"""Agent work queue: AI jobs that an agent (e.g. a Claude-led T3 "KB worker" using GLM 5.3 Flash)
does instead of the API model. See docs/AGENT_JOBS.md.

Files (one JSON file per job, moved between folders with atomic renames):

    data/<kb>/jobs/pending/<id>.json    waiting for an agent
    data/<kb>/jobs/claimed/<id>.json    an agent holds it until lease_until
    data/<kb>/jobs/done/<id>.json       result submitted and valid; the next run uses it
    data/<kb>/jobs/failed/<id>.json     max_attempts bad results or expired leases; the chain goes on
    data/<kb>/jobs/deferred_sources.json  sources whose card/facts wait for jobs (pipeline resumes them)

A job carries its whole prompt (system + user) and JSON schema, so the agent needs nothing else.
The id is a hash of job + prompt: the same request in the next run finds the same job.
Results are checked here exactly like API replies (schema; quotes must occur in the job text),
and then flow through the same code as API results (quote verification, review rules).
"""
from __future__ import annotations

import contextvars
import datetime as dt
import json
import os
import re
from dataclasses import dataclass
from pathlib import Path
from typing import Any

from .config import Settings
from .mdstore import fold

# data/<kb>/jobs of the KB being worked on (set by KB.activate_schema)
CURRENT: contextvars.ContextVar[Path | None] = contextvars.ContextVar("intelkb_jobs_dir", default=None)
STATES = ("pending", "claimed", "done", "failed")
JOB_ID = re.compile(r"[0-9a-f]{24}")       # routing.job_key: sha256 hex, 24 characters


def valid_id(jid) -> bool:
    """Only ids of the job_key form reach the file system (no path traversal through job_id)."""
    return isinstance(jid, str) and JOB_ID.fullmatch(jid) is not None


def _now() -> dt.datetime:
    return dt.datetime.now().replace(microsecond=0)


def _iso(t: dt.datetime) -> str:
    return t.isoformat(timespec="seconds")


def enabled(s: Settings) -> bool:
    """The agent work queue is used only when switched on ([agent_jobs] enabled = true)."""
    return bool(s.get("agent_jobs.enabled", False))


def jobs_dir(s: Settings, kb_name: str | None = None) -> Path:
    if kb_name:
        return s.kb_index(kb_name).parent / "jobs"
    cur = CURRENT.get()
    if cur is not None:
        return cur
    return s.resolve(s.get("workspace.root", "../data")) / "_jobs"


@dataclass
class Got:
    status: str                  # done | waiting | expired | failed
    job_id: str
    result: Any = None
    model: str | None = None


class Queue:
    def __init__(self, root: Path, s: Settings | None = None):
        self.root = Path(root)
        g = (lambda k, d: s.get(f"agent_jobs.{k}", d)) if s else (lambda k, d: d)
        self.lease_minutes = int(g("lease_minutes", 30))
        self.max_attempts = int(g("max_attempts", 3))
        self.max_wait_hours = float(g("max_wait_hours", 48))
        self.keep_days = int(g("keep_done_days", 14))

    def _p(self, state: str, jid: str) -> Path:
        if state not in STATES:
            raise ValueError(f"unknown job state {state!r}")
        if not isinstance(jid, str) or not jid or not re.fullmatch(r"[A-Za-z0-9_-]{1,64}", jid):
            raise ValueError(f"bad job id {str(jid)[:80]!r}")
        return self.root / state / f"{jid}.json"

    def _read(self, p: Path) -> dict | None:
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            return None

    def _write(self, state: str, rec: dict) -> Path:
        p = self._p(state, rec["id"])
        p.parent.mkdir(parents=True, exist_ok=True)
        tmp = p.with_suffix(".tmp")
        tmp.write_text(json.dumps(rec, ensure_ascii=False, indent=1), encoding="utf-8")
        os.replace(tmp, p)
        return p

    def _move(self, rec: dict, src: str, dst: str) -> None:
        self._write(dst, rec)
        if src != dst:
            try:
                self._p(src, rec["id"]).unlink()
            except FileNotFoundError:
                pass

    def find(self, jid: str) -> tuple[str, dict] | None:
        for st in STATES:
            rec = self._read(self._p(st, jid))
            if rec is not None:
                return st, rec
        return None

    # ---- pipeline side
    def add(self, jid: str, job: str, task: str, system: str, user: str, schema: dict | None, kb: str = "") -> dict:
        rec = {"id": jid, "job": job, "task": task, "kb": kb, "created": _iso(_now()), "attempts": 0,
               "max_attempts": self.max_attempts, "system": system, "user": user, "schema": schema,
               "agent": None, "lease_until": None, "problems": [], "result": None}
        self._write("pending", rec)
        return rec

    def get(self, jid: str, job: str, task: str, system: str, user: str, schema: dict | None) -> Got:
        found = self.find(jid)
        if found is None:
            self.add(jid, job, task, system, user, schema, self.root.parent.name)
            return Got("waiting", jid)
        st, rec = found
        if st == "done":
            return Got("done", jid, rec.get("result"), rec.get("model") or (f"agent:{rec.get('agent')}"))
        if st == "failed":
            return Got("failed", jid)
        age = (_now() - dt.datetime.fromisoformat(rec["created"])).total_seconds() / 3600
        if age > self.max_wait_hours:
            rec["problems"] = (rec.get("problems") or []) + [f"no result after {self.max_wait_hours:g} h"]
            self._move(rec, st, "failed")
            return Got("expired", jid)
        return Got("waiting", jid)

    # ---- agent side
    def reclaim(self) -> int:
        """Claimed jobs whose lease ran out go back to pending (or to failed after max_attempts)."""
        n = 0
        for p in sorted((self.root / "claimed").glob("*.json")):
            rec = self._read(p)
            if not rec or not rec.get("lease_until"):
                continue
            if dt.datetime.fromisoformat(rec["lease_until"]) < _now():
                rec["attempts"] = int(rec.get("attempts", 0)) + 1
                rec["problems"] = (rec.get("problems") or []) + [f"lease expired ({rec.get('agent')})"]
                rec["agent"], rec["lease_until"] = None, None
                self._move(rec, "claimed", "failed" if rec["attempts"] >= rec.get("max_attempts", 3) else "pending")
                n += 1
        return n

    def claim(self, kinds: list[str] | None, agent: str) -> dict | None:
        self.reclaim()
        for p in sorted((self.root / "pending").glob("*.json"), key=lambda q: q.stat().st_mtime):
            rec = self._read(p)
            if not rec or (kinds and rec.get("job") not in kinds):
                continue
            dst = self._p("claimed", rec["id"])
            dst.parent.mkdir(parents=True, exist_ok=True)
            try:
                os.replace(p, dst)               # atomic: two agents never get the same job
            except OSError:                      # gone, or held by another process (Windows PermissionError)
                continue
            rec["agent"] = agent
            rec["lease_until"] = _iso(_now() + dt.timedelta(minutes=self.lease_minutes))
            self._write("claimed", rec)
            return rec
        return None

    def submit(self, jid: str, result: Any, agent: str = "", model: str | None = None) -> dict:
        """Accepted only for a job claimed (next_job) by this same agent and still in its claimed folder."""
        if not valid_id(jid):
            return {"ok": False, "problems": [f"bad job id {str(jid)[:80]!r}: use the job_id from next_job"]}
        found = self.find(jid)
        if found is None:
            return {"ok": False, "problems": [f"unknown job {jid}"]}
        st, rec = found
        if st in ("done", "failed"):
            return {"ok": False, "problems": [f"job {jid} is already {st}"]}
        if st != "claimed":
            return {"ok": False, "problems": [f"job {jid} is not claimed: take it with next_job first"]}
        if not agent or str(rec.get("agent") or "") != str(agent):
            return {"ok": False, "problems": [f"job {jid} is claimed by another agent"]}
        problems: list[str] = []
        if isinstance(result, str):
            from .llm import LLMError, _extract_json
            try:
                result = _extract_json(result)
            except LLMError as e:
                result, problems = None, [str(e)]
        if result is None:
            problems = problems or ["empty result"]
        else:
            problems = check(rec, result)
        if problems:
            rec["attempts"] = int(rec.get("attempts", 0)) + 1
            rec["problems"] = (rec.get("problems") or []) + problems[:5]
            left = rec.get("max_attempts", 3) - rec["attempts"]
            if st == "claimed" and left > 0:      # same agent may fix it within its lease
                self._write("claimed", rec)
            else:
                rec["agent"], rec["lease_until"] = None, None
                self._move(rec, st, "pending" if left > 0 else "failed")
            return {"ok": False, "problems": problems, "attempts_left": max(0, left)}
        rec.update(result=result, agent=agent, model=model,
                   finished=_iso(_now()), lease_until=None)
        self._move(rec, st, "done")
        return {"ok": True}

    def status(self) -> dict:
        out: dict = {}
        for st in STATES:
            by: dict[str, int] = {}
            for p in (self.root / st).glob("*.json"):
                rec = self._read(p) or {}
                by[rec.get("job", "?")] = by.get(rec.get("job", "?"), 0) + 1
            out[st] = {"total": sum(by.values()), "by_job": by}
        return out

    def cleanup(self) -> int:
        n = 0
        cut = _now() - dt.timedelta(days=self.keep_days)
        for st in ("done", "failed"):
            for p in (self.root / st).glob("*.json"):
                if dt.datetime.fromtimestamp(p.stat().st_mtime) < cut:
                    p.unlink(missing_ok=True)
                    n += 1
        return n

    # ---- deferred sources (pipeline): card/facts of these snapshots wait for agent jobs
    def _dpath(self) -> Path:
        return self.root / "deferred_sources.json"

    def deferred_sources(self) -> list[dict]:
        p = self._dpath()
        try:
            return json.loads(p.read_text(encoding="utf-8")) if p.exists() else []
        except (OSError, json.JSONDecodeError):
            return []

    def set_deferred_sources(self, items: list[dict]) -> None:
        p = self._dpath()
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")

    def defer_source(self, sid: str, version: int, job_id: str) -> None:
        items = [d for d in self.deferred_sources() if not (d["source_id"] == sid and d["version"] == version)]
        items.append({"source_id": sid, "version": version, "job": job_id, "since": _iso(_now())})
        self.set_deferred_sources(items)


def _quotes(obj: Any, skip: frozenset = frozenset()) -> list[str]:
    out: list[str] = []
    if isinstance(obj, dict):
        for k, v in obj.items():
            if k == "quote" and isinstance(v, str):
                out.append(v)
            elif k not in skip:
                out += _quotes(v, skip)
    elif isinstance(obj, list):
        for v in obj:
            out += _quotes(v, skip)
    return out


# Quotes that the pipeline itself checks and drops one by one, so a wrong one must not fail the whole job:
# card questions (D5, cards.py keeps a question only when its quote is in the document).
_SKIP_QUOTES = {"card": frozenset({"questions"})}


def check(rec: dict, result: Any) -> list[str]:
    """Same checks as an API reply: the job's schema; plus every "quote" must occur in the job's
    text (the pipeline later verifies and snaps quotes against the source as for API results)."""
    from .schemas import validate
    problems = validate(result, rec.get("schema"))
    if problems:
        return problems
    text = " ".join(fold(rec.get("user") or "").split())
    for q in _quotes(result, _SKIP_QUOTES.get(rec.get("task") or "", frozenset())):
        fq = " ".join(fold(q).split())
        if fq and fq not in text:
            problems.append(f"quote not found in the job text: {q[:80]!r}")
            if len(problems) >= 5:
                break
    return problems


def request(s: Settings, job: str, task: str, system: str, user: str, schema: dict | None) -> Got:
    from .routing import job_key
    return Queue(jobs_dir(s), s).get(job_key(job, task, system, user), job, task, system, user, schema)


def prompt_for(rec: dict) -> dict:
    """What next_job hands an agent."""
    return {"job_id": rec["id"], "job": rec["job"], "kb": rec.get("kb"), "lease_until": rec.get("lease_until"),
            "attempts": rec.get("attempts", 0), "previous_problems": (rec.get("problems") or [])[-5:],
            "system": rec["system"], "user": rec["user"], "schema": rec.get("schema"),
            "how": "Do the task in 'system' on the text in 'user'. Reply by calling submit_job(job_id, result) "
                   "with the JSON object only. Quotes must be copied exactly from 'user'."}

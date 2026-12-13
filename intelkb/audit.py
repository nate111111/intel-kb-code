"""Audit log of every MCP tool call and every auth failure (research I1, controls C5/C7).

[audit]
enabled = true
dir = "../logs/audit"          # one file per day: audit-YYYY-MM-DD.jsonl
include_args = false           # false: only hashes of the arguments (no query text on disk)
anchor_in_git = false          # true: the nightly run writes the chain's last hash into each KB repo
keep_days = 0                  # 0 = keep every file

One JSON line per event: time, agent, kind (agent | shared | anonymous), token id, client IP, tool,
kb, args_sha, query_sha, ok, error, ms, fact_ids and source_ids returned, plus `prev` and `hash`.
Each line's hash covers the line and the previous line's hash (a hash chain across days), so a
removed or edited line is found by `intelkb audit verify`. Never stores a token.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import threading
from pathlib import Path

FACT = re.compile(r"\bf-[0-9a-f]{8}\b")
DOC = re.compile(r"\bdoc-[0-9a-f]{10}\b")
_lock = threading.Lock()
GENESIS = "0" * 64


def enabled(s) -> bool:
    return bool(s.get("audit.enabled", True))


def audit_dir(s) -> Path:
    return s.resolve(s.get("audit.dir", "../logs/audit") or "../logs/audit")


def _sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, ensure_ascii=False, default=str).encode("utf-8")).hexdigest()


def ids(obj, limit: int = 200) -> tuple[list[str], list[str]]:
    text = obj if isinstance(obj, str) else json.dumps(obj, ensure_ascii=False, default=str)
    return list(dict.fromkeys(FACT.findall(text)))[:limit], list(dict.fromkeys(DOC.findall(text)))[:limit]


def _files(d: Path) -> list[Path]:
    return sorted(d.glob("audit-*.jsonl")) if d.exists() else []


def _last_hash(d: Path) -> str:
    for p in reversed(_files(d)):
        try:
            with open(p, "rb") as fh:
                fh.seek(0, 2)
                size = fh.tell()
                fh.seek(max(0, size - 65536))
                lines = [x for x in fh.read().decode("utf-8", "replace").splitlines() if x.strip()]
            for line in reversed(lines):
                try:
                    return json.loads(line)["hash"]
                except (ValueError, KeyError):
                    continue
        except OSError:
            continue
    return GENESIS


def write(s, event: dict) -> dict | None:
    """Append one event to today's file (hash-chained). Never raises."""
    if not enabled(s):
        return None
    try:
        from .locks import write_lock
        d = audit_dir(s)
        d.mkdir(parents=True, exist_ok=True)
        now = dt.datetime.now()
        rec = {"ts": now.isoformat(timespec="milliseconds"), **event}
        with _lock, write_lock(d / ".audit.lock", 30, "audit"):
            rec["prev"] = _last_hash(d)
            rec["hash"] = _sha({k: v for k, v in rec.items() if k != "hash"})
            with open(d / f"audit-{now:%Y-%m-%d}.jsonl", "a", encoding="utf-8", newline="\n") as fh:
                fh.write(json.dumps(rec, ensure_ascii=False, default=str) + "\n")
        return rec
    except Exception:          # noqa: BLE001  the audit must never break a tool call
        return None


def tool_event(s, ident, tool: str, args: dict, ok: bool, result=None, error: str = "", ms: float = 0.0) -> dict | None:
    args = {k: v for k, v in (args or {}).items()}
    ev = {"event": "tool", "agent": ident.agent, "kind": ident.kind, "token_id": ident.token_id,
          "client": ident.client, "tool": tool, "kb": args.get("kb"), "args_sha": _sha(args),
          "ok": bool(ok), "ms": round(ms, 1)}
    if "query" in args:
        ev["query_sha"] = _sha(str(args.get("query")))
    if s.get("audit.include_args", False):
        ev["args"] = args
    if error:
        ev["error"] = str(error)[:300]
    if ident.note:
        ev["note"] = ident.note
    if result is not None:
        ev["fact_ids"], ev["source_ids"] = ids(result)
    return write(s, ev)


def auth_failure(s, client: str, reason: str, path: str = "") -> dict | None:
    return write(s, {"event": "auth_failure", "client": client, "reason": reason[:200], "path": path})


def admin_event(s, what: str, detail: dict) -> dict | None:
    """Token issued or revoked, hold set, purge, ... (never a secret)."""
    return write(s, {"event": "admin", "what": what, **detail})


# ---- reading --------------------------------------------------------------------------------------
def read(s, days: float | None = None) -> list[dict]:
    d = audit_dir(s)
    since = dt.datetime.now() - dt.timedelta(days=days) if days else None
    out = []
    for p in _files(d):
        if since and p.stem[6:] < (since - dt.timedelta(days=1)).strftime("%Y-%m-%d"):
            continue
        for line in p.read_text(encoding="utf-8").splitlines():
            if not line.strip():
                continue
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if since and str(r.get("ts", "")) < since.isoformat():
                continue
            out.append(r)
    return out


def verify(s) -> dict:
    """Check the whole chain. Returns {ok, lines, files, problems}."""
    # keep_days > 0: the first kept line may follow removed files, so its `prev` is not checked
    prev = None if int(s.get("audit.keep_days", 0) or 0) > 0 else GENESIS
    n, problems = 0, []
    files = _files(audit_dir(s))
    for p in files:
        for i, line in enumerate(p.read_text(encoding="utf-8").splitlines(), 1):
            if not line.strip():
                continue
            n += 1
            try:
                r = json.loads(line)
            except ValueError:
                problems.append(f"{p.name}:{i} not JSON")
                continue
            if prev is not None and r.get("prev") != prev:
                problems.append(f"{p.name}:{i} chain broken (a line before it was removed or changed)")
            if _sha({k: v for k, v in r.items() if k != "hash"}) != r.get("hash"):
                problems.append(f"{p.name}:{i} line changed after it was written")
            prev = r.get("hash", "")
    return {"ok": not problems, "lines": n, "files": len(files), "last_hash": prev or GENESIS, "problems": problems[:50]}


def report(s, days: float = 1) -> dict:
    """Calls per agent and tool, denials, errors, auth failures (for people and the watchdog)."""
    rows = read(s, days)
    agents: dict[str, dict] = {}
    fails: dict[str, int] = {}
    for r in rows:
        if r.get("event") == "auth_failure":
            fails[str(r.get("client"))] = fails.get(str(r.get("client")), 0) + 1
            continue
        if r.get("event") != "tool":
            continue
        a = agents.setdefault(str(r.get("agent")), {"calls": 0, "errors": 0, "denied": 0, "tools": {}})
        a["calls"] += 1
        a["tools"][r.get("tool")] = a["tools"].get(r.get("tool"), 0) + 1
        if not r.get("ok"):
            a["errors"] += 1
            if str(r.get("error", "")).startswith(("denied", "rate limit")):
                a["denied"] += 1
    return {"days": days, "events": len(rows), "agents": agents, "auth_failures": sum(fails.values()),
            "auth_failures_by_client": fails}


def prune(s) -> int:
    keep = int(s.get("audit.keep_days", 0) or 0)
    if keep <= 0:
        return 0
    cut = (dt.date.today() - dt.timedelta(days=keep)).isoformat()
    n = 0
    for p in _files(audit_dir(s)):
        if p.stem[6:] < cut:
            p.unlink(missing_ok=True)
            n += 1
    return n


def anchor(kb) -> dict | None:
    """Append the chain's last hash to the KB repo (governance/audit-anchors.jsonl); the caller commits."""
    d = audit_dir(kb.s)
    h = _last_hash(d)
    if h == GENESIS:
        return None
    p = kb.repo_path / "governance" / "audit-anchors.jsonl"
    p.parent.mkdir(parents=True, exist_ok=True)
    rec = {"date": dt.date.today().isoformat(), "last_hash": h}
    if p.exists() and p.read_text(encoding="utf-8").strip().endswith(json.dumps(rec, ensure_ascii=False)):
        return rec
    with open(p, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec

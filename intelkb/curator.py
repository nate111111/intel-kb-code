"""Curator: checks the KB, routes proposals (auto-merge vs human), handles agent proposals,
and stamps approvals after merge requests are merged."""
from __future__ import annotations

import datetime as dt
import subprocess
from pathlib import Path

from . import mdstore
from .facts import Proposal

STATUSES = {"verified", "single_source", "ai_verified", "disputed", "superseded", "retired", "needs_recheck"}


def check(kb) -> list[dict]:
    """Validate the verified layer: ontology types, properties, evidence quotes, references."""
    issues = []
    onto, store, citer = kb.ontology, kb.store, kb.citer
    for e in store.all():
        where = store.path_of(e.id).relative_to(kb.repo_path).as_posix()
        if not onto.is_class(e.type) and e.type != "Thing":
            issues.append({"file": where, "entity": e.id, "issue": f"type '{e.type}' not in ontology"})
        elif onto.is_deprecated(e.type):
            issues.append({"file": where, "entity": e.id, "severity": "warning",
                           "issue": f"type '{e.type}' is deprecated; run intelkb ontology-migrate"})
        ids = set()
        for f in e.facts:
            fid = f.get("id")
            if fid in ids:
                issues.append({"file": where, "fact": fid, "issue": "duplicate fact id"})
            ids.add(fid)
            if f.get("status") not in STATUSES:
                issues.append({"file": where, "fact": fid, "issue": f"bad status '{f.get('status')}'"})
            if not onto.is_prop(f.get("property", "")):
                issues.append({"file": where, "fact": fid, "issue": f"property '{f.get('property')}' not in ontology"})
            elif onto.is_deprecated(f.get("property", "")) and f.get("status") not in ("retired", "superseded"):
                issues.append({"file": where, "fact": fid, "severity": "warning",
                               "issue": f"property '{f.get('property')}' is deprecated"
                                        + (f" (use {onto.current(f['property'])}; run intelkb ontology-migrate)"
                                           if onto.current(f["property"]) else "")})
            p = onto.props.get(f.get("property", ""))
            if p and p.kind == "object" and store.get(str(f.get("value"))) is None:
                issues.append({"file": where, "fact": fid, "issue": f"value '{f.get('value')}' is not a known entity"})
            if f.get("status") != "retired" and not f.get("evidence"):
                issues.append({"file": where, "fact": fid, "issue": "no evidence"})
            for ev in f.get("evidence", []):
                try:
                    r = citer.verify(ev["quote"], ev["cite"])
                    if not r.ok:
                        issues.append({"file": where, "fact": fid, "issue": f"quote not found at {ev['cite']}"})
                except Exception as ex:
                    issues.append({"file": where, "fact": fid, "issue": f"bad citation {ev.get('cite')}: {ex}"})
            if f.get("status") in ("verified", "single_source") and f.get("verified_by") in (None, "", "pending-review") \
                    and kb.git.current() == kb.git.main:
                issues.append({"file": where, "fact": fid, "issue": "approved status without approver",
                               "severity": "warning"})
            if f.get("status") == "ai_verified" and not str(f.get("verified_by", "")).startswith(("ai:", "auto")) \
                    and f.get("verified_by") != "pending-review":
                issues.append({"file": where, "fact": fid, "issue": "ai_verified without an AI/auto reviewer",
                               "severity": "warning"})
            if f.get("status") == "superseded" and not f.get("superseded_by"):
                issues.append({"file": where, "fact": fid, "issue": "superseded without superseded_by",
                               "severity": "warning"})
    return issues


def route(proposals: list[Proposal], auto_kinds: list[str]) -> tuple[list[Proposal], list[Proposal]]:
    """Legacy split by kind. The review policy (review.decide) now routes candidates before promotion."""
    auto = [p for p in proposals if p.kind in auto_kinds and not p.flags]
    human = [p for p in proposals if p not in auto]
    return auto, human


def mr_body(proposals: list[Proposal], store, citer, header: str, usage: dict | None = None,
            notes: dict | None = None) -> str:
    """usage: fact id -> times agents used it (most used first). notes: fact id -> why a person sees it."""
    lines = [header, "", "Merging this request approves the facts below. Edit the entity files in this branch to "
             "correct anything before merging; close it to reject.", ""]
    if usage:
        proposals = sorted(proposals, key=lambda p: -usage.get(p.fact_id or "", 0))
    for p in proposals:
        lines.append(f"- **{p.kind}** `{p.entity_id}`" + (f" `{p.fact_id}`" if p.fact_id else "") + f": {p.summary}")
        if p.fact_id:
            hit = store.find_fact(p.fact_id)
            if hit:
                for ev in hit[1].get("evidence", [])[-2:]:
                    try:
                        d = citer.describe(ev["cite"])
                        link = f" [open]({d['link']})" if d.get("link") else ""
                        lines.append(f"  - > {ev['quote']}  \n    {d['title']} (v{d['version']}), {d['label']}{link}")
                    except Exception:
                        lines.append(f"  - > {ev['quote']} ({ev['cite']})")
                tc = _tradecraft_line(store, hit[1])
                if tc:
                    lines.append(f"  - Tradecraft: {tc}")
        for fl in p.flags:
            lines.append(f"  - FLAG: {fl}")
        if notes and p.fact_id in notes:
            lines.append(f"  - Why you see this: {notes[p.fact_id]}")
        if usage and usage.get(p.fact_id or "", 0):
            lines.append(f"  - Used by agents: {usage[p.fact_id]} times")
    return "\n".join(lines)


def _tradecraft_line(store, f: dict) -> str:
    """Source grades, independent originators, as-of and time words for the review screen (tradecraft.py)."""
    try:
        from . import tradecraft
        from .sources import Registry
        if not tradecraft.on(None, "enabled"):
            return ""
        cfg = tradecraft.load(store.repo)
        reg = Registry(store.repo)
        c = tradecraft.corroborate(store.repo, f, None, reg, cfg)
        parts = [f"{c['independent']} independent originator(s) of {c['sources']} source(s)"]
        grades = sorted({tradecraft.grade_text(cfg, tradecraft.source_grading(reg, str(ev.get('cite', '')).split('@')[0]))
                         or "ungraded" for ev in f.get("evidence", [])})
        parts.append("source grade " + "; ".join(grades))
        dates = sorted({str(ev.get("as_of")) for ev in f.get("evidence", []) if ev.get("as_of")})
        if dates:
            parts.append("as of " + ", ".join(dates[-3:]))
        words = sorted({w for ev in f.get("evidence", []) for w in ev.get("time_qualifiers") or []})
        if words:
            parts.append("time words: " + ", ".join(words))
        if c["circular"]:
            parts.append("CIRCULAR: " + "; ".join(c["circular"][:2]))
        return "; ".join(parts)
    except Exception:
        return ""


def agent_proposal(kb, agent: str, subject: str, subject_type: str, prop: str, value: str,
                   quote: str, cite_or_source: str, value_type: str | None = None, note: str = "",
                   llm=None) -> dict:
    """Validate an agent's proposed fact and return the changes to write (no git here)."""
    onto = kb.ontology
    errors = []
    if not onto.is_class(subject_type):
        errors.append(f"subject_type '{subject_type}' not in ontology")
    if not onto.is_prop(prop):
        errors.append(f"property '{prop}' not in ontology")
    r = kb.citer.verify(quote, cite_or_source)
    if not r.ok:
        errors.append(f"quote check failed: {r.reason}")
    if errors:
        return {"ok": False, "errors": errors, "suggestions": getattr(r, "suggestions", [])}
    flags = []
    if llm is not None:
        try:
            from . import prompts
            ans = llm.json("support", prompts.SUPPORT_SYSTEM,
                           prompts.as_data("claim and quote", f"CLAIM: {subject} {prop.replace('_', ' ')} {value}\nQUOTE: {r.quote}"))
            if ans.get("supported") is False:
                flags.append(f"quote may not support the claim: {ans.get('reason', '')}"[:200])
        except Exception:
            pass
    as_of = (None, "unknown")
    try:
        from .facts import evidence_date
        sid, rest = r.key.split("@", 1)
        as_of = evidence_date(kb.repo_path, kb.registry.snapshot(sid, int(rest[1:].split("#")[0])))
    except Exception:
        pass
    cand = {"id": "c-agent-" + mdstore.sha(f"{agent}{subject}{prop}{value}{r.key}", 8), "subject": subject,
            "subject_type": subject_type, "property": prop, "object": value, "object_type": value_type,
            "quote": r.quote, "cite": r.key, "quote_sha": r.quote_sha, "source_title": r.title,
            "flags": [], "review_flags": flags, "status": "candidate",
            "extracted_by": {"agent": agent, "at": dt.date.today().isoformat(), "note": note}}
    if as_of[0]:
        cand["as_of"], cand["as_of_source"] = as_of
    from . import tradecraft                     # time words in the quote ("planned", "since"; time.yaml)
    if tradecraft.on(kb.s, "time_qualifiers"):
        tradecraft.apply_time(cand, tradecraft.load(kb.repo_path))
    return {"ok": True, "candidate": cand}


def stamp_approvals(kb) -> list[str]:
    """After merges: replace verified_by 'pending-review' with the person who merged (git history).
    A person approving an ai_verified fact makes it verified / single_source. Human decisions on
    items the review policy is tracking are written to review/decisions.jsonl."""
    stamped = []
    who_by_fact: dict[str, str] = {}
    store = kb.store
    for e in store.all():
        path = store.path_of(e.id)
        changed = False
        for f in e.facts:
            if f.get("verified_by") != "pending-review":
                continue
            who = _merger(kb.repo_path, path) or "approved-via-merge"
            f["verified_by"] = who
            f["verified_at"] = dt.date.today().isoformat()
            if f.get("status") == "ai_verified":
                from . import tradecraft          # independent originators (F2)
                f["status"] = tradecraft.status_for(kb.repo_path, f, kb.s, kb.registry)
            stamped.append(f["id"]); changed = True
            who_by_fact[f["id"]] = who
        if changed:
            store.upsert(e, "intelkb-bot")
    try:
        from . import review
        review.record_human(kb, who_by_fact)
    except Exception:            # never block stamping on the decision log
        pass
    return stamped


def _merger(repo: Path, path: Path) -> str | None:
    r = subprocess.run(["git", "log", "-1", "--first-parent", "--merges", "--format=%an", "--", path.relative_to(repo).as_posix()],
                       cwd=repo, capture_output=True, text=True, encoding="utf-8", errors="replace")
    name = r.stdout.strip()
    return name if name and name != "intelkb-bot" else None


def retire(kb, fid: str, reason: str, by: str) -> bool:
    hit = kb.store.find_fact(fid)
    if not hit:
        return False
    e, f = hit
    f["status"] = "retired"
    f["retired_at"] = dt.date.today().isoformat()
    f["retired_reason"] = reason
    kb.store.upsert(e, by)
    return True

"""Reports of wrong facts from agents and people (research I6, control C10).

The MCP tool `report_wrong_fact` and `intelkb reports add` append one line to
data/<kb>/reports.jsonl (local, not in Git; included in backups). Nothing changes in the KB by
itself: a person checks the report (`intelkb reports list`), fixes the fact through the normal
review flow if needed, and closes it (`intelkb reports close <id> --note ...`). Open reports are
listed in the digest and by the watchdog.

[reports]
enabled = true                 # false: the tool refuses
mark_needs_recheck = false     # true: a report also sets the fact to needs_recheck (a direct commit
                               #   on main, logged in log.md); agents then see the fact as unsure
"""
from __future__ import annotations

import datetime as dt
import json
import secrets as _rand
from pathlib import Path


def path(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "reports.jsonl"


def _read(kb) -> list[dict]:
    p = path(kb)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        try:
            out.append(json.loads(line))
        except ValueError:
            continue
    return out


def _write_all(kb, rows: list[dict]) -> None:
    p = path(kb)
    tmp = p.with_suffix(".tmp")
    tmp.write_text("".join(json.dumps(r, ensure_ascii=False) + "\n" for r in rows), encoding="utf-8", newline="\n")
    tmp.replace(p)


def add(kb, reporter: str, fact_id: str, problem: str, correct_value: str = "", quote: str = "",
        source: str = "") -> dict:
    if not kb.s.get("reports.enabled", True):
        return {"ok": False, "status": "disabled", "reason": "reports are switched off ([reports] enabled = false)"}
    hit = kb.store.find_fact(fact_id)
    if not hit:
        return {"ok": False, "status": "unknown_fact",
                "reason": f"No fact '{fact_id}'. Fact ids look like f-1a2b3c4d (from search, get_entity, find_facts)."}
    if not (problem or "").strip():
        return {"ok": False, "status": "no_problem", "reason": "Say what is wrong with the fact (problem=...)."}
    e, f = hit
    rep = {"id": "r-" + _rand.token_hex(4), "at": dt.datetime.now().isoformat(timespec="seconds"),
           "by": reporter or "unknown", "fact_id": fact_id, "entity": e.id, "property": f.get("property"),
           "value": f.get("value"), "fact_status": f.get("status"), "problem": problem.strip()[:2000],
           "correct_value": (correct_value or "")[:500], "status": "open"}
    if quote:                       # optional evidence for the correction: checked like any quote
        v = kb.citer.verify(quote, source or None).as_dict()
        rep["evidence"] = {"quote": quote[:1000], "cite": v.get("key") if v.get("ok") else None,
                           "quote_ok": bool(v.get("ok"))}
    path(kb).parent.mkdir(parents=True, exist_ok=True)
    with open(path(kb), "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(rep, ensure_ascii=False) + "\n")
    from . import kblog
    kblog.log_event(kb, "report", f"{rep['id']} by {rep['by']}: {fact_id} ({e.id} {f.get('property')}) {problem[:120]}")
    if kb.s.get("reports.mark_needs_recheck", False) and f.get("status") not in ("retired", "superseded"):
        f["status_before_report"] = f.get("status")
        f["status"] = "needs_recheck"
        kb.store.upsert(e, f"report {rep['id']}")
        try:
            if kb.git.commit_all(f"Report {rep['id']}: {fact_id} needs recheck"):
                kb.git.push_main()
        except Exception:           # noqa: BLE001  the report itself is saved
            pass
        rep["marked_needs_recheck"] = True
    return {"ok": True, "report": rep["id"], "status": "open",
            "next_step": "A person will check the fact. Until then treat it with care; do not restate it as certain."}


def listing(kb, status: str | None = "open") -> list[dict]:
    return [r for r in _read(kb) if status in (None, "all") or r.get("status") == status]


def close(kb, rid: str, note: str, by: str) -> bool:
    rows = _read(kb)
    hit = False
    for r in rows:
        if r.get("id") == rid and r.get("status") == "open":
            r.update(status="closed", closed_at=dt.datetime.now().isoformat(timespec="seconds"), closed_by=by,
                     note=note)
            hit = True
    if hit:
        _write_all(kb, rows)
        from . import kblog
        kblog.log_event(kb, "report", f"{rid} closed by {by}: {note[:120]}")
    return hit


def digest_lines(kb) -> list[str]:
    """Open reports for the morning digest (no fact text beyond property and value)."""
    rows = listing(kb)
    if not rows:
        return []
    out = ["", f"## Wrong-fact reports ({len(rows)} open; `intelkb reports list`)", ""]
    for r in rows[:15]:
        out.append(f"- {r['id']} ({r['at'][:10]}, {r['by']}): `{r['fact_id']}` {r['entity']} {r['property']}: "
                   f"{str(r['problem'])[:120]}")
    return out

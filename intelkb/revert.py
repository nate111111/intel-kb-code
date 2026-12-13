"""intelkb revert: undo what one reviewer approved in a period, as a merge request.

Uses review/decisions.jsonl (who approved what, when) and the current KB files:
  facts approved by that reviewer     -> retired, reason "reverted: <who> <period>" (history kept)
  an extra source added (add_source)  -> that piece of evidence removed from the fact
  a supersession                      -> the new fact retired, the old fact restored
  wiki / concept / comparison pages   -> restored to the version before the period (or removed
                                         if they did not exist then)
  findings                            -> marked retired
Nothing is pushed to main: everything goes to a new branch revert/<date>-<who> and a merge
request that a person merges. `--dry-run` only lists what would change.

Only changes that are still as that reviewer left them are reverted: a fact a person has since
approved (verified_by a person) is skipped and listed as such.
"""
from __future__ import annotations

import datetime as dt
import json
import re
from pathlib import Path

from . import kblog, mdstore, review
from .entities import EntityStore

PAGE_KINDS = ("wiki_page", "concept_page", "comparison")
_CITE = re.compile(r"\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\]\s*$")


def normalize_by(by: str) -> str:
    """'ai', 'auto', 'human', 'ai:<model>', 'human:<name>' as given; a bare name means 'human:<name>'."""
    b = str(by or "").strip()
    if b in ("ai", "auto", "human") or ":" in b:
        return b
    return f"human:{b}" if b else b


def _matches_by(by: str, want: str) -> bool:
    by = str(by or "")
    if want == "ai":
        return by.startswith("ai:")
    if want == "human":
        return by.startswith("human:")
    return by == want


def _in_period(at: str, since: str | None, until: str | None) -> bool:
    day = str(at or "")[:10]
    return (not since or day >= since) and (not until or day <= until)


def _read(path: Path) -> list[dict]:
    rows = []
    if path.exists():
        for line in path.read_text(encoding="utf-8").splitlines():
            try:
                rows.append(json.loads(line))
            except ValueError:
                continue
    return rows


def select(kb, by: str, since: str | None = None, until: str | None = None,
           kinds: list[str] | None = None) -> list[dict]:
    """Decisions that applied a change: approvals by `by` in the period (not shadow advice, not
    audit-sample items, which a person decided)."""
    out: dict[str, dict] = {}
    for r in _read(review.decisions_path(kb.repo_path)):
        if r.get("decision") != "approve" or r.get("shadow") or r.get("kind") == "meaning":
            continue
        if not _matches_by(r.get("by"), by) or not _in_period(r.get("at"), since, until):
            continue
        if kinds and r.get("kind") not in kinds:
            continue
        if r.get("audit") and not str(r.get("by", "")).startswith("human:"):
            continue                           # an audited AI approval was decided by a person
        out[str(r["id"])] = r                  # latest wins
    return list(out.values())


def _who(by: str, since: str | None, until: str | None) -> str:
    return f"{by} {since or 'start'}..{until or 'today'}"


def _plan_fact(store: EntityStore, r: dict, by: str, reason: str) -> dict:
    hit = store.find_fact(r["id"])
    item = {"id": r["id"], "kind": r.get("kind"), "item": r.get("item"), "at": r.get("at"), "by": r.get("by")}
    if not hit:
        return {**item, "action": "skip", "why": "fact not found (already removed?)"}
    e, f = hit
    if r.get("kind") == "add_source":
        m = _CITE.search(str(r.get("item") or ""))
        cite = m.group(1) if m else None
        if not cite or not any(ev.get("cite") == cite for ev in f.get("evidence") or []):
            return {**item, "action": "skip", "why": "evidence not found"}
        return {**item, "action": "remove_evidence", "cite": cite, "entity": e.id}
    vb = str(f.get("verified_by") or "")
    if f.get("status") == "retired":
        return {**item, "action": "skip", "why": "already retired"}
    if by != "human" and not by.startswith("human:") and not vb.startswith(("ai:", "auto")):
        return {**item, "action": "skip", "why": f"since approved by a person ({vb})"}
    act = "retire_supersede" if r.get("kind") == "supersede" else "retire"
    return {**item, "action": act, "entity": e.id, "reason": reason}


def _apply_fact(store: EntityStore, p: dict) -> None:
    hit = store.find_fact(p["id"])
    if not hit:
        return
    e, f = hit
    today = dt.date.today().isoformat()
    if p["action"] == "remove_evidence":
        f["evidence"] = [ev for ev in f.get("evidence") or [] if ev.get("cite") != p["cite"]]
        if not f["evidence"]:
            f.update(status="retired", retired_at=today, retired_reason="reverted: its only evidence was removed")
        store.upsert(e, "intelkb revert")
        return
    f.update(status="retired", retired_at=today, retired_reason=p["reason"], retired_by="intelkb revert")
    store.upsert(e, "intelkb revert")
    if p["action"] == "retire_supersede":       # bring back the value it replaced
        for e2 in store.all():
            changed = False
            for old in e2.facts:
                if old.get("superseded_by") == p["id"] and old.get("status") == "superseded":
                    old["status"] = old.pop("status_before_supersede", None) or "single_source"
                    old.pop("superseded_by", None)
                    old.pop("valid_until", None)
                    changed = True
            if changed:
                store.upsert(e2, "intelkb revert")


def _plan_page(kb, r: dict, since: str | None, until: str | None) -> dict:
    from .synthesis import page_path
    kind, key = r["id"].split(":", 1)
    rel = page_path(key).as_posix()
    item = {"id": r["id"], "kind": kind, "item": r.get("item"), "at": r.get("at"), "by": r.get("by"), "path": rel}
    g = kb.git
    args = ["log", "--format=%H", "--reverse"]
    if since:
        args.append(f"--since={since} 00:00")
    if until:
        args.append(f"--until={until} 23:59")
    commits = g.git(*args, g.main, "--", rel, check=False).split()
    if not commits:
        return {**item, "action": "skip", "why": "no change to this page in the period"}
    first = commits[0]
    before = g.run("show", f"{first}^:{rel}")
    if before.returncode == 0:
        return {**item, "action": "restore_page", "from_commit": first, "content": before.stdout}
    return {**item, "action": "remove_page", "from_commit": first}


def _plan_finding(kb, r: dict, reason: str) -> dict:
    name = r["id"].split(":", 1)[1]
    rel = f"findings/{name}.md"
    item = {"id": r["id"], "kind": "finding", "item": r.get("item"), "at": r.get("at"), "by": r.get("by"), "path": rel}
    p = kb.repo_path / rel
    if not p.exists():
        return {**item, "action": "skip", "why": "finding not on main"}
    meta, _ = mdstore.read(p)
    if meta.get("status") == "retired":
        return {**item, "action": "skip", "why": "already retired"}
    return {**item, "action": "retire_finding", "reason": reason}


def plan(kb, by: str, since: str | None = None, until: str | None = None,
         kinds: list[str] | None = None) -> list[dict]:
    reason = f"reverted: {_who(by, since, until)}"
    store = kb.store
    out = []
    for r in select(kb, by, since, until, kinds):
        k = r.get("kind")
        if k in PAGE_KINDS:
            out.append(_plan_page(kb, r, since, until))
        elif k == "finding":
            out.append(_plan_finding(kb, r, reason))
        elif str(r.get("id", "")).startswith("f-"):
            out.append(_plan_fact(store, r, by, reason))
        else:
            out.append({"id": r.get("id"), "kind": k, "item": r.get("item"), "action": "skip",
                        "why": "kind cannot be reverted automatically"})
    return out


def run(kb, by: str, since: str | None = None, until: str | None = None, kinds: list[str] | None = None,
        dry_run: bool = False, log=None) -> dict:
    """Revert as a branch + merge request. Returns {"plan": [...], "branch", "merge_request"}."""
    by = normalize_by(by)
    items = plan(kb, by, since, until, kinds)
    todo = [p for p in items if p["action"] != "skip"]
    res = {"by": by, "since": since, "until": until, "plan": [{k: v for k, v in p.items() if k != "content"}
                                                             for p in items],
           "changes": len(todo), "branch": None, "merge_request": None, "dry_run": dry_run}
    if not items:
        seen = sorted({str(r.get("by")) for r in _read(review.decisions_path(kb.repo_path))
                       if r.get("decision") == "approve" and r.get("by")})
        res["hint"] = (f"Nothing approved by '{by}' in this period. Reviewers in the decision log: "
                       f"{', '.join(seen) or 'none'}. Use ai, auto, ai:<model>, human or human:<name>.")
    if dry_run or not todo:
        return res
    from . import proposals
    from .gitops import open_merge_request
    g = kb.git
    today = dt.date.today().isoformat()
    branch = f"revert/{today}-{mdstore.slug(by, 20)}-{mdstore.sha(json.dumps([p['id'] for p in todo]), 6)}"
    base_commit = g.rev(g.main)
    with g.worktree(branch) as wt:
        store = EntityStore(wt.path)
        for p in todo:
            if p["action"] in ("retire", "retire_supersede", "remove_evidence"):
                _apply_fact(store, p)
            elif p["action"] == "restore_page":
                dest = wt.path / p["path"]
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.write_text(p["content"], encoding="utf-8", newline="\n")
            elif p["action"] == "remove_page":
                (wt.path / p["path"]).unlink(missing_ok=True)
            elif p["action"] == "retire_finding":
                fp = wt.path / p["path"]
                meta, body = mdstore.read(fp)
                meta.update(status="retired", retired_at=today, retired_reason=p["reason"])
                mdstore.write(fp, meta, body)
        msg = f"Revert {len(todo)} changes approved by {_who(by, since, until)}"
        if not wt.commit_all(msg):
            return res
        wt.push(branch)
        lines = [f"- `{p['id']}` ({p['kind']}, approved {str(p.get('at'))[:10]} by {p.get('by')}): "
                 f"{p['action'].replace('_', ' ')} - {str(p.get('item') or '')[:150]}" for p in todo]
        skipped = [f"- `{p['id']}`: {p.get('why')}" for p in items if p["action"] == "skip"]
        body = (f"Reverts everything approved by **{by}** from {since or 'the start'} to {until or 'today'}.\n"
                "Facts are retired (not deleted), extra sources removed, superseded values restored, pages "
                "restored to their earlier version, findings retired. Merge to apply; close to keep things "
                "as they are.\n\n## Reverted\n\n" + "\n".join(lines)
                + ("\n\n## Skipped\n\n" + "\n".join(skipped) if skipped else "")
                + proposals.footer(proposals.describe_base(g, base_commit, branch)))
        try:
            url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                     f"[{kb.name}] revert: {len(todo)} changes by {by}", body)
        except Exception as e:
            url = None
            if log is not None:
                log.failed.append({"source": f"merge request {branch}", "error": str(e)})
    proposals.record_branch(kb, branch, "revert", base_commit, f"revert: {len(todo)} changes by {by}", url)
    kblog.log_event(kb, "revert", f"{branch}: {len(todo)} changes approved by {_who(by, since, until)}"
                    f" proposed for revert")
    res.update(branch=branch, merge_request=url)
    return res

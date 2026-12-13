"""Proposal branches that never clash: optimistic concurrency for merge requests.

Every proposal branch (facts/*, proposal/*, wiki/*, findings/*) records what it read:
  base_commit   the main commit the branch was made from
  base_blobs    {path: blob hash at base_commit, or null if the file did not exist}
in the merge request description and in <workspace>/<kb>/index/pending/<branch>.json.

After merges to main (poll and the start of nightly), rebuild_open() looks at every open bot
branch. If main changed a file the branch touches, the branch is regenerated on the new main by
re-applying its candidates (not a textual rebase) and force-pushed (bot branches only):
  - nothing left to change  -> branch and merge request closed ("redundant")
  - value changed meanwhile -> marked "stale-base" and re-routed as a dispute, never overwritten
  - otherwise               -> rebuilt; it merges cleanly on the new main
A branch a person has edited on the server is left alone (flagged in the digest).
"""
from __future__ import annotations

import copy
import datetime as dt
import json
from pathlib import Path

from . import curator, facts, kblog
from .entities import EntityStore
from .gitops import GitError, open_merge_request, update_merge_request

BOT_PREFIXES = ("facts/", "proposal/", "wiki/", "findings/", "grading/", "recheck/")
STALE_NOTE = ("**stale-base:** main changed since this proposal was made and the proposed value now "
              "conflicts with an approved fact. It was re-routed as a dispute; nothing was overwritten.")


# ------------------------------------------------------------------ records
def pending_dir(kb) -> Path:
    return kb.s.kb_index(kb.name) / "pending"


def _rec_path(kb, branch: str) -> Path:
    return pending_dir(kb) / f"{branch.replace('/', '_')}.json"


def save_record(kb, rec: dict) -> None:
    p = _rec_path(kb, rec["branch"])
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(rec, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    tmp.replace(p)


def load_records(kb, status: str | None = "open") -> list[dict]:
    d = pending_dir(kb)
    out = []
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        try:
            rec = json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            continue
        if status is None or rec.get("status") == status:
            out.append(rec)
    return out


def describe_base(repo, base_commit: str, head: str = "HEAD") -> dict:
    files = repo.changed_files(base_commit, head)
    return {"base_commit": base_commit, "base_blobs": {f: repo.blob(base_commit, f) for f in files}}


def footer(base: dict) -> str:
    lines = ["", "---", f"<sub>base_commit: `{base['base_commit'][:12]}`; files read: "
             + ", ".join(f"`{p}`@{(b or 'new')[:8]}" for p, b in sorted(base["base_blobs"].items())) + "</sub>"]
    return "\n".join(lines)


def _fresh(cands: list[dict]) -> list[dict]:
    out = copy.deepcopy(cands)
    for c in out:
        c["status"] = "candidate"
    return out


def _kw(kb) -> dict:
    s = kb.s
    return dict(verification=s.get("facts.verification", "human"), min_sources=s.get("facts.min_sources_for_auto", 2),
                merge=s.get("facts.fuzzy_merge_threshold", 92), review=s.get("facts.fuzzy_review_threshold", 80),
                settings=s)


def _changes(props) -> list[dict]:
    return [{"kind": p.kind, "entity_id": p.entity_id, "fact_id": p.fact_id, "summary": p.summary,
             "candidate_ids": list(p.candidate_ids)} for p in props]


def _usage(kb) -> dict:
    try:
        from . import usage
        return usage.load(kb)
    except Exception:
        return {}


def _open_mr(kb, branch: str, title: str, body: str, log=None) -> str | None:
    try:
        return open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch, title, body)
    except Exception as e:
        if log is not None:
            log.failed.append({"source": f"merge request {branch}", "error": str(e)})
        return None


def _update_mr(kb, branch: str, body: str | None = None, close: bool = False, log=None) -> bool:
    try:
        return update_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch, body, close)
    except Exception as e:
        if log is not None:
            log.failed.append({"source": f"merge request update {branch}", "error": str(e)})
        return False


# ------------------------------------------------------------------ create
def create_branch(kb, branch: str, cands: list[dict], *, kind: str, commit_msg: str, header: str,
                  mr_title: str, log=None, extra_flags: list[str] | None = None, notes: dict | None = None,
                  after=None) -> dict | None:
    """Apply candidates on a fresh branch from main, push it, open the MR, record the base.
    notes: fact id -> why a person sees it (shown in the MR). after(store, props, branch): called with the
    branch's entity store and final branch name once the branch is pushed (e.g. to remember pending review items).
    Returns {branch, url, props, body} or None when there is nothing to change."""
    g = kb.git
    # The same name again (the same candidates proposed twice on one day): if that proposal is still
    # open it already waits for a person; otherwise take a free name (a push to an existing remote
    # branch would be rejected as non-fast-forward).
    rp = _rec_path(kb, branch)
    if rp.exists():
        try:
            old = json.loads(rp.read_text(encoding="utf-8"))
        except ValueError:
            old = {}
        if old.get("status") == "open":
            return {"branch": branch, "url": old.get("url"), "props": [], "body": "", "already_open": True}
    stem, n = branch, 2
    while g.remote_head(branch) is not None:
        branch, n = f"{stem}-{n}", n + 1
    with g.worktree(branch) as wt:
        store = EntityStore(wt.path)
        props = facts.promote(store, kb.ontology, _fresh(cands), kb.shared.llm, **_kw(kb))
        for p in props:
            p.flags += list(extra_flags or [])
        base_commit = wt.rev(g.main)
        if not props or not wt.commit_all(commit_msg):
            return None
        base = describe_base(wt, base_commit)
        wt.push(branch)
        head = wt.rev("HEAD")
        body = curator.mr_body(props, store, kb.citer, header, usage=_usage(kb), notes=notes) + footer(base)
        if after is not None:
            after(store, props, branch)
    url = _open_mr(kb, branch, mr_title, body, log)
    save_record(kb, {"branch": branch, "kind": kind, "status": "open", "created": dt.datetime.now().isoformat(
        timespec="seconds"), "title": mr_title, "header": header, "commit_msg": commit_msg, "url": url,
        "head": head, **base, "candidates": cands, "extra_flags": list(extra_flags or []),
        "notes": notes or {}, "changes": _changes(props)})
    pend = pending_dir(kb)
    (pend / f"{branch.replace('/', '_')}.md").write_text(body, encoding="utf-8")
    kblog.log_event(kb, "review", f"opened {branch}: {len(props)} changes for review")
    return {"branch": branch, "url": url, "props": props, "body": body}


def record_branch(kb, branch: str, kind: str, base_commit: str, title: str, url: str | None,
                  extra: dict | None = None) -> None:
    """Record a branch made elsewhere (wiki pages, findings) so it is watched like the others."""
    g = kb.git
    base = describe_base(g, base_commit, branch)
    save_record(kb, {"branch": branch, "kind": kind, "status": "open", "title": title, "url": url,
                     "created": dt.datetime.now().isoformat(timespec="seconds"), "head": g.rev(branch),
                     **base, **(extra or {})})


# ------------------------------------------------------------------ watch and rebuild
def _merged_by(g, head: str) -> str | None:
    out = g.git("log", g.main, "--merges", "--ancestry-path", f"{head}..{g.main}", "--format=%an",
                check=False).splitlines()
    return out[-1].strip() if out else None


def rebuild_open(kb, log=None) -> dict:
    """Check every open bot branch against the current main. Call with main freshly pulled."""
    if not kb.s.get("concurrency.rebuild_open_branches", True):
        return {"skipped": "rebuild_open_branches = false"}
    g = kb.git
    main = g.rev(g.main)
    res = {"merged": [], "closed": [], "rebuilt": [], "redundant": [], "stale_base": [], "human_edited": [],
           "requeued": [], "errors": []}
    for rec in load_records(kb, "open"):
        br = rec["branch"]
        try:
            _one(kb, g, main, rec, res, log)
        except Exception as e:     # one bad branch must not stop the others
            res["errors"].append(f"{br}: {type(e).__name__}: {e}"[:300])
    if log is not None:
        log.branches = getattr(log, "branches", []) + [f"{k}: {b}" for k, v in res.items() if k != "errors" for b in v]
        for e in res["errors"]:
            log.failed.append({"source": "branch rebuild", "error": e})
    return res


def _one(kb, g, main: str, rec: dict, res: dict, log) -> None:
    br, head = rec["branch"], rec.get("head")
    if head and g.is_ancestor(head, main):
        who = _merged_by(g, head) or "unknown"
        rec.update(status="merged", merged_by=who, closed_at=dt.date.today().isoformat())
        save_record(kb, rec)
        kblog.log_event(kb, "merge", f"{br} by {who}")
        if rec.get("ai_pages"):                      # human decision on pages the AI judged (shadow/audit)
            from . import review
            review.record_pages_human(kb, rec["ai_pages"], "approve", who)
        res["merged"].append(br)
        return
    remote = g.remote_head(br)
    if remote is None:
        rec.update(status="closed", closed_at=dt.date.today().isoformat())
        save_record(kb, rec)
        kblog.log_event(kb, "close", f"{br} closed without merge (rejected, or squash-merged)")
        if rec.get("ai_pages"):
            from . import review
            review.record_pages_human(kb, rec["ai_pages"], "reject", "unknown")
        res["closed"].append(br)
        return
    if head and remote != head:
        if not rec.get("human_edit_noted"):
            rec["human_edit_noted"] = True
            save_record(kb, rec)
            res["human_edited"].append(br)
        return
    blobs = rec.get("base_blobs") or {}
    moved = [p for p, b in blobs.items() if g.blob(main, p) != b]
    if not moved:
        return
    if not br.startswith(BOT_PREFIXES):
        return
    if rec.get("candidates"):
        _reapply(kb, g, main, rec, res, log)
    elif rec.get("kind") == "wiki":
        _requeue_wiki(kb, g, rec, res, log)
    else:
        _rebase(kb, g, main, rec, res, log)


def _replan(kb, g, rec: dict, log) -> list[dict]:
    """Candidates whose kind changed on the new main (e.g. new_fact -> add_source or supersede) go
    through the review policy again: some may now go to main or be rejected. Returns the candidates
    that stay on the branch for a person."""
    from . import review
    old = {cid: ch["kind"] for ch in rec.get("changes", []) for cid in ch.get("candidate_ids", [])}
    if not old:
        return rec["candidates"]
    keep, changed = [], []
    for c in _fresh(rec["candidates"]):
        before = old.get(c["id"])
        try:
            now = review.plan_candidate(kb.store, kb.ontology, c, kb.s).fact_kind
        except Exception:
            now = before
        (changed if before and now != before else keep).append(c)
    if not changed:
        return rec["candidates"]
    plans = review.decide(kb, changed)                       # writes its own decision-log rows
    to_main = [p for p in plans if p.route == "main"]
    rejected = [p for p in plans if p.route == "rejected"]
    if to_main:
        approvals = {p.cand["id"]: review.approval_for(p) for p in to_main}
        snap = _fresh([p.cand for p in to_main])
        facts.promote(kb.store, kb.ontology, [p.cand for p in to_main], kb.shared.llm, approvals=approvals, **_kw(kb))
        msg = f"Review policy: {len(to_main)} changes from {rec['branch']} approved after main moved"
        if g.commit_all(msg):

            def _redo():
                kb.reload()
                facts.promote(kb.store, kb.ontology, _fresh(snap), kb.shared.llm, approvals=approvals, **_kw(kb))
                g.commit_all(msg)
            g.push_main(_redo)
        kb.reload()
    moved = {p.cand["id"] for p in to_main + rejected}
    notes = rec.setdefault("notes", {})
    for p in plans:
        if p.route == "human":
            notes[p.fid] = f"re-planned after main moved: {p.why}"
    kblog.log_event(kb, "rebuild", f"{rec['branch']}: {len(changed)} re-planned (kind changed): "
                    f"{len(to_main)} to main, {len(rejected)} rejected, {len(changed) - len(moved)} for a person")
    return [c for c in rec["candidates"] if c["id"] not in moved]


def _reapply(kb, g, main: str, rec: dict, res: dict, log) -> None:
    br = rec["branch"]
    old_disputes = {c["fact_id"] for c in rec.get("changes", []) if c["kind"] == "dispute"}
    kb.reload()
    remaining = _replan(kb, g, rec, log)
    if not remaining:
        _drop(kb, g, rec, res, log, "redundant: the review policy routed everything in it after main moved")
        return
    rec["candidates"] = remaining
    main = g.rev(g.main)
    with g.worktree(br) as wt:               # fresh branch on the new main
        store = EntityStore(wt.path)
        props = facts.promote(store, kb.ontology, _fresh(rec["candidates"]), kb.shared.llm, **_kw(kb))
        for p in props:
            p.flags += list(rec.get("extra_flags") or [])
        if not props or not wt.commit_all(rec.get("commit_msg") or f"Rebuilt {br} on new main"):
            _drop(kb, g, rec, res, log, "redundant: everything in it is already on main")
            return
        new_disputes = {p.fact_id for p in props if p.kind == "dispute"} - old_disputes
        base = describe_base(wt, main)
        wt.force_push_branch(br)
        head = wt.rev("HEAD")
        body = curator.mr_body(props, store, kb.citer, rec.get("header") or rec.get("title", ""),
                               usage=_usage(kb), notes=rec.get("notes") or None) + footer(base)
    stale = bool(new_disputes)
    if stale:
        body = STALE_NOTE + "\n\n" + body
        res["stale_base"].append(br)
        kblog.log_event(kb, "rebuild", f"{br} stale-base: value changed on main, re-routed as dispute")
    else:
        res["rebuilt"].append(br)
        kblog.log_event(kb, "rebuild", f"{br} rebuilt on new main ({len(props)} changes)")
    _update_mr(kb, br, body=body, log=log)
    rec.update(head=head, **base, changes=_changes(props), stale_base=stale or rec.get("stale_base", False),
               rebuilt_at=dt.datetime.now().isoformat(timespec="seconds"))
    save_record(kb, rec)
    (pending_dir(kb) / f"{br.replace('/', '_')}.md").write_text(body, encoding="utf-8")


def _drop(kb, g, rec: dict, res: dict, log, why: str) -> None:
    br = rec["branch"]
    _update_mr(kb, br, body=f"Closed by intelkb: {why}.", close=True, log=log)
    g.delete_branch(br)
    rec.update(status="redundant", closed_at=dt.date.today().isoformat(), reason=why)
    save_record(kb, rec)
    kblog.log_event(kb, "close", f"{br} {why}")
    res["redundant"].append(br)


def _requeue_wiki(kb, g, rec: dict, res: dict, log) -> None:
    """Wiki pages are regenerated from facts; drop the old branch and let the next night redo them."""
    lp = kb.s.kb_index(kb.name) / "wiki_proposed.json"
    try:
        already = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {}
        for t in rec.get("topics") or []:
            already.pop(t, None)
        lp.write_text(json.dumps(already), encoding="utf-8")
    except (OSError, ValueError):
        pass
    _update_mr(kb, rec["branch"], body="Closed by intelkb: the facts behind these pages changed; the pages "
               "will be regenerated in the next nightly run.", close=True, log=log)
    g.delete_branch(rec["branch"])
    rec.update(status="requeued", closed_at=dt.date.today().isoformat())
    save_record(kb, rec)
    kblog.log_event(kb, "close", f"{rec['branch']} facts changed; pages requeued for the next night")
    res["requeued"].append(rec["branch"])


def _rebase(kb, g, main: str, rec: dict, res: dict, log) -> None:
    """Fallback for branches without re-appliable operations: a textual rebase, if it is clean."""
    br = rec["branch"]
    with g.existing_worktree(br) as wt:
        r = wt.run("rebase", main)
        if r.returncode != 0:
            wt.run("rebase", "--abort")
            if not rec.get("stale_base"):
                rec["stale_base"] = True
                save_record(kb, rec)
                _update_mr(kb, br, body=STALE_NOTE.replace("It was re-routed as a dispute; nothing was "
                           "overwritten.", "Please re-check it; nothing was overwritten."), log=log)
                kblog.log_event(kb, "rebuild", f"{br} stale-base: does not apply on new main")
                res["stale_base"].append(br)
            return
        base = describe_base(wt, main)
        wt.force_push_branch(br)
        rec.update(head=wt.rev("HEAD"), **base, rebuilt_at=dt.datetime.now().isoformat(timespec="seconds"))
    save_record(kb, rec)
    kblog.log_event(kb, "rebuild", f"{br} rebased on new main")
    res["rebuilt"].append(br)


# ------------------------------------------------------------------ agent proposals (server) and queue
def submit_agent_proposal(kb, agent: str, res: dict, note: str = "", log=None) -> dict:
    """Route one validated agent proposal (curator.agent_proposal result) through the review policy
    (pipeline.propose_and_route): auto/AI-approved -> main; otherwise branch + merge request.
    Call under the KB write lock."""
    from .pipeline import RunLog, propose_and_route
    cand = res["candidate"]
    flags = cand.get("review_flags") or []
    run = log if log is not None else RunLog(kb.name)
    out = propose_and_route(kb, run, [cand], f"proposal/{_slug(agent)}",
                            f"[{kb.name}] {agent}: {cand['subject']} {cand['property']} {cand['object']}"
                            + (f" ({note})" if note else ""),
                            {cand["id"]: flags} if flags else None)
    if out["main"]:
        return {"ok": True, "result": "approved without a person by the review policy; status ai_verified "
                "(AI-checked). A person may still review it.", "changes": out["main"]}
    if out["rejected"]:
        return {"ok": False, "result": "rejected by the AI reviewer; kept as an unverified candidate",
                "details": out["rejected"]}
    if out.get("already_open"):
        return {"ok": True, "branch": out["branch"], "merge_request": out["merge_request"],
                "status": "already awaiting human review",
                "result": "the same proposal is already open and waiting for a person; nothing new was opened"}
    if not out["branch"]:
        return {"ok": True, "result": "already known with this evidence; nothing to change"}
    return {"ok": True, "branch": out["branch"], "merge_request": out["merge_request"],
            "changes": out["human"], "status": "awaiting human review"}


def _slug(x: str) -> str:
    from .mdstore import slug
    return slug(x, 20)


def queue_dir(kb) -> Path:
    return kb.s.kb_index(kb.name) / "queue"


def enqueue(kb, agent: str, res: dict, note: str = "") -> dict:
    d = queue_dir(kb)
    d.mkdir(parents=True, exist_ok=True)
    item = {"agent": agent, "res": res, "note": note, "at": dt.datetime.now().isoformat(timespec="seconds")}
    p = d / f"{res['candidate']['id']}.json"
    p.write_text(json.dumps(item, ensure_ascii=False, default=str), encoding="utf-8")
    return {"ok": True, "status": "queued", "queued_as": p.name,
            "note": "The knowledge base is busy (nightly run). The proposal is saved and will be routed by the "
                    "review policy when the run finishes; it is not approved until then."}


def process_queue(kb, log=None) -> list[dict]:
    """Route proposals queued while the KB was busy (review policy). Call under the write lock."""
    d = queue_dir(kb)
    out = []
    for p in sorted(d.glob("*.json")) if d.exists() else []:
        try:
            item = json.loads(p.read_text(encoding="utf-8"))
            out.append(submit_agent_proposal(kb, item["agent"], item["res"], item.get("note", ""), log))
            p.unlink()
        except (GitError, OSError, ValueError, KeyError) as e:
            if log is not None:
                log.failed.append({"source": f"queued proposal {p.name}", "error": str(e)})
    return out

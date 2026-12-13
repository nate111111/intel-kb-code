"""Ingestion and the nightly cycle.

ingest_file / ingest_confluence -> snapshot (layer 1) + card + candidates (layer 2)
nightly(kb):
  1  pull merged changes, stamp approvals            6  propose new facts/entities/disputes -> MR
  2  scan the watchlist (files + Confluence spaces)  7  regenerate stale wiki pages -> MR
  3  ingest new/changed sources (time window, budget) 8  morning digest
  4  mark facts of changed sources needs_recheck      9  re-index
  5  auto-merge extra sources and rechecks
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
import os
import re
import traceback
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import cards as cards_mod
from . import curator, facts, mdstore, parsers, synthesis, wiki
from . import checks as checks_mod
from . import gaps as gaps_mod
from . import isolate, kblog, originals, proposals, review, tradecraft
from .locks import LockBusy, kb_write_lock
from .gitops import open_merge_request
from .entities import EntityStore
from .kb import KB
from .llm import BudgetExceeded
from .routing import JobDeferred
from .tracing import traced    # Langfuse traces per job (no-op unless configured)


@dataclass
class RunLog:
    kb: str
    started: str = field(default_factory=lambda: dt.datetime.now().isoformat(timespec="seconds"))
    ingested: list[dict] = field(default_factory=list)
    unchanged: int = 0
    failed: list[dict] = field(default_factory=list)
    flagged_cards: list[str] = field(default_factory=list)
    candidates: int = 0
    rejected_quotes: int = 0
    auto_merged: list[str] = field(default_factory=list)
    merge_requests: list[dict] = field(default_factory=list)
    disputes: list[str] = field(default_factory=list)
    rechecks: dict = field(default_factory=dict)
    stamped: int = 0
    wiki_pages: list[str] = field(default_factory=list)
    index: dict = field(default_factory=dict)
    index_stats: dict = field(default_factory=dict)
    llm_calls: int = 0
    stopped_early: str | None = None
    fault: str | None = None              # disk full, damaged index...: exit code 4 (see exit_code)
    not_started: str | None = None        # "lock" (exit 2) or "format" (exit 3)
    ontology_suggestions: list[str] = field(default_factory=list)
    # review policy (review.py)
    ai_approved: list[str] = field(default_factory=list)
    ai_rejected: list[str] = field(default_factory=list)
    to_person: list[str] = field(default_factory=list)
    supersessions: list[str] = field(default_factory=list)
    working_pages: list[str] = field(default_factory=list)     # working wiki (working.py)
    # operations (proposals.py, checks.py)
    branches: list[str] = field(default_factory=list)       # proposal branches merged/rebuilt/closed
    checks: dict = field(default_factory=dict)              # wider check counts by kind
    reprocessed: list = field(default_factory=list)         # [reprocess] auto (reprocess.py)
    # safety (safety.py): passages that look like instructions to an AI
    suspicious: list[str] = field(default_factory=list)
    # agent work queue (agentjobs.py): sources / items waiting for agent results
    agent_jobs: list[str] = field(default_factory=list)
    # tradecraft (tradecraft.py): grades confirmed, statuses recomputed, review-by lapses, AI grade proposals
    tradecraft: dict = field(default_factory=dict)
    # long documents (longdoc.py): fact extraction continues over several nights
    long_docs: list[dict] = field(default_factory=list)
    # names (name_review.py): AI merges of name pairs ([names] ai_merge = "earned"), always flagged
    ai_name_merges: list[str] = field(default_factory=list)


# ------------------------------------------------------------------ one source
@traced("ingest", lambda kb, origin, *a, **k: {"kb": kb.name, "origin": origin.get("key")})
def _process(kb: KB, origin: dict, parsed: parsers.Parsed, content_sha: str, title: str, log: RunLog,
             extra: dict | None = None, original: dict | None = None) -> None:
    kb.activate_schema()                     # SCHEMA.md into the card / fact prompts (schema.py)
    snap, is_new = kb.registry.save(origin, parsed, content_sha, title, extra, original)
    if not is_new:
        if processed(kb, snap.source_id, snap.version):
            log.unchanged += 1
            return
        # the snapshot was saved but its card or facts were not (model failure, crash, kill):
        # finish it now instead of skipping the document for ever
        kblog.log_event(kb, "ingest", f"{snap.meta.get('title')} | {snap.source_id} v{snap.version} (resumed)")
    else:
        kblog.log_event(kb, "ingest", f"{snap.meta.get('title')} | {snap.source_id} v{snap.version}")
    sinfo = _classify(kb, snap, origin)      # item / synthesis, item id, mentions (sourceinfo.py)
    sus = snap.meta.get("suspicious") or {}
    if sus:                                  # safety.py: changes citing these passages go to a person
        rules = sorted({r for v in sus.values() for r in v})
        log.suspicious.append(f"{snap.meta.get('title')} ({snap.source_id} v{snap.version}): {len(sus)} passages "
                              f"({', '.join(rules)}): {', '.join(list(sus)[:5])}")
        kblog.log_event(kb, "safety", f"{snap.source_id} v{snap.version}: {len(sus)} passages look like "
                        f"instructions to an AI ({', '.join(rules)})")
    try:
        _derive(kb, snap, log)
    except JobDeferred as e:                 # card/facts wait for an agent job (agentjobs.py): next run
        _defer_source(kb, snap, e, log)
    log.ingested.append({"source_id": snap.source_id, "version": snap.version, "title": snap.meta.get("title"),
                         "parser": parsed.parser, "ocr_pages": parsed.ocr_pages, "images": parsed.images,
                         "warnings": parsed.warnings[:5],
                         **{k: sinfo.get(k) for k in ("source_class", "item_type", "item_id", "item_warning")
                            if sinfo.get(k)}})


# --- agent work queue (agentjobs.py): sources whose card/facts wait for agent results -----------------
def _defer_source(kb: KB, snap, e, log: RunLog) -> None:
    from . import agentjobs
    agentjobs.Queue(agentjobs.jobs_dir(kb.s, kb.name), kb.s).defer_source(snap.source_id, snap.version, e.job_id)
    log.agent_jobs.append(f"{snap.source_id} v{snap.version}: {e.job} waits for an agent")


def resume_deferred(kb: KB, log: RunLog) -> int:
    """Re-run card + facts for snapshots that waited for agent jobs; results submitted since are used."""
    from . import agentjobs
    q = agentjobs.Queue(agentjobs.jobs_dir(kb.s, kb.name), kb.s)
    items, keep, done = q.deferred_sources(), [], 0
    for i, d in enumerate(items):
        try:
            snap = kb.registry.snapshot(d["source_id"], d["version"])
        except Exception:
            continue                                   # snapshot gone: nothing to resume
        try:
            _derive(kb, snap, log)
            done += 1
        except JobDeferred as e:
            keep.append({**d, "job": e.job_id})
        except BudgetExceeded:
            q.set_deferred_sources(keep + items[i:])
            raise
        except Exception as e:                        # noqa: BLE001
            keep.append(d)
            log.failed.append({"source": d["source_id"], "error": f"resume: {type(e).__name__}: {e}"})
    if items:
        q.set_deferred_sources(keep)
    return done
# ------------------------------------------------------------------------------------------------------


def _derive(kb: KB, snap, log: RunLog) -> None:
    """Card and fact candidates of one snapshot (LLM jobs)."""
    s = kb.s
    kb.citer._cache.clear()
    # a long document part-way through its fact extraction (longdoc.py): the card is already written
    prev = facts.unfinished(kb.repo_path, snap.source_id, snap.version) if s.get("facts.extract", True) else None
    old_card = cards_mod.load(kb.repo_path, snap.source_id) if prev else None
    if prev and old_card and int(old_card.get("version") or 0) == int(snap.version):
        pass
    else:
        card = cards_mod.generate(kb.shared.llm, snap, kb.ontology, s.get("llm.max_input_chars", 60000),
                                  s.get("ingest.section_card_threshold_chars", 40000))
        if s.get("cards.link_entities", True):          # D5: card entities carry their KB ids
            cards_mod.link_entities(card, kb.store, s.get("facts.fuzzy_merge_threshold", 92),
                                    s.get("facts.fuzzy_review_threshold", 80))
        flags = cards_mod.check(card, snap, kb.ontology)
        cards_mod.save(kb.repo_path, snap, card, flags, kb.shared.llm.stamp("card"), s.get("cards.review", "flagged_plus_sample"),
                       float(s.get("cards.sample_rate", 0.05)))
        log.ontology_suggestions += [str(x) for x in card.get("ontology_suggestions") or []]
        if flags:
            log.flagged_cards.append(f"{snap.source_id}: {'; '.join(flags)}")
    if s.get("facts.extract", True):
        n_before = len((prev or {}).get("candidates") or [])
        rej_before = len((prev or {}).get("rejected") or [])
        data = facts.extract(kb.shared.llm, snap, kb.ontology, kb.citer, facts.evidence_date(kb.repo_path, snap),
                             previous=prev)
        stopped = data.pop("stopped", None)
        facts.save_candidates(kb.repo_path, data)
        if data.get("parts_total", 0) > 1 and data.get("parts_done", 0) < data["parts_total"]:
            log.long_docs.append({"source_id": snap.source_id, "version": snap.version,
                                  "title": snap.meta.get("title"), "done": data["parts_done"],
                                  "total": data["parts_total"], "stopped": stopped})
            kblog.log_event(kb, "ingest", f"{snap.source_id} v{snap.version}: long document, facts from "
                            f"{data['parts_done']} of {data['parts_total']} parts (continues next night)")
        if stopped == "budget":
            log.candidates += len(data["candidates"]) - n_before
            log.rejected_quotes += len(data["rejected"]) - rej_before
            raise BudgetExceeded("LLM call budget reached (long document saved part-way)")
        if kb.s.get("ontology.unknown_relations", "queue") == "queue":   # C3: candidate-property queue
            from .ontology_ops import queue_relations
            queue_relations(kb.repo_path, snap.source_id, data.get("unmapped") or [], kb.ontology)
        log.candidates += len(data["candidates"]) - n_before
        log.rejected_quotes += len(data["rejected"]) - rej_before
        log.ontology_suggestions += [f"{u.get('suggested_property')}: {u.get('statement')}"
                                     for u in data.get("unmapped", []) if isinstance(u, dict)]


def processed(kb: KB, source_id: str, version: int) -> bool:
    """Was this snapshot version fully processed: card written and (when extraction is on) facts
    extracted? A snapshot is saved before the model runs, so a model failure or a killed run
    leaves it unprocessed; ingest_file and _process then finish it on the next run."""
    try:
        card = cards_mod.load(kb.repo_path, source_id) or {}
        if int(card.get("version") or 0) < int(version):
            return False
        if kb.s.get("facts.extract", True):
            p = kb.repo_path / "candidates" / f"{source_id}.yaml"
            if not p.exists():
                return False
            import yaml as _yaml
            d = _yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            if int(d.get("version") or 0) < int(version):
                return False
            if int(d.get("version") or 0) == int(version) and \
                    int(d.get("parts_done") or 0) < int(d.get("parts_total") or 0):
                return False                  # long document: facts continue on the next night
        return True
    except Exception:
        return False


def _classify(kb: KB, snap, origin: dict) -> dict:
    """[citations] item types: classify the new snapshot and store it in source.yaml. Never fails ingestion."""
    from . import sourceinfo
    try:
        info = sourceinfo.classify(kb.s, snap, origin, origin.get("path"))
        sourceinfo.record(kb.registry, snap.source_id, info)
        return info
    except Exception as e:                    # noqa: BLE001
        return {"item_warning": f"classification failed: {type(e).__name__}: {e}"}


def ingest_file(kb: KB, path: Path, log: RunLog, extra_origin: dict | None = None) -> None:
    path = Path(path).resolve()
    key = "file:" + str(path).replace("\\", "/").lower()
    origin = {"kind": "file", "key": key, "path": str(path), "url": path.as_uri(), **(extra_origin or {})}
    sha = mdstore.file_sha(path)
    rec = kb.registry.find_by_origin(key)
    if rec and rec["versions"][-1]["content_sha"] == sha and processed(kb, rec["source_id"], rec["current_version"]):
        log.unchanged += 1
        return
    try:                                     # own process, time limit, memory cap, quarantine (isolate.py)
        parsed = isolate.parse_file(kb, path, key, sha)
    except isolate.ParseFailed as e:
        log.failed.append({"source": str(path), "scope": "document", "error": f"parse failed: {e}"})
        return
    if not parsed.segments:
        log.failed.append({"source": str(path), "scope": "document", "error": "no text extracted",
                           "warnings": parsed.warnings[:5]})
        return
    _process(kb, origin, parsed, sha, path.stem, log, original=_keep_original(kb, log, lambda: originals.keep_file(kb, path)))


def _keep_original(kb: KB, log: RunLog, fn) -> dict | None:
    """Keep the original bytes ([sources] keep_originals); a failure never stops ingestion."""
    try:
        rec = fn()
    except Exception as e:
        log.failed.append({"source": "originals store", "error": f"{type(e).__name__}: {e}"})
        return None
    for w in (rec or {}).pop("original_warnings", []) if rec else []:
        if w not in [f.get("error") for f in log.failed]:
            log.failed.append({"source": "originals store", "error": w})
    return rec


CONFLUENCE_PENDING = "_retry_pages"      # confluence_state.json: {space: [page ids]} to retry


def ingest_confluence(kb: KB, space: str, since: str | None, log: RunLog, deadline: dt.datetime | None,
                      retry: list[str] | None = None, client=None) -> list[str]:
    """Ingest pages changed since `since`, plus the pages in `retry` (failed earlier).

    A page whose card or facts failed is listed in the returned ids and retried by id on the
    next run, even when it has not changed; it is never skipped as "unchanged" until it is
    fully processed (like files, see processed())."""
    from .confluence import Confluence

    cf = client or Confluence(kb.s)
    failed: list[str] = []
    seen: set[str] = set()
    retrying = {str(p) for p in retry or []}

    def one(page: dict) -> None:
        key = f"confluence:{page['page_id']}"
        origin = {"kind": "confluence", "key": key, "page_id": page["page_id"], "space": space,
                  "url": page["url"], "page_version": page["version"], "page_updated": page.get("updated")}
        sha = mdstore.sha(page["html"], 16)
        rec = kb.registry.find_by_origin(key)
        if rec and rec["versions"][-1]["content_sha"] == sha and processed(kb, rec["source_id"], rec["current_version"]):
            log.unchanged += 1
            if str(page["page_id"]) not in retrying:
                return                              # retried page: its attachments may be what failed
        else:
            segs = parsers.parse_html(page["html"])
            _process(kb, origin, parsers.Parsed(segs, "confluence-storage"), sha, page["title"], log,
                     {"space": space, "url": page["url"]},
                     _keep_original(kb, log, lambda: originals.keep_bytes(kb, page["html"].encode("utf-8"), ".html")))
        for meta, path in cf.attachments(page["page_id"]):
            ingest_file(kb, path, log, {"key": f"confluence-att:{meta['attachment_id']}", "url": meta["url"],
                                        "page_id": page["page_id"], "attachment_of": page["url"]})

    def pages():
        yield from cf.pages(space, since)
        for pid in retry or []:
            if pid in seen:
                continue
            try:
                p = cf.page(pid, space)
            except Exception as e:                  # noqa: BLE001 - keep it pending, try next run
                failed.append(pid)
                log.failed.append({"source": f"confluence:{pid}", "scope": "document",
                                   "error": f"retry fetch: {type(e).__name__}: {e}"})
                continue
            if p is not None:                       # deleted page: drop it from the retry list
                yield p

    for page in pages():
        pid = str(page["page_id"])
        if pid in seen:
            continue
        if deadline and dt.datetime.now() > deadline:
            log.stopped_early = "time window ended"
            break
        seen.add(pid)
        try:
            one(page)
        except BudgetExceeded:
            failed.append(pid)
            raise
        except Exception as e:                      # noqa: BLE001 - one bad page must not stop the space
            failed.append(pid)
            log.failed.append({"source": f"confluence:{pid}", "title": page.get("title"), "scope": "document",
                               "error": f"{type(e).__name__}: {e}"})
    if log.stopped_early:                           # not reached this run: keep them pending
        failed += [p for p in (retry or []) if p not in seen]
    return sorted(set(failed))


# ------------------------------------------------------------------ watchlist
def watchlist(kb: KB) -> dict:
    p = kb.repo_path / "sources.yaml"
    return yaml.safe_load(p.read_text(encoding="utf-8")) or {} if p.exists() else {}


def scan_files(kb: KB) -> list[Path]:
    wl = watchlist(kb)
    out = []
    for f in wl.get("folders") or []:
        root = Path(os.path.expandvars(f["path"]))
        if not root.exists():
            continue
        pats = f.get("include") or ["*"]
        excl = f.get("exclude") or ["~$*", "*.tmp"]
        it = root.rglob("*") if f.get("recursive", True) else root.glob("*")
        for p in it:
            if p.is_file() and p.suffix.lower() in parsers.SUPPORTED \
                    and any(fnmatch.fnmatch(p.name, x) for x in pats) \
                    and not any(fnmatch.fnmatch(p.name, x) for x in excl):
                out.append(p)
    inbox = kb.s.resolve(kb.s.get("workspace.inbox", "../inbox")) / kb.name
    if inbox.exists():
        out += [p for p in inbox.rglob("*") if p.is_file() and p.suffix.lower() in parsers.SUPPORTED]
    return sorted(set(out))


# ------------------------------------------------------------------ nightly
def _deadline(window: str) -> dt.datetime | None:
    try:
        start, end = window.split("-")
        now = dt.datetime.now()
        eh, em = map(int, end.split(":"))
        d = now.replace(hour=eh, minute=em, second=0, microsecond=0)
        return d if d > now else d + dt.timedelta(days=1)
    except Exception:
        return None


def _lower_priority(s) -> None:
    if s.get("schedule.priority") != "below_normal":
        return
    try:
        import psutil
        p = psutil.Process()
        p.nice(psutil.BELOW_NORMAL_PRIORITY_CLASS if os.name == "nt" else 10)
    except Exception:
        pass


def _memory_ok(s) -> bool:
    try:
        import psutil
        return psutil.Process().memory_info().rss / 2**30 < float(s.get("limits.max_ram_gb", 3))
    except Exception:
        return True


def _ledger(kb: KB) -> tuple[Path, dict]:
    p = kb.s.kb_index(kb.name) / "proposed.json"
    return p, (json.loads(p.read_text(encoding="utf-8")) if p.exists() else {})


def _open_mr(kb: KB, branch: str, title: str, body: str, log: RunLog) -> str | None:
    try:
        return open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch, title, body)
    except Exception as e:
        log.failed.append({"source": f"merge request {branch}", "error": str(e)})
        return None


@traced("review", lambda kb, *a, **k: {"kb": kb.name})
def propose_and_route(kb: KB, log: RunLog, candidates: list[dict] | None = None, branch_prefix: str = "facts",
                      title: str | None = None, force_human: dict[str, list[str]] | None = None) -> dict:
    """Route candidate facts by the review policy ([review] in settings, see review.py):
    auto-approved and AI-approved changes are applied on main; everything else goes to a branch
    (separate worktree) + merge request for a person. force_human: candidate id -> reasons."""
    from . import review
    kb.activate_schema()
    s, g = kb.s, kb.git
    today = dt.date.today().isoformat()
    lp, ledger = _ledger(kb)
    cands = candidates if candidates is not None else \
        [c for c in facts.load_candidates(kb.repo_path) if c["id"] not in ledger]
    out: dict = {"main": [], "human": [], "rejected": [], "branch": None, "merge_request": None}
    if not cands:
        return out
    kw = dict(verification=s.get("facts.verification", "human"), min_sources=s.get("facts.min_sources_for_auto", 2),
              merge=s.get("facts.fuzzy_merge_threshold", 92), review=s.get("facts.fuzzy_review_threshold", 80),
              settings=s)
    human_plans: list = []
    applied_main: list[tuple[dict, dict]] = []   # (candidate copy, approval) applied on main
    todo = cands
    for _round in range(3):                    # re-plan items whose kind changed while applying
        kb.reload()
        plans = review.decide(kb, todo, force_human, write_log=False)
        main = [p for p in plans if p.route == "main"]
        human_plans += [p for p in plans if p.route == "human"]
        log.ai_name_merges += [n + (" (in the merge request)" if p.route == "human" else "")
                               for p in plans for n in p.name_notes if n.startswith("AI merged")]
        for p in plans:
            if p.route == "rejected":
                ledger[p.cand["id"]] = today
                out["rejected"].append(p.item)
                log.ai_rejected.append(f"{p.item} - {p.why}")
        todo = []
        if main:
            approvals = {p.cand["id"]: review.approval_for(p) for p in main}
            snapshot = {p.cand["id"]: proposals._fresh([p.cand])[0] for p in main}   # for a redo on fresh main
            applied = facts.promote(kb.store, kb.ontology, [p.cand for p in main], kb.shared.llm,
                                    approvals=approvals, **kw)
            todo = [p.cand for p in main if p.cand.pop("_replan", False)]
            for p in main:
                if p.cand not in todo:
                    ledger[p.cand["id"]] = today
                    applied_main.append((snapshot[p.cand["id"]], approvals[p.cand["id"]]))
            out["main"] += [a.summary for a in applied]
            for a in applied:
                (log.auto_merged if a.kind == "add_source" else log.ai_approved).append(a.summary)
                if a.kind == "supersede":
                    log.supersessions.append(a.summary)
                    kblog.log_event(kb, "supersede", a.summary)
        review.log_decisions(kb.repo_path, [p.row for p in plans if p.row and p.cand not in todo])
        if not todo:
            break
    for c in todo:                              # still changing kind: a person decides
        force_human = {**(force_human or {}), c["id"]: ["kind changed while applying"]}
    if todo:
        kb.reload()
        human_plans += review.decide(kb, todo, force_human)      # logs its own rows
    if out["main"] or out["rejected"]:
        kblog.log_event(kb, "review", f"{len(out['main'])} changes approved without a person, "
                        f"{len(out['rejected'])} rejected by the AI reviewer")
    msg = (f"Review policy {today}: {len(out['main'])} changes approved without a person, "
           f"{len(out['rejected'])} rejected by the AI reviewer")
    if g.commit_all(msg):

        def _redo():         # main moved and the rebase conflicted: redo the approved changes on the server's main
            kb.reload()
            facts.promote(kb.store, kb.ontology, proposals._fresh([c for c, _ in applied_main]), kb.shared.llm,
                          approvals={c["id"]: a for c, a in applied_main}, **kw)
            g.commit_all(msg)
        g.push_main(_redo)
    human_plans = [p for p in human_plans if p.route == "human"]
    rest = [p.cand for p in human_plans]
    if rest:
        branch = f"{branch_prefix}/{today}-{mdstore.sha(''.join(c['id'] for c in rest), 6)}"
        notes = {p.fid: review.mr_note(s, p.why) for p in human_plans}     # E5: AI verdict hidden

        def _after(store, props, name):    # once the branch exists: remember what waits for a person
            review.remember_pending(kb, [p for p in human_plans if store.find_fact(p.fid)], name)

        # branch + MR + recorded base (proposals.py keeps it mergeable when main moves on)
        made = proposals.create_branch(
            kb, branch, rest, kind=branch_prefix.split("/")[0], log=log,
            commit_msg=title or f"Proposed facts {today}: {len(rest)} candidates",
            header=title or f"Nightly fact proposals for KB '{kb.name}', {today}",
            mr_title=title or f"[{kb.name}] proposed facts ({today})",
            notes=notes, after=_after)
        if made and made.get("already_open"):         # identical proposal still waiting for a person
            branch = made["branch"]
            out.update(branch=branch, merge_request=made["url"], human=[], already_open=True)
        elif made:
            branch = made["branch"]                      # create_branch may pick a free name
            props = made["props"]
            log.merge_requests.append({"branch": branch, "url": made["url"], "changes": len(props)})
            log.disputes += [p.summary for p in props if p.kind == "dispute"]
            log.supersessions += [p.summary for p in props if p.kind == "supersede"]
            log.to_person += [f"{p.item} - {p.why}" for p in human_plans]
            out.update(branch=branch, merge_request=made["url"], human=[p.summary for p in props])
        for c in rest:
            ledger[c["id"]] = today
    lp.parent.mkdir(parents=True, exist_ok=True)
    lp.write_text(json.dumps(ledger), encoding="utf-8")
    kb.reload()
    return out


@traced("wiki", lambda kb, *a, **k: {"kb": kb.name})
def refresh_wiki(kb: KB, log: RunLog) -> None:
    if not kb.s.get("wiki.enabled", True) or not wiki.load_tree(kb.repo_path):
        return
    g = kb.git
    today = dt.date.today().isoformat()
    lp = kb.s.kb_index(kb.name) / "wiki_proposed.json"
    already = json.loads(lp.read_text(encoding="utf-8")) if lp.exists() else {}
    branch = f"wiki/{today}-{dt.datetime.now().strftime('%H%M%S')}"
    kb.reload()
    with g.worktree(branch) as wt:
        # --- synthesis (topic, concept and comparison pages); see synthesis.py
        changed = synthesis.refresh_all(kb.shared.llm, wt.path, EntityStore(wt.path), kb.s, already)
        lp.parent.mkdir(parents=True, exist_ok=True)
        lp.write_text(json.dumps(already), encoding="utf-8")
        if not changed or not wt.commit_all(f"Wiki: {len(changed)} pages regenerated ({today})"):
            return
        log.wiki_pages = changed
        kblog.log_event(kb, "wiki", f"{len(changed)} pages regenerated: {', '.join(changed[:10])}")
        page_notes, ai_pages = {}, {}
        to_main, to_person = _wiki_route(kb, wt, changed, page_notes, ai_pages)
        if not to_person:                                    # everything approved: fast-forward main
            g.git("merge", "--ff-only", branch)
            g.push_main()
            kblog.log_event(kb, "wiki", f"{len(to_main)} pages approved by the review policy, on main")
        else:
            if to_main:                                      # approved pages go to main now ...
                import shutil as _sh

                def _copy():
                    for key in to_main:
                        for rel in synthesis.page_paths(key, wt.path):     # + language versions
                            (kb.repo_path / rel).parent.mkdir(parents=True, exist_ok=True)
                            _sh.copyfile(wt.path / rel, kb.repo_path / rel)
                msg = f"Wiki: {len(to_main)} pages approved by review policy ({today})"
                _copy()
                if g.commit_all(msg):

                    def _redo():
                        _copy()
                        g.commit_all(msg)
                    g.push_main(_redo)
                kblog.log_event(kb, "wiki", f"{len(to_main)} pages approved by the review policy, on main")
            # ... the rest wait in a merge request; the base is main *after* the approved pages, so
            # our own commit does not make the branch look stale
            base_commit = g.rev(g.main)
            wt.push(branch)
            base = proposals.describe_base(g, base_commit, branch)
            url = _open_mr(kb, branch, f"[{kb.name}] wiki: {len(to_person)} pages ({today})",
                           "Regenerated from approved facts. Every sentence cites fact ids.\n\n"
                           + "\n".join(f"- {c} ({synthesis.page_kind(c)})"
                                       + (f" - {review.mr_note(kb.s, page_notes[c])}" if c in page_notes else "") for c in to_person)
                           + (f"\n\nAlready approved and on main (shown as unchanged here): {len(to_main)}"
                              if to_main else "") + proposals.footer(base), log)
            log.merge_requests.append({"branch": branch, "url": url, "changes": len(to_person)})
            proposals.record_branch(kb, branch, "wiki", base_commit, f"wiki: {len(to_person)} pages", url,
                                    {"topics": to_person,
                                     # pages the AI also judged: the person's merge/close is logged
                                     # under the same id (review.record_pages_human, review-audit)
                                     "ai_pages": {i: v for i, v in ai_pages.items() if i.split(":", 1)[1] in to_person}})
            kblog.log_event(kb, "review", f"opened {branch}: {len(to_person)} pages for a person")
    kb.reload()


def refresh_working(kb: KB, log: RunLog, changed_sources: list[dict] | None = None) -> None:
    """Working wiki (wiki/working/): the AI updates its own pages for new or changed sources and
    commits them to main. Not reviewed; logged in log.md and checked by `intelkb check`."""
    from . import working
    if not kb.s.get("working_wiki.enabled", True):
        return
    kb.reload()
    res = working.refresh(kb, changed_sources)
    if not res["changed"]:
        return
    log.working_pages = res["changed"]
    msg = f"Working wiki: {len(res['changed'])} pages updated ({dt.date.today().isoformat()})"
    if kb.git.commit_all(msg):
        def _redo():
            working.refresh(kb, changed_sources)
            kb.git.commit_all(msg)
        kb.git.push_main(_redo)
    kblog.log_event(kb, "working", f"{len(res['changed'])} AI-written pages updated: {', '.join(res['changed'][:10])}"
                    + (f"; {res['removed_quotes']} unverifiable quotes removed" if res["removed_quotes"] else ""))


def _wiki_route(kb: KB, wt, changed: list[str], notes: dict | None = None,
                ai_pages: dict | None = None) -> tuple[list[str], list[str]]:
    """Review policy per regenerated page (topic, concept, comparison), by its kind:
    'auto' goes to main, 'human' to a merge request, 'ai' asks the AI reviewer (any doubt, or an
    audit sample, goes to a person), 'shadow' asks the AI but a person decides. A sample of cited
    sentences gets a meaning check (review.meaning_check). Returns (to_main, to_person);
    fills notes {page: what the MR shows} and ai_pages {item id: {kind, title}} for pages the AI judged."""
    from . import review
    notes = {} if notes is None else notes
    ai_pages = {} if ai_pages is None else ai_pages
    on_flag = str(kb.s.get("review.meaning_on_flag", "remove"))
    rows, to_main, to_person = [], [], []
    for key in changed:
        kind = synthesis.page_kind(key)
        p = wt.path / synthesis.page_path(key)
        if not p.exists():
            to_person.append(key); continue
        meta, body = mdstore.read(p)
        title = str(meta.get("title", key))
        route, note, row = review.page_decision(kb, kind, key, title, body,
                                                _facts_part(body), meta)
        if row:
            rows.append(row)
            ai_pages[f"{kind}:{key}"] = {"kind": kind, "title": title}
        # --- meaning check: do cited sentences say what their facts say? (pages the AI judged)
        if review.uses_ai(review.mode(kb.s, kind)):
            mc = review.meaning_check(kb, kind, key, body, EntityStore(wt.path))
            rows += mc["rows"]
            if mc["flagged"]:
                bad = [f["sentence"] for f in mc["flagged"]]
                why = "; ".join(f"\"{f['sentence'][:80]}\" - {f['problem']}" for f in mc["flagged"][:3])
                if route == "main" and on_flag == "remove":
                    mdstore.write(p, {**meta, "meaning_removed": len(bad)}, review.remove_sentences(body, bad))
                    wt.commit_all(f"Wiki: {len(bad)} overstated sentences removed from {key}")
                else:
                    route = "human"
                    note = (note + " | " if note else "") + f"meaning check flagged {len(bad)}: {why}"
        if note:
            notes[key] = note
        (to_main if route == "main" else to_person).append(key)
    review.log_decisions(kb.repo_path, rows)
    return to_main, to_person


def _facts_part(body: str) -> str:
    from .language import facts_used_split          # page language may be Hebrew ([language])
    return facts_used_split(body)


def _long_doc_lines(kb: KB, log: RunLog) -> list[str]:
    """'long document in progress: N of M parts' for each document whose fact extraction continues
    on the next nights ([ingest] max_fact_calls_per_doc_per_night)."""
    titles = {d["source_id"]: d.get("title") for d in log.long_docs}
    out = []
    for d in facts.in_progress(kb.repo_path):
        t = titles.get(d["source_id"])
        if t is None:
            try:
                t = (kb.registry.record(d["source_id"]) or {}).get("title")
            except Exception:                       # noqa: BLE001
                t = None
        out.append(f"{t or d['source_id']} ({d['source_id']} v{d['version']}): long document in progress: "
                   f"{d['done']} of {d['total']} parts")
    return out


def digest(kb: KB, log: RunLog) -> Path:
    L = [f"# Morning digest: {kb.name}, {log.started[:10]}", ""]
    L.append(f"- New or changed sources: **{len(log.ingested)}** (unchanged {log.unchanged}, failed {len(log.failed)})")
    L.append(f"- Candidate facts extracted: **{log.candidates}** (quotes that failed verification: {log.rejected_quotes})")
    L.append(f"- Auto-merged extra sources: {len(log.auto_merged)}")
    L.append(f"- Merge requests to review: **{len(log.merge_requests)}**")
    L.append(f"- Disputes: **{len(log.disputes)}**, rechecks restored {len(log.rechecks.get('restored', []))}, "
             f"still to check {len(log.rechecks.get('still_missing', []))}")
    L.append(f"- Approvals stamped from merges: {log.stamped}; wiki pages regenerated: {len(log.wiki_pages)}")
    L.append(f"- LLM calls: {log.llm_calls}" + (f"; stopped early: {log.stopped_early}" if log.stopped_early else ""))
    # --- Y3: model replies that did not fit their JSON schema after one repair (llm.LLMQuarantined)
    _q = list(getattr(kb.shared.llm, "quarantined", []) or [])
    if _q:
        L.append(f"- Model replies quarantined (bad JSON after one repair): **{len(_q)}** "
                 f"({', '.join(sorted({q['task'] for q in _q}))}); see <workspace>/_quarantine/")
    # --- agent work queue (agentjobs.py): jobs waiting for an agent
    _d = list(getattr(kb.shared.llm, "deferred", []) or [])
    if _d or log.agent_jobs:
        L.append(f"- Waiting for agents: **{len(_d)}** jobs ({', '.join(sorted({d['job'] for d in _d})) or '-'}); "
                 f"{len(log.agent_jobs)} sources resume next run. Queue: `intelkb jobs`")
    L.append(f"- Review policy: approved without a person **{len(log.ai_approved)}**, rejected by the AI reviewer "
             f"{len(log.ai_rejected)}, sent to a person {len(log.to_person)}, supersessions {len(log.supersessions)}")
    try:                                            # long documents, facts part by part (longdoc.py)
        _long = _long_doc_lines(kb, log)
    except Exception as e:                          # noqa: BLE001
        _long = [f"(not available: {type(e).__name__})"]
    for x in _long:
        L.append(f"- {x}")
    ist = log.index_stats or {}
    if ist:
        mb = (ist.get("bytes") or 0) / 2**20
        L.append(f"- Search index: generation {ist.get('current')} ({ist.get('files')} files, {mb:.1f} MB, "
                 f"table versions {ist.get('versions') or {}}); previous {ist.get('previous') or 'none'}"
                 + (f"; being built {ist['building']}" if ist.get("building") else "")
                 + (f"; waiting to delete {ist['pending_delete']}" if ist.get("pending_delete") else ""))
    try:
        from . import review
        L += ["", "## Review backlog", ""] + [f"- {x}" if not x.startswith("  ") else x for x in review.backlog(kb)]
    except Exception as e:
        L += ["", "## Review backlog", "", f"- (not available: {type(e).__name__})"]
    for title, items in (("Merge requests", [f"{m['branch']}: {m['changes']} changes {m['url'] or ''}" for m in log.merge_requests]),
                         ("Disputes", log.disputes), ("Supersessions (newer source replaces an older value)",
                                                      log.supersessions),
                         ("Approved without a person (AI reviewer or auto rule)", log.ai_approved[:50]),
                         ("Rejected by the AI reviewer (kept as candidates)", log.ai_rejected[:50]),
                         ("Sent to a person, and why", log.to_person[:50]),
                         ("Possible instructions to an AI in documents (changes citing them go to a person)",
                          log.suspicious),
                         ("Originals", [w for w in [originals.lfs_warning(kb)] if w]),
                         ("Source types: new sources that matched no item type ([[citations.item_types]])",
                          [f"{x['source_id']}: {x.get('title')} ({x['item_warning']})" for x in log.ingested
                           if x.get("item_warning")]),
                         ("Flagged cards", log.flagged_cards),
                         ("Needs recheck (quote no longer found)", log.rechecks.get("still_missing", [])),
                         ("Failures", [f"{f['source']}: {f['error']}" for f in log.failed]),
                         ("Ontology suggestions", sorted(set(log.ontology_suggestions))[:30]),
                         ("Proposal branches (merged, rebuilt, closed)", log.branches),
                         ("Gaps: searches with no approved answer (last 24 h)", _gap_lines(kb)),
                         ("Health checks (warnings by kind; run `intelkb check` for details)",
                          [f"{k}: {v}" for k, v in sorted(log.checks.items())]),
                         ("Ingested", [f"{i['source_id']} v{i['version']}: {i['title']} ({i['parser']}"
                                       f"{', OCR ' + str(i['ocr_pages']) + ' pages' if i['ocr_pages'] else ''}"
                                       f"{', ' + str(i['images']) + ' images' if i['images'] else ''})" for i in log.ingested])):
        if items:
            L += ["", f"## {title}", ""] + [f"- {x}" for x in items]
    try:                                            # files whose parsing failed (isolate.py)
        q = isolate.digest_lines(kb)
        if q:
            L += ["", "## Quarantined files (parsing timed out, used too much memory or crashed)", ""] + q
    except Exception:
        pass
    try:
        L += synthesis.digest_lines(kb)             # synthesis page counts, stale findings
        if log.working_pages:                       # working wiki (working.py)
            L += ["", f"- Working wiki (AI-written, not reviewed): {len(log.working_pages)} pages updated: "
                      + ", ".join(log.working_pages[:12])]
    except Exception as e:
        L += ["", f"(synthesis digest failed: {e})"]
    try:                                            # names: AI merges (flagged), pairs waiting, earned kinds
        from . import name_review
        L += name_review.digest_lines(kb, log.ai_name_merges)
    except Exception:
        pass
    try:                                            # wrong-fact reports from agents (reports.py)
        from . import reports as _rep
        L += _rep.digest_lines(kb)
    except Exception:
        pass
    try:
        L += tradecraft.digest_lines(kb, log.tradecraft)   # grades, independent originators, review-by
    except Exception as e:
        L += ["", f"(tradecraft digest failed: {type(e).__name__}: {e})"]
    path = kb.repo_path / "digests" / f"{log.started[:10]}.md"
    # Several runs on one day: keep every run's numbers. The first run stays on top; later runs
    # are appended under their own heading (the front matter lists all runs).
    meta, body = {"kb": kb.name, "run": log.started, "runs": [log.started]}, "\n".join(L)
    if path.exists():
        try:
            old_meta, old_body = mdstore.read(path)
        except Exception:
            old_meta, old_body = {}, ""
        runs = list(old_meta.get("runs") or ([old_meta["run"]] if old_meta.get("run") else []))
        secs = [x.strip() for x in re.split(r"(?m)^(?=# (?:Morning digest|Later run): )", old_body or "")]
        secs = [re.sub(r"\n+---\s*$", "", x).strip() for x in secs if x]
        if log.started not in runs:
            runs.append(log.started)
        i = runs.index(log.started)
        if i > 0:
            L[0] = f"# Later run: {kb.name}, {log.started.replace('T', ' ')}"
        mine = "\n".join(L).strip()
        if len(secs) == len(runs) - 1 and i == len(runs) - 1:
            secs.append(mine)                      # a new run: add its section after the others
        elif i < len(secs):
            secs[i] = mine                         # the same run written again: replace its section
        else:                                      # unreadable old file: keep what is there, add ours
            secs.append(mine)
        body = "\n\n---\n\n".join(secs)
        meta = {"kb": kb.name, "run": runs[0], "runs": runs}
    mdstore.write(path, meta, body)
    return path


def _gap_lines(kb: KB) -> list[str]:
    try:
        return gaps_mod.digest_lines(kb, since=dt.datetime.now() - dt.timedelta(days=1))
    except Exception as e:
        return [f"(gap report failed: {e})"]


def _wider_checks(kb: KB, log: RunLog) -> None:
    if not kb.s.get("checks.nightly", True):
        return
    try:
        issues = checks_mod.run(kb)
        log.checks = checks_mod.counts(issues)
        kblog.log_event(kb, "check", f"{len(issues)} issues" + (
            ": " + ", ".join(f"{k} {v}" for k, v in sorted(log.checks.items())) if issues else ""))
    except Exception as e:
        log.failed.append({"source": "checks", "error": f"{type(e).__name__}: {e}"})


@traced("nightly", lambda kb, *a, **k: {"kb": kb.name})
def _stay_awake(on: bool) -> None:
    """Ask Windows not to sleep while this process runs (SetThreadExecutionState); a no-op elsewhere.
    Windows clears it when the process exits, so a crash cannot leave the PC awake for good."""
    import sys
    if sys.platform != "win32":
        return
    try:
        import ctypes
        flags = 0x80000000 | (0x00000001 if on else 0)          # ES_CONTINUOUS [| ES_SYSTEM_REQUIRED]
        ctypes.windll.kernel32.SetThreadExecutionState(flags)
    except Exception:
        pass


def nightly(kb: KB, budget: int | None = None, ignore_window: bool = False) -> RunLog:
    """The nightly cycle, holding the KB write lock (poll waits; agent proposals are queued)."""
    _stay_awake(True)                        # Windows: no sleep mid-run (the setting itself is unchanged)
    try:
        with kb_write_lock(kb, what="nightly"):
            return _nightly(kb, budget, ignore_window)
    except LockBusy as e:
        log = RunLog(kb.name)
        log.failed.append({"source": "nightly", "error": f"not started: {e}"})
        log.not_started = "lock"
        return log
    except OSError as e:                     # disk full, permissions: stop cleanly, say why
        log = RunLog(kb.name)
        log.failed.append({"source": "nightly", "error": f"stopped: {type(e).__name__}: {e}"})
        log.stopped_early = f"{e.strerror or e}"
        log.fault = _fault(e) or f"{type(e).__name__}: {e.strerror or e}"
        return log
    except Exception as e:
        from .index import IndexDamaged
        from .migrations import FormatError
        log = RunLog(kb.name)
        if isinstance(e, IndexDamaged):
            log.failed.append({"source": "index", "error": str(e)})
            log.fault = "search index damaged"
            return log
        if not isinstance(e, FormatError):
            raise
        log.failed.append({"source": "nightly", "error": f"not started: {e}"})
        log.not_started = "format"
        return log


# Exit codes of `intelkb nightly` (docs/OPERATIONS.md). The scheduled task shows them as
# "Last Run Result"; with several KBs the highest code wins.
EXIT_OK = 0            # finished, or stopped at the time window / call budget / memory limit
EXIT_FAILED = 1        # finished, but a run step failed (git pull/push, index, checks, a crash)
EXIT_NOT_STARTED = 2   # another run holds the KB lock (or a model file check failed)
EXIT_FORMAT = 3        # KB data is newer than this program: update intelkb or run `intelkb migrate`
EXIT_FAULT = 4         # stopped by a system fault: disk full, no permission, damaged search index

_FAULT_ERRNOS = {28, 122, 13, 30}       # ENOSPC, EDQUOT, EACCES, EROFS


def _fault(e: BaseException) -> str | None:
    """A system fault that no retry of one document fixes; None for an ordinary error."""
    from .index import IndexDamaged
    if isinstance(e, IndexDamaged):
        return "search index damaged"
    if isinstance(e, OSError) and (e.errno in _FAULT_ERRNOS or getattr(e, "winerror", None) in (39, 112)):
        return f"{type(e).__name__}: {e.strerror or e}"
    return None


def exit_code(log: RunLog, s=None) -> int:
    """The process exit code for one KB's nightly run.

    Failures of single documents (a broken file, a page the LLM could not read) and AI steps whose
    model call failed or gave an unusable reply (scope "llm": source grading, working wiki, ...) do
    not change the code: they are in the digest and retried next run. With [schedule]
    fail_on_document_errors = true they give exit code 1 too."""
    if log.not_started == "format":
        return EXIT_FORMAT
    if log.not_started:
        return EXIT_NOT_STARTED
    if log.fault:
        return EXIT_FAULT
    run_level = [f for f in log.failed if f.get("scope") not in ("document", "llm")]
    if run_level:
        return EXIT_FAILED
    if log.failed and s is not None and s.get("schedule.fail_on_document_errors", False):
        return EXIT_FAILED
    return EXIT_OK


def _step(log: RunLog, name: str, fn, *args):
    """Run one nightly step. The call budget stops the night's AI work; a system fault (disk full)
    goes up; any other error is listed and the night continues with the next step. A model that
    failed or gave an unusable reply (LLMError, LLMQuarantined) is scope "llm": retried next run,
    not a failed run (exit_code)."""
    from .llm import LLMError
    try:
        return fn(*args)
    except BudgetExceeded:
        log.stopped_early = "LLM call budget reached"
    except Exception as e:                       # noqa: BLE001
        if _fault(e):
            raise
        log.failed.append({"source": name, "scope": "llm" if isinstance(e, LLMError) else "run",
                           "error": f"{type(e).__name__}: {str(e)[:300]}",
                           "trace": traceback.format_exc()[-800:]})
    return None


def clear_stale_git_locks(kb: KB, min_age_s: float = 60) -> list[str]:
    """A run killed during a git command leaves .git/index.lock behind and every later commit fails.
    Called while holding the KB write lock (no other intelkb writer runs), so an old lock is stale."""
    import time
    out = []
    gd = kb.repo_path / ".git"
    for p in [gd / "index.lock", *gd.glob("worktrees/*/index.lock")] if gd.is_dir() else []:
        try:
            # min_age_s <= 0: remove whatever age (Windows mtimes can be a hair in the future)
            if p.exists() and (min_age_s <= 0 or time.time() - p.stat().st_mtime >= min_age_s):
                p.unlink()
                out.append(str(p))
        except OSError:
            pass
    return out


def _nightly(kb: KB, budget: int | None = None, ignore_window: bool = False) -> RunLog:
    s, g = kb.s, kb.git
    log = RunLog(kb.name)
    for p in clear_stale_git_locks(kb, 0):     # we hold the KB write lock: any git lock is from a killed run
        kblog.log_event(kb, "recover", f"removed a stale git lock left by a killed run: {p}")
    kb.activate_schema()                     # SCHEMA.md into every AI prompt of this run (schema.py)
    _lower_priority(s)
    llm = kb.shared.llm
    llm.calls, llm.budget = 0, budget if budget is not None else s.get("limits.llm_calls_per_night", 2000)
    deadline = None if ignore_window else _deadline(s.get("schedule.window", "01:00-06:00"))
    try:
        g.checkout_main()
        try:
            g.pull()
        except Exception as e:
            log.failed.append({"source": "git pull", "error": str(e)})
        kb.reload()
        stamped = curator.stamp_approvals(kb)
        stamped += synthesis.stamp_findings(kb)      # merged findings: proposed -> accepted
        log.stamped = len(stamped)
        try:                                     # E2/E3: score thresholds and fallback from the audits
            from . import evaluate
            if str(s.get("review.min_score", "auto")) == "auto":
                evaluate.calibrate(kb)
            evaluate.update_fallback(kb)
        except Exception as e:                   # noqa: BLE001 - never block the night on statistics
            log.failed.append({"source": "review calibration", "error": f"{type(e).__name__}: {e}"[:200]})
        try:                                     # agent results that arrived since the last run
            resume_deferred(kb, log)
        except BudgetExceeded:
            log.stopped_early = "LLM call budget reached"
        # 2-3 ingest
        changed_sources = []
        for path in scan_files(kb):
            if deadline and dt.datetime.now() > deadline:
                log.stopped_early = "time window ended"; break
            if not _memory_ok(s):
                log.stopped_early = "memory limit reached"; break
            n = len(log.ingested)
            try:
                ingest_file(kb, path, log)
            except BudgetExceeded:
                log.stopped_early = "LLM call budget reached"; break
            except Exception as e:
                fault = _fault(e)                    # disk full: a system fault, not this file's
                if fault:
                    log.fault = log.fault or fault
                log.failed.append({"source": str(path), "scope": "run" if fault else "document",
                                   "error": f"{type(e).__name__}: {e}"})
            if len(log.ingested) > n:
                changed_sources.append(log.ingested[-1])
        state_p = s.kb_index(kb.name) / "confluence_state.json"
        cstate = json.loads(state_p.read_text(encoding="utf-8")) if state_p.exists() else {}
        if s.get("confluence.mode") in ("api_ingest", "both") and not log.stopped_early:
            pending = cstate.setdefault(CONFLUENCE_PENDING, {})
            for space in watchlist(kb).get("confluence_spaces") or []:
                started = dt.datetime.now().strftime("%Y-%m-%d %H:%M")
                retry = list(pending.get(space) or [])
                n = len(log.ingested)
                try:
                    failed_pages = ingest_confluence(kb, space, cstate.get(space), log, deadline, retry)
                    # the watermark never moves past a page that failed: it stays where it was
                    # and the failed pages are also retried by id until they are processed
                    if not log.stopped_early and not failed_pages:
                        cstate[space] = started
                    pending[space] = failed_pages
                except BudgetExceeded:
                    log.stopped_early = "LLM call budget reached"; break
                except Exception as e:
                    log.failed.append({"source": f"confluence:{space}", "error": f"{type(e).__name__}: {e}"})
                finally:
                    changed_sources += log.ingested[n:]
                if not pending.get(space):
                    pending.pop(space, None)
            if not pending:
                cstate.pop(CONFLUENCE_PENDING, None)
            state_p.parent.mkdir(parents=True, exist_ok=True)
            state_p.write_text(json.dumps(cstate), encoding="utf-8")
        # 4-5 rechecks on main (auto)
        kb.reload()
        for src in changed_sources:
            if src["version"] > 1:
                facts.mark_recheck(kb.store, src["source_id"], src["version"])
        log.rechecks = facts.recheck(kb.store, kb.citer, settings=s)
        if log.stamped or log.ingested or log.rechecks.get("restored") or log.rechecks.get("still_missing") \
                or g.dirty():
            if g.commit_all(f"Nightly ingest {log.started[:10]}: {len(log.ingested)} sources, "
                            f"{log.stamped} approvals stamped"):
                g.push_main()
        # tradecraft: stamp merged grades / re-confirmations, recompute statuses, lapse review-by, AI grades
        try:
            log.tradecraft = tradecraft.nightly(kb, log)
        except BudgetExceeded:
            log.stopped_early = "LLM call budget reached"
        except Exception as e:
            log.failed.append({"source": "tradecraft", "error": f"{type(e).__name__}: {e}"})
        # 6-7 proposals and wiki; then the working wiki (working.py: AI-owned pages, straight to main).
        # A step that fails is listed and the night goes on with the next one (_step).
        _step(log, "proposals", propose_and_route, kb, log)
        try:                                     # names: earned kinds, AI decisions on possible duplicates
            from . import name_review
            nr = name_review.nightly(kb, log)
            log.ai_name_merges += nr.get("merged") or []
        except BudgetExceeded:
            log.stopped_early = "LLM call budget reached"
        except Exception as e:
            log.failed.append({"source": "names", "error": f"{type(e).__name__}: {e}"[:200]})
        _step(log, "wiki", refresh_wiki, kb, log)
        _step(log, "working wiki", refresh_working, kb, log, changed_sources)
        try:                                     # [reprocess] auto: outdated items, a few per night
            from . import reprocess as _reprocess
            log.reprocessed = _reprocess.nightly(kb, log)
        except BudgetExceeded:
            log.stopped_early = "LLM call budget reached"
        except Exception as e:
            log.failed.append({"source": "reprocess", "error": f"{type(e).__name__}: {e}"})
        proposals.process_queue(kb, log)         # agent proposals that arrived during the run
        proposals.rebuild_open(kb, log)          # after all writes to main: keep open branches mergeable
    except Exception as e:
        log.fault = log.fault or _fault(e)
        log.failed.append({"source": "nightly", "error": f"{type(e).__name__}: {e}",
                           "trace": traceback.format_exc()[-800:]})
    finally:
        try:
            g.checkout_main()
        except Exception:
            pass
        log.llm_calls = llm.calls
        llm.budget = None
        kb.reload()
        try:
            log.index = kb.index.sync(kb.repo_path, kb.store)
            if kb.index.keep_versions_hours > 0:              # drop old LanceDB versions (index.py)
                kb.index.cleanup(hours=kb.index.keep_versions_hours)
            log.index_stats = kb.index.stats()
        except Exception as e:
            from .index import IndexDamaged, _is_damage
            if isinstance(e, IndexDamaged) or _is_damage(e):
                d = e if isinstance(e, IndexDamaged) else IndexDamaged(kb.name, f"{type(e).__name__}: {str(e)[:160]}")
                log.fault = log.fault or "search index damaged"
                log.failed.append({"source": "index", "error": str(d)})
            else:
                log.failed.append({"source": "index", "error": str(e)})
        _wider_checks(kb, log)
        n_gaps = len(gaps_mod.load(gaps_mod.gaps_path(kb), days=1))
        if n_gaps:
            kblog.log_event(kb, "gap", f"{n_gaps} searches in the last 24 h found no approved answer")
        digest(kb, log)
        _save_run(kb, log)  # eval: run record for `intelkb stats`
        if g.commit_all(f"Digest {log.started[:10]}"):
            try:
                g.push_main()
            except Exception as e:
                log.failed.append({"source": "git push", "error": str(e)})
    return log


def _save_run(kb: KB, log: RunLog) -> None:
    """eval: keep a JSON record of each nightly run (local, not in Git) for `intelkb stats`."""
    try:
        import dataclasses as _dc
        d = kb.s.kb_index(kb.name) / "runs"
        d.mkdir(parents=True, exist_ok=True)
        rec = {**_dc.asdict(log), "finished": dt.datetime.now().isoformat(timespec="seconds")}
        (d / f"{log.started.replace(':', '')}.json").write_text(json.dumps(rec, default=str), encoding="utf-8")
    except Exception:
        pass


def poll(kb: KB) -> dict:
    """Daytime: pull merged changes, stamp approvals, keep open proposal branches mergeable,
    open queued agent proposals, re-index. Cheap; run every few minutes. Skips while the
    nightly run holds the KB."""
    try:
        with kb_write_lock(kb, timeout=0, what="poll"):
            return _poll(kb)
    except LockBusy as e:
        return {"changed": False, "skipped": str(e)}


def _poll(kb: KB) -> dict:
    g = kb.git
    kb.activate_schema()
    for p in clear_stale_git_locks(kb, 0):      # holding the KB write lock: a git lock is from a killed run
        kblog.log_event(kb, "recover", f"removed a stale git lock left by a killed run: {p}")
    try:
        changed = g.pull()
    except Exception as e:
        return {"error": str(e)}
    from .migrations import FormatError, check as format_check    # data format (docs/DATA_FORMAT.md)
    try:
        format_check(kb, "write")
    except FormatError as e:          # pulled, but nothing else is written until the format matches
        return {"changed": changed, "format": str(e)}
    stamped = []
    if changed:
        kb.reload()
        stamped = curator.stamp_approvals(kb)
        stamped += synthesis.stamp_findings(kb)          # merged findings: proposed -> accepted
        if tradecraft.on(kb.s, "enabled"):               # merged source grades and re-confirmations
            stamped += tradecraft.stamp_grades(kb) + tradecraft.stamp_reconfirmed(kb)
        msg = f"Stamp {len(stamped)} approvals"
        if g.dirty() and g.commit_all(msg):               # also human review decisions (review/)

            def _redo():
                kb.reload()
                curator.stamp_approvals(kb)
                synthesis.stamp_findings(kb)
                if tradecraft.on(kb.s, "enabled"):
                    tradecraft.stamp_grades(kb); tradecraft.stamp_reconfirmed(kb)
                g.commit_all(msg)
            g.push_main(_redo)
    # after every write to main: merged branches noticed, open ones kept mergeable (cheap if none moved)
    branches = proposals.rebuild_open(kb)
    queued = proposals.process_queue(kb)
    moved = {k: v for k, v in branches.items() if v and k != "skipped"}
    if (moved or queued) and g.dirty() and g.commit_all("Log update"):
        g.push_main()
    if not changed and not moved and not queued:
        return {"changed": False}
    kb.reload()
    out = {"changed": changed, "stamped": len(stamped), "index": kb.index.sync(kb.repo_path, kb.store)}
    if moved:
        out["branches"] = moved
    if queued:
        out["queued_opened"] = len(queued)
    return out

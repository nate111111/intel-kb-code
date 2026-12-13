"""intelkb reprocess: re-run jobs for items made by an older prompt version or another model.

Every product records what made it (prompts.PROMPT_VERSIONS, llm.stamp):
  cards      cards/<source>.md                  generated_by: {model, prompt_version, job, prompt, at}
  facts      candidates/<source>.yaml           extracted_by (copied onto each fact)
  wiki       wiki/*.md, wiki/concepts/*.md       generated_by
  working    pages with kind 'working*'          generated_by (AI-owned working wiki, if present)
  review     ai_verified facts                   review: {by: ai:<model>, prompt_version, at}

Selection (all given filters must match): --prompt-version-below N (the job's own prompt
version number), --model M (items made by model M), --source doc-..., --since YYYY-MM-DD
(made on or after). With no version/model filter, items whose job prompt differs from the
current one in prompts.PROMPT_VERSIONS are selected ("outdated").

What a re-run does:
  cards   regenerate the card; unchanged content only refreshes the stamp
  facts   re-extract; new candidates go through the normal routing and review policy;
          identical candidates are no-ops; facts no longer extracted are reported, never removed
  wiki    mark the pages stale and regenerate them through the normal wiki routing
  working mark pages for regeneration (reprocess: true) for the working-wiki generator
  review  re-run the AI reviewer: confirmed facts get the new review stamp; facts it no longer
          confirms keep their status, get a 'rereview' note and go to a person (merge request)
"""
from __future__ import annotations

import datetime as dt
import json
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import cards as cards_mod
from . import facts, kblog, mdstore
from .llm import BudgetExceeded
from .prompts import PROMPT_VERSIONS, version_number

JOBS = ("cards", "facts", "wiki", "working", "review")
JOB_PROMPT = {"cards": "card", "facts": "facts", "wiki": "wiki", "concept": "concept", "working": "working",
              "review": "review"}


@dataclass
class Item:
    job: str
    key: str                      # source id, page key or fact id
    path: str                     # repo-relative file
    model: str | None
    prompt: str | None            # job prompt version that made it, e.g. 'facts-1'
    at: str | None
    why: str = ""


@dataclass
class Result:
    job: str
    selected: list[Item] = field(default_factory=list)
    done: list[str] = field(default_factory=list)
    changed: list[str] = field(default_factory=list)
    unchanged: list[str] = field(default_factory=list)
    to_person: list[str] = field(default_factory=list)
    notes: list[str] = field(default_factory=list)
    stopped: str | None = None

    def summary(self) -> dict:
        return {"job": self.job, "selected": len(self.selected), "done": len(self.done),
                "changed": self.changed, "unchanged": len(self.unchanged), "to_person": self.to_person,
                "notes": self.notes, "stopped": self.stopped,
                "items": [f"{i.key} ({i.model}, {i.prompt or 'no version'}, {i.at})" for i in self.selected[:200]]}


# ------------------------------------------------------------------ selection
def _stamp_prompt(stamp: dict | None, job: str) -> str | None:
    if not isinstance(stamp, dict):
        return None
    return stamp.get("prompt") or None


def _matches(job_prompt_name: str, model, prompt, at, *, below=None, want_model=None, since=None) -> tuple[bool, str]:
    current = PROMPT_VERSIONS.get(job_prompt_name)
    if below is None and want_model is None:
        if prompt == current and current is not None:
            return False, ""
        why = f"prompt {prompt or 'unknown'} != current {current}"
    else:
        why = []
        if below is not None:
            n = version_number(prompt) if prompt else 0
            if n is None or n >= int(below):
                return False, ""
            why.append(f"prompt {prompt or 'unknown'} < {below}")
        if want_model is not None:
            if str(model) != str(want_model):
                return False, ""
            why.append(f"model {model}")
        why = ", ".join(why)
    if since and (not at or str(at) < str(since)):
        return False, ""
    return True, why


def select(kb, job: str, *, below: int | None = None, model: str | None = None, source: str | None = None,
           since: str | None = None) -> list[Item]:
    repo = kb.repo_path
    out: list[Item] = []
    kw = dict(below=below, want_model=model, since=since)
    if job == "cards":
        for p in sorted((repo / "cards").glob("*.md")) if (repo / "cards").exists() else []:
            meta, _ = mdstore.read(p)
            sid = meta.get("source_id") or p.stem
            if source and sid != source:
                continue
            st = meta.get("generated_by") or {}
            ok, why = _matches("card", st.get("model"), _stamp_prompt(st, "card"), st.get("at"), **kw)
            if ok:
                out.append(Item(job, sid, p.relative_to(repo).as_posix(), st.get("model"), st.get("prompt"),
                                st.get("at"), why))
    elif job == "facts":
        for p in sorted((repo / "candidates").glob("*.yaml")) if (repo / "candidates").exists() else []:
            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            sid = d.get("source_id") or p.stem
            if source and sid != source:
                continue
            st = d.get("extracted_by") or {}
            ok, why = _matches("facts", st.get("model"), _stamp_prompt(st, "facts"), st.get("at"), **kw)
            if ok:
                out.append(Item(job, sid, p.relative_to(repo).as_posix(), st.get("model"), st.get("prompt"),
                                st.get("at"), why))
    elif job in ("wiki", "working"):
        for p in sorted((repo / "wiki").rglob("*.md")) if (repo / "wiki").exists() else []:
            meta, _ = mdstore.read(p)
            kind = str(meta.get("kind", ""))
            st = meta.get("generated_by")
            if not isinstance(st, dict):
                continue                       # map pages, comparison tables: no LLM
            is_working = kind.startswith("working")
            if (job == "working") != is_working:
                continue
            if source and source not in (meta.get("sources") or []) and source not in json.dumps(meta, default=str):
                continue
            pname = st.get("job") or ("concept" if kind == "concept_page" else "working" if is_working else "wiki")
            ok, why = _matches(pname, st.get("model"), _stamp_prompt(st, pname), st.get("at"), **kw)
            if ok:
                rel = p.relative_to(repo).as_posix()
                out.append(Item(job, _page_key(rel, kind), rel, st.get("model"), st.get("prompt"), st.get("at"), why))
    elif job == "review":
        for e in kb.store.all():
            for f in e.facts:
                rv = f.get("review") or {}
                if f.get("status") != "ai_verified" or not str(rv.get("by", "")).startswith("ai:"):
                    continue
                if source and not any(str(ev.get("cite", "")).startswith(source + "@") for ev in f.get("evidence", [])):
                    continue
                m = str(rv["by"])[3:]
                ok, why = _matches("review", m, rv.get("prompt_version"), rv.get("at"), **kw)
                if ok:
                    rel = kb.store.path_of(e.id).relative_to(repo).as_posix()
                    out.append(Item(job, f["id"], rel, m, rv.get("prompt_version"), rv.get("at"), why))
    else:
        raise ValueError(f"unknown job '{job}'; use one of {', '.join(JOBS)} or all")
    return out


def _page_key(rel: str, kind: str) -> str:
    """Page key as used by synthesis.refresh_all: topic id, 'concept:<key>', 'comparison:<key>'."""
    p = Path(rel)
    if kind == "concept_page" or p.parent.name == "concepts":
        return f"concept:{p.stem}"
    if kind == "comparison" or p.parent.name == "comparisons":
        return f"comparison:{p.stem}"
    return p.stem if p.parent.as_posix() == "wiki" else p.relative_to("wiki").with_suffix("").as_posix()


# ------------------------------------------------------------------ jobs
def _cards(kb, items: list[Item], res: Result) -> None:
    s, llm = kb.s, kb.shared.llm
    for it in items:
        snap = kb.registry.snapshot(it.key)
        old = cards_mod.load(kb.repo_path, it.key) or {}
        card = cards_mod.generate(llm, snap, kb.ontology, s.get("llm.max_input_chars", 60000),
                                  s.get("ingest.section_card_threshold_chars", 40000))
        if s.get("cards.link_entities", True):
            cards_mod.link_entities(card, kb.store, s.get("facts.fuzzy_merge_threshold", 92),
                                    s.get("facts.fuzzy_review_threshold", 80))
        flags = cards_mod.check(card, snap, kb.ontology)
        fields = ("title", "doc_type", "summary", "key_points", "keywords", "entities", "questions_answered",
                  "date", "language", "aliases")
        same = all(old.get(k) == card.get(k) for k in fields if card.get(k) is not None)
        cards_mod.save(kb.repo_path, snap, card, flags, llm.stamp("card"), s.get("cards.review", "flagged_plus_sample"),
                       float(s.get("cards.sample_rate", 0.05)))
        res.done.append(it.key)
        (res.unchanged if same else res.changed).append(it.key)


def _facts(kb, items: list[Item], res: Result, log) -> None:
    from . import pipeline
    llm = kb.shared.llm
    new_cands: list[dict] = []
    for it in items:
        p = kb.repo_path / it.path
        old = yaml.safe_load(p.read_text(encoding="utf-8")) or {} if p.exists() else {}
        old_ids = {c["id"] for c in old.get("candidates", [])}
        snap = kb.registry.snapshot(it.key)
        data = facts.extract(llm, snap, kb.ontology, kb.citer, facts.evidence_date(kb.repo_path, snap))
        facts.save_candidates(kb.repo_path, data)
        if kb.s.get("ontology.unknown_relations", "queue") == "queue":   # C3: candidate-property queue
            from .ontology_ops import queue_relations
            queue_relations(kb.repo_path, snap.source_id, data.get("unmapped") or [], kb.ontology)
        ids = {c["id"] for c in data["candidates"]}
        added, gone = ids - old_ids, old_ids - ids
        res.done.append(it.key)
        if added or gone:
            res.changed.append(f"{it.key}: +{len(added)} new, {len(gone)} no longer extracted")
        else:
            res.unchanged.append(it.key)
        if gone:
            res.notes.append(f"{it.key}: {len(gone)} earlier candidates are no longer extracted; their facts stay "
                             "(retire them by hand if they are wrong)")
        for c in data["candidates"]:
            if c["id"] in added:
                c.setdefault("extracted_by", data["extracted_by"])
                new_cands.append(c)
    g = kb.git
    if g.commit_all(f"Reprocess facts: {len(res.done)} sources re-extracted"):
        g.push_main()
    if new_cands:
        _, ledger = pipeline._ledger(kb)
        todo = [c for c in new_cands if c["id"] not in ledger]
        if todo:
            out = pipeline.propose_and_route(kb, log, candidates=todo, branch_prefix="facts",
                                             title=f"[{kb.name}] reprocessed facts")
            res.to_person += [str(x) for x in out.get("human", [])][:50]
            res.notes.append(f"{len(out.get('main', []))} changes approved by the review policy, "
                             f"{len(out.get('human', []))} for a person, {len(out.get('rejected', []))} rejected")


def _pages(kb, items: list[Item], res: Result, log, working: bool) -> None:
    """Mark pages stale on main (facts_hash 'reprocess'), forget them in the proposed ledger, then let
    the normal wiki refresh regenerate and route them."""
    from . import pipeline
    for it in items:
        p = kb.repo_path / it.path
        meta, body = mdstore.read(p)
        meta["facts_hash"] = "reprocess"
        meta["reprocess"] = True
        mdstore.write(p, meta, body)
    lp = kb.s.kb_index(kb.name) / "wiki_proposed.json"
    if lp.exists():
        already = json.loads(lp.read_text(encoding="utf-8"))
        for it in items:
            already.pop(it.key, None)
        lp.write_text(json.dumps(already), encoding="utf-8")
    g = kb.git
    if g.commit_all(f"Reprocess: {len(items)} {'working ' if working else ''}pages marked for regeneration"):
        g.push_main()
    if working:
        try:
            from . import working as working_mod             # AI-owned working wiki, when present
        except ImportError:
            res.notes.append("no working-wiki generator in this version: pages are marked 'reprocess: true' "
                             "and will be regenerated when it runs")
            res.done += [i.key for i in items]
            return
        fn = getattr(working_mod, "reprocess", None)
        if fn:
            fn(kb, [i.key for i in items], log)
        res.done += [i.key for i in items]
        return
    log.wiki_pages = []
    pipeline.refresh_wiki(kb, log)
    regenerated = set(log.wiki_pages or [])
    for it in items:
        res.done.append(it.key)
        (res.changed if it.key in regenerated else res.unchanged).append(it.key)
    if any(i.key not in regenerated for i in items):
        res.notes.append("pages not regenerated now are outside the topic tree or concept rules; "
                         "they stay marked and are retried by the next wiki refresh")


def _review(kb, items: list[Item], res: Result, log) -> None:
    """Re-run the AI reviewer on ai_verified facts reviewed by an older prompt or another model."""
    from . import review
    from .pipeline import _open_mr
    from . import proposals
    s, llm = kb.s, kb.shared.llm
    min_conf = float(s.get("review.ai_min_confidence", 0.8))
    store = kb.store
    rows, doubted = [], []
    for it in items:
        hit = store.find_fact(it.key)
        if not hit:
            continue
        e, f = hit
        c = _as_candidate(store, e, f)
        plan = review.Plan(cand=c, fact_kind="new_fact", kinds={"new_fact"}, subject_id=e.id,
                           value=str(f.get("value")), fid=f["id"])
        v = review.review_fact(llm, store, kb.ontology, c, plan)
        res.done.append(it.key)
        old = dict(f.get("review") or {})
        if v.decision == "approve" and v.confidence >= min_conf:
            f["review"] = {**v.as_review(), "previous": {k: old.get(k) for k in ("by", "prompt_version", "at")}}
            f.pop("rereview", None)
            res.unchanged.append(it.key)
            rows.append(review.decision_row(f["id"], "new_fact", plan.item, "approve", v.by, v.confidence,
                                            ["re-review with " + str(v.as_review().get("prompt_version"))] + v.reasons,
                                            False))
        else:
            f["rereview"] = {**v.as_review(), "note": "the current AI reviewer does not confirm this fact; "
                                                       "a person decides (merge to confirm, or retire it)"}
            doubted.append((e.id, f["id"], plan.item, v))
            res.changed.append(it.key)
            rows.append(review.decision_row(f["id"], "new_fact", plan.item,
                                            v.decision if v.confidence >= min_conf else "escalate", v.by,
                                            v.confidence, v.reasons, False))
        store.upsert(e, "intelkb-bot")
    review.log_decisions(kb.repo_path, rows)
    g = kb.git
    if g.commit_all(f"Reprocess review: {len(res.done)} ai_verified facts re-reviewed"):
        g.push_main()
    if not doubted:
        return
    today = dt.date.today().isoformat()
    branch = f"facts/rereview-{today}-{mdstore.sha(''.join(d[1] for d in doubted), 6)}"
    with g.worktree(branch) as wt:
        from .entities import EntityStore
        ws = EntityStore(wt.path)
        for eid, fid, _, _ in doubted:
            ent = ws.get(eid)
            ff = ent.fact(fid) if ent else None
            if ff is not None:
                ff["verified_by"] = "pending-review"      # merging = a person confirms (stamp_approvals)
                ws.upsert(ent, "intelkb-bot")
        base_commit = wt.rev(g.main)
        if not wt.commit_all(f"Re-review: {len(doubted)} AI-approved facts for a person"):
            return
        wt.push(branch)
    body = ["The current AI reviewer no longer confirms these AI-approved facts. Merge to confirm them "
            "(they become verified / single_source); to reject one, retire it instead.", ""]
    body += [f"- `{fid}` {item} - {v.decision} ({v.confidence:.2f}): {'; '.join(v.reasons[:2])}"
             for _, fid, item, v in doubted]
    url = _open_mr(kb, branch, f"[{kb.name}] re-review: {len(doubted)} facts", "\n".join(body), log)
    proposals.record_branch(kb, branch, "rereview", base_commit, f"re-review: {len(doubted)} facts", url,
                            {"facts": [d[1] for d in doubted]})
    pend = {fid: {"kind": "new_fact", "item": item, "branch": branch, "since": today, "audit": False,
                  "ai": v.as_review(), "why": "re-review did not confirm"} for _, fid, item, v in doubted}
    review.update_json(review.pending_path(kb), lambda d: d.update(pend), {})
    res.to_person += [d[1] for d in doubted]
    log.merge_requests.append({"branch": branch, "url": url, "changes": len(doubted)})


def _as_candidate(store, e, f: dict) -> dict:
    ev = (f.get("evidence") or [{}])[0]
    val = f.get("value")
    obj = store.get(str(val)) if isinstance(val, str) else None
    return {"id": f"rr-{f['id']}", "subject": e.name, "subject_type": e.type, "property": f["property"],
            "object": obj.name if obj else str(val), "object_type": obj.type if obj else None,
            "quote": ev.get("quote", ""), "cite": ev.get("cite", ""), "source_title": ev.get("source_title"),
            "as_of": ev.get("as_of"), "as_of_source": ev.get("as_of_source")}


# ------------------------------------------------------------------ entry points
def run(kb, job: str = "all", *, below: int | None = None, model: str | None = None, source: str | None = None,
        since: str | None = None, budget: int | None = None, dry_run: bool = False, limit: int | None = None,
        log=None) -> list[dict]:
    """Re-run `job` (or all jobs) for selected items. Returns one summary per job."""
    from .locks import kb_write_lock
    from .pipeline import RunLog
    jobs = list(JOBS) if job == "all" else [job]
    log = log or RunLog(kb.name)
    llm = kb.shared.llm
    results = []
    if dry_run:
        for j in jobs:
            r = Result(j, select(kb, j, below=below, model=model, source=source, since=since))
            results.append(r.summary())
        return results
    old_budget = llm.budget
    llm.budget = (llm.calls + int(budget)) if budget else llm.budget
    try:
        with kb_write_lock(kb, what="reprocess"):
            kb.git.checkout_main()
            try:
                kb.git.pull()
            except Exception:
                pass
            kb.reload()
            for j in jobs:
                items = select(kb, j, below=below, model=model, source=source, since=since)
                if limit is not None:
                    items = items[: max(0, int(limit))]
                r = Result(j, items)
                if items:
                    try:
                        if j == "cards":
                            _cards(kb, items, r)
                            if kb.git.commit_all(f"Reprocess cards: {len(r.done)} regenerated"):
                                kb.git.push_main()
                        elif j == "facts":
                            _facts(kb, items, r, log)
                        elif j in ("wiki", "working"):
                            _pages(kb, items, r, log, working=(j == "working"))
                        elif j == "review":
                            _review(kb, items, r, log)
                    except BudgetExceeded:
                        r.stopped = "LLM call budget reached; the rest is picked up next time"
                        if kb.git.commit_all(f"Reprocess {j}: partial ({len(r.done)} items)"):
                            kb.git.push_main()
                    kb.reload()
                    kblog.log_event(kb, "reprocess", f"{j}: {len(r.done)}/{len(items)} done, {len(r.changed)} changed, "
                                    f"{len(r.to_person)} for a person" + (f" ({r.stopped})" if r.stopped else ""))
                    if kb.git.commit_all(f"Reprocess {j}: log"):
                        kb.git.push_main()
                results.append(r.summary())
                if r.stopped:
                    break
    finally:
        llm.budget = old_budget
    try:
        kb.index.sync(kb.repo_path, kb.store)
    except Exception:
        pass
    return results


def nightly(kb, log) -> list[dict]:
    """[reprocess] auto = true: spread outdated items over nights (per_night items per job, within
    the night's LLM budget). Called by the nightly run while it holds the write lock."""
    s = kb.s
    if not s.get("reprocess.auto", False):
        return []
    out = []
    per = int(s.get("reprocess.per_night", 20))
    for j in s.get("reprocess.jobs", ["cards", "facts"]) or []:
        if j not in JOBS:
            continue
        items = select(kb, j)[:per]
        if not items:
            continue
        r = Result(j, items)
        try:
            if j == "cards":
                _cards(kb, items, r)
                if kb.git.commit_all(f"Reprocess cards: {len(r.done)} regenerated"):
                    kb.git.push_main()
            elif j == "facts":
                _facts(kb, items, r, log)
            elif j in ("wiki", "working"):
                _pages(kb, items, r, log, working=(j == "working"))
            elif j == "review":
                _review(kb, items, r, log)
        except BudgetExceeded:
            r.stopped = "LLM call budget reached"
        kb.reload()
        kblog.log_event(kb, "reprocess", f"{j}: {len(r.done)}/{len(items)} done, {len(r.changed)} changed (nightly)")
        out.append(r.summary())
        if r.stopped:
            break
    return out

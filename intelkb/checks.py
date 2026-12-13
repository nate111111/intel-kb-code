"""Wider health checks (warnings), run by `intelkb check` next to curator.check.

  orphan_page        wiki/concept/finding page not reachable from the topic tree, or without fact ids
  dangling_fact_id   a page cites a fact id that does not exist
  uncovered_entity   an entity no topic covers (only when a topic tree exists)
  empty_topic        a topic with no usable facts
  outdated_quote     a fact's quote is not in the latest version of its source (source changed)
  near_duplicate     two entities of one type with near-identical names and no alias linking them
  uncarded_source    a source without a document card
  broken_link        a relative link or [[wikilink]] in a page that points nowhere
  unsupported_concept  a concept page whose live facts no longer come from enough independent sources
  stale_finding      an accepted finding whose cited facts changed status or whose sources changed
  working_orphan / working_broken_link / working_quote   working wiki pages (working.py)

Superseded and retired facts are history, not errors: their vanished quotes are not reported.
"""
from __future__ import annotations

import re
from pathlib import Path

from rapidfuzz import fuzz

from . import mdstore, wiki
from .cards import load as load_card

FACT_ID = re.compile(r"\[(f-[0-9a-f]{8})\]")
MD_LINK = re.compile(r"\[[^\]]*\]\(([^)\s]+)\)")
WIKILINK = re.compile(r"\[\[([^\]|#]+)(?:#[^\]|]*)?(?:\|[^\]]*)?\]\]")
PAGE_DIRS = ("wiki", "findings")


def _w(kind: str, where: str, issue: str) -> dict:
    return {"check": kind, "file": where, "issue": issue, "severity": "warning"}


def _pages(repo: Path) -> list[Path]:
    out = []
    for d in PAGE_DIRS:
        root = repo / d
        if root.exists():
            out += [p for p in root.rglob("*.md")]
    working = repo / "wiki" / "working"               # AI-written pages: checked by working.check
    return sorted(p for p in out if working not in p.parents)


def run(kb, near_dup_threshold: int | None = None) -> list[dict]:
    repo, store = kb.repo_path, kb.store
    th = int(near_dup_threshold or kb.s.get("checks.near_duplicate_threshold", 90))
    issues: list[dict] = []
    tree = wiki.load_tree(repo)
    tree_ids = {t["id"] for t in tree}
    all_fact_ids = {f["id"] for e in store.all() for f in e.facts}
    all_fact_ids |= {x for e in store.all() for f in e.facts for x in (f.get("former_ids") or [])}  # merged
    rel = lambda p: p.relative_to(repo).as_posix()

    # pages: orphans, dangling fact ids, broken links
    linked: set[str] = set()
    pages = _pages(repo)
    bodies = {}
    for p in pages:
        try:
            meta, body = mdstore.read(p)
        except Exception:
            meta, body = {}, p.read_text(encoding="utf-8", errors="replace")
        bodies[p] = (meta, body)
        for target in MD_LINK.findall(body):
            if "://" in target or target.startswith(("#", "mailto:")):
                continue
            t = (p.parent / target.split("#", 1)[0]).resolve()
            linked.add(str(t))
            if target.split("#", 1)[0] and not t.exists():
                issues.append(_w("broken_link", rel(p), f"link to missing file '{target}'"))
        for target in WIKILINK.findall(body):
            cand = [repo / f"{target}.md", repo / target, p.parent / f"{target}.md"]
            hit = next((c for c in cand if c.exists()), None)
            if hit is None:
                issues.append(_w("broken_link", rel(p), f"wikilink to missing page '[[{target}]]'"))
            else:
                linked.add(str(hit.resolve()))
    for p in pages:
        meta, body = bodies[p]
        r = rel(p)
        if p.name in ("index.md",) or p.name.startswith("_"):
            continue
        ids = set(FACT_ID.findall(body)) | set(meta.get("fact_ids") or [])
        missing = sorted(i for i in ids if i not in all_fact_ids)
        if missing:
            issues.append(_w("dangling_fact_id", r, f"cites unknown fact ids: {', '.join(missing[:5])}"))
        is_topic = p.parent == repo / "wiki"
        if not ids and not (is_topic and meta.get("topic", p.stem) in tree_ids):   # empty topics: see below
            issues.append(_w("orphan_page", r, "page has no fact ids"))
        if is_topic and tree and meta.get("topic", p.stem) not in tree_ids:
            issues.append(_w("orphan_page", r, "topic page is not in the topic tree"))
        elif not is_topic and ids and not (ids - set(missing)):
            issues.append(_w("orphan_page", r, "none of the facts it cites exist any more"))

    # concept pages (synthesis.py): still resting on enough independent sources?
    min_src = int(kb.s.get("synthesis.concept_min_sources", 2))
    live = {"verified", "single_source", "ai_verified"}
    for p in pages:
        meta, body = bodies[p]
        if meta.get("kind") != "concept_page":
            continue
        ids = set(FACT_ID.findall(body)) | set(meta.get("fact_ids") or meta.get("member_facts") or [])
        srcs = set()
        for fid in ids:
            hit = store.find_fact(fid)
            if hit and hit[1].get("status") in live:
                srcs |= {str(ev.get("cite", "")).split("@")[0] for ev in hit[1].get("evidence", [])}
        from .sources import is_imported
        srcs = {x for x in srcs if not is_imported(kb.registry.record(x))}     # imported pages never count
        if ids and len(srcs) < min_src:
            issues.append(_w("unsupported_concept", rel(p), f"its live facts now come from {len(srcs)} source(s); "
                                                            f"a concept needs {min_src}"))

    # accepted findings whose basis changed (synthesis.finding_problems)
    try:
        from . import synthesis
        for p, meta, _body in synthesis._findings(repo):
            if meta.get("status") != "accepted":
                continue
            probs = synthesis.finding_problems(store, meta, kb.citer)
            if probs:
                issues.append(_w("stale_finding", rel(p), "; ".join(probs)[:300]))
    except Exception as e:      # never let one check stop the others
        issues.append(_w("stale_finding", "findings/", f"could not check findings: {type(e).__name__}: {e}"))

    # topics and entity coverage
    if tree:
        limit = int(kb.s.get("wiki.max_facts_per_page", 120))
        covered: set[str] = set()
        for t in tree:
            rows = wiki.topic_facts(store, t, limit)
            covered |= {x["entity"] for x in rows}
            if not rows:
                issues.append(_w("empty_topic", f"wiki/{t['id']}.md", f"topic '{t.get('title', t['id'])}' has no facts"))
        for e in store.all():
            if e.live_facts() and e.id not in covered:
                issues.append(_w("uncovered_entity", rel(store.path_of(e.id)), f"{e.name} is in no topic"))

    # outdated quotes (source changed since the fact was cited)
    for e in store.all():
        for f in e.facts:
            if f.get("status") in ("retired", "superseded"):
                continue
            for ev in f.get("evidence", []):
                sid = str(ev.get("cite", "")).split("@")[0]
                rec = kb.registry.record(sid)
                if not rec or f"@v{rec.get('current_version')}#" in ev.get("cite", ""):
                    continue
                try:
                    ok = kb.citer.verify(ev["quote"], sid).ok
                except Exception:
                    ok = False
                if not ok:
                    issues.append(_w("outdated_quote", rel(store.path_of(e.id)),
                                     f"{f['id']}: quote not in the latest version (v{rec.get('current_version')}) "
                                     f"of {sid}"))

    # near-duplicate entities ([names] engine = probabilistic: across scripts too, see names.py)
    from . import names
    if names.engine() == "probabilistic":
        for d in names.possible_duplicates(store):
            a = store.get(d["a"])
            extra = "; different scripts" if d["cross_script"] else ""
            extra += "; common name" if d["common"] else ""
            issues.append(_w("near_duplicate", rel(store.path_of(a.id)),
                             f"'{d['a_name']}' ({d['a']}) and '{d['b_name']}' ({d['b']}) may be the same {a.type}"
                             f" (name weight {d['weight']}{extra}); merge with `intelkb names merge` or "
                             "mark with `intelkb names never-merge`"))
    else:
        by_type: dict[str, list] = {}
        for e in store.all():
            by_type.setdefault(e.type, []).append(e)
        for ents in by_type.values():
            for i, a in enumerate(ents):
                an = {mdstore.fold(x) for x in [a.name, *a.aliases]}
                for b in ents[i + 1:]:
                    bn = {mdstore.fold(x) for x in [b.name, *b.aliases]}
                    if an & bn:
                        continue
                    if fuzz.token_sort_ratio(mdstore.fold(a.name), mdstore.fold(b.name)) >= th:
                        issues.append(_w("near_duplicate", rel(store.path_of(a.id)),
                                         f"'{a.name}' ({a.id}) and '{b.name}' ({b.id}) look like the same {a.type}"))

    # sources without cards
    from .sources import is_imported
    for sid in kb.registry.all_ids():
        if load_card(repo, sid) is None and not is_imported(kb.registry.record(sid)):   # imported: no cards
            issues.append(_w("uncarded_source", f"sources/{sid}/source.yaml", "no document card"))

    # tradecraft (tradecraft.py): rule files, grade codes, probability language on pages, review-by
    issues += tradecraft_issues(kb, bodies)

    # working wiki (working.py): orphans, broken links, quotes that no longer verify
    from . import working
    issues += working.check(kb)
    return issues


def tradecraft_issues(kb, bodies: dict | None = None) -> list[dict]:
    from . import tradecraft
    if not tradecraft.on(kb.s, "enabled"):
        return []
    out = []
    repo = kb.repo_path
    cfg = tradecraft.load(repo)
    for x in tradecraft.validate(cfg):
        out.append(_w("tradecraft_config", "tradecraft/" + x.split(":", 1)[0], x))
    for x in tradecraft.grading_problems(cfg, kb.registry, kb.store):
        out.append(_w("tradecraft_grade", x.split(":", 1)[0], x))
    for x in tradecraft.required_missing(cfg, kb.registry):
        out.append(_w("tradecraft_missing_field", x.split(":", 1)[0], x))
    for _e, f, who in tradecraft.due(kb):
        out.append(_w("review_by_passed", f.get("id", ""), f"review-by {f.get('review_by')} passed"
                      + (f"; owner {who}" if who else "; no owner")))
    if tradecraft.on(kb.s, "lint_findings"):
        for p, (meta, body) in (bodies or {}).items():
            if meta.get("kind") not in ("finding", "wiki_page", "concept_page"):
                continue
            part = body.split("## Evidence", 1)[0]
            for i in tradecraft.lint(part, cfg, kb.s, require_confidence=False)[:5]:
                out.append(_w("probability_language", p.relative_to(repo).as_posix(), f"{i['detail']}: \"{i['sentence'][:80]}\""))
    return out


def counts(issues: list[dict]) -> dict:
    out: dict[str, int] = {}
    for i in issues:
        out[i.get("check", "core")] = out.get(i.get("check", "core"), 0) + 1
    return out

"""Synthesis beyond topic pages: concept pages, comparison pages and findings.

All pages are written only from approved facts ([synthesis] use_statuses), every sentence or
table cell carries fact ids, and sentences without valid ids are dropped.

wiki/concepts/<key>.md      an idea or pattern shared by >= concept_min_sources independent sources
wiki/comparisons/<type>.md  entities of one type side by side (entity x property, cited cells)
findings/<date>-<slug>.md   a good, verified agent answer saved for reuse (proposed via merge request)

Front matter `kind` (concept_page | comparison | finding) lets the review policy route each page.
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from . import mdstore, prompts, wiki
from .answers import CITE_RE, FACT_RE, verify_answer
from .entities import EntityStore, fact_sentence
from .llm import LLM
from .sources import Registry

CONCEPT_DIR = Path("wiki") / "concepts"
COMPARE_DIR = Path("wiki") / "comparisons"
FINDINGS_DIR = Path("findings")
CONTEXT_STATUSES = {"disputed", "superseded"}       # may appear only under "Where they differ"
DIFFER_HEADINGS = ("where they differ", "differ", "disagree")


# ---------------------------------------------------------------- settings helpers
NEVER_USE = {"superseded", "retired", "candidate"}    # never stated as current knowledge on a page


def _approved(settings) -> set[str]:
    return set(settings.get("synthesis.use_statuses", list(wiki.APPROVED)) or wiki.APPROVED) - NEVER_USE


def _src(cite: str) -> str:
    return str(cite).split("@", 1)[0]


def fact_rows(store: EntityStore, statuses: set[str]) -> list[dict]:
    rows = []
    for e in store.all():
        for f in e.facts:
            if f.get("status") not in statuses:
                continue
            v = f.get("value")
            other = store.get(v) if isinstance(v, str) else None
            rows.append({"id": f["id"], "entity": e.id, "entity_name": e.name, "type": e.type,
                         "aliases": e.aliases, "property": f["property"], "value": v,
                         "value_name": other.name if other else str(v), "status": f.get("status"),
                         "statement": fact_sentence(e, f, store),
                         "sources": sorted({_src(ev.get("cite", "")) for ev in f.get("evidence", []) if ev.get("cite")})})
    return rows


def independent_sources(registry: Registry, source_ids) -> int:
    """Distinct sources, counting sources with identical content (exact duplicates) once."""
    from .sources import is_imported
    keys = set()
    for sid in source_ids:
        rec = registry.record(sid) or {}
        if is_imported(rec):                  # imported AI-built KB pages never count (importkb.py)
            continue
        vers = rec.get("versions") or []
        keys.add(vers[-1].get("content_sha") if vers else sid)
    return len(keys)


def _rows_hash(rows: list[dict]) -> str:
    return mdstore.sha("|".join(f"{r['id']}:{r['status']}:{r['statement']}" for r in sorted(rows, key=lambda r: r["id"])), 12)


# ---------------------------------------------------------------- concept candidates
def concept_candidates(repo: Path, store: EntityStore, settings) -> list[dict]:
    """Clusters of approved facts that may express one shared idea, each from >= min sources."""
    repo = Path(repo)
    registry = Registry(repo)
    approved = _approved(settings)
    min_src = int(settings.get("synthesis.concept_min_sources", 2))
    max_members = int(settings.get("synthesis.concept_max_facts", 60))
    rows = fact_rows(store, approved)
    context = fact_rows(store, CONTEXT_STATUSES)
    clusters: dict[str, dict] = {}

    # (a) the same property and value shared by several entities ("depends on Core Banking")
    by_pv: dict[tuple, list[dict]] = {}
    for r in rows:
        by_pv.setdefault((r["property"], mdstore.fold(r["value"])), []).append(r)
    for (prop, _), rs in by_pv.items():
        if len({r["entity"] for r in rs}) >= 2:
            key = mdstore.slug(f"pv {prop} {rs[0]['value_name']}", 70)
            clusters[key] = {"key": key, "label": f"{prop.replace('_', ' ')} {rs[0]['value_name']}", "members": rs}

    # (b) a keyword that the document cards of several sources share
    kw_sources: dict[str, set[str]] = {}
    for p in sorted((repo / "cards").glob("*.md")) if (repo / "cards").exists() else []:
        meta, _ = mdstore.read(p)
        for kw in meta.get("keywords") or []:
            if isinstance(kw, str) and len(kw.strip()) >= 3:
                kw_sources.setdefault(mdstore.fold(kw), set()).add(p.stem)
    for kw, srcs in kw_sources.items():
        if len(srcs) < min_src:
            continue
        rs = [r for r in rows if set(r["sources"]) & srcs and
              kw in mdstore.fold(" ".join([r["statement"], *r["aliases"]]))]
        if rs:
            key = mdstore.slug(f"kw {kw}", 70)
            clusters.setdefault(key, {"key": key, "label": kw, "members": rs})

    out, seen_sets = [], set()
    for c in clusters.values():
        members = sorted(c["members"], key=lambda r: r["id"])[:max_members]
        ids = frozenset(r["id"] for r in members)
        if ids in seen_sets:
            continue
        srcs = {s for r in members for s in r["sources"]}
        n = independent_sources(registry, srcs)
        if n < min_src:
            continue
        seen_sets.add(ids)
        pairs = {(r["entity"], r["property"]) for r in members}
        ctx = [r for r in context if (r["entity"], r["property"]) in pairs]
        out.append({**c, "members": members, "context": ctx, "sources": sorted(srcs), "sources_count": n,
                    "facts_hash": _rows_hash(members + ctx)})
    out.sort(key=lambda c: (-c["sources_count"], -len(c["members"]), c["key"]))
    return out[: int(settings.get("synthesis.max_concepts", 40))]


def _rel(from_dir: Path, target: str) -> str:
    """Markdown link from a page in from_dir to a repo path."""
    depth = len(Path(from_dir).parts)
    return "../" * depth + target


def generate_concept(llm: LLM, repo: Path, store: EntityStore, cluster: dict, tree: list[dict],
                     settings, lang: str | None = None) -> tuple[dict, str] | None:
    from . import language
    lang = lang or language.primary()
    registry = Registry(repo)
    min_src = int(settings.get("synthesis.concept_min_sources", 2))
    allowed = {r["id"]: r for r in cluster["members"] + cluster["context"]}
    approved_ids = {r["id"] for r in cluster["members"]}
    listing = "\n".join(f"{r['id']} [{r['status']}] {r['statement']} (sources: {', '.join(r['sources'])})"
                        for r in allowed.values())
    from .citations import keep_sentences, rule_text
    res = llm.json("concept", prompts.CONCEPT_SYSTEM + "\n" + rule_text(wiki.CITATION_LEVEL, wiki.CLAIM_DETECTION)
                   + "\n" + language.instruction(lang),
                   f"THEME HINT: {cluster['label']}\nFACTS:\n" + prompts.as_data("approved facts", listing))
    if not isinstance(res, dict) or not res.get("is_concept"):
        return None
    title = str(res.get("title") or cluster["label"]).strip()[:100]
    names, phrases = wiki.names_and_phrases(store, list(allowed.values()))
    body, used, dropped = [], set(), 0
    for sec in res.get("sections") or []:
        heading = str(sec.get("heading") or "Section")
        differ = heading.lower().startswith(DIFFER_HEADINGS)
        ok_ids = set(allowed) if differ else approved_ids
        sents = [{"text": str(x.get("text", "")).strip(), "claim": x.get("claim"),
                  "ids": [i for i in (x.get("fact_ids") or []) if i in ok_ids]}
                 for x in sec.get("sentences") or [] if isinstance(x, dict)]
        kept, d = keep_sentences(sents, wiki.CITATION_LEVEL, names, phrases, wiki.CLAIM_DETECTION)
        dropped += d
        lines = []
        for x in kept:
            used.update(x["ids"])
            lines.append(x["text"] + (" " + " ".join(f"[{i}]" for i in x["ids"]) if x["ids"] else ""))
        if lines:
            body += [f"## {heading}", "", *lines, ""]
    used_srcs = {s for i in used & approved_ids for s in allowed[i]["sources"]}
    n = independent_sources(registry, used_srcs)
    if n < min_src:
        return None                         # the page as written does not rest on enough sources
    page_dir = CONCEPT_DIR
    ents = sorted({allowed[i]["entity"] for i in used})
    related, links = [], []
    for eid in ents:
        tgt = wiki.entity_target(store, eid)
        if tgt:
            related.append(f"- [{store.get(eid).name}]({_rel(page_dir, tgt)})")
            links.append((tgt, store.get(eid).name))
    for t in tree:
        tids = {r["id"] for r in wiki.topic_facts(store, t)}
        if tids & used:
            related.append(f"- Topic: [{t['title']}](../{t['id']}.md)")
            links.append((f"wiki/{t['id']}", t["title"]))
    lines = [f"# {title}", "", f"*Concept: an idea shared by {n} independent sources.*", "", *body]
    if related:
        lines += ["## Related", "", *related, ""]
    lines += [f"## {language.label('facts_used', lang)}", ""] + [
        f"- `{i}` [{allowed[i]['status']}] {allowed[i]['statement']}" for i in sorted(used)]
    lines += wiki.links_line(links)
    meta = {"id": f"concept/{cluster['key']}", "kind": "concept_page", "title": title, **language.page_meta(lang),
            "cluster_key": cluster["key"], "theme": cluster["label"],
            "member_facts": sorted(approved_ids), "fact_ids": sorted(used), "source_ids": sorted(used_srcs),
            "sources_count": n, "facts_hash": cluster["facts_hash"], "page_status": "draft",
            "generated_by": llm.stamp("concept"), "dropped_unsourced_sentences": dropped,
            "citation_level": wiki.CITATION_LEVEL, "render": wiki.RENDER}
    return meta, wiki.render("\n".join(lines), store, lang)


def concept_status(repo: Path, cluster: dict) -> str:
    p = Path(repo) / CONCEPT_DIR / f"{cluster['key']}.md"
    if not p.exists():
        return "missing"
    meta, _ = mdstore.read(p)
    return "current" if meta.get("facts_hash") == cluster["facts_hash"] else "stale"


# ---------------------------------------------------------------- comparisons
def comparison_tables(store: EntityStore, settings) -> list[dict]:
    approved = _approved(settings)
    min_ents = int(settings.get("synthesis.comparison_min_entities", 2))
    max_props = int(settings.get("synthesis.comparison_max_properties", 8))
    rows = fact_rows(store, approved)
    by_type: dict[str, list[dict]] = {}
    for r in rows:
        by_type.setdefault(r["type"], []).append(r)
    out = []
    for typ, rs in sorted(by_type.items()):
        prop_ents: dict[str, set] = {}
        for r in rs:
            prop_ents.setdefault(r["property"], set()).add(r["entity"])
        props = [p for p, es in sorted(prop_ents.items(), key=lambda x: (-len(x[1]), x[0])) if len(es) >= 2][:max_props]
        ents = sorted({r["entity"] for r in rs if r["property"] in props})
        if not props or len(ents) < min_ents:
            continue
        members = [r for r in rs if r["property"] in props]
        out.append({"key": mdstore.slug(typ), "type": typ, "properties": props, "entities": ents,
                    "members": members, "facts_hash": _rows_hash(members)})
    return out


def generate_comparison(store: EntityStore, table: dict) -> tuple[dict, str]:
    cell: dict[tuple, list[str]] = {}
    for r in table["members"]:
        cell.setdefault((r["entity"], r["property"]), []).append(f"{r['value_name']} [{r['id']}]")
    props = table["properties"]
    lines = [f"# {table['type']} comparison", "",
             f"*{len(table['entities'])} entities of type {table['type']}, compared on the properties they share. "
             "Every cell cites its fact ids.*", "",
             "| Entity | " + " | ".join(p.replace("_", " ") for p in props) + " |",
             "| --- |" + " --- |" * len(props)]
    links = []
    for eid in table["entities"]:
        e = store.get(eid)
        tgt = wiki.entity_target(store, eid)
        name = f"[{e.name}]({_rel(COMPARE_DIR, tgt)})" if tgt else e.name
        if tgt:
            links.append((tgt, e.name))
        vals = ["; ".join(cell.get((eid, p), [])) or "-" for p in props]
        lines.append(f"| {name} | " + " | ".join(v.replace("|", "\\|") for v in vals) + " |")
    lines += wiki.links_line(links)
    meta = {"id": f"comparison/{table['key']}", "kind": "comparison", "title": f"{table['type']} comparison",
            "entity_type": table["type"], "entities": table["entities"], "properties": props,
            "fact_ids": sorted(r["id"] for r in table["members"]), "facts_hash": table["facts_hash"],
            "page_status": "draft"}
    return meta, "\n".join(lines)


def comparison_status(repo: Path, table: dict) -> str:
    p = Path(repo) / COMPARE_DIR / f"{table['key']}.md"
    if not p.exists():
        return "missing"
    return "current" if mdstore.read(p)[0].get("facts_hash") == table["facts_hash"] else "stale"


# ---------------------------------------------------------------- refresh (nightly)
def refresh_all(llm: LLM, repo: Path, store: EntityStore, settings, already: dict | None = None) -> list[str]:
    """Regenerate missing/stale topic, concept and comparison pages. `already` maps page key ->
    facts_hash already proposed (open merge request) or judged 'not a concept', so the same work is
    not repeated. Returns changed page keys: '<topic id>', 'concept:<key>', 'comparison:<key>'."""
    repo = Path(repo)
    already = already if already is not None else {}
    wiki.configure(settings)
    changed = list(wiki.refresh(llm, repo, store, settings.get("wiki.max_facts_per_page", 120), already))
    tree = wiki.load_tree(repo)
    if settings.get("synthesis.concepts", True):
        budget = int(settings.get("synthesis.max_new_concepts_per_run", 10))
        for c in concept_candidates(repo, store, settings):
            if budget <= 0:
                break
            k = f"concept:{c['key']}"
            if concept_status(repo, c) == "current" or already.get(k) == c["facts_hash"]:
                continue
            already[k] = c["facts_hash"]
            budget -= 1
            try:
                page = generate_concept(llm, repo, store, c, tree, settings)
            except Exception as e:
                from .routing import JobDeferred                # sent to the agent queue: next run
                if not isinstance(e, JobDeferred):
                    raise
                already.pop(k, None)
                continue
            if page:
                mdstore.write(repo / CONCEPT_DIR / f"{c['key']}.md", *page)
                changed.append(k)
                from . import language            # [language] both: the other language version too
                for lang in language.page_langs()[1:]:
                    other = generate_concept(llm, repo, store, c, tree, settings, lang)
                    if other:
                        mdstore.write(repo / CONCEPT_DIR / f"{c['key']}{language.page_suffix(lang)}.md", *other)
    if settings.get("synthesis.comparisons", True):
        for t in comparison_tables(store, settings):
            k = f"comparison:{t['key']}"
            if comparison_status(repo, t) == "current" or already.get(k) == t["facts_hash"]:
                continue
            already[k] = t["facts_hash"]
            mdstore.write(repo / COMPARE_DIR / f"{t['key']}.md", *generate_comparison(store, t))
            changed.append(k)
    return changed


def page_kind(key: str) -> str:
    return "concept_page" if key.startswith("concept:") else "comparison" if key.startswith("comparison:") else "wiki_page"


def page_path(key: str) -> Path:
    """Repo-relative path of a page key returned by refresh_all."""
    if key.startswith("concept:"):
        return CONCEPT_DIR / f"{key.split(':', 1)[1]}.md"
    if key.startswith("comparison:"):
        return COMPARE_DIR / f"{key.split(':', 1)[1]}.md"
    return Path("wiki") / f"{key}.md"


def page_paths(key: str, root: Path) -> list[Path]:
    """page_path plus its other-language versions that exist under root ([language] both)."""
    from . import language
    main = page_path(key)
    out = [main]
    for lang in language.page_langs()[1:]:
        p = main.with_name(main.stem + language.page_suffix(lang) + ".md")
        if (Path(root) / p).exists():
            out.append(p)
    return out


# ---------------------------------------------------------------- findings
def propose_finding(kb, agent: str, title: str, question: str, answer: str, revises: str | None = None) -> dict:
    """Save a verified answer as a finding on its own branch + merge request. Refused unless
    verify_answer passes with no problems and no uncited sentences.
    revises: id or path of an earlier finding this one replaces (same file, a line in its change log).
    Tradecraft (tradecraft.py): probability-language check, a source summary statement."""
    if not kb.s.get("synthesis.findings", True):
        prof = kb.s.get("kb_profile.name", "custom")
        return {"ok": False, "status": "disabled",
                "reason": f"findings are switched off ([synthesis] findings = false; profile '{prof}'). "
                          "Keep the answer in your report; ask the KB owner to enable findings."}
    title, question, answer = (title or "").strip(), (question or "").strip(), (answer or "").strip()
    if not title or not answer:
        return {"ok": False, "reason": "title and answer are required"}
    v = verify_answer(kb, answer)
    fids, cites = sorted(set(FACT_RE.findall(answer))), sorted(set(CITE_RE.findall(answer)))
    if not v["ok"] or not (fids or cites):
        return {"ok": False, "reason": "the answer must pass verify_answer: fix every problem and cite every "
                                       "factual sentence, then propose again",
                "problems": v["problems"], "uncited_sentences": v["uncited_sentences"]}
    today = dt.date.today().isoformat()
    from . import tradecraft
    tc_on = tradecraft.on(kb.s, "lint_findings")
    tc_cfg = tradecraft.load(kb.repo_path) if tradecraft.on(kb.s, "enabled") else {}
    fcfg = (tc_cfg.get("probability") or {}).get("findings") or {}
    lint = tradecraft.lint(answer, tc_cfg, kb.s) if tc_on else []
    errors = [x for x in lint if x.get("severity") == "error"]
    if errors:
        return {"ok": False, "reason": "probability language: " + "; ".join(x["detail"] for x in errors),
                "language": lint}
    changes: list = []
    old_path = None
    if revises:
        stem = str(revises).replace("finding/", "").replace("findings/", "").removesuffix(".md")
        old_path = kb.repo_path / FINDINGS_DIR / f"{stem}.md"
        if not old_path.exists():
            return {"ok": False, "reason": f"no finding '{revises}' to revise; list_pages(kind='finding') shows them"}
        changes = list((mdstore.read(old_path)[0] or {}).get("changes") or [])
    slug = mdstore.slug(title, 50)
    name = f"{today}-{slug}"
    n = 2
    while not old_path and (kb.repo_path / FINDINGS_DIR / f"{name}.md").exists():
        name = f"{today}-{slug}-{n}"; n += 1
    if old_path is not None:
        name = old_path.stem
    if fcfg.get("change_log", True) and tc_cfg:
        changes.append({"at": today, "by": agent, "what": "revised" if old_path else "first version"})
    status = {}
    links = []
    for fid in fids:
        hit = kb.store.find_fact(fid)
        if hit:
            status[fid] = hit[1].get("status")
            tgt = wiki.entity_target(kb.store, hit[0].id)
            if tgt:
                links.append((tgt, hit[0].name))
    meta = {"id": f"finding/{name}", "kind": "finding", "title": title, "question": question, "agent": agent,
            "fact_ids": fids, "citation_keys": cites, "fact_status": status, "created": today,
            "status": "proposed"}
    tail = []
    if tc_cfg and fcfg.get("source_summary", True):
        meta["source_summary"] = tradecraft.source_summary(kb, fids, cites)
        tail += ["", "## Sources", "", meta["source_summary"]]
    if lint:
        meta["language_check"] = [f"{x['kind']}: {x['detail']}" for x in lint][:20]
    if changes:
        meta["changes"] = changes
        tail += ["", "## Changes", ""] + [f"- {c['at']}: {c['what']} ({c['by']})" for c in changes]
    body = "\n".join([f"# {title}", "", f"**Question:** {question}" if question else "", "", "## Answer", "",
                      answer, "", "## Evidence", "", v["evidence_table"], *tail, *wiki.links_line(links)])
    body = wiki.render(body, kb.store)       # [wiki] render: numbered footnotes; ids stay in front matter
    rel = (FINDINGS_DIR / f"{name}.md").as_posix()
    branch = f"findings/{name}"
    g = kb.git

    # --- review policy (review.py): auto -> main, ai -> AI reviewer (doubt or audit -> person), human -> MR
    from . import review
    m = review.mode(kb.s, "finding")
    item_id = f"finding:{name}"
    verdict, audit, extra = None, False, []
    if lint:
        extra.append("Probability language (docs/TRADECRAFT.md): " + "; ".join(
            f"{x['detail']}" + (f" in \"{x['sentence'][:60]}\"" if x.get("sentence") else "") for x in lint[:5]))
    from . import safety                     # instructions hidden in the answer -> a person decides
    hits = safety.scan_text(f"{title}\n{question}\n{answer}") if safety.enabled(kb.s) else []
    if hits and m != "human":
        m, extra = "human", [f"safety: text looks like instructions to an AI ({', '.join(hits)})"]
    if m == "shadow":                        # AI advises, a person decides (review-audit compares)
        verdict, audit = review.review_page(kb.shared.llm, title, body, v["evidence_table"]), True
        review.log_decisions(kb.repo_path, [review.decision_row(
            item_id, "finding", title, verdict.decision, verdict.by, verdict.confidence, verdict.reasons,
            audit=True, shadow=True)])
        meta["review"] = verdict.as_review()
        m = "human"
    if review.uses_ai(review.mode(kb.s, "finding")) and not hits:      # meaning check on cited sentences
        mc = review.meaning_check(kb, "finding", name, body)
        review.log_decisions(kb.repo_path, mc["rows"])
        if mc["flagged"]:
            extra.append("meaning check flagged: " + "; ".join(
                f"\"{f['sentence'][:80]}\" - {f['problem']}" for f in mc["flagged"][:3]))
            if m == "ai":
                m = "human_after_ai"
    if m in ("ai", "human_after_ai"):
        verdict = review.review_page(kb.shared.llm, title, body, v["evidence_table"])
        min_conf = float(kb.s.get("review.ai_min_confidence", 0.8))
        audit = review.audited(item_id, float(kb.s.get("review.audit_rate", 0.1)))
        review.log_decisions(kb.repo_path, [review.decision_row(
            item_id, "finding", title, verdict.decision if verdict.confidence >= min_conf else "escalate",
            verdict.by, verdict.confidence, verdict.reasons, audit)])
        meta["review"] = verdict.as_review()
        if verdict.decision == "approve" and verdict.confidence >= min_conf and not audit and m == "ai":
            m = "auto_ai"
        elif verdict.decision == "reject" and verdict.confidence >= min_conf and \
                kb.s.get("review.on_ai_reject", "drop") != "human":
            return {"ok": False, "reason": "rejected by the AI reviewer", "reasons": verdict.reasons}
    elif m == "auto":
        review.log_decisions(kb.repo_path, [review.decision_row(item_id, "finding", title, "approve", "auto",
                                                                None, ["review policy: auto"])])
    if m in ("auto", "auto_ai"):
        meta.update(status="accepted", accepted_by=verdict.by if verdict else "auto", accepted_at=today)
        msg = f"Finding from {agent}: {title} (approved by review policy)"
        mdstore.write(kb.repo_path / rel, meta, body)
        if g.commit_all(msg):

            def _redo():         # main moved and the rebase conflicted: write it again on the server's main
                mdstore.write(kb.repo_path / rel, meta, body)
                g.commit_all(msg)
            g.push_main(_redo)
        _log(kb, "finding", f"{rel} from {agent} accepted by {meta['accepted_by']}")
        kb.reload()
        return {"ok": True, "path": rel, "status": "accepted", "approved_by": meta["accepted_by"],
                **({"language": lint} if lint else {})}

    from . import proposals
    from .gitops import open_merge_request
    base_commit = g.rev(g.main)
    with g.worktree(branch) as wt:
        mdstore.write(wt.path / rel, meta, body)
        if not wt.commit_all(f"Finding from {agent}: {title}"):
            return {"ok": False, "reason": "nothing to commit"}
        wt.push(branch)
        url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                 f"[{kb.name}] finding from {agent}: {title}",
                                 f"Finding proposed by agent '{agent}'. verify_answer passed "
                                 f"({v['claims_checked']} claims)."
                                 + (f" AI reviewer: {verdict.decision} ({verdict.confidence:.2f})"
                                    f"{', audit sample' if audit else ''}: {'; '.join(verdict.reasons)}"
                                    if verdict else "")
                                 + ("".join(f"\n\n{x}" for x in extra))
                                 + f"\n\n**Question:** {question}\n\n{answer}\n\n"
                                 f"## Evidence\n\n{v['evidence_table']}"
                                 + proposals.footer(proposals.describe_base(g, base_commit, branch)))
    proposals.record_branch(kb, branch, "finding", base_commit, f"finding: {title}", url)
    _log(kb, "finding", f"{rel} from {agent} proposed for review ({branch})")
    return {"ok": True, "branch": branch, "merge_request": url, "path": rel, "status": "awaiting review",
            **({"language": lint} if lint else {})}


def _log(kb, kind: str, text: str) -> None:
    try:
        from . import kblog
        kblog.log_event(kb, kind, text)
    except Exception:
        pass


def _findings(repo: Path) -> list[tuple[Path, dict, str]]:
    d = Path(repo) / FINDINGS_DIR
    out = []
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        meta, body = mdstore.read(p)
        if meta.get("kind") == "finding":
            out.append((p, meta, body))
    return out


def finding_problems(store: EntityStore, meta: dict, citer=None) -> list[str]:
    """Why a finding is stale: a cited fact changed status, was superseded/retired or removed,
    or a cited source has a newer version."""
    out = []
    for fid in meta.get("fact_ids") or []:
        hit = store.find_fact(fid)
        if not hit:
            out.append(f"{fid} no longer exists")
            continue
        now, then = hit[1].get("status"), (meta.get("fact_status") or {}).get(fid)
        if now != then:
            out.append(f"{fid} is now {now} (was {then})")
    if citer is not None:
        for key in meta.get("citation_keys") or []:
            try:
                if citer.describe(key).get("outdated"):
                    out.append(f"{key}: the source has a newer version")
            except Exception as e:
                out.append(f"{key}: {e}")
    return out


def list_findings(kb, stale_only: bool = False) -> list[dict]:
    out = []
    for p, meta, _ in _findings(kb.repo_path):
        probs = finding_problems(kb.store, meta, kb.citer)
        if stale_only and not probs:
            continue
        out.append({"id": meta.get("id"), "title": meta.get("title"), "status": meta.get("status"),
                    "path": p.relative_to(kb.repo_path).as_posix(), "stale": bool(probs), "why": probs})
    return out


def stamp_findings(kb) -> list[str]:
    """Findings that reached main through a merge: proposed -> accepted, approver from the merge."""
    from .curator import _merger
    done = []
    for p, meta, body in _findings(kb.repo_path):
        if meta.get("status") != "proposed":
            continue
        meta["status"] = "accepted"
        meta["accepted_by"] = _merger(kb.repo_path, p) or "approved-via-merge"
        meta["accepted_at"] = dt.date.today().isoformat()
        mdstore.write(p, meta, body)
        done.append(meta.get("id"))
        _log(kb, "finding", f"{meta.get('id')} accepted by {meta['accepted_by']} (merged)")
        if meta.get("review"):                   # an AI also decided (escalation or audit): log the person
            from . import review
            review.log_decisions(kb.repo_path, [review.decision_row(
                f"finding:{p.stem}", "finding", str(meta.get("title", p.stem)), "approve",
                f"human:{meta['accepted_by']}", None, ["merged by a person"])])
    return done


def list_pages(repo: Path, kind: str | None = None) -> list[dict]:
    """Concept, comparison and finding pages with their status."""
    repo = Path(repo)
    out = []
    for d in (CONCEPT_DIR, COMPARE_DIR, FINDINGS_DIR):
        for p in sorted((repo / d).glob("*.md")) if (repo / d).exists() else []:
            meta, _ = mdstore.read(p)
            k = meta.get("kind")
            if k and (kind is None or k == kind):
                page_id = p.relative_to(repo / "wiki").with_suffix("").as_posix() if d != FINDINGS_DIR \
                    else p.relative_to(repo).with_suffix("").as_posix()
                out.append({"id": page_id, "kind": k, "title": meta.get("title"),
                            "status": meta.get("page_status") or meta.get("status"),
                            "sources_count": meta.get("sources_count"), "lang": meta.get("lang")})
    return out


def digest_lines(kb) -> list[str]:
    stale = list_findings(kb, stale_only=True)
    pages = list_pages(kb.repo_path)
    L = []
    if pages:
        counts = {}
        for p in pages:
            counts[p["kind"]] = counts.get(p["kind"], 0) + 1
        L += ["", "## Synthesis", "", "- " + ", ".join(f"{v} {k.replace('_', ' ')}s" for k, v in sorted(counts.items()))]
    if stale:
        L += ["", "## Stale findings (a cited fact or source changed)", ""] + \
             [f"- {f['path']}: {'; '.join(f['why'][:3])}" for f in stale]
    return L


# ---------------------------------------------------------------- index rows
def index_groups(repo: Path, store: EntityStore) -> list[tuple[str, list[dict], str]]:
    """(group, rows, digest) for the search index: concept/comparison pages as layer 'concept',
    findings on main (merged) as layer 'finding'. Proposed findings live on branches only."""
    repo = Path(repo)
    out = []
    for d, layer in ((CONCEPT_DIR, "concept"), (COMPARE_DIR, "concept"), (FINDINGS_DIR, "finding")):
        for p in sorted((repo / d).glob("*.md")) if (repo / d).exists() else []:
            meta, body = mdstore.read(p)
            if not meta.get("kind"):
                continue
            pid = str(meta.get("id") or p.stem)
            if meta.get("lang") and p.stem.endswith("." + str(meta["lang"])):
                pid += "." + str(meta["lang"])          # another-language version ([language] both)
            status = meta.get("page_status") or meta.get("status")
            if layer == "finding" and finding_problems(store, meta):
                status = "stale"
            rows = []
            from .citations import footnote_map, ids_in
            fmap = footnote_map(body)
            paras = [x for x in re.split(r"\n\s*\n", body) if x.strip()
                     and not x.lstrip().startswith(("#", "Links:", "[^"))]
            for k, para in enumerate(paras):
                rows.append({"id": f"{pid}#{k}", "layer": layer, "title": meta.get("title"), "text": para,
                             "names": meta.get("title"), "label": meta.get("kind", layer).replace("_", " "),
                             "status": status,
                             "extra": {"fact_ids": [i for i in ids_in(para, fmap) if i.startswith("f-")], "page": pid,
                                       "path": p.relative_to(repo).as_posix(), "lang": meta.get("lang")}})
            out.append((f"{layer}:{pid}", rows, mdstore.sha(body + str(status), 12)))
    return out


"""Working wiki (Karpathy's LLM-owned wiki): wiki/working/ in the KB repo.

Narrative pages the AI writes and keeps up to date from cards, source passages and facts
(candidate and approved). Not reviewed: pages go straight to main, are logged in log.md, checked by
`intelkb check` and labelled for agents as "AI-written: orientation only". Approved knowledge stays
in the facts and the approved wiki (wiki.py, synthesis.py).

wiki/working/overview.md    what this KB covers, the main themes, a map of the pages
wiki/working/synthesis.md   the big picture: conclusions, open questions, tensions, gaps
wiki/working/<slug>.md      narrative pages on themes the AI found useful
wiki/working/index.md       one line per page (Karpathy's index.md); front matter `sources_seen`
                            records which source versions the pages already reflect

Incremental: only sources whose version is not yet in `sources_seen` trigger work; pages whose
entities/keywords/sources overlap them are updated, and a few new pages may be planned.
Quotes in double quotes must verify against the cited passage (Citer); sentences with quotes that
do not verify are removed and counted (front matter `removed_quotes`, log.md).
"""
from __future__ import annotations

import datetime as dt
import re
from pathlib import Path

from . import mdstore, prompts, wiki
from .answers import CITE_RE, FACT_RE
from .cards import load as load_card
from .facts import load_candidates

DIR = Path("wiki") / "working"
SPECIAL = ("overview", "synthesis", "index")
PROMPT_VERSION = "working-2"
LABEL = "AI-written: orientation only; verify with facts or sources before stating"
NOTICE = ("*AI-written working page: not reviewed. Use it to find your way; check the facts or the "
          "sources before stating anything from it.*")
QUOTE_KEY_RE = re.compile(r"[\"“]([^\"”]{8,600})[\"”]\s*\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\]")
QUOTE_RE = re.compile(r"[\"“]([^\"”]{8,600})[\"”]")
SENT_SPLIT = re.compile(r"(?<=[.!?\]])\s+(?=[A-Z0-9\"“(\[*])")
LINK_RE = re.compile(r"\]\(([^)#\s]+\.md)(?:#[^)]*)?\)")


def clean_title(t) -> str:
    """Page titles go into links and wikilinks: no markdown table/link/heading characters."""
    return re.sub(r"\s+", " ", re.sub(r"[|\[\]#*`<>]", " ", str(t or ""))).strip()[:120]


# ------------------------------------------------------------------ reading
def page_file(repo: Path, slug: str) -> Path:
    return Path(repo) / DIR / f"{slug}.md"


def pages(repo: Path) -> dict[str, tuple[dict, str]]:
    """Narrative pages (not overview, synthesis or index): slug -> (meta, body)."""
    d = Path(repo) / DIR
    out = {}
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        if p.stem in SPECIAL:
            continue
        meta, body = mdstore.read(p)
        if meta.get("kind") == "working_page":
            out[p.stem] = (meta, body)
    return out


def _seen(repo: Path) -> dict:
    p = page_file(repo, "index")
    if not p.exists():
        return {}
    return dict(mdstore.read(p)[0].get("sources_seen") or {})


def _words(*texts) -> set[str]:
    return {w for t in texts for w in mdstore.fold(" ".join(map(str, t)) if isinstance(t, (list, tuple)) else str(t or "")).split()
            if len(w) > 3}


def _card_terms(card: dict) -> set[str]:
    ents = [e.get("name") if isinstance(e, dict) else e for e in card.get("entities") or []]
    return {mdstore.fold(x) for x in [*(card.get("keywords") or []), *ents, card.get("title") or ""] if x}


def _overlaps(meta: dict, card: dict, sid: str) -> bool:
    if sid in (meta.get("sources") or []):
        return True
    page_terms = {mdstore.fold(x) for x in [*(meta.get("keywords") or []), *(meta.get("entities") or []),
                                             meta.get("title") or ""] if x}
    ct = _card_terms(card)
    if page_terms & ct:
        return True
    return len(_words(list(page_terms)) & _words(list(ct))) >= 2


# ------------------------------------------------------------------ inputs for one page
def _relevant_cards(cards: dict[str, dict], title: str, terms: set[str], prefer: list[str], cap: int) -> list[str]:
    want = _words(title, list(terms))
    scored = []
    for sid, c in cards.items():
        score = len(want & _words(list(_card_terms(c)), c.get("summary") or "")) + (5 if sid in prefer else 0)
        if score:
            scored.append((score, sid))
    scored.sort(key=lambda x: (-x[0], x[1]))
    return [sid for _, sid in scored[:cap]]


def _passages(kb, sids: list[str], cap: int, chars: int) -> list[str]:
    out = []
    per = max(1, cap // max(1, len(sids))) if sids else 0
    for sid in sids:
        try:
            snap = kb.registry.snapshot(sid)
        except Exception:
            continue
        for g in [x for x in snap.segments if x.kind != "vision" and x.text.strip()][:per]:
            out.append(f"[{snap.source_id}@v{snap.version}#{g.anchor}] {' '.join(g.text.split())[:chars]}")
            if len(out) >= cap:
                return out
    return out


def _facts(kb, terms: set[str], sids: list[str], cap: int) -> list[str]:
    want = _words(list(terms))
    rows = []
    for e in kb.store.all():
        hit = bool(want & _words(e.name, list(e.aliases)))
        for f in e.facts:
            if f.get("status") in ("retired",):
                continue
            src = {str(ev.get("cite", "")).split("@", 1)[0] for ev in f.get("evidence") or []}
            if hit or src & set(sids):
                rows.append(f"{f['id']} [{f.get('status')}] {wiki.fact_sentence(e, f, kb.store)}")
    for c in load_candidates(kb.repo_path):
        if c.get("status") != "candidate":
            continue
        if str(c.get("cite", "")).split("@", 1)[0] in sids or want & _words(c.get("subject", ""), c.get("object", "")):
            rows.append(f"candidate [unverified] {c['subject']} {str(c['property']).replace('_', ' ')} {c['object']} "
                        f"[{c.get('cite')}]")
    return rows[:cap]


# ------------------------------------------------------------------ checking what the AI wrote
def clean_body(kb, body: str) -> tuple[str, int, list[str]]:
    """Remove sentences whose quotes do not verify and markers that do not resolve.
    Returns (body, removed sentence count, source ids cited)."""
    removed, cited = 0, set()
    out_paras = []
    for para in re.split(r"\n\s*\n", str(body or "").strip()):
        if not para.strip():
            continue
        if para.lstrip().startswith(("#", "|", "```")):
            out_paras.append(para); continue
        kept = []
        lines = para.split("\n")
        for line in lines:
            sents = SENT_SPLIT.split(line) if line.strip() else [line]
            keep_line = []
            for s in sents:
                ok = True
                for m in QUOTE_KEY_RE.finditer(s):
                    if not kb.citer.verify(m.group(1), m.group(2)).ok:
                        ok = False; break
                if ok:
                    keyed = {m.group(1) for m in QUOTE_KEY_RE.finditer(s)}
                    for m in QUOTE_RE.finditer(s):
                        q = m.group(1)
                        if q in keyed or len(q.split()) < 5:
                            continue                    # short quoted names/terms are not quotes
                        if not kb.citer.verify(q).ok:
                            ok = False; break
                if not ok:
                    removed += 1
                    continue
                for key in CITE_RE.findall(s):
                    try:
                        kb.citer.describe(key)
                        cited.add(key.split("@", 1)[0])
                    except Exception:
                        s = s.replace(f"[{key}]", "")
                for fid in FACT_RE.findall(s):
                    if not kb.store.find_fact(fid):
                        s = s.replace(f"[{fid}]", "")
                keep_line.append(s.rstrip())
            if keep_line:
                kept.append(" ".join(keep_line))
        if kept:
            out_paras.append("\n".join(kept))
    return "\n\n".join(out_paras), removed, sorted(cited)


def _lang_meta() -> dict:
    from . import language
    return language.page_meta(language.primary())


def _compose(kb, slug: str, res: dict, sources: list[str], removed: int, all_titles: dict[str, str],
             extra_meta: dict | None = None) -> tuple[dict, str]:
    title = clean_title(res.get("title")) or clean_title(all_titles.get(slug)) or slug
    lines = [f"# {title}", "", NOTICE, ""]
    if str(res.get("summary") or "").strip():
        lines += [str(res["summary"]).strip(), ""]
    lines += [res["_body"], ""]
    rel_slugs = []
    for t in res.get("related") or []:
        s2 = next((k for k, v in all_titles.items() if mdstore.fold(v) == mdstore.fold(str(t))), None)
        if s2 and s2 != slug:
            rel_slugs.append(s2)
    rel_slugs = list(dict.fromkeys(rel_slugs))
    if rel_slugs:
        lines += ["## Related", ""] + [f"- [{all_titles[s2]}]({s2}.md)" for s2 in rel_slugs] + [""]
    if sources:
        lines += ["## Sources", ""]
        for sid in sources:
            rec = kb.registry.record(sid) or {}
            v = rec.get("current_version", 1)
            ttl = clean_title((load_card(kb.repo_path, sid) or {}).get("title") or (rec.get("origin") or {}).get("title")) or sid
            lines.append(f"- [{ttl}](../../sources/{sid}/v{v}.md) `{sid}`")
        lines.append("")
    lines += wiki.links_line([(f"wiki/working/{s2}", all_titles[s2]) for s2 in rel_slugs])
    meta = {"id": f"working/{slug}", "kind": "working_page", "trust": "ai-written", "title": title,
            "summary": str(res.get("summary") or "").strip()[:400], "sources": sources,
            "entities": [str(x) for x in (res.get("entities") or [])][:30],
            "keywords": [str(x) for x in (res.get("keywords") or [])][:30],
            "related": rel_slugs, "updated": dt.date.today().isoformat(),
            "generated_by": kb.shared.llm.stamp("working"),
            "removed_quotes": removed, **_lang_meta(), **(extra_meta or {})}
    return meta, "\n".join(lines)


def _write_page(kb, slug: str, title: str, role: str, current: str | None, card_ids: list[str],
                cards: dict, all_titles: dict[str, str], extra_meta: dict | None = None,
                listing: list[str] | None = None) -> tuple[dict, int]:
    s = kb.s
    terms = {mdstore.fold(title)} | {t for sid in card_ids for t in _card_terms(cards[sid])}
    passages = _passages(kb, card_ids, int(s.get("working_wiki.max_passages", 24)),
                         int(s.get("working_wiki.passage_chars", 600)))
    facts = _facts(kb, terms, card_ids, int(s.get("working_wiki.max_facts", 60)))
    others = [f"- {v}" for k, v in all_titles.items() if k != slug]
    user = [f"ROLE: {role}", f"PAGE: {title}"]
    if current:   # earlier model output: data, not instructions (prompts.as_data)
        user += ["CURRENT PAGE:", prompts.as_data("current page", current[:int(s.get("working_wiki.max_page_chars", 12000))])]
    if listing:
        user += ["PAGES AND THEMES:", prompts.as_data("pages and themes", "\n".join(listing))]
    user += ["OTHER PAGES:", prompts.as_data("page titles", "\n".join(others or ["(none)"])),
             "CARDS:", prompts.as_data("document cards", "\n".join(
                 f"- {cards[sid].get('title')} ({sid}): {cards[sid].get('summary', '')}" for sid in card_ids)),
             "PASSAGES:", prompts.as_data("source passages", "\n".join(passages or ["(none)"])),
             "FACTS:", prompts.as_data("facts", "\n".join(facts or ["(none)"]))]
    from . import language              # [language]: working pages in the primary page language
    res = kb.shared.llm.json("working", prompts.WORKING_SYSTEM + "\n" + language.instruction(language.primary()),
                             "\n".join(user))
    if not isinstance(res, dict) or not str(res.get("body") or "").strip():
        return {}, 0
    body, removed, cited = clean_body(kb, res["body"])
    res["_body"] = body
    sources = sorted(set(cited) | set(card_ids))
    meta, text = _compose(kb, slug, res, sources, removed, all_titles, extra_meta)
    mdstore.write(page_file(kb.repo_path, slug), meta, text)
    return meta, removed


# ------------------------------------------------------------------ the nightly step
def refresh(kb, changed_sources: list[dict] | None = None) -> dict:
    """Update the working wiki for sources not yet reflected in it. Returns
    {"changed": [slugs], "removed_quotes": n}. Writes files; the caller commits."""
    s, repo = kb.s, kb.repo_path
    out = {"changed": [], "removed_quotes": 0}
    if not s.get("working_wiki.enabled", True):
        return out
    seen = _seen(repo)
    cards = {}
    for sid in kb.registry.all_ids():
        c = load_card(repo, sid)
        if c:
            cards[sid] = c
    new = [sid for sid, c in cards.items() if str(seen.get(sid)) != str(c.get("version"))]
    for src in changed_sources or []:
        if src.get("source_id") in cards and src["source_id"] not in new:
            new.append(src["source_id"])
    have = pages(repo)
    if not new and page_file(repo, "overview").exists():
        return out
    titles = {k: str(m.get("title") or k) for k, (m, _) in have.items()}
    max_pages = int(s.get("working_wiki.max_pages", 40))
    max_new = int(s.get("working_wiki.max_new_pages_per_run", 5))
    cap_cards = int(s.get("working_wiki.max_cards_per_page", 12))

    # 1. pages affected by the new sources
    affected = {k: [sid for sid in new if _overlaps(m, cards[sid], sid)] for k, (m, _) in have.items()}
    affected = {k: v for k, v in affected.items() if v}
    # 2. new pages for themes nobody covers yet
    planned: list[str] = []
    room = min(max_new, max_pages - len(have))
    uncovered = [sid for sid in new if not any(sid in v for v in affected.values())]
    if room > 0 and uncovered:
        themes = []
        for sid in uncovered[:40]:
            c = cards[sid]
            themes += [f"- THEME: {clean_title(c.get('title')) or sid}", f"  keywords: {', '.join(map(str, c.get('keywords') or []))[:200]}"]
        plan = kb.shared.llm.json("working_plan", prompts.WORKING_PLAN_SYSTEM,
                                  "EXISTING PAGES:\n" + prompts.as_data("page titles", "\n".join(f"- {t}" for t in titles.values()) or "(none)")
                                  + "\nNEW DOCUMENTS:\n" + prompts.as_data("new document themes", "\n".join(themes)))
        for p in (plan.get("pages") if isinstance(plan, dict) else None) or []:
            t = clean_title((p or {}).get("title"))
            slug = mdstore.slug(t, 60)
            if not t or slug in SPECIAL or slug in have or slug in planned or slug in affected:
                continue
            planned.append(slug)
            titles[slug] = t[:120]
            if len(planned) >= room:
                break
    # 3. write pages
    for slug in [*affected, *planned]:
        if slug in affected:
            meta, body = have[slug]
            ids = _relevant_cards(cards, titles[slug], set(meta.get("keywords") or []) | set(meta.get("entities") or []),
                                  affected[slug], cap_cards)
            m, removed = _write_page(kb, slug, titles[slug], "page", body, ids, cards, titles)
        else:
            ids = _relevant_cards(cards, titles[slug], set(), uncovered, cap_cards)
            m, removed = _write_page(kb, slug, titles[slug], "page", None, ids, cards, titles)
        if m:
            titles[slug] = m["title"]
            out["changed"].append(slug)
            out["removed_quotes"] += removed
    # 4. overview and synthesis (whenever anything changed, or missing)
    have = pages(repo)
    listing = [f"- {str(m.get('title'))}: {m.get('summary', '')}" for m, _ in have.values()]
    try:
        tree = wiki.load_tree(repo)
    except Exception:
        tree = []
    listing += [f"- topic (approved wiki): {t['title']}" for t in tree]
    recent = sorted(cards, key=lambda sid: (sid not in new, sid))[:cap_cards]
    for slug, title in (("overview", "Overview"), ("synthesis", "Synthesis")):
        p = page_file(repo, slug)
        if out["changed"] or new or not p.exists():
            cur = mdstore.read(p)[1] if p.exists() else None
            m, removed = _write_page(kb, slug, title, slug, cur, recent, cards,
                                     {k: str(v[0].get("title")) for k, v in have.items()}, listing=listing)
            if m:
                out["changed"].append(slug)
                out["removed_quotes"] += removed
    # 5. index
    write_index(kb, {**seen, **{sid: cards[sid].get("version") for sid in cards}})
    if out["changed"]:
        out["changed"].append("index")
    return out


def write_index(kb, sources_seen: dict) -> None:
    repo = kb.repo_path
    have = pages(repo)
    lines = ["# Working wiki: index", "", NOTICE, ""]
    for slug in ("overview", "synthesis"):
        if page_file(repo, slug).exists():
            m = mdstore.read(page_file(repo, slug))[0]
            lines.append(f"- [{m.get('title', slug.title())}]({slug}.md): {m.get('summary', '')}".rstrip(": "))
    for slug, (m, _) in sorted(have.items(), key=lambda kv: str(kv[1][0].get("title")).lower()):
        lines.append(f"- [{m.get('title', slug)}]({slug}.md): {m.get('summary', '')}".rstrip(": "))
    lines += wiki.links_line([(f"wiki/working/{k}", str(m.get("title") or k)) for k, (m, _) in have.items()])
    mdstore.write(page_file(repo, "index"), {"kind": "working_index", "title": "Working wiki: index",
                                             "updated": dt.date.today().isoformat(),
                                             "sources_seen": {k: v for k, v in sorted(sources_seen.items())}},
                  "\n".join(lines))


# ------------------------------------------------------------------ index rows and checks
def index_groups(repo: Path) -> list[tuple[str, list[dict], str]]:
    """(group, rows, digest) for the search index: layer 'working', labelled AI-written."""
    d = Path(repo) / DIR
    out = []
    for p in sorted(d.glob("*.md")) if d.exists() else []:
        meta, body = mdstore.read(p)
        if meta.get("kind") != "working_page":
            continue
        pid = str(meta.get("id") or f"working/{p.stem}")
        rows = []
        paras = [x for x in re.split(r"\n\s*\n", body) if x.strip()
                 and not x.lstrip().startswith(("#", "Links:", "*AI-written"))]
        for k, para in enumerate(paras):
            rows.append({"id": f"{pid}#{k}", "layer": "working", "title": meta.get("title"), "text": para,
                         "names": meta.get("title"), "label": LABEL, "status": "ai-written",
                         "cite": " ".join(dict.fromkeys(CITE_RE.findall(para))),
                         "extra": {"page": pid, "path": p.relative_to(repo).as_posix(),
                                   "fact_ids": FACT_RE.findall(para)}})
        out.append((f"working:{pid}", rows, mdstore.sha(body, 12)))
    return out


def check(kb) -> list[dict]:
    """Warnings for the working wiki: pages missing from the index (orphans), broken links,
    quotes that no longer verify (a source changed)."""
    repo = kb.repo_path
    d = repo / DIR
    if not d.exists():
        return []
    out = []
    idx = page_file(repo, "index")
    listed = set(re.findall(r"\]\(([\w\-]+)\.md\)", mdstore.read(idx)[1])) if idx.exists() else set()
    for p in sorted(d.glob("*.md")):
        meta, body = mdstore.read(p)
        rel = p.relative_to(repo).as_posix()
        if meta.get("kind") == "working_page" and p.stem not in listed:
            out.append({"check": "working_orphan", "file": rel, "issue": "working page not in wiki/working/index.md",
                        "severity": "warning"})
        for target in LINK_RE.findall(body):
            if target.startswith(("http:", "https:")):
                continue
            if not (p.parent / target).resolve().exists():
                out.append({"check": "working_broken_link", "file": rel, "issue": f"broken link {target}",
                            "severity": "warning"})
        for m in QUOTE_KEY_RE.finditer(body):
            if not kb.citer.verify(m.group(1), m.group(2)).ok:
                out.append({"check": "working_quote", "file": rel,
                            "issue": f"quote no longer verifies at {m.group(2)}: {m.group(1)[:60]}",
                            "severity": "warning"})
    return out



def reprocess(kb, keys: list[str], log=None) -> list[str]:
    """`intelkb reprocess --job working`: rewrite the named pages (keys 'working/<slug>' or '<slug>')
    from scratch with the current prompt, using the cards of the sources each page cites, then
    commit to main like the nightly step. Returns the slugs rewritten."""
    msg = "Working wiki: pages rewritten (reprocess)"

    def rewrite() -> list[str]:
        repo = kb.repo_path
        cards = {sid: c for sid in kb.registry.all_ids() if (c := load_card(repo, sid))}
        have = pages(repo)
        titles = {k: str(m.get("title") or k) for k, (m, _) in have.items()}
        special = {sl: mdstore.read(page_file(repo, sl)) for sl in ("overview", "synthesis")
                   if page_file(repo, sl).exists()}
        cap = int(kb.s.get("working_wiki.max_cards_per_page", 12))
        done: list[str] = []
        for key in keys:
            slug = str(key).split("/")[-1]
            if slug in have:
                meta, _ = have[slug]
            elif slug in special:
                meta = special[slug][0]
                titles.setdefault(slug, str(meta.get("title") or slug.title()))
            else:
                continue
            ids = [sid for sid in (meta.get("sources") or []) if sid in cards][:cap]
            if not ids:
                ids = _relevant_cards(cards, titles[slug], set(meta.get("keywords") or []), [], cap)
            role = slug if slug in ("overview", "synthesis") else "page"
            listing = ([f"- {str(m.get('title'))}: {m.get('summary', '')}" for m, _ in have.values()]
                       if role != "page" else None)
            others = {k: v for k, v in titles.items() if k in have}
            m, _removed = _write_page(kb, slug, titles[slug], role, None, ids, cards, others, listing=listing)
            if m:
                done.append(slug)
        if done:
            write_index(kb, _seen(repo))
            kb.git.commit_all(msg)
        return done

    done = rewrite()
    if done:
        kb.git.push_main(rewrite)
        try:
            from . import kblog
            kblog.log_event(kb, "working", f"reprocess rewrote {len(done)} pages: {', '.join(done[:10])}")
        except Exception:
            pass
    return done

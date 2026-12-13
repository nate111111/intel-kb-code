"""Topic wiki (layer 4): sourced pages written only from verified facts.

wiki/_tree.yaml      approved topic tree:
  topics:
    - id: payments            # page file: wiki/payments.md
      title: Payments
      parent: null
      types: [System]         # include all entities of these types (optional)
      entities: [sys/payments-gateway]
      keywords: [payment, PayGW]
  A two-level tree may also nest children:  - id: payments ... subtopics: [{id: gateway, title: ...}]
wiki/<id>.md         generated page; every sentence carries [f-...] fact ids. Front matter kind: wiki_page.
Concept and comparison pages live in wiki/concepts/ and wiki/comparisons/ (see synthesis.py).
"""
from __future__ import annotations

from pathlib import Path

import yaml

from . import mdstore, prompts
from .entities import EntityStore, fact_sentence
from .llm import LLM

# Statuses a page may use. Configurable via [synthesis] use_statuses (+ disputed when show_disputed).
APPROVED = ("verified", "single_source", "ai_verified")
USABLE = {*APPROVED, "disputed"}
WIKILINKS = True                       # [synthesis] wikilinks; set by kb.KB from settings
# [wiki] citation_level / render / claim_detection (citations.py); set by configure()
CITATION_LEVEL = "claim"
RENDER = "footnotes"
CLAIM_DETECTION = "heuristic"


def configure(settings) -> None:
    """Apply [synthesis] settings to this module (statuses pages may use, wikilinks)."""
    global USABLE, WIKILINKS, CITATION_LEVEL, RENDER, CLAIM_DETECTION
    use = list(settings.get("synthesis.use_statuses", list(APPROVED)) or APPROVED)
    if settings.get("synthesis.show_disputed", True):
        use.append("disputed")
    USABLE = set(use) - {"superseded", "retired", "candidate"}
    WIKILINKS = bool(settings.get("synthesis.wikilinks", True))
    from . import citations
    CITATION_LEVEL = citations.level(settings.get("wiki.citation_level", "claim"))
    RENDER = "inline" if str(settings.get("wiki.render", "footnotes")) == "inline" else "footnotes"
    CLAIM_DETECTION = "llm" if str(settings.get("wiki.claim_detection", "heuristic")) == "llm" else "heuristic"
    from . import entities
    entities.WIKILINKS = WIKILINKS
    from . import language, notes                     # [language] and [citations] (notes.py)
    language.configure(settings)
    notes.configure(settings)


def load_tree(repo: Path) -> list[dict]:
    """The approved topic tree, flattened: nested `subtopics` become topics with `parent` set."""
    p = repo / "wiki" / "_tree.yaml"
    if not p.exists():
        return []
    out: list[dict] = []

    def add(t: dict, parent: str | None) -> None:
        if not isinstance(t, dict) or not t.get("id"):
            return
        node = {k: v for k, v in t.items() if k != "subtopics"}
        node.setdefault("title", t["id"])
        node["parent"] = t.get("parent", parent)
        out.append(node)
        for c in t.get("subtopics") or []:
            add(c, node["id"])

    for t in (yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("topics", []) or []:
        add(t, None)
    return out


def wikilink(target: str, name: str) -> str:
    """Obsidian-style link to a repo path without .md: [[entities/System/core-banking|Core Banking]]."""
    return f"[[{target.removesuffix('.md')}|{name}]]"


def links_line(items: list[tuple[str, str]]) -> list[str]:
    """A 'Links:' line of wikilinks (Obsidian graph); plain markdown links stay in the page body."""
    if not WIKILINKS or not items:
        return []
    seen = list(dict.fromkeys(items))
    return ["", "Links: " + " · ".join(wikilink(t, n) for t, n in seen), ""]


def entity_target(store: EntityStore, eid: str) -> str | None:
    if store.get(eid) is None:
        return None
    try:
        return store.path_of(eid).relative_to(store.repo).as_posix()
    except Exception:
        return None


def topic_facts(store: EntityStore, topic: dict, limit: int = 120) -> list[dict]:
    ents = set(topic.get("entities") or [])
    types = set(topic.get("types") or [])
    kws = [mdstore.fold(k) for k in topic.get("keywords") or [] if k]
    rows = []
    for e in store.all():
        names = " ".join(mdstore.fold(n) for n in [e.name, *e.aliases])
        pick = e.id in ents or e.type in types or any(k in names for k in kws)
        for f in e.facts:
            if f.get("status") not in USABLE:
                continue
            sent = fact_sentence(e, f, store)
            if pick or any(k in mdstore.fold(sent) for k in kws):
                rows.append({"id": f["id"], "status": f["status"], "statement": sent, "entity": e.id})
    rows.sort(key=lambda r: (r["status"] != "verified", r["entity"], r["id"]))
    return rows[:limit]


def facts_hash(rows: list[dict]) -> str:
    return mdstore.sha("|".join(f"{r['id']}:{r['status']}:{r['statement']}" for r in rows), 12)


def page_status(repo: Path, store: EntityStore, topic: dict, limit: int = 120) -> str:
    p = repo / "wiki" / f"{topic['id']}.md"
    if not p.exists():
        return "missing"
    meta, _ = mdstore.read(p)
    return "current" if meta.get("facts_hash") == facts_hash(topic_facts(store, topic, limit)) else "stale"


def names_and_phrases(store: EntityStore, rows: list[dict]) -> tuple[list[str], list[str]]:
    """Entity names/aliases and property phrases of a page's facts (claim detection, citations.py)."""
    names, phrases = set(), set()
    for r in rows:
        e = store.get(r["entity"])
        if e:
            names.update([e.name, *e.aliases])
        f = e.fact(r["id"]) if e else None
        if f and f.get("property"):
            phrases.add(str(f["property"]).replace("_", " "))
    return sorted(names), sorted(phrases)


def render(body: str, store: EntityStore, lang: str | None = None) -> str:
    """[wiki] render: numbered notes per [citations] (default; notes.py) or inline [f-...] markers."""
    if RENDER != "footnotes":
        return body
    from . import notes
    from .cite import Citer
    from .sources import Registry
    reg = Registry(store.repo)
    text, _warn = notes.render(body, store, Citer(reg, notes.WEB_URL), reg, lang, store.repo)
    return text


def generate(llm: LLM, store: EntityStore, topic: dict, tree: list[dict], limit: int = 120,
             lang: str | None = None) -> tuple[dict, str]:
    """Write one topic page in `lang` ([language]; default: the primary page language)."""
    from . import language
    from .citations import keep_sentences, rule_text
    lang = lang or language.primary()
    L = lambda k: language.label(k, lang)       # noqa: E731  fixed words in the page language
    rows = topic_facts(store, topic, limit)
    allowed = {r["id"]: r for r in rows}
    if rows:
        listing = "\n".join(f"{r['id']} [{r['status']}] {r['statement']}" for r in rows)
        res = llm.json("wiki", prompts.WIKI_SYSTEM + "\n" + rule_text(CITATION_LEVEL, CLAIM_DETECTION)
                       + "\n" + language.instruction(lang),
                       f"TOPIC: {topic['title']}\nFACTS:\n" + prompts.as_data("approved facts", listing))
    else:
        res = {"sections": [{"heading": L("gaps"), "sentences": [{"text": L("no_facts"), "fact_ids": []}]}]}
    names, phrases = names_and_phrases(store, rows)
    lines, used, dropped = [f"# {topic['title']}", ""], set(), 0
    parent = next((t for t in tree if t["id"] == topic.get("parent")), None)
    if parent:
        lines += [f"{L('part_of')} [{parent['title']}]({parent['id']}.md).", ""]
    summary_heads = {"summary", L("summary").lower()}
    gap_heads = {"gaps", L("gaps").lower()}
    sections = list(res.get("sections") or [])
    sections.sort(key=lambda x: 0 if str(x.get("heading", "")).lower() in summary_heads else 1)   # summary on top
    for sec in sections:
        sents = [{"text": str(x.get("text", "")).strip(), "claim": x.get("claim"),
                  "ids": [i for i in (x.get("fact_ids") or []) if i in allowed]}
                 for x in sec.get("sentences") or [] if isinstance(x, dict)]
        kept, d = keep_sentences(sents, CITATION_LEVEL, names, phrases, CLAIM_DETECTION,
                                 exempt=str(sec.get("heading", "")).lower() in gap_heads)
        dropped += d
        body = []
        for x in kept:
            used.update(x["ids"])
            body.append(x["text"] + (" " + " ".join(f"[{i}]" for i in x["ids"]) if x["ids"] else ""))
        if body:
            lines += [f"## {sec.get('heading', 'Section')}", "", *(f"{b}" for b in body), ""]
    kids = [t for t in tree if t.get("parent") == topic["id"]]
    if kids:
        lines += [f"## {L('subtopics')}", ""] + [f"- [{k['title']}]({k['id']}.md)" for k in kids] + [""]
    lines += [f"## {L('facts_used')}", ""] + [f"- `{i}` [{allowed[i]['status']}] {allowed[i]['statement']}"
                                              for i in sorted(used)]
    links = [(f"wiki/{t['id']}", t["title"]) for t in ([parent] if parent else []) + kids]
    for i in sorted(used):
        tgt = entity_target(store, allowed[i]["entity"])
        if tgt:
            links.append((tgt, store.get(allowed[i]["entity"]).name))
    lines += links_line(links)
    meta = {"topic": topic["id"], "kind": "wiki_page", "title": topic["title"], "parent": topic.get("parent"),
            "facts_hash": facts_hash(rows), "fact_ids": sorted(used), "generated_by": llm.stamp("wiki"),
            "page_status": "draft", "dropped_unsourced_sentences": dropped,
            "citation_level": CITATION_LEVEL, "render": RENDER, **language.page_meta(lang)}
    return meta, render("\n".join(lines), store, lang)


def save(repo: Path, meta: dict, body: str) -> Path:
    """wiki/<topic>.md for the primary language, wiki/<topic>.<lang>.md for the others ([language] both)."""
    from . import language
    suffix = language.page_suffix(meta["lang"]) if meta.get("lang") else ""
    p = repo / "wiki" / f"{meta['topic']}{suffix}.md"
    mdstore.write(p, meta, body)
    return p


def companions_missing(repo: Path, topic_id: str) -> bool:
    """[language] both: a language version of an existing page is missing."""
    from . import language
    return any(not (Path(repo) / "wiki" / f"{topic_id}{language.page_suffix(l)}.md").exists()
               for l in language.page_langs()[1:])


def refresh(llm: LLM, repo: Path, store: EntityStore, limit: int = 120,
            already: dict | None = None) -> list[str]:
    """Regenerate missing/stale pages. `already` maps topic -> facts_hash already proposed
    (an open merge request), so the same page is not proposed again. Returns changed topic ids."""
    tree = load_tree(repo)
    changed = []
    already = already if already is not None else {}
    from . import language
    for t in tree:
        if page_status(repo, store, t, limit) != "current" or companions_missing(repo, t["id"]):
            h = facts_hash(topic_facts(store, t, limit))
            if already.get(t["id"]) == h and not companions_missing(repo, t["id"]):
                continue
            already[t["id"]] = h
            try:
                pages = [generate(llm, store, t, tree, limit, lang)       # [language] both: Hebrew and English
                         for lang in language.page_langs()]
            except Exception as e:
                from .routing import JobDeferred                # sent to the agent queue: next run
                if not isinstance(e, JobDeferred):
                    raise
                already.pop(t["id"], None)
                continue
            for meta, body in pages:
                save(repo, meta, body)
            changed.append(t["id"])
    if tree:
        root = ["# Knowledge map", ""]

        def walk(parent, depth):
            for t in [x for x in tree if x.get("parent") == parent]:
                root.append("  " * depth + f"- [{t['title']}]({t['id']}.md)")
                walk(t["id"], depth + 1)
        walk(None, 0)
        root += links_line([(f"wiki/{t['id']}", t["title"]) for t in tree])
        mdstore.write(repo / "wiki" / "index.md", {"title": "Knowledge map", "kind": "map"}, "\n".join(root))
    return changed

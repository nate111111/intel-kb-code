"""Citation notes: footnotes or endnotes "the way Word does them" (Ctrl+Alt+F / Ctrl+Alt+D).

Every generated text cites with numbered notes. A marker in the text ([f-…] fact, [doc-…@vN#a]
passage, [page:wiki/x] one of our own pages) becomes [^n]; the note holds the verbatim quote, a
link to the passage (and original file), the source's own id and/or full details. The format is
set in [citations] so it can match the organisation's own citation rules:

[citations]
style = "footnote"          # footnote | endnote (Word export: real footnotes or endnotes)
placement = "claim"         # claim: note right after the sentence / clause it supports
                            # paragraph: all notes of a paragraph together at its end
note_template = "..."       # synthesis sources (reports, summaries, our pages): full details
item_template = "..."       # raw intel items (when the item type has no note_template of its own)
page_template = "..."       # our own wiki / concept / finding pages cited inside other outputs
short_template = "{ref}, n. {first_n}"   # a later note to an already-cited source (Word export)
fields_required = []        # warn when a note lacks one of these fields

Templates: {field} is replaced by the field's value; a part in [? … ?] is dropped when any
field inside it is empty. Fields: n, first_n, quote, ref, source_ref, source_id, source_class,
cite_key, fact_id, status, title, originator, date, version, location, link, original_link,
reliability, credibility, item_type, item_id, based_on_items, based_on_facts, kind, approved_by,
plus every named group of the item type's id_pattern as item_<name> (item_number, item_date…).

Markdown uses [^n] notes (GitLab, Gitea, GitHub and Obsidian render them). Each note ends with a
hidden comment <!-- id:KEY | short:… --> so tools still find the fact id or citation key.
"""
from __future__ import annotations

import re
from pathlib import Path

from . import language, mdstore

STYLE = "footnote"
PLACEMENT = "claim"
DEFAULT_NOTE = ('[?{source_ref} · ?]{title}[?, {originator}?][?, {date}?][?, v{version}?][?, {location}?]'
                '[?: "{quote}"?][? (based on items: {based_on_items})?][? <{link}>?]')
DEFAULT_ITEM = '{item_type} {item_id}[?, {date}?][?, {location}?][?: "{quote}"?][? <{link}>?]'
DEFAULT_PAGE = ('{title} ({kind}[?, {date}?][?, approved by {approved_by}?])[? (facts: {based_on_facts})?]'
                '[? (based on items: {based_on_items})?][? <{link}>?]')
DEFAULT_SHORT = "{ref}, n. {first_n}"
NOTE = DEFAULT_NOTE
ITEM_T = DEFAULT_ITEM
PAGE_T = DEFAULT_PAGE
SHORT = DEFAULT_SHORT
REQUIRED: list[str] = []
TYPE_TEMPLATES: dict[str, str] = {}
WEB_URL = ""                       # [[kb]] web_file_url of the KB being rendered (link to pages)

MARKER_RE = re.compile(r"\[((?:f-[0-9a-f]{8})|(?:doc-[0-9a-f]+@v\d+#[\w.\-]+)|(?:page:[\w/\-.]+))\]")
QUOTE_KEY_RE = re.compile(r"[\"“]([^\"”]{8,600})[\"”]\s*\[((?:doc-[0-9a-f]+@v\d+#[\w.\-]+)|(?:f-[0-9a-f]{8}))\]")
_OPT = re.compile(r"\[\?(.*?)\?\]", re.S)
_FIELD = re.compile(r"\{(\w+)\}")
HIDDEN = re.compile(r"\s*<!--\s*id:([^\s|>]+)(?:\s*\|\s*short:(.*?))?\s*-->")


def configure(settings) -> None:
    global STYLE, PLACEMENT, NOTE, ITEM_T, PAGE_T, SHORT, REQUIRED, TYPE_TEMPLATES
    c = settings.get("citations", {}) or {}
    STYLE = "endnote" if str(c.get("style", "footnote")).lower() == "endnote" else "footnote"
    PLACEMENT = "paragraph" if str(c.get("placement", "claim")).lower() == "paragraph" else "claim"
    NOTE = str(c.get("note_template") or DEFAULT_NOTE)
    ITEM_T = str(c.get("item_template") or DEFAULT_ITEM)
    PAGE_T = str(c.get("page_template") or DEFAULT_PAGE)
    SHORT = str(c.get("short_template") or DEFAULT_SHORT)
    REQUIRED = [str(x) for x in c.get("fields_required") or []]
    TYPE_TEMPLATES = {str(t.get("name")): str(t.get("note_template")) for t in c.get("item_types") or []
                      if isinstance(t, dict) and t.get("name") and t.get("note_template")}


def fill(template: str, fields: dict) -> str:
    """Format a template; [? … ?] parts vanish when a field inside them is empty."""
    def val(name):
        v = fields.get(name)
        if v is None:
            return ""
        if isinstance(v, (list, tuple)):
            return ", ".join(str(x) for x in v if str(x))
        return str(v).replace("\n", " ").strip()

    def opt(m):
        part = m.group(1)
        names = _FIELD.findall(part)
        if names and any(not val(n) for n in names):
            return ""
        return part
    out = _OPT.sub(opt, template)
    out = _FIELD.sub(lambda m: val(m.group(1)), out)
    return re.sub(r"[ \t]{2,}", " ", out).strip()


# ------------------------------------------------------------------ fields of one note
def _src_fields(registry, citer, cite_key: str) -> dict:
    out: dict = {"cite_key": cite_key}
    try:
        d = citer.describe(cite_key)
    except Exception:
        d = {}
    sid = cite_key.split("@", 1)[0]
    rec = registry.record(sid) if registry is not None else None
    rec = rec or {}
    origin = rec.get("origin") or {}
    props = rec.get("doc_props") or {}
    ver = d.get("version") or rec.get("current_version")
    vrec = next((v for v in rec.get("versions") or [] if v.get("version") == ver), {})
    out.update({
        "source_id": sid, "title": d.get("title") or rec.get("title"), "location": d.get("label"),
        "version": ver, "link": d.get("link"),
        "original_link": origin.get("url") or d.get("original_url"),
        "originator": rec.get("originator") or props.get("author") or rec.get("owner") or origin.get("space"),
        "date": rec.get("date") or origin.get("page_updated") or props.get("created")
                or (vrec.get("ingested_at") or "")[:10] or None,
        "reliability": rec.get("reliability"), "source_class": rec.get("source_class", "synthesis"),
        "item_type": rec.get("item_type"), "item_id": rec.get("item_id"),
    })
    for k, v in (rec.get("item_fields") or {}).items():
        out[f"item_{k}"] = v
    if out["date"]:
        out["date"] = str(out["date"])[:10]
    if out["source_class"] == "item" and out.get("item_id"):
        out["source_ref"] = out["ref"] = " ".join(x for x in (str(out.get("item_type") or ""), str(out["item_id"])) if x)
    else:
        out["source_ref"] = rec.get("source_ref")
        out["ref"] = rec.get("source_ref") or out.get("title") or sid
        ids = [str(m.get("item_id")) for m in rec.get("mentions") or [] if m.get("item_id")]
        out["based_on_items"] = list(dict.fromkeys(ids))[:12]
    if d.get("kind") == "vision":
        out["location"] = f"{out.get('location') or ''} (model description of an image, not a quote)".strip()
    return out


def fields_for(key: str, store, citer, registry, quote: str | None = None, repo: Path | None = None) -> dict:
    """Everything a note template may use, for a fact id, a citation key or a page:<id>."""
    if key.startswith("page:"):
        return _page_fields(key[5:], store, registry, repo)
    if key.startswith("f-"):
        hit = store.find_fact(key) if store is not None else None
        if not hit:
            return {"fact_id": key, "ref": key, "title": key}
        e, f = hit
        ev = (f.get("evidence") or [{}])[0]
        out = _src_fields(registry, citer, ev.get("cite", "")) if ev.get("cite") else {}
        out.update({"fact_id": key, "status": f.get("status"), "quote": quote or ev.get("quote"),
                    "credibility": f.get("credibility")})
        if ev.get("as_of") and not out.get("date"):
            out["date"] = str(ev["as_of"])[:10]
        return out
    out = _src_fields(registry, citer, key)
    if quote:
        out["quote"] = quote
    return out


def _page_fields(pid: str, store, registry, repo: Path | None) -> dict:
    pid = pid.strip("/").removesuffix(".md")
    if repo is None and store is not None:
        repo = store.repo
    p = Path(repo) / (pid if pid.startswith("findings/") else f"wiki/{pid}") if repo else None
    p = p.with_name(p.name + ".md") if p is not None else None
    if p is None or not p.exists():
        return {"title": pid, "ref": pid, "kind": "page"}
    meta, body = mdstore.read(p)
    fids = list(dict.fromkeys(meta.get("fact_ids") or re.findall(r"f-[0-9a-f]{8}", body)))
    items: list[str] = []
    seen_src = set()
    for fid in fids:
        hit = store.find_fact(fid) if store is not None else None
        for ev in (hit[1].get("evidence") or []) if hit else []:
            sid = str(ev.get("cite", "")).split("@", 1)[0]
            if not sid or sid in seen_src or registry is None:
                continue
            seen_src.add(sid)
            rec = registry.record(sid) or {}
            if rec.get("source_class") == "item" and rec.get("item_id"):
                items.append(str(rec["item_id"]))
            items += [str(m.get("item_id")) for m in rec.get("mentions") or [] if m.get("item_id")]
    rel = p.relative_to(repo).as_posix()
    link = WEB_URL.replace("{path}", rel).replace("{anchor}", "") if WEB_URL else None
    return {"title": meta.get("title") or pid, "ref": meta.get("title") or pid,
            "kind": {"wiki_page": "topic page", "concept_page": "concept page", "comparison": "comparison",
                     "finding": "finding", "working_page": "working page (AI-written)"}.get(meta.get("kind"), "page"),
            "date": str(meta.get("updated") or meta.get("created") or (meta.get("generated_by") or {}).get("at") or "")[:10] or None,
            "approved_by": meta.get("approved_by") or meta.get("verified_by"),
            "based_on_facts": fids[:12], "based_on_items": list(dict.fromkeys(items))[:12],
            "link": link, "source_class": "synthesis", "cite_key": f"page:{pid}"}


def template_for(fields: dict) -> str:
    if str(fields.get("cite_key", "")).startswith("page:"):
        return PAGE_T
    if fields.get("source_class") == "item" and fields.get("item_id"):
        return TYPE_TEMPLATES.get(str(fields.get("item_type")), ITEM_T)
    return NOTE


def note_text(fields: dict) -> tuple[str, list[str]]:
    """(note text, missing required fields)."""
    txt = fill(template_for(fields), fields)
    missing = [f for f in REQUIRED if not fields.get(f)]
    return txt, missing


# ------------------------------------------------------------------ render a body
def render(body: str, store, citer, registry=None, lang: str | None = None, repo: Path | None = None) -> tuple[str, list[str]]:
    """Inline markers -> numbered notes per [citations]. Returns (body, warnings). Lines that are
    lists of fact ids ('- `f-…`'), tables, code and existing note definitions are left alone."""
    if registry is None and citer is not None:
        registry = getattr(citer, "reg", None)
    quotes: dict[str, str] = {}
    for m in QUOTE_KEY_RE.finditer(body):
        quotes.setdefault(m.group(2), m.group(1))
    numbers: dict[str, int] = {}

    def num(key):
        if key not in numbers:
            numbers[key] = len(numbers) + 1
        return numbers[key]

    def skip(line: str) -> bool:
        s = line.lstrip()
        return s.startswith(("- `", "|", "[^", "```", "Links:")) or "`" in line

    out_paras = []
    for para in re.split(r"(\n\s*\n)", body):
        if not para.strip() or para.startswith("\n"):
            out_paras.append(para); continue
        lines = para.split("\n")
        if PLACEMENT == "paragraph" and not any(skip(l) for l in lines) and not para.lstrip().startswith("#"):
            keys = list(dict.fromkeys(MARKER_RE.findall(para)))
            if keys:
                text = MARKER_RE.sub("", para)
                text = re.sub(r"[ \t]+([.,;:!?])", r"\1", text).rstrip()
                text += "".join(f"[^{num(k)}]" for k in keys)
                out_paras.append(text); continue
        new = []
        for line in lines:
            if skip(line):
                new.append(line); continue
            line = MARKER_RE.sub(lambda m: f"[^{num(m.group(1))}]", line)
            new.append(re.sub(r"\s+(\[\^\d+\])", r"\1", line))
        out_paras.append("\n".join(new))
    if not numbers:
        return body, []
    warnings, defs, first = [], [], {}
    for key, n in sorted(numbers.items(), key=lambda kv: kv[1]):
        f = fields_for(key, store, citer, registry, quotes.get(key), repo)
        f["n"] = f["first_n"] = n
        first[key] = n
        txt, missing = note_text(f)
        if missing:
            warnings.append(f"note {n} ({key}) lacks {', '.join(missing)}")
        short = fill(SHORT, f).replace("--", "—")
        defs.append(f"[^{n}]: {txt or key} <!-- id:{key} | short:{short} -->")
    text = "".join(out_paras).rstrip()
    if STYLE == "endnote":
        text += f"\n\n## {language.label('notes', lang)}\n"
    return text + "\n\n" + "\n".join(defs) + "\n", warnings


def footnote_keys(body: str) -> dict[str, str]:
    """note number -> key, for notes written by render() and the older '[^n]: [key] …' form."""
    out = {}
    for line in body.splitlines():
        m = re.match(r"^\[\^(\d+)\]:\s*(.*)$", line.strip())
        if not m:
            continue
        h = HIDDEN.search(m.group(2))
        if h:
            out[m.group(1)] = h.group(1)
            continue
        k = MARKER_RE.search(m.group(2))
        if k:
            out[m.group(1)] = k.group(1)
    return out


def notes_of(body: str) -> list[dict]:
    """[{n, key, text, short}] of a rendered body (Word export)."""
    out = []
    for line in body.splitlines():
        m = re.match(r"^\[\^(\d+)\]:\s*(.*)$", line.strip())
        if not m:
            continue
        h = HIDDEN.search(m.group(2))
        text = HIDDEN.sub("", m.group(2)).strip()
        out.append({"n": int(m.group(1)), "key": h.group(1) if h else None, "text": text,
                    "short": (h.group(2) or "").strip() if h else ""})
    return out

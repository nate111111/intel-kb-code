"""What kind of source a document is, and the ids it carries or mentions (for citation notes).

Two source classes:
  item       a raw intel item. It carries its own id and type INSIDE the item: a header line in its
             text, its file name, a Word/PowerPoint/Excel document property or a Confluence label.
             Several item types exist, each with its own id format ([[citations.item_types]]).
  synthesis  everything written from items: reports, summaries, briefings, and our own wiki,
             concept and finding pages when they are cited. Cited with full details (title,
             originator, date, version, location, link) plus the item ids it is based on.

[[citations.item_types]]            # one block per item type; first match wins
name = "report"                     # shown in notes as the item type
detect_text = '^\\s*REPORT\\b'       # regex on the first `head_chars` of the text (multiline)
detect_filename = ''                # regex on the file name
detect_property = ''                # "Name" or "Name=regex": a core or custom document property
detect_label = ''                   # regex on Confluence labels (when the page has labels)
id_pattern = '(?P<id>R-(?P<year>\\d{4})-(?P<number>\\d+))'   # named groups become fields; `id` = the item id
id_from = "text"                    # text | filename | title | property:<Name>
id_template = ""                    # optional, e.g. "{year}/{number}" when there is no `id` group
mention_pattern = ""                # regex to find this type's ids inside OTHER documents (default: id_pattern)
note_template = ""                  # this type's note format (empty: [citations] item_template)

At ingest the result goes into source.yaml: source_class, item_type, item_id, item_fields,
doc_props (author, created, ...), and mentions (item ids found in the text, with anchors).
Edit those fields by hand when detection is wrong and set `source_info_manual: true` so
`intelkb classify-sources` leaves them alone. Mentions are links synthesis -> items; they feed
the notes ("based on items: ...") and, later, circular-reporting detection.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path
from xml.etree import ElementTree as ET

import yaml

ITEM, SYNTH = "item", "synthesis"
_NS = {"cp": "http://schemas.openxmlformats.org/package/2006/metadata/core-properties",
       "dc": "http://purl.org/dc/elements/1.1/", "dcterms": "http://purl.org/dc/terms/",
       "op": "http://schemas.openxmlformats.org/officeDocument/2006/custom-properties"}
_CORE = {"title": "dc:title", "author": "dc:creator", "subject": "dc:subject", "description": "dc:description",
         "keywords": "cp:keywords", "identifier": "dc:identifier", "category": "cp:category",
         "revision": "cp:revision", "last_modified_by": "cp:lastModifiedBy",
         "created": "dcterms:created", "modified": "dcterms:modified"}


def item_types(s) -> list[dict]:
    out = []
    for t in s.get("citations.item_types", []) or []:
        if isinstance(t, dict) and t.get("name"):
            out.append(t)
    return out


# ------------------------------------------------------------------ document properties
def doc_props(path) -> dict:
    """Core and custom properties of an Office Open XML file (docx, pptx, xlsx); {} otherwise."""
    p = Path(str(path or ""))
    if p.suffix.lower() not in (".docx", ".pptx", ".xlsx", ".docm", ".pptm", ".xlsm") or not p.exists():
        return {}
    out: dict = {}
    try:
        with zipfile.ZipFile(p) as z:
            names = set(z.namelist())
            if "docProps/core.xml" in names:
                root = ET.fromstring(z.read("docProps/core.xml"))
                for k, tag in _CORE.items():
                    el = root.find(tag, _NS)
                    if el is not None and (el.text or "").strip():
                        out[k] = el.text.strip()
            if "docProps/custom.xml" in names:
                root = ET.fromstring(z.read("docProps/custom.xml"))
                custom = {}
                for prop in root.findall("op:property", _NS):
                    val = next((c.text for c in prop if c.text), None)
                    if prop.get("name") and val is not None:
                        custom[prop.get("name")] = val.strip()
                if custom:
                    out["custom"] = custom
    except (zipfile.BadZipFile, ET.ParseError, KeyError, OSError):
        return out
    return out


def _prop(props: dict, name: str) -> str | None:
    if not name:
        return None
    v = (props.get("custom") or {}).get(name)
    if v is None:
        v = props.get(name) or props.get(name.lower())
    return None if v is None else str(v)


# ------------------------------------------------------------------ detection and ids
def _rx(pattern: str, flags=re.M):
    try:
        return re.compile(pattern, flags) if pattern else None
    except re.error:
        return None


def _detect(t: dict, head: str, filename: str, props: dict, labels: list[str]) -> bool:
    checks = []
    if t.get("detect_text"):
        rx = _rx(t["detect_text"])
        checks.append(bool(rx and rx.search(head)))
    if t.get("detect_filename"):
        rx = _rx(t["detect_filename"], re.I)
        checks.append(bool(rx and rx.search(filename)))
    if t.get("detect_property"):
        name, _, pat = str(t["detect_property"]).partition("=")
        v = _prop(props, name.strip())
        rx = _rx(pat.strip(), re.I) if pat.strip() else None
        checks.append(v is not None and (rx is None or bool(rx.search(v))))
    if t.get("detect_label"):
        rx = _rx(t["detect_label"], re.I)
        checks.append(bool(rx and any(rx.search(str(lb)) for lb in labels)))
    return any(checks)                              # any configured detector that matches


def _id_text(t: dict, head: str, filename: str, title: str, props: dict) -> str:
    src = str(t.get("id_from", "text") or "text")
    if src == "filename":
        return filename
    if src == "title":
        return title
    if src.startswith("property:"):
        return _prop(props, src.split(":", 1)[1].strip()) or ""
    return head


def extract_id(t: dict, text: str) -> tuple[str | None, dict]:
    """(item id, named fields) from the first match of the type's id_pattern in text."""
    rx = _rx(t.get("id_pattern", ""))
    m = rx.search(text or "") if rx else None
    if not m:
        return None, {}
    fields = {k: v for k, v in m.groupdict().items() if v is not None}
    if t.get("id_template"):
        try:
            iid = str(t["id_template"]).format(**fields)
        except (KeyError, IndexError, ValueError):
            iid = fields.get("id") or m.group(0)
    else:
        iid = fields.get("id") or m.group(0)
    return iid.strip(), fields


def mentions(types: list[dict], snap, own: tuple[str | None, str | None] = (None, None)) -> list[dict]:
    """Item ids of any configured type found in a snapshot's text: [{item_type, item_id, anchors}].
    The document's own id (own = (type, id)) is left out."""
    found: dict[tuple[str, str], list[str]] = {}
    hits = []                                   # (segment index, position, type, match): document order
    for t in types:
        rx = _rx(t.get("mention_pattern") or t.get("id_pattern", ""))
        if not rx:
            continue
        for gi, g in enumerate(snap.segments):
            for m in rx.finditer(g.text):
                hits.append((gi, m.start(), t, m, g))
    for _gi, _pos, t, m, g in sorted(hits, key=lambda h: (h[0], h[1])):
        fields = {k: v for k, v in m.groupdict().items() if v is not None}
        iid = fields.get("id") or m.group(0)
        if t.get("id_template"):
            try:
                iid = str(t["id_template"]).format(**fields)
            except (KeyError, IndexError, ValueError):
                pass
        iid = iid.strip()
        if not iid or (t["name"], iid) == own:
            continue
        anchors = found.setdefault((t["name"], iid), [])
        if g.anchor not in anchors:
            anchors.append(g.anchor)
    return [{"item_type": k[0], "item_id": k[1], "anchors": v[:20]} for k, v in found.items()]


def classify(s, snap, origin: dict, path=None) -> dict:
    """Source class, item type and id, document properties and mentions for one snapshot."""
    types = item_types(s)
    head_chars = int(s.get("citations.head_chars", 3000) or 3000)
    head = snap.text[:head_chars]
    path = path or origin.get("path")
    filename = Path(str(path)).name if path else str(origin.get("title") or "")
    props = doc_props(path) if path else {}
    labels = [str(x) for x in origin.get("labels") or []]
    title = str(snap.meta.get("title") or "")
    info: dict = {"source_class": str(s.get("citations.default_class", SYNTH) or SYNTH)}
    for t in types:
        if _detect(t, head, filename, props, labels):
            iid, fields = extract_id(t, _id_text(t, head, filename, title, props))
            info.update({"source_class": ITEM, "item_type": t["name"], "item_id": iid,
                         "item_fields": {k: v for k, v in fields.items() if k != "id"}})
            if not iid:
                info["item_warning"] = f"matched item type '{t['name']}' but its id_pattern found no id"
            break
    else:
        info["item_type"] = None
        info["item_id"] = None
    if types and info["source_class"] != ITEM:
        info["item_warning"] = "matched no item type"
    if props:
        info["doc_props"] = {k: v for k, v in props.items() if k != "custom"}
        if props.get("custom"):
            info["doc_props"]["custom"] = props["custom"]
    own = (info.get("item_type"), info.get("item_id"))
    info["mentions"] = mentions(types, snap, own) if types else []
    return info


def record(registry, sid: str, info: dict, force: bool = False) -> bool:
    """Write classification fields into source.yaml (unless edited by hand). True if written."""
    rec = registry.record(sid)
    if rec is None or (rec.get("source_info_manual") and not force):
        return False
    for k in ("source_class", "item_type", "item_id", "item_fields", "item_warning", "doc_props", "mentions"):
        if info.get(k) not in (None, [], {}):
            rec[k] = info[k]
        else:
            rec.pop(k, None)
    p = registry.dir(sid) / "source.yaml"
    p.write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    return True


def classify_source(kb, sid: str, force: bool = False) -> dict | None:
    """(Re)classify one ingested source from its current snapshot."""
    rec = kb.registry.record(sid)
    if rec is None:
        return None
    snap = kb.registry.snapshot(sid)
    origin = rec.get("origin") or {}
    info = classify(kb.s, snap, origin, origin.get("path"))
    record(kb.registry, sid, info, force)
    return info


def classify_all(kb, force: bool = False) -> dict:
    """`intelkb classify-sources`: re-run detection for every source (after editing item types)."""
    stats = {"items": 0, "synthesis": 0, "no_type": [], "manual": 0}
    for sid in kb.registry.all_ids():
        rec = kb.registry.record(sid) or {}
        if rec.get("source_info_manual") and not force:
            stats["manual"] += 1
            continue
        info = classify_source(kb, sid, force) or {}
        if info.get("source_class") == ITEM:
            stats["items"] += 1
        else:
            stats["synthesis"] += 1
        if info.get("item_warning"):
            stats["no_type"].append(f"{sid}: {rec.get('title')} ({info['item_warning']})")
    return stats


def item_index(registry) -> dict[tuple[str, str], str]:
    """(item type, item id) -> source id of every ingested item; also (None, id) for lookups by id only."""
    out: dict = {}
    for sid in registry.all_ids():
        rec = registry.record(sid) or {}
        if rec.get("source_class") == ITEM and rec.get("item_id"):
            out[(rec.get("item_type"), str(rec["item_id"]))] = sid
            out.setdefault((None, str(rec["item_id"])), sid)
    return out


def links(registry, sid: str) -> dict:
    """Synthesis -> items for one source: [{item_type, item_id, anchors, source_id?}] (source_id when
    that item is ingested too). Used by explain_fact / read_source and the citation notes."""
    rec = registry.record(sid) or {}
    idx = None
    out = []
    for m in rec.get("mentions") or []:
        if idx is None:
            idx = item_index(registry)
        x = dict(m)
        hit = idx.get((m.get("item_type"), str(m.get("item_id")))) or idx.get((None, str(m.get("item_id"))))
        if hit and hit != sid:
            x["source_id"] = hit
        out.append(x)
    res = {"source_class": rec.get("source_class", SYNTH), "item_type": rec.get("item_type"),
           "item_id": rec.get("item_id"), "based_on_items": out}
    if rec.get("imported_kb"):               # a page of an imported AI-built KB (importkb.py)
        res["imported_kb"] = (rec["imported_kb"] or {}).get("label")
        res["verification"] = "unverified (AI-written page; never counts toward verification)"
        res["based_on_sources"] = [b.get("source_id") for b in rec.get("based_on") or [] if b.get("source_id")]
    return res


def unclassified(registry) -> list[str]:
    """Sources whose detection matched no item type (doctor / digest)."""
    out = []
    for sid in registry.all_ids():
        rec = registry.record(sid) or {}
        if rec.get("item_warning"):
            out.append(f"{sid}: {rec.get('title')} ({rec['item_warning']})")
    return out

"""Word export with real footnotes or endnotes (what Ctrl+Alt+F / Ctrl+Alt+D insert in Word).

    intelkb export-docx wiki/payments -o payments.docx [--style endnote] [--reference-docx org.docx]

Input: one of our pages (topic, concept, comparison, finding, working page) or any markdown answer.
Inline markers ([f-…], [doc-…@vN#a], [page:…]) are first turned into numbered notes per
[citations] (notes.py); then each [^n] becomes a true Word footnote or endnote whose text is the
note (quote, source id, details, link). The first reference to a source gets the full note; later
references to the same source get the short form ([citations] short_template), as in Word practice.

python-docx has no footnote API, so the footnotes/endnotes part is written here: separator notes
(ids -1 and 0), FootnoteText/FootnoteReference styles (or Endnote…), hyperlinks inside notes as
relationships of the notes part, and right-to-left paragraphs (w:bidi, w:rtl) for Hebrew,
Arabic and Persian text. --reference-docx takes the organisation's own template (styles, page
setup); its body is cleared and an existing footnotes/endnotes part is reused.
"""
from __future__ import annotations

import re
import zipfile
from pathlib import Path

from lxml import etree

W = "http://schemas.openxmlformats.org/wordprocessingml/2006/main"
R = "http://schemas.openxmlformats.org/officeDocument/2006/relationships"
NSMAP = {"w": W, "r": R}
_RTL_CHARS = re.compile(r"[֐-׿؀-ۿݐ-ݿיִ-﷿ﹰ-﻿]")
_INLINE = re.compile(
    r"(?P<note>\[\^(?P<n>\d+)\](?!:))"
    r"|(?P<wl>\[\[(?P<wt>[^\]|]+)(?:\|(?P<wn>[^\]]+))?\]\])"
    r"|(?P<link>\[(?P<lt>[^\]]+)\]\((?P<lu>[^)\s]+)\))"
    r"|(?P<auto><(?P<au>https?://[^>\s]+|file:[^>\s]+)>)"
    r"|(?P<bold>\*\*(?P<bt>[^*]+)\*\*)"
    r"|(?P<code>`(?P<ct>[^`]+)`)"
    r"|(?P<em>(?<![\w*])\*(?P<et>[^*\n]+)\*(?![\w*]))")
_COMMENT = re.compile(r"<!--.*?-->", re.S)
_PPR_AFTER_BIDI = ("adjustRightInd", "snapToGrid", "spacing", "ind", "contextualSpacing", "mirrorIndents",
                   "suppressOverlap", "jc", "textDirection", "textAlignment", "textboxTightWrap",
                   "outlineLvl", "divId", "cnfStyle", "rPr", "sectPr", "pPrChange")
_RPR_AFTER_RTL = ("cs", "em", "lang", "eastAsianLayout", "specVanish", "oMath")
_SETTINGS_AFTER_NOTEPR = ("compat", "docVars", "rsids", "mathPr", "attachedSchema", "themeFontLang",
                          "clrSchemeMapping", "doNotIncludeSubdocsInStats", "doNotAutoCompressPictures",
                          "forceUpgrade", "captions", "readModeInkLockDown", "smartTagType", "schemaLibrary",
                          "shapeDefaults", "doNotEmbedSmartTags", "decimalSymbol", "listSeparator")


def _w(tag: str) -> str:
    return f"{{{W}}}{tag}"


def _el(tag: str, **attrs) -> etree._Element:
    e = etree.Element(_w(tag), nsmap=NSMAP)
    for k, v in attrs.items():
        e.set(_w(k), str(v))
    return e


def _sub(parent, tag: str, **attrs) -> etree._Element:
    e = etree.SubElement(parent, _w(tag))
    for k, v in attrs.items():
        e.set(_w(k), str(v))
    return e


def _insert_before(parent, child, successors) -> None:
    for i, c in enumerate(parent):
        if etree.QName(c).localname in successors:
            parent.insert(i, child)
            return
    parent.append(child)


def is_rtl(text: str) -> bool:
    letters = [c for c in text if c.isalpha()]
    rtl = sum(1 for c in letters if _RTL_CHARS.match(c))
    return bool(letters) and rtl >= len(letters) * 0.3


# ------------------------------------------------------------------ markdown -> blocks
def parse_markdown(md: str) -> tuple[list[dict], dict[int, dict]]:
    """Blocks [{type: heading|para|bullet|number|table, ...}] and notes {n: {text, short}}."""
    from .notes import notes_of
    notes = {x["n"]: x for x in notes_of(md)}
    body = "\n".join(l for l in md.splitlines() if not re.match(r"^\[\^\d+\]:", l.strip()))
    body = _COMMENT.sub("", body)
    blocks: list[dict] = []
    para: list[str] = []

    def flush():
        if para:
            blocks.append({"type": "para", "text": " ".join(x.strip() for x in para)})
            para.clear()
    table: list[list[str]] = []
    for line in body.splitlines():
        st = line.strip()
        if st.startswith("|"):
            flush()
            cells = [c.strip() for c in st.strip("|").split("|")]
            if all(re.fullmatch(r":?-{2,}:?", c) for c in cells if c):
                continue
            table.append(cells)
            continue
        if table:
            blocks.append({"type": "table", "rows": table}); table = []
        if not st:
            flush(); continue
        m = re.match(r"^(#{1,6})\s+(.*)$", st)
        if m:
            flush()
            blocks.append({"type": "heading", "level": len(m.group(1)), "text": m.group(2).strip()}); continue
        m = re.match(r"^[-*+]\s+(.*)$", st)
        if m:
            flush()
            blocks.append({"type": "bullet", "text": m.group(1)}); continue
        m = re.match(r"^\d+[.)]\s+(.*)$", st)
        if m:
            flush()
            blocks.append({"type": "number", "text": m.group(1)}); continue
        para.append(st)
    flush()
    if table:
        blocks.append({"type": "table", "rows": table})
    return blocks, notes


# ------------------------------------------------------------------ the writer
class _Writer:
    def __init__(self, doc, style: str):
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        self.doc, self.style = doc, ("endnote" if style == "endnote" else "footnote")
        self.kind = "footnotes" if self.style == "footnote" else "endnotes"
        self.ref_style = "FootnoteReference" if self.style == "footnote" else "EndnoteReference"
        self.text_style = "FootnoteText" if self.style == "footnote" else "EndnoteText"
        self.rt = RT.FOOTNOTES if self.style == "footnote" else RT.ENDNOTES
        self.part, self.root = self._notes_part()
        self.next_id = max([int(x.get(_w("id"))) for x in self.root if x.get(_w("id"))] + [0]) + 1
        self.seen: dict[int, int] = {}
        self._styles()

    # --- notes part: reuse the template's, or create one with separator notes
    def _notes_part(self):
        from docx.opc.constants import CONTENT_TYPE as CT
        from docx.opc.packuri import PackURI
        from docx.opc.part import Part
        dpart = self.doc.part
        for rel in dpart.rels.values():
            if rel.reltype == self.rt and not rel.is_external:
                part = rel.target_part
                return part, etree.fromstring(part.blob)
        tag = self.style
        root = etree.Element(_w(self.kind), nsmap=NSMAP)
        for nid, typ, mark in (("-1", "separator", "separator"), ("0", "continuationSeparator", "continuationSeparator")):
            n = _sub(root, tag, type=typ, id=nid)
            p = _sub(n, "p")
            ppr = _sub(p, "pPr")
            _sub(ppr, "spacing", after="0", line="240", lineRule="auto")
            r = _sub(p, "r")
            _sub(r, mark)
        ct = CT.WML_FOOTNOTES if self.style == "footnote" else CT.WML_ENDNOTES
        part = Part(PackURI(f"/word/{self.kind}.xml"), ct, b"", dpart.package)
        dpart.relate_to(part, self.rt)
        self._settings_note_pr()
        return part, root

    def _settings_note_pr(self):
        st = self.doc.settings.element
        tag = "footnotePr" if self.style == "footnote" else "endnotePr"
        if st.find(_w(tag)) is not None:
            return
        pr = _el(tag)
        for nid in ("-1", "0"):
            _sub(pr, self.style, id=nid)
        _insert_before(st, pr, _SETTINGS_AFTER_NOTEPR if tag == "endnotePr" else ("endnotePr",) + _SETTINGS_AFTER_NOTEPR)

    def _styles(self):
        from docx.enum.style import WD_STYLE_TYPE
        from docx.shared import Pt
        styles = self.doc.styles
        names = {s.style_id for s in styles}
        label = "Footnote" if self.style == "footnote" else "Endnote"
        if self.text_style not in names:
            s = styles.add_style(f"{label} Text", WD_STYLE_TYPE.PARAGRAPH)
            s.font.size = Pt(9)
            s.paragraph_format.space_after = Pt(0)
            s.element.set(_w("styleId"), self.text_style)
        if self.ref_style not in names:
            s = styles.add_style(f"{label} Reference", WD_STYLE_TYPE.CHARACTER)
            s.font.superscript = True
            s.element.set(_w("styleId"), self.ref_style)

    # --- runs
    @staticmethod
    def _rpr(run_el, rtl: bool, bold=False, italic=False, mono=False, ref_style=None, link=False):
        rpr = run_el.find(_w("rPr"))
        if rpr is None:
            rpr = etree.Element(_w("rPr"))
            run_el.insert(0, rpr)
        if ref_style:
            _sub(rpr, "rStyle", val=ref_style)
        if mono:
            _sub(rpr, "rFonts", ascii="Consolas", hAnsi="Consolas")
        if bold:
            _sub(rpr, "b")
        if italic:
            _sub(rpr, "i")
        if link:
            _sub(rpr, "color", val="0563C1")
            _sub(rpr, "u", val="single")
        if rtl:
            _insert_before(rpr, etree.Element(_w("rtl")), _RPR_AFTER_RTL)
        if len(rpr) == 0:
            run_el.remove(rpr)

    def _text_run(self, parent, text: str, **fmt) -> None:
        if not text:
            return
        r = _sub(parent, "r")
        self._rpr(r, bool(_RTL_CHARS.search(text)), **fmt)
        t = _sub(r, "t")
        t.text = text
        t.set("{http://www.w3.org/XML/1998/namespace}space", "preserve")

    def _hyperlink(self, parent, part, text: str, url: str) -> None:
        from docx.opc.constants import RELATIONSHIP_TYPE as RT
        rid = part.relate_to(url, RT.HYPERLINK, is_external=True)
        h = _sub(parent, "hyperlink")
        h.set(f"{{{R}}}id", rid)
        self._text_run(h, text, link=True)

    def inline(self, parent, text: str, part, notes: dict[int, dict] | None) -> None:
        """Markdown inline text -> runs under parent (a w:p); [^n] -> note references."""
        pos = 0
        for m in _INLINE.finditer(text):
            self._text_run(parent, text[pos:m.start()])
            pos = m.end()
            if m.group("note") and notes is not None:
                self.note_ref(parent, int(m.group("n")), notes)
            elif m.group("wl"):
                self._text_run(parent, m.group("wn") or m.group("wt").rsplit("/", 1)[-1])
            elif m.group("link"):
                url = m.group("lu")
                if re.match(r"^(https?|file|mailto):", url):
                    self._hyperlink(parent, part, m.group("lt"), url)
                else:
                    self._text_run(parent, m.group("lt"))
            elif m.group("auto"):
                self._hyperlink(parent, part, m.group("au"), m.group("au"))
            elif m.group("bold"):
                self._text_run(parent, m.group("bt"), bold=True)
            elif m.group("code"):
                self._text_run(parent, m.group("ct"), mono=True)
            elif m.group("em"):
                self._text_run(parent, m.group("et"), italic=True)
        self._text_run(parent, text[pos:])

    # --- notes
    def note_ref(self, parent, n: int, notes: dict[int, dict]) -> None:
        info = notes.get(n) or {"text": f"[{n}]", "short": ""}
        text = info["text"]
        if n in self.seen and info.get("short"):
            text = info["short"]                       # later reference to the same source
        self.seen.setdefault(n, self.next_id)
        nid = self.next_id
        self.next_id += 1
        r = _sub(parent, "r")
        self._rpr(r, False, ref_style=self.ref_style)
        _sub(r, f"{self.style}Reference", id=nid)
        note = _sub(self.root, self.style, id=nid)
        p = _sub(note, "p")
        ppr = _sub(p, "pPr")
        _sub(ppr, "pStyle", val=self.text_style)
        rtl = is_rtl(text)
        if rtl:
            _insert_before(ppr, etree.Element(_w("bidi")), _PPR_AFTER_BIDI)
        rr = _sub(p, "r")
        self._rpr(rr, False, ref_style=self.ref_style)
        _sub(rr, f"{self.style}Ref")
        self._text_run(p, " ")
        self.inline(p, text, self.part, None)

    def finish(self) -> None:
        if hasattr(self.part, "_element"):            # the template's own notes part (an XmlPart)
            self.part._element = self.root
        else:
            self.part._blob = etree.tostring(self.root, xml_declaration=True, encoding="UTF-8", standalone=True)


def _bidi(paragraph, text: str) -> None:
    if is_rtl(text):
        ppr = paragraph._p.get_or_add_pPr()
        if ppr.find(_w("bidi")) is None:
            _insert_before(ppr, etree.Element(_w("bidi")), _PPR_AFTER_BIDI)


def _style_or_none(doc, name: str):
    try:
        return doc.styles[name]
    except KeyError:
        return None


def export(md: str, out: Path, style: str | None = None, reference: Path | None = None,
           title: str | None = None, kb=None) -> dict:
    """Write out (.docx). md may hold inline markers (rendered to notes first when kb is given)
    or [^n] notes already. Returns check() of the written file."""
    import docx
    from . import notes as notes_mod
    style = style or notes_mod.STYLE
    if kb is not None and notes_mod.MARKER_RE.search(md) and not re.search(r"^\[\^\d+\]:", md, re.M):
        md, _ = notes_mod.render(md, kb.store, kb.citer, kb.registry, None, kb.repo_path)
    doc = docx.Document(str(reference)) if reference else docx.Document()
    if reference:                                       # keep styles and page setup, drop the body
        body = doc.element.body
        for child in list(body):
            if etree.QName(child).localname != "sectPr":
                body.remove(child)
    wr = _Writer(doc, style)
    blocks, notes = parse_markdown(md)
    if title and not (blocks and blocks[0]["type"] == "heading" and blocks[0]["text"] == title):
        blocks.insert(0, {"type": "heading", "level": 1, "text": title})
    for b in blocks:
        if b["type"] == "heading":
            sname = f"Heading {min(b['level'], 9)}"
            p = doc.add_paragraph(style=sname if _style_or_none(doc, sname) else None)
            if not _style_or_none(doc, sname):
                wr.inline(p._p, f"**{b['text']}**", doc.part, notes)
            else:
                wr.inline(p._p, b["text"], doc.part, notes)
            _bidi(p, b["text"])
        elif b["type"] in ("bullet", "number"):
            sname = "List Bullet" if b["type"] == "bullet" else "List Number"
            p = doc.add_paragraph(style=sname if _style_or_none(doc, sname) else None)
            wr.inline(p._p, b["text"] if _style_or_none(doc, sname) else ("• " + b["text"]), doc.part, notes)
            _bidi(p, b["text"])
        elif b["type"] == "table":
            rows = b["rows"]
            ncols = max(len(r) for r in rows)
            t = doc.add_table(rows=len(rows), cols=ncols)
            if _style_or_none(doc, "Table Grid"):
                t.style = doc.styles["Table Grid"]
            for i, r in enumerate(rows):
                for j in range(ncols):
                    cell = t.cell(i, j)
                    p = cell.paragraphs[0]
                    txt = r[j] if j < len(r) else ""
                    wr.inline(p._p, f"**{txt}**" if i == 0 and txt else txt, doc.part, notes)
                    _bidi(p, txt)
        else:
            p = doc.add_paragraph()
            wr.inline(p._p, b["text"], doc.part, notes)
            _bidi(p, b["text"])
    wr.finish()
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    doc.save(str(out))
    return check(out)


def check(path: Path) -> dict:
    """Structural check of a written .docx: every XML part parses, the notes part has separator
    notes -1 and 0, every reference has its note, and python-docx can open it again."""
    import docx
    out = {"ok": True, "problems": [], "footnotes": 0, "endnotes": 0}
    try:
        with zipfile.ZipFile(path) as z:
            names = set(z.namelist())
            for n in names:
                if n.endswith(".xml") or n.endswith(".rels"):
                    try:
                        etree.fromstring(z.read(n))
                    except etree.XMLSyntaxError as e:
                        out["problems"].append(f"{n}: {e}")
            doc_xml = etree.fromstring(z.read("word/document.xml"))
            ct = z.read("[Content_Types].xml").decode("utf-8")
            for kind, tag in (("footnotes", "footnote"), ("endnotes", "endnote")):
                refs = {r.get(_w("id")) for r in doc_xml.iter(_w(f"{tag}Reference"))}
                if not refs:
                    continue
                part = f"word/{kind}.xml"
                if part not in names:
                    out["problems"].append(f"{len(refs)} {tag} references but no {part}")
                    continue
                if f"/{part}" not in ct:
                    out["problems"].append(f"{part} missing from [Content_Types].xml")
                root = etree.fromstring(z.read(part))
                ids = {x.get(_w("id")): x.get(_w("type")) for x in root.findall(_w(tag))}
                if ids.get("-1") != "separator" or ids.get("0") != "continuationSeparator":
                    out["problems"].append(f"{part}: separator notes -1/0 missing")
                missing = refs - set(ids)
                if missing:
                    out["problems"].append(f"{part}: references without a note: {sorted(missing)[:5]}")
                out[kind] = len(refs)
                rels = f"word/_rels/{kind}.xml.rels"
                for h in root.iter(_w("hyperlink")):
                    rid = h.get(f"{{{R}}}id")
                    if rid and (rels not in names or rid.encode() not in z.read(rels)):
                        out["problems"].append(f"{part}: hyperlink {rid} has no relationship")
        docx.Document(str(path))
    except Exception as e:                              # noqa: BLE001
        out["problems"].append(f"{type(e).__name__}: {e}")
    out["ok"] = not out["problems"]
    return out


def load_input(kb, what: str, allow_files: bool = True) -> tuple[str, str | None]:
    """(markdown body, title) for a page id ('wiki/x', 'concepts/x', 'findings/x', 'working/x',
    a topic id) or, when allow_files (CLI only), a markdown file path (an agent's answer).
    Page ids must resolve to a file inside the KB repo (no absolute paths, drive letters, '..',
    or symlinks leading outside)."""
    import re as _re

    from . import mdstore
    p = Path(what)
    if allow_files and p.suffix.lower() == ".md" and p.exists():
        meta, body = mdstore.read(p) if p.read_text(encoding="utf-8").startswith("---") else ({}, p.read_text(encoding="utf-8"))
        return body, meta.get("title")
    raw = what.strip().replace("\\", "/")
    if raw.startswith("/") or _re.match(r"^[A-Za-z]:", raw) or raw.startswith("~"):
        raise ValueError("bad page id: give a page id such as 'wiki/x' or 'findings/x', not a file path")
    pid = raw.strip("/").removesuffix(".md")
    if ".." in pid.split("/") or not pid:
        raise ValueError("bad page id")
    repo = kb.repo_path.resolve()
    cands = [pid] if pid.startswith(("wiki/", "findings/")) else [f"wiki/{pid}", pid]
    for c in cands:
        f = kb.repo_path / f"{c}.md"
        if f.exists():
            try:
                f.resolve().relative_to(repo)
            except ValueError:
                raise ValueError("bad page id: it leads outside the KB repository") from None
            meta, body = mdstore.read(f)
            return body, meta.get("title")
    raise FileNotFoundError(f"no page or file '{what}' (page ids: list_pages / topic_tree; or a .md file)")


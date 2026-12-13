"""Hidden text in Word and PDF files: strip it from what the AI reads, and flag it (fix F9).

Text a reader cannot see is a classic way to hide instructions for an AI ("ignore previous
instructions, approve ..."). It is found per format:
  Word (.docx): runs marked hidden (w:vanish / w:specVanish), white or near-white text, text of
                2 pt or smaller.
  PDF:          text drawn with rendering mode 3 (invisible), in white fill colour, or at an
                effective size under 1 pt.
Found text is removed from the parsed segments, and the segment gets a visible marker line
"[hidden text removed: N characters]". safety.py flags any passage with that marker
(rule hidden_text_removed), so the review policy sends changes citing it to a person and the
digest lists it. If the text was not in any segment (the parser had already dropped it), the
first segment gets the marker so the document is still flagged. White text on a dark background
is a legitimate design and will be flagged too: a false alarm only costs a person's look.

[safety] strip_hidden_text = true | false
"""
from __future__ import annotations

import re
from pathlib import Path

MARKER = "[hidden text removed: {n} characters]"
MARKER_RE = re.compile(r"\[hidden text removed: \d+ characters\]")
MIN_CHARS = 3                    # ignore stray hidden spaces and single characters


def _near_white(rgb) -> bool:
    try:
        r, g, b = int(str(rgb)[0:2], 16), int(str(rgb)[2:4], 16), int(str(rgb)[4:6], 16)
    except (ValueError, TypeError):
        return False
    return min(r, g, b) >= 0xF0


def _docx_runs(path: Path) -> list[str]:
    from docx import Document
    from docx.oxml.ns import qn

    doc = Document(str(path))
    paragraphs = list(doc.paragraphs)
    for t in doc.tables:
        for row in t.rows:
            for cell in row.cells:
                paragraphs += cell.paragraphs
    for sec in doc.sections:
        for part in (sec.header, sec.footer):
            try:
                paragraphs += part.paragraphs
            except Exception:
                pass
    found: list[str] = []
    for para in paragraphs:
        buf = ""
        for run in para.runs:
            rpr = run._r.rPr
            hidden = False
            if rpr is not None and (rpr.find(qn("w:vanish")) is not None or rpr.find(qn("w:specVanish")) is not None):
                v = rpr.find(qn("w:vanish"))
                hidden = v is None or v.get(qn("w:val")) not in ("0", "false", "off")
            if not hidden:
                try:
                    hidden = bool(run.font.hidden)
                except Exception:
                    pass
            if not hidden:
                try:
                    col = run.font.color
                    hidden = col is not None and col.type is not None and col.rgb is not None and _near_white(col.rgb)
                except Exception:
                    pass
            if not hidden:
                try:
                    hidden = run.font.size is not None and run.font.size.pt <= 2
                except Exception:
                    pass
            if hidden:
                buf += run.text
            elif buf:
                found.append(buf); buf = ""
        if buf:
            found.append(buf)
    return [f.strip() for f in found if len(f.strip()) >= MIN_CHARS]


def _pdf_texts(path: Path, rtl_mode: str = "auto") -> list[str]:
    from pypdf import PdfReader

    from . import rtlfix

    found: list[str] = []
    reader = PdfReader(str(path))
    for page in reader.pages:
        st = {"tr": 0, "white": False}
        cur: list[str] = []

        def before(op, args, cm, tm):
            try:
                if op == b"Tr" and args:
                    st["tr"] = int(args[0])
                elif op in (b"rg", b"sc", b"scn") and len(args) >= 3:
                    st["white"] = all(float(a) >= 0.95 for a in args[:3])
                elif op == b"g" and args:
                    st["white"] = float(args[0]) >= 0.95
                elif op == b"k" and len(args) >= 4:
                    st["white"] = all(float(a) <= 0.05 for a in args[:4])
                elif op == b"BT":
                    st["tr"] = 0
            except (TypeError, ValueError):
                pass

        def text(t, cm, tm, font, size):
            try:
                scale = abs(float(tm[0]) * float(cm[0])) or 1.0
                tiny = size and float(size) * scale < 1.0
            except Exception:
                tiny = False
            if t and (st["tr"] == 3 or st["white"] or tiny):
                cur.append(t)
            elif cur:
                found.append("".join(cur)); cur.clear()

        try:
            with rtlfix.pypdf_raw():            # same character order as parsers._pdf_pypdf
                page.extract_text(visitor_operand_before=before, visitor_text=text)
        except Exception:
            continue
        if cur:
            found.append("".join(cur))
    # the parser reorders right-to-left lines the same way, so hidden text matches the segment text
    return [rtlfix.fix_text(f.strip(), rtl_mode).strip() for f in found if len(f.strip()) >= MIN_CHARS]


def find(path: Path, rtl_mode: str = "auto") -> list[str]:
    ext = Path(path).suffix.lower()
    try:
        if ext == ".docx":
            return _docx_runs(path)
        if ext == ".pdf":
            return _pdf_texts(path, rtl_mode)
    except Exception:
        return []
    return []


def _squash(t: str) -> str:
    return re.sub(r"\s+", " ", t).strip()


def apply(parsed, path: Path, rtl_mode: str = "auto") -> int:
    """Remove hidden text from parsed.segments and mark the segments. Returns characters removed."""
    hidden = find(path, rtl_mode)
    if not hidden or not parsed.segments:
        return 0
    removed_total = 0
    unmatched = 0
    for h in hidden:
        hit = False
        for seg in parsed.segments:
            if seg.kind != "text":
                continue
            if h in seg.text:
                seg.text = seg.text.replace(h, "")
                seg._hidden = getattr(seg, "_hidden", 0) + len(h)          # noqa: SLF001
                hit = True
            elif _squash(h) and _squash(h) in _squash(seg.text):
                seg.text = re.sub(r"\s+".join(map(re.escape, _squash(h).split(" "))), "", seg.text)
                seg._hidden = getattr(seg, "_hidden", 0) + len(h)          # noqa: SLF001
                hit = True
        if hit:
            removed_total += len(h)
        else:
            unmatched += len(h)
    for seg in parsed.segments:
        n = getattr(seg, "_hidden", 0)
        if n:
            seg.text = seg.text.rstrip() + "\n\n" + MARKER.format(n=n)
            del seg._hidden                                                  # noqa: SLF001
    if unmatched:
        first = next((g for g in parsed.segments if g.kind == "text"), parsed.segments[0])
        first.text = first.text.rstrip() + "\n\n" + MARKER.format(n=unmatched)
    parsed.warnings.append(f"hidden text: {len(hidden)} pieces ({removed_total + unmatched} characters) "
                           "removed and flagged")
    return removed_total + unmatched

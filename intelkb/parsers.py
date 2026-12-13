"""Turn any supported file into text segments with a citation locator.

Routing (OCR / vision only where needed):
  .docx       MarkItDown, split by headings   + embedded images  locator: section (+ image)
  .pptx       MarkItDown, split by slide      + pictures         locator: slide (+ image)
  .xlsx       table walker (openpyxl): table regions, merged and
              multi-row headers, row text                        locator: sheet + table (+ rows)
  .xls/.csv   MarkItDown, split by sheet                         locator: sheet
  .html/.htm  MarkItDown, split by headings                      locator: section
  .md/.txt    as is, split by headings                           locator: section
  .pdf        Docling (headings, tables) when installed and its
              models are in the bundle, else text layer per page;
              pages without a text layer -> OCR                  locator: page (+ section path)
  images      OCR / vision                                       locator: page
Segment.kind: text | ocr | vision. 'vision' = a model's description of an image:
stored and searchable, labelled, and never accepted as a verbatim quote.
"""
from __future__ import annotations

import io
import re
from dataclasses import dataclass, field
from pathlib import Path

from .config import Settings

IMAGE_EXT = {".png", ".jpg", ".jpeg", ".tif", ".tiff", ".bmp", ".gif", ".webp"}
SUPPORTED = {".docx", ".pptx", ".xlsx", ".xls", ".csv", ".html", ".htm", ".md", ".txt", ".pdf"} | IMAGE_EXT


@dataclass
class Segment:
    text: str
    locator: dict = field(default_factory=dict)
    kind: str = "text"   # text | ocr | vision


@dataclass
class Parsed:
    segments: list[Segment]
    parser: str
    ocr_pages: int = 0
    images: int = 0
    warnings: list[str] = field(default_factory=list)

    @property
    def text(self) -> str:
        return "\n\n".join(s.text for s in self.segments)


# ---------------------------------------------------------------- helpers
def _markitdown(path: Path) -> str:
    from markitdown import MarkItDown

    return MarkItDown(enable_plugins=False).convert(str(path)).text_content or ""


def split_by_headings(md: str) -> list[Segment]:
    segs: list[Segment] = []
    path: list[str] = []
    buf: list[str] = []

    def flush():
        txt = "\n".join(buf).strip()
        if txt:
            segs.append(Segment(txt, {"section": " > ".join(path)} if path else {}))
        buf.clear()

    for line in md.splitlines():
        m = re.match(r"^(#{1,6})\s+(.*)", line)
        if m:
            flush()
            level = len(m.group(1))
            path[:] = path[: level - 1] + [m.group(2).strip()]
        buf.append(line)
    flush()
    return segs or ([Segment(md.strip(), {})] if md.strip() else [])


def _strip_md_images(text: str) -> str:
    return re.sub(r"!\[([^\]]*)\]\([^)]*\)", lambda m: m.group(1), text)


def _split_slides(md: str) -> list[Segment]:
    parts = re.split(r"<!--\s*Slide number:\s*(\d+)\s*-->", md)
    if len(parts) < 3:
        return split_by_headings(md)
    segs = []
    for i in range(1, len(parts), 2):
        txt = _strip_md_images(parts[i + 1]).strip()
        if txt:
            segs.append(Segment(txt, {"slide": int(parts[i])}))
    return segs


def _split_sheets(md: str) -> list[Segment]:
    parts = re.split(r"^##\s+(.+)$", md, flags=re.M)
    if len(parts) < 3:
        return [Segment(md.strip(), {})] if md.strip() else []
    return [Segment(parts[i + 1].strip(), {"sheet": parts[i].strip()})
            for i in range(1, len(parts), 2) if parts[i + 1].strip()]


def _big_enough(data: bytes, s: Settings) -> bool:
    try:
        from PIL import Image

        w, h = Image.open(io.BytesIO(data)).size
        return min(w, h) >= s.get("vision.min_image_px", 160)
    except Exception:
        return len(data) > 8000


def _image_segments(s: Settings, data: bytes, mime: str, locator: dict, warns: list[str]) -> list[Segment]:
    from .ocr import OCRUnavailable, describe_image

    try:
        text, desc = describe_image(s, data, mime)
    except OCRUnavailable:
        return []
    except Exception as e:
        warns.append(f"image {locator}: vision/OCR failed: {e}")
        return []
    from . import rtlfix

    out = []
    text = rtlfix.fix_text(text or "", rtlfix.mode_of(s))
    if text.strip():
        out.append(Segment(text.strip(), dict(locator), "ocr"))
    if desc.strip():
        out.append(Segment(desc.strip(), dict(locator), "vision"))
    return out


# ---------------------------------------------------------------- per format
def _docx_images(path: Path, s: Settings, warns: list[str]) -> list[Segment]:
    if s.get("vision.mode", "off") == "off":
        return []
    from docx import Document

    doc = Document(str(path))
    rels = doc.part.rels
    heads: list[str] = []
    out: list[Segment] = []
    n = 0
    for p in doc.paragraphs:
        style = (p.style.name or "") if p.style is not None else ""
        m = re.match(r"Heading (\d)", style)
        if m and p.text.strip():
            lvl = int(m.group(1))
            heads[:] = heads[: lvl - 1] + [p.text.strip()]
        for blip in p._p.xpath(".//a:blip"):
            rid = blip.get("{http://schemas.openxmlformats.org/officeDocument/2006/relationships}embed")
            part = rels[rid].target_part if rid in rels else None
            if part is None or not _big_enough(part.blob, s):
                continue
            n += 1
            if n > s.get("vision.max_images_per_doc", 40):
                return out
            loc = {"section": " > ".join(heads)} if heads else {}
            loc["image"] = n
            out += _image_segments(s, part.blob, part.content_type, loc, warns)
    return out


def _pptx_images(path: Path, s: Settings, warns: list[str]) -> list[Segment]:
    if s.get("vision.mode", "off") == "off":
        return []
    from pptx import Presentation
    from pptx.enum.shapes import MSO_SHAPE_TYPE

    out: list[Segment] = []
    total = 0
    for si, slide in enumerate(Presentation(str(path)).slides, start=1):
        k = 0
        for shape in slide.shapes:
            if shape.shape_type != MSO_SHAPE_TYPE.PICTURE:
                continue
            blob = shape.image.blob
            if not _big_enough(blob, s):
                continue
            k += 1
            total += 1
            if total > s.get("vision.max_images_per_doc", 40):
                return out
            out += _image_segments(s, blob, shape.image.content_type, {"slide": si, "image": k}, warns)
    return out


def docling_status(s: Settings) -> tuple[bool, str]:
    """(usable, reason) for the Docling PDF parser: importable and its models in the bundle."""
    if s.get("parsers.pdf", "docling") != "docling":
        return False, "[parsers] pdf = pypdf"
    try:
        import docling  # noqa: F401
    except Exception as e:
        return False, f"docling not installed ({type(e).__name__})"
    if s.get("parsers.docling_artifacts"):
        art = s.resolve(s.get("parsers.docling_artifacts"))
    else:
        from . import models as _models
        art = _models.folder(s, "docling")
    if not Path(art).is_dir() or not any(Path(art).iterdir()):
        return False, f"Docling models missing in {art}"
    return True, str(art)


def _pdf(path: Path, s: Settings) -> Parsed:
    ok, why = docling_status(s)
    if ok:
        try:
            return _pdf_docling(path, s, Path(why))
        except Exception as e:                       # fall back, keep going, say why
            res = _pdf_pypdf(path, s)
            res.warnings.insert(0, f"Docling failed ({type(e).__name__}: {str(e)[:120]}); used the text layer")
            return res
    return _pdf_pypdf(path, s)


def _table_text(rows: list[list[str]], header: list[str], title: str) -> str:
    """Markdown table + one-line description + one line per row ('RowLabel: Col = Val; ...')."""
    def esc(x):
        return str(x if x is not None else "").replace("|", "\\|").replace("\n", " ").strip()
    w = max([len(header)] + [len(r) for r in rows]) if (rows or header) else 0
    head = [esc(h) or f"col{i + 1}" for i, h in enumerate((header + [""] * w)[:w])]
    md = ["| " + " | ".join(head) + " |", "| " + " | ".join("---" for _ in head) + " |"]
    lines = []
    for r in rows:
        r = [esc(x) for x in (r + [""] * w)[:w]]
        md.append("| " + " | ".join(r) + " |")
        label = r[0] if r and r[0] else ""
        pairs = [f"{head[i]} = {r[i]}" for i in range(1 if label else 0, w) if r[i]]
        if pairs:
            lines.append(f"{title} > {label or 'row'}: " + "; ".join(pairs))
    desc = f"Table {title}: {len(rows)} rows, columns: {', '.join(h for h in head if h)}."
    return "\n".join([desc, "", *md, "", *lines]).strip()


def _pdf_docling(path: Path, s: Settings, artifacts: Path) -> Parsed:
    """Docling on CPU without OCR (tables: TableFormer FAST). Text grouped per page and heading path;
    each table its own segment (markdown + description + row text). Pages Docling finds no text on
    go to the OCR API, as with the text-layer parser; pictures to the vision API when it is on."""
    conv = docling_converter(artifacts, int(s.get("limits.cpu_threads", 2)))
    doc = conv.convert(str(path)).document
    return Parsed(*_docling_segments(doc, path, s))


def docling_converter(artifacts: Path, threads: int = 2):
    """The Docling converter intel-kb uses: CPU, no OCR, TableFormer FAST, models from `artifacts`.
    Also used by the build's offline model check (initialize_pipeline loads the models)."""
    from docling.datamodel.base_models import InputFormat
    from docling.datamodel.pipeline_options import PdfPipelineOptions
    from docling.document_converter import DocumentConverter, PdfFormatOption

    opts = PdfPipelineOptions(artifacts_path=str(artifacts))
    opts.do_ocr = False
    opts.do_table_structure = True
    try:
        from docling.datamodel.pipeline_options import TableFormerMode
        opts.table_structure_options.mode = TableFormerMode.FAST
    except Exception:
        pass
    try:
        from docling.datamodel.accelerator_options import AcceleratorDevice, AcceleratorOptions
        opts.accelerator_options = AcceleratorOptions(num_threads=int(threads), device=AcceleratorDevice.CPU)
    except Exception:
        pass
    return DocumentConverter(format_options={InputFormat.PDF: PdfFormatOption(pipeline_options=opts)})


def _docling_segments(doc, path: Path, s: Settings) -> tuple:
    """Docling document -> (segments, parser, ocr_pages, images, warnings). Split out for tests."""
    from . import rtlfix

    rtl = rtlfix.mode_of(s)
    heads: list[str] = []
    segs: list[Segment] = []
    buf: list[str] = []
    cur: tuple[int, str] | None = None
    seen_pages: dict[int, int] = {}
    ntab = 0

    def flush():
        if buf and cur:
            loc = {"page": cur[0]}
            if cur[1]:
                loc["section"] = cur[1]
            segs.append(Segment("\n".join(buf).strip(), loc))
            seen_pages[cur[0]] = seen_pages.get(cur[0], 0) + len("".join(buf))
        buf.clear()

    for item, _level in doc.iterate_items():
        label = str(getattr(getattr(item, "label", ""), "value", getattr(item, "label", ""))).lower()
        prov = (getattr(item, "prov", None) or [None])[0]
        page = int(getattr(prov, "page_no", 0) or 0) or (cur[0] if cur else 1)
        if label in ("page_header", "page_footer"):
            continue
        if label in ("section_header", "title"):
            text = rtlfix.fix_text((getattr(item, "text", "") or "").strip(), rtl)
            if text:
                lvl = int(getattr(item, "level", 1) or 1) if label == "section_header" else 0
                flush()
                heads[:] = heads[: max(0, lvl)] + [text]
                cur = (page, " > ".join(heads))
                buf.append(("#" * max(1, lvl + 1)) + " " + text)
            continue
        if label == "table":
            flush()
            ntab += 1
            try:
                df = item.export_to_dataframe(doc) if "doc" in item.export_to_dataframe.__code__.co_varnames \
                    else item.export_to_dataframe()
                header = [str(c) for c in df.columns]
                header = [rtlfix.fix_text(h, rtl) for h in header]
                rows = [[rtlfix.fix_text("" if v is None else str(v), rtl) for v in r]
                        for r in df.itertuples(index=False)]
                text = _table_text(rows, header, f"{path.stem} table {ntab}")
            except Exception:
                text = rtlfix.fix_text(item.export_to_markdown(doc) if hasattr(item, "export_to_markdown") else "", rtl)
            if text.strip():
                loc = {"page": page}
                if heads:
                    loc["section"] = " > ".join(heads)
                segs.append(Segment(text.strip(), loc))
                seen_pages[page] = seen_pages.get(page, 0) + len(text)
            cur = (page, " > ".join(heads))
            continue
        text = rtlfix.fix_text((getattr(item, "text", "") or "").strip(), rtl)
        if not text:
            continue
        key = (page, " > ".join(heads))
        if cur != key:
            flush()
            cur = key
        buf.append(("- " + text) if label == "list_item" else text)
    flush()
    # pages without text (scans) -> OCR API; pictures -> vision API (same rules as the text-layer parser)
    warns: list[str] = []
    ocr_count, imgs = 0, 0
    n_pages = len(getattr(doc, "pages", {}) or {}) or (max(seen_pages) if seen_pages else 0)
    min_chars = s.get("ocr.min_chars_per_page", 40)
    from .ocr import OCRUnavailable, ocr_pdf_page
    for i in range(1, n_pages + 1):
        if seen_pages.get(i, 0) >= min_chars:
            continue
        try:
            txt = rtlfix.fix_text(ocr_pdf_page(s, path, i - 1), rtl)
            if txt.strip():
                segs.append(Segment(txt.strip(), {"page": i}, "ocr")); ocr_count += 1
        except OCRUnavailable as e:
            warns.append(f"page {i}: no text layer and {e}")
        except Exception as e:
            warns.append(f"page {i}: OCR failed: {e}")
    if s.get("vision.mode", "off") == "api":
        try:
            from pypdf import PdfReader
            for i, page in enumerate(PdfReader(str(path)).pages, start=1):
                for k, im in enumerate(page.images, start=1):
                    if imgs >= s.get("vision.max_images_per_doc", 40) or not _big_enough(im.data, s):
                        continue
                    imgs += 1
                    segs += _image_segments(s, im.data, "image/png", {"page": i, "image": k}, warns)
        except Exception as e:
            warns.append(f"image extraction failed: {e}")
    segs.sort(key=lambda g: (g.locator.get("page", 0), "image" in g.locator))
    return segs, "docling-pdf", ocr_count, imgs, warns


def _pdf_pypdf(path: Path, s: Settings) -> Parsed:
    from pypdf import PdfReader

    from . import rtlfix
    from .ocr import OCRUnavailable, ocr_pdf_page

    reader = PdfReader(str(path))
    min_chars = s.get("ocr.min_chars_per_page", 40)
    rtl = rtlfix.mode_of(s)
    segs, ocr_count, warns, imgs = [], 0, [], 0
    for i, page in enumerate(reader.pages):
        try:
            with rtlfix.pypdf_raw():            # characters as stored; we reorder right-to-left lines below
                txt = page.extract_text() or ""
        except Exception:
            txt = ""
        txt = rtlfix.fix_text(txt, rtl)
        kind = "text"
        if len(txt.strip()) < min_chars:
            try:
                txt, kind = rtlfix.fix_text(ocr_pdf_page(s, path, i), rtl), "ocr"
                ocr_count += 1
            except OCRUnavailable as e:
                warns.append(f"page {i + 1}: no text layer and {e}")
            except Exception as e:
                warns.append(f"page {i + 1}: OCR failed: {e}")
        elif s.get("vision.mode", "off") == "api":
            try:
                for k, im in enumerate(page.images, start=1):
                    if imgs >= s.get("vision.max_images_per_doc", 40) or not _big_enough(im.data, s):
                        continue
                    imgs += 1
                    segs += _image_segments(s, im.data, "image/png", {"page": i + 1, "image": k}, warns)
            except Exception as e:
                warns.append(f"page {i + 1}: image extraction failed: {e}")
        if txt.strip():
            segs.append(Segment(txt.strip(), {"page": i + 1}, kind))
    segs.sort(key=lambda g: (g.locator.get("page", 0), "image" in g.locator))
    return Parsed(segs, "pdf", ocr_count, imgs, warns)


def _image(path: Path, s: Settings) -> Parsed:
    from .ocr import ocr_file

    warns: list[str] = []
    segs: list[Segment] = []
    if s.get("ocr.mode") == "http":
        from . import rtlfix
        rtl = rtlfix.mode_of(s)
        pages = [rtlfix.fix_text(t or "", rtl) for t in ocr_file(s, path.read_bytes(), path.name)]
        segs = [Segment(t.strip(), {"page": i + 1}, "ocr") for i, t in enumerate(pages) if t.strip()]
    if s.get("vision.mode") == "api":
        mime = "image/jpeg" if path.suffix.lower() in {".jpg", ".jpeg"} else "image/png"
        segs += [g for g in _image_segments(s, path.read_bytes(), mime, {"page": 1, "image": 1}, warns)
                 if g.kind == "vision"]
    return Parsed(segs, "image", len(segs), 1, warns)


def needs_ocr(path: Path, s: Settings) -> bool:
    ext = path.suffix.lower()
    if ext in IMAGE_EXT:
        return True
    if ext != ".pdf":
        return False
    from pypdf import PdfReader

    try:
        r = PdfReader(str(path))
        sample = r.pages[: min(3, len(r.pages))]
        return all(len((p.extract_text() or "").strip()) < s.get("ocr.min_chars_per_page", 40) for p in sample)
    except Exception:
        return True


def parse(path: Path, s: Settings) -> Parsed:
    path = Path(path)
    ext = path.suffix.lower()
    if ext == ".pdf":
        return _pdf(path, s)
    if ext in IMAGE_EXT:
        return _image(path, s)
    if ext in {".md", ".txt"}:
        return Parsed(split_by_headings(path.read_text(encoding="utf-8", errors="replace")), "text")
    if ext not in SUPPORTED:
        raise ValueError(f"Unsupported file type: {ext}")
    if ext == ".xlsx" and s.get("parsers.excel", "walker") == "walker":
        try:
            return Parsed(xlsx_tables(path), "xlsx-walker")
        except Exception as e:
            res = Parsed(_split_sheets(_markitdown(path)), "markitdown-table")
            res.warnings.append(f"Excel walker failed ({type(e).__name__}: {str(e)[:120]}); used MarkItDown")
            return res
    md = _markitdown(path)
    warns: list[str] = []
    if ext == ".pptx":
        segs = _split_slides(md)
        imgs = _pptx_images(path, s, warns)
        segs = sorted(segs + imgs, key=lambda g: (g.locator.get("slide", 0), "image" in g.locator))
        n = len({(g.locator.get("slide"), g.locator.get("image")) for g in imgs})
        return Parsed(segs, "markitdown-pptx", 0, n, warns)
    if ext in {".xlsx", ".xls", ".csv"}:
        return Parsed(_split_sheets(md), "markitdown-table")
    segs = split_by_headings(_strip_md_images(md))
    if ext == ".docx":
        imgs = _docx_images(path, s, warns)
        return Parsed(segs + imgs, "markitdown-docx", 0, len({g.locator.get("image") for g in imgs}), warns)
    return Parsed(segs, f"markitdown-{ext[1:]}", 0, 0, warns)


def parse_html(html: str) -> list[Segment]:
    """Confluence storage/view HTML -> heading-split segments."""
    from markitdown import MarkItDown, StreamInfo

    res = MarkItDown(enable_plugins=False).convert_stream(
        io.BytesIO(html.encode("utf-8")), stream_info=StreamInfo(extension=".html", mimetype="text/html"))
    return split_by_headings(_strip_md_images(res.text_content or ""))


# ---------------------------------------------------------------- Excel table walker
def _cell_str(v) -> str:
    if v is None:
        return ""
    if hasattr(v, "isoformat"):
        return v.isoformat()[:10] if getattr(v, "hour", 0) == 0 and getattr(v, "minute", 0) == 0 else v.isoformat()
    if isinstance(v, float) and v.is_integer():
        return str(int(v))
    return str(v).strip()


def _sheet_grid(ws) -> list[list[str]]:
    """Cell values as strings, merged ranges filled with their top-left value."""
    grid = [[_cell_str(c) for c in row] for row in ws.iter_rows(values_only=True)]
    for rng in list(getattr(ws, "merged_cells", None) and ws.merged_cells.ranges or []):
        r0, c0, r1, c1 = rng.min_row - 1, rng.min_col - 1, rng.max_row - 1, rng.max_col - 1
        if r0 >= len(grid):
            continue
        val = grid[r0][c0] if c0 < len(grid[r0]) else ""
        for r in range(r0, min(r1, len(grid) - 1) + 1):
            row = grid[r]
            row.extend([""] * (c1 + 1 - len(row)))
            for c in range(c0, c1 + 1):
                if not row[c]:
                    row[c] = val
    return grid


def _blocks(grid: list[list[str]]) -> list[tuple[int, int]]:
    """Table regions: runs of non-empty rows separated by at least one empty row."""
    out, start = [], None
    for i, row in enumerate(grid + [[]]):
        empty = not any(x for x in row)
        if not empty and start is None:
            start = i
        elif empty and start is not None:
            out.append((start, i - 1)); start = None
    return out


def _is_header_row(row: list[str]) -> bool:
    vals = [x for x in row if x]
    return bool(vals) and sum(1 for x in vals if not re.fullmatch(r"[-+]?[\d.,%/ :]+", x)) >= max(1, len(vals) * 0.7)


def xlsx_tables(path: Path) -> list[Segment]:
    """One segment per table region: description + markdown table + row text. Merged cells are
    filled; a second header row (e.g. under a merged group heading) is joined as 'Group / Column'."""
    from openpyxl import load_workbook

    wb = load_workbook(str(path), data_only=True, read_only=False)
    segs: list[Segment] = []
    for ws in wb.worksheets:
        grid = _sheet_grid(ws)
        for k, (r0, r1) in enumerate(_blocks(grid), start=1):
            rows = grid[r0: r1 + 1]
            used = [i for i in range(max(len(r) for r in rows)) if any(i < len(r) and r[i] for r in rows)]
            if not used:
                continue
            c0, c1 = used[0], used[-1]
            rows = [(r + [""] * (c1 + 1))[c0: c1 + 1] for r in rows]
            header, body, first_row = [], rows, r0 + 1
            if len(rows) > 1 and _is_header_row(rows[0]):
                header, body, first_row = rows[0], rows[1:], r0 + 2
                if len(body) > 1 and len(set(x for x in header if x)) < len([x for x in header if x]):
                    # repeated values = a merged group heading: the next row holds the column names
                    header = [f"{a} / {b}" if a and b and a != b else (b or a) for a, b in zip(header, body[0])]
                    body, first_row = body[1:], first_row + 1
            if not body:
                body, header = rows, []
            title = f"{ws.title} table {k}"
            text = _table_text(body, header, title)
            loc = {"sheet": ws.title, "table": k, "rows": f"{first_row}-{r1 + 1}"}
            segs.append(Segment(text, loc))
    return segs

"""Right-to-left text from PDFs: lines come back in logical order whether the PDF stores them in
logical or visual order (intelkb/rtlfix.py, used by parsers and hidden-text stripping)."""
from __future__ import annotations

from pathlib import Path

import pytest

from intelkb import config, rtlfix

# logical text -> the same line in visual (drawn left-to-right) order, as PDF producers store it.
# Visual forms are fixed strings (computed once with the Unicode bidi algorithm), so the tests do not
# depend on the code under test.
CASES = [
    ("מערכת הכספים שייכת ליחידה 8200 מאז 2024.", ".2024 זאמ 8200 הדיחיל תכייש םיפסכה תכרעמ"),
    ("הקוד (PG-2) שייך למערכת התשלומים.", ".םימולשתה תכרעמל ךייש (PG-2) דוקה"),
    ('צה"ל הודיע על 3 מערכות חדשות.', '.תושדח תוכרעמ 3 לע עידוה ל"הצ'),
    ("النظام يتبع وزارة المالية منذ 2023.", ".2023 ذنم ةيلاملا ةرازو عبتي ماظنلا"),
    ("سامانه متعلق به وزارت دفاع است.", ".تسا عافد ترازو هب قلعتم هناماس"),
    ("Core Banking depends on מערכת התשלומים (PG-2) today.",
     "Core Banking depends on םימולשתה תכרעמ (PG-2) today."),
    ("مركز البيانات (DC-7) تابع لشركة النور.", ".رونلا ةكرشل عبات (DC-7) تانايبلا زكرم"),
]


@pytest.mark.parametrize("logical,visual", CASES)
def test_fix_line_visual_to_logical(logical, visual):
    assert rtlfix.fix_line(visual) == logical


@pytest.mark.parametrize("logical,visual", CASES)
def test_fix_line_keeps_logical(logical, visual):
    assert rtlfix.fix_line(logical) == logical


def test_modes_and_plain_text():
    vis = CASES[0][1]
    assert rtlfix.fix_line(vis, "off") == vis
    assert rtlfix.fix_line(vis, "force") == CASES[0][0]
    assert rtlfix.fix_text("plain English line\nanother", "auto") == "plain English line\nanother"
    mixed = "\n".join([CASES[0][1], "English only", CASES[3][0]])
    assert rtlfix.fix_text(mixed) == "\n".join([CASES[0][0], "English only", CASES[3][0]])
    s = config.load(overrides={"parsers": {"rtl_fix": "force"}})
    assert rtlfix.mode_of(s) == "force"
    s = config.load(overrides={"parsers": {"rtl_fix": "nonsense"}})
    assert rtlfix.mode_of(s) == "auto"


def _font():
    pytest.importorskip("reportlab")
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    for cand in ("/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf", "C:/Windows/Fonts/arial.ttf",
                 "/Library/Fonts/Arial Unicode.ttf"):
        if Path(cand).exists():
            pdfmetrics.registerFont(TTFont("RtlTest", cand))
            return "RtlTest"
    pytest.skip("no font with Hebrew and Arabic glyphs")


def _write_pdf(path: Path, lines: list[str], hidden: str | None = None):
    from reportlab.pdfgen import canvas
    font = _font()
    c = canvas.Canvas(str(path))
    y = 800
    for ln in lines:
        c.setFont(font, 11)
        c.drawString(40, y, ln)
        y -= 20
    if hidden:
        t = c.beginText(40, y)
        t.setFont(font, 11)
        t.setTextRenderMode(3)                       # invisible text
        t.textLine(hidden)
        c.drawText(t)
    c.save()


@pytest.mark.parametrize("order", ["logical", "visual"])
def test_pdf_text_comes_back_in_logical_order(tmp_path, order):
    from intelkb import parsers
    f = tmp_path / f"{order}.pdf"
    _write_pdf(f, [lg if order == "logical" else vi for lg, vi in CASES])
    s = config.load(overrides={"parsers": {"pdf": "pypdf"}, "vision": {"mode": "off"},
                               "ocr": {"mode": "none", "min_chars_per_page": 5}})
    text = parsers.parse(f, s).text
    got = [ln for ln in text.splitlines() if ln.strip()]
    assert got == [lg for lg, _ in CASES]


def test_hidden_rtl_text_matches_after_reordering(tmp_path):
    """Invisible Hebrew text stored in visual order is found and removed from the reordered segment."""
    from intelkb import hidden, parsers
    f = tmp_path / "hidden.pdf"
    secret_logical = "מערכת הכספים שייכת ליחידה 9999 מאז 2020."
    secret_visual = ".2020 זאמ 9999 הדיחיל תכייש םיפסכה תכרעמ"
    _write_pdf(f, [CASES[0][1], CASES[3][1]], hidden=secret_visual)
    s = config.load(overrides={"parsers": {"pdf": "pypdf"}, "vision": {"mode": "off"},
                               "ocr": {"mode": "none", "min_chars_per_page": 5}})
    parsed = parsers.parse(f, s)
    assert secret_logical in parsed.text
    assert secret_logical in hidden.find(f)
    assert hidden.apply(parsed, f) > 0
    assert secret_logical not in parsed.text
    assert CASES[0][0] in parsed.text and CASES[3][0] in parsed.text


def test_docling_items_are_reordered():
    """Docling output goes through the same per-line fix (fake Docling document)."""
    from intelkb import parsers

    class Item:
        def __init__(self, label, text):
            self.label, self.text, self.prov = label, text, []

    class Doc:
        pages = {1: None}

        def iterate_items(self):
            yield Item("section_header", CASES[0][1]), 1
            yield Item("text", CASES[3][1]), 1
            yield Item("text", "English stays as it is, 2024."), 1

    s = config.load(overrides={"ocr": {"mode": "none", "min_chars_per_page": 0}, "vision": {"mode": "off"}})
    segs, *_ = parsers._docling_segments(Doc(), Path("x.pdf"), s)
    text = "\n".join(g.text for g in segs)
    assert CASES[0][0] in text and CASES[3][0] in text
    assert "English stays as it is, 2024." in text

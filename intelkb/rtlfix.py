"""Right-to-left text from PDFs and OCR: put lines back into logical (reading) order.

PDF producers store Hebrew, Arabic and Persian either in logical order or in visual order (left to
right as drawn). Text extractors return whatever is stored, and pypdf additionally reverses runs of
right-to-left characters, which is right for neither case on its own. Without a fix, quotes and
search fail on such PDFs.

This module:
- `pypdf_raw()`: a context in which pypdf returns the stored characters unchanged (its own RTL
  reordering switched off), so we start from what the file holds;
- `fix_text(text, mode)`: per line, decides whether a line with right-to-left letters reads in
  logical or visual order and converts visual lines to logical order.

Decision ("auto"): each line is scored for how natural it looks as logical text (Hebrew final letters
at word ends, frequent words and prefixes, the Arabic article at word starts, ta marbuta / alef
maqsura at word ends, frequent Persian words); the visual-to-logical conversion of the line is
scored the same way, and the better one wins (ties keep the line unchanged). "force" always
converts lines with right-to-left letters, "off" leaves text unchanged.

The reordering is a minimal, dependency-free version of the Unicode bidi algorithm for one line:
a line whose base direction is right-to-left is reversed, then runs of left-to-right characters
(Latin words, numbers such as 8200, 2024, PG-2) are put back in their own order, and mirrored
brackets are swapped; in a left-to-right line only the right-to-left runs are reversed in place.
"""
from __future__ import annotations

import re
import threading
from contextlib import contextmanager

RTL = "֐-ࣿיִ-﷿ﹰ-﻿"
_RTL_CH = re.compile(f"[{RTL}]")
_LTR_CH = re.compile(r"[A-Za-z0-9À-ɏ]")
# A left-to-right run inside a right-to-left line: starts and ends with a Latin letter or digit and
# contains no right-to-left letter (spaces and punctuation between them belong to the run).
_LTR_RUN = re.compile(rf"[A-Za-z0-9À-ɏ](?:[^{RTL}]*[A-Za-z0-9À-ɏ])?")
# A right-to-left run inside a left-to-right line: right-to-left letters and the neutrals between them.
_RTL_RUN = re.compile(rf"[{RTL}](?:[^A-Za-z0-9À-ɏ]*[{RTL}])?")
_MIRROR = str.maketrans("()[]{}<>«»", ")(][}{><»«")
_WORD = re.compile(rf"[{RTL}]+")

_HE_FINALS = set("ךםןףץ")
_HE_NONFINAL_END = set("כמנפצ")
_HE_COMMON = {"של", "את", "על", "עם", "הוא", "היא", "כי", "זה", "גם", "אם", "או", "מאז", "כל", "יש",
              "אין", "בין", "עד", "אחרי", "לפני", "הם", "הן", "אשר", "כמו", "היה", "היו", "לפי", "שלו"}
_AR_COMMON = {"في", "من", "على", "إلى", "الى", "عن", "مع", "هذا", "هذه", "التي", "الذي", "منذ", "كان",
              "بين", "بعد", "قبل", "أن", "ان", "هو", "هي"}
_FA_COMMON = {"است", "به", "از", "که", "را", "این", "با", "در", "برای", "های", "آن", "شد", "می", "تا",
              "هم", "یک", "بود", "شده"}
_COMMON = _HE_COMMON | _AR_COMMON | _FA_COMMON
_COMMON_REV = {w[::-1] for w in _COMMON} - _COMMON


def has_rtl(text: str) -> bool:
    return bool(_RTL_CH.search(text or ""))


def _word_score(w: str) -> float:
    s = 0.0
    if w in _COMMON:
        s += 2
    elif w in _COMMON_REV:
        s -= 2
    if len(w) >= 2:
        if w[-1] in _HE_FINALS:
            s += 1
        if any(c in _HE_FINALS for c in w[:-1]):
            s -= 1.5
        if w[-1] in _HE_NONFINAL_END and len(w) >= 3:
            s -= 0.5
        if w.startswith("ال") and len(w) >= 4:
            s += 1
        if w.endswith("لا") and len(w) >= 4:
            s -= 1
        if w[-1] in "ةى":
            s += 1
        if w[0] in "ةى":
            s -= 1.5
    return s


def score(line: str) -> float:
    """How much a line looks like right-to-left text in logical order (higher = more natural)."""
    return sum(_word_score(w) for w in _WORD.findall(line or ""))


def visual_to_logical(line: str) -> str:
    """One line in visual (left-to-right drawn) order -> logical order."""
    if not has_rtl(line):
        return line
    n_rtl = len(_RTL_CH.findall(line))
    n_ltr = len(re.findall(r"[A-Za-zÀ-ɏ]", line))
    lead = len(line) - len(line.lstrip())
    trail = len(line) - len(line.rstrip())
    core = line.strip()
    if n_rtl >= n_ltr:                       # right-to-left base direction
        rev = core[::-1].translate(_MIRROR)
        out = _LTR_RUN.sub(lambda m: m.group(0)[::-1].translate(_MIRROR), rev)
    else:                                    # left-to-right base: reverse the right-to-left runs in place
        out = _RTL_RUN.sub(lambda m: m.group(0)[::-1].translate(_MIRROR), core)
    return line[:lead] + out + (line[len(line) - trail:] if trail else "")


def fix_line(line: str, mode: str = "auto") -> str:
    if mode == "off" or not has_rtl(line):
        return line
    cand = visual_to_logical(line)
    if mode == "force":
        return cand
    if cand == line:
        return line
    return cand if score(cand) > score(line) else line


def fix_text(text: str, mode: str = "auto") -> str:
    """Apply fix_line to every line of a text (no-op when there is no right-to-left letter)."""
    if not text or mode == "off" or not has_rtl(text):
        return text
    return "\n".join(fix_line(l, mode) for l in text.split("\n"))


def mode_of(s) -> str:
    try:
        m = str(s.get("parsers.rtl_fix", "auto") or "auto").lower()
    except Exception:
        m = "auto"
    return m if m in ("auto", "off", "force") else "auto"


_LOCK = threading.RLock()


@contextmanager
def pypdf_raw():
    """pypdf returns characters as stored in the file (its own right-to-left reordering switched off).
    If this pypdf version is laid out differently, the context does nothing (fix_text still helps)."""
    with _LOCK:
        try:
            from pypdf import _text_extraction as te
        except Exception:
            yield False
            return
        saved = {}
        never = re.compile(r"(?!x)x")
        try:
            if hasattr(te, "RTL_CHARACTER_PATTERN"):
                saved["RTL_CHARACTER_PATTERN"] = te.RTL_CHARACTER_PATTERN
                te.RTL_CHARACTER_PATTERN = never
            if hasattr(te, "is_char_rtl"):
                saved["is_char_rtl"] = te.is_char_rtl
                te.is_char_rtl = lambda *a, **k: False
            yield bool(saved)
        finally:
            for k, v in saved.items():
                setattr(te, k, v)

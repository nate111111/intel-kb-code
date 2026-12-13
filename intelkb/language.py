"""Writing language of AI-written text: cards, wiki/concept pages, working wiki, eval answers.

[language]
output = "he"      # he | en | mixed | both
wiki   = "he"      # language of pages when output = "mixed" (cards follow each document)

  he     everything the AI writes is Hebrew
  en     everything the AI writes is English
  mixed  cards in the document's own language (Hebrew, Arabic, Persian or English, detected from
         its script); wiki, concept pages and findings in [language] wiki
  both   Hebrew and English versions, to compare: cards get *_en fields next to the Hebrew ones;
         pages are written twice: <page>.md (Hebrew) and <page>.en.md (English)

Quotes always stay in the original language; names, codes and ids are never translated.
The pilot profile sets output = "both" so the two can be compared on real material.

Why two files per page in "both" mode (not one file with two sections): each file has its own
numbered footnotes, its own right-to-left setting (dir: rtl) and its own search rows, renders
cleanly on the Git server and in Obsidian, and a reviewer sees each language's diff separately.
"""
from __future__ import annotations

import re
import unicodedata

MODES = ("he", "en", "mixed", "both")
NAMES = {"he": "Hebrew", "en": "English", "ar": "Arabic", "fa": "Persian"}
RTL = {"he", "ar", "fa"}

OUTPUT = "he"
WIKI = "he"

_PERSIAN_ONLY = set("پچژگکی")          # letters Persian uses and Arabic does not (plus Persian kaf/yeh)


def configure(settings) -> None:
    """[language] output / wiki. $INTELKB_LANGUAGE overrides output (quick switch for a test run)."""
    global OUTPUT, WIKI
    import os
    o = str(os.environ.get("INTELKB_LANGUAGE") or settings.get("language.output", "he") or "he").lower()
    OUTPUT = o if o in MODES else "he"
    w = str(settings.get("language.wiki", "he") or "he").lower()
    WIKI = w if w in ("he", "en") else "he"


def detect(text: str) -> str:
    """'he' | 'ar' | 'fa' | 'en' by script share of the letters (cheap, deterministic)."""
    he = ar = lat = fa = 0
    for ch in str(text or "")[:20000]:
        o = ord(ch)
        if 0x0590 <= o <= 0x05FF:
            he += 1
        elif 0x0600 <= o <= 0x06FF or 0x0750 <= o <= 0x077F or 0xFB50 <= o <= 0xFEFF:
            ar += 1
            if ch in _PERSIAN_ONLY:
                fa += 1
        elif ch.isalpha() and unicodedata.category(ch).startswith("L"):
            lat += 1
    if he >= max(ar, lat) and he:
        return "he"
    if ar >= lat and ar:
        return "fa" if fa >= max(3, ar * 0.02) else "ar"
    return "en"


def is_rtl(text_or_lang: str) -> bool:
    v = str(text_or_lang or "")
    return v in RTL if v in NAMES else detect(v) in RTL


def card_langs(doc_text: str = "") -> list[str]:
    """Languages a document card is written in: first = main fields, rest = *_<lang> fields."""
    if OUTPUT == "both":
        return ["he", "en"]
    if OUTPUT == "mixed":
        return [detect(doc_text)]
    return [OUTPUT]


def page_langs() -> list[str]:
    """Languages pages are written in: first = <page>.md, the rest = <page>.<lang>.md."""
    if OUTPUT == "both":
        return ["he", "en"]
    if OUTPUT == "mixed":
        return [WIKI]
    return [OUTPUT]


def primary() -> str:
    return page_langs()[0]


def instruction(lang: str) -> str:
    """The language rule appended to a writing prompt."""
    name = NAMES.get(lang, "English")
    return (f"OUTPUT LANGUAGE: {name}. Write every sentence, heading, summary, key point and question in {name}. "
            "Keep quotes exactly as they appear in the source, in their original language; never translate quotes. "
            "Keep names of people, organisations and systems, codes, numbers and ids unchanged.")


def card_instruction(langs: list[str]) -> str:
    """Card prompt rule: main fields in langs[0]; for each extra language, add the same fields with a suffix."""
    rule = instruction(langs[0])
    for extra in langs[1:]:
        n = NAMES.get(extra, extra)
        rule += (f"\nALSO give an {n} version of the prose fields as summary_{extra}, key_points_{extra} and "
                 f"questions_answered_{extra} (same meaning, written in {n}).")
    return rule


def page_suffix(lang: str) -> str:
    """'' for the primary language, '.en' etc. for the others (file name: <page><suffix>.md)."""
    return "" if lang == primary() else f".{lang}"


def page_meta(lang: str) -> dict:
    """Front matter for a page written in lang (right-to-left pages get dir: rtl)."""
    m = {"lang": lang}
    if lang in RTL:
        m["dir"] = "rtl"
    return m


def query_lang(q: str) -> str:
    return detect(q)


_SPLIT = re.compile(r"^(.*?)(\.(he|en|ar|fa))?$")


def split_page_id(pid: str) -> tuple[str, str | None]:
    """'payments.en' -> ('payments', 'en'); 'payments' -> ('payments', None)."""
    m = _SPLIT.match(pid)
    return (m.group(1), m.group(3)) if m else (pid, None)


# --- labels for the few fixed words generated pages contain
LABELS = {
    "he": {"notes": "הערות", "facts_used": "עובדות בשימוש", "subtopics": "תתי-נושאים", "part_of": "חלק מ",
           "gaps": "פערים", "no_facts": "אין עדיין עובדות מאומתות בנושא זה.", "summary": "תקציר"},
    "en": {"notes": "Notes", "facts_used": "Facts used", "subtopics": "Subtopics", "part_of": "Part of",
           "gaps": "Gaps", "no_facts": "No verified facts on this topic yet.", "summary": "Summary"},
}


def facts_used_split(body: str) -> str:
    """The part of a page after its 'Facts used' heading (any language); the whole body if none."""
    for lab in {v["facts_used"] for v in LABELS.values()}:
        if f"## {lab}" in body:
            return body.split(f"## {lab}", 1)[-1]
    return body


def label(key: str, lang: str | None = None) -> str:
    lang = lang or primary()
    return LABELS.get(lang, LABELS["en"]).get(key, LABELS["en"].get(key, key))


def prefer(ids: list[str], rows: dict, query: str) -> list[str]:
    """Search ([language] both): of a page that exists in two languages, keep the version in the
    query's language. Rows without a language, or queries in other languages, are untouched."""
    import json as _json
    q = detect(query)
    if q not in ("he", "en"):
        return ids

    def info(rid):
        r = rows.get(rid) or {}
        ex = r.get("extra") or {}
        if isinstance(ex, str):
            try:
                ex = _json.loads(ex or "{}")
            except ValueError:
                ex = {}
        lang, page = ex.get("lang"), ex.get("page") or ex.get("topic")
        if not lang or not page:
            return None
        base, _ = split_page_id(str(page))
        return (r.get("layer"), base), lang

    have = {}
    for rid in rows:
        i = info(rid)
        if i and i[1] == q:
            have[i[0]] = True
    out = []
    for rid in ids:
        i = info(rid)
        if i and i[1] != q and have.get(i[0]):
            continue
        out.append(rid)
    return out

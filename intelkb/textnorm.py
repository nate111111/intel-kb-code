"""Text normalisation for matching Hebrew, Arabic, Persian and English (search, quotes, names).

Nothing here changes stored or displayed text: these functions build *match keys* only.

- ``clean``        NFKC, strip bidi/control/zero-width characters (ZWNJ kept), digits to ASCII.
- ``match_key``    clean + strip Hebrew niqqud/cantillation and Arabic tashkeel/tatweel,
                   Hebrew final letters -> regular, geresh/gershayim -> ASCII (and removed inside
                   acronyms), Arabic alef/yeh/waw/teh-marbuta variants, Persian yeh/kaf unified,
                   ZWNJ removed (joined form), curly quotes/dashes to ASCII, whitespace collapsed.
- ``key_with_map`` the same key plus, for every key character, the index of the original
                   character it came from (used to return the ORIGINAL span of a matched quote).
- ``name_key``     match_key + case folding + punctuation removed: entity names, aliases, n-grams.
- ``lex_text``     name_key tokens plus light morphological variants (Hebrew prefixes, Arabic
                   article/conjunction prefixes, Persian ZWNJ split forms and plural suffix):
                   the second full-text column 'text_lex'.
"""
from __future__ import annotations

import functools
import re
import unicodedata

# --- character classes -------------------------------------------------------------------
_STRIP = {0x200B, 0x200D, 0x200E, 0x200F, 0x202A, 0x202B, 0x202C, 0x202D, 0x202E, 0x2060, 0x2061,
          0x2062, 0x2063, 0x2064, 0x2066, 0x2067, 0x2068, 0x2069, 0xFEFF, 0x00AD, 0x061C}
ZWNJ = "‌"


def _is_strip(cp: int) -> bool:
    if cp in _STRIP:
        return True
    cat = unicodedata.category(chr(cp))
    return cat == "Cc" and chr(cp) not in "\t\n\r"


def _is_mark(cp: int) -> bool:
    """Hebrew niqqud/cantillation and Arabic diacritics (not letters, not punctuation)."""
    if 0x0591 <= cp <= 0x05C7:
        return unicodedata.category(chr(cp)) == "Mn"
    if 0x0610 <= cp <= 0x061A or 0x064B <= cp <= 0x065F or cp == 0x0670 or 0x06D6 <= cp <= 0x06ED:
        return True
    return cp == 0x0640  # Arabic tatweel


_MAP = {
    # digits (Arabic-Indic, Extended Arabic-Indic / Persian)
    **{chr(0x0660 + i): str(i) for i in range(10)},
    **{chr(0x06F0 + i): str(i) for i in range(10)},
    # Hebrew final letters -> regular
    "ך": "כ", "ם": "מ", "ן": "נ", "ף": "פ", "ץ": "צ",
    # Hebrew punctuation
    "׳": "'", "״": '"', "־": "-", "׀": " ", "׃": " ", "׆": " ",
    # Arabic letter variants
    "أ": "ا", "إ": "ا", "آ": "ا", "ٱ": "ا", "ؤ": "و", "ة": "ه", "ۀ": "ه",
    # yeh / kaf: Arabic and Persian forms unified on the Persian letters
    "ي": "ی", "ى": "ی", "ئ": "ی", "ك": "ک",
    # punctuation look-alikes
    "‘": "'", "’": "'", "‚": "'", "‛": "'", "“": '"', "”": '"', "„": '"', "«": '"', "»": '"',
    "–": "-", "—": "-", "‐": "-", "‑": "-", " ": " ", "،": ",", "؛": ";", "؟": "?",
}
_HEB = re.compile(r"[א-ת]")
_QUOTE_IN_WORD = re.compile(r"(?<=[א-ת])['\"](?=[א-ת])")


def clean(text: str) -> str:
    """Display-safe clean-up: NFKC, no invisible direction/zero-width characters, ASCII digits."""
    out = []
    for ch in unicodedata.normalize("NFKC", str(text or "")):
        cp = ord(ch)
        if _is_strip(cp):
            continue
        if 0x0660 <= cp <= 0x0669 or 0x06F0 <= cp <= 0x06F9:
            ch = _MAP[ch]
        out.append(ch)
    return "".join(out)


_MD = set("*_`")


def key_with_map(text: str, casefold: bool = False, keep_zwnj: bool = False,
                 strip_md: bool = False) -> tuple[str, list[int]]:
    """Cached front for _key_with_map: quote checks and indexing normalise the same passages
    many times per run (a profile of 200 documents spent ~15% of the night here)."""
    k, m = _key_with_map_cached(str(text or ""), casefold, keep_zwnj, strip_md)
    return k, list(m)


@functools.lru_cache(maxsize=4096)
def _key_with_map_cached(text: str, casefold: bool, keep_zwnj: bool, strip_md: bool) -> tuple[str, tuple[int, ...]]:
    k, m = _key_with_map(text, casefold, keep_zwnj, strip_md)
    return k, tuple(m)


def _key_with_map(text: str, casefold: bool = False, keep_zwnj: bool = False,
                  strip_md: bool = False) -> tuple[str, list[int]]:
    """Match key of ``text`` and, per key character, the index of its source character.
    strip_md also drops markdown emphasis characters (* _ `), as quote checks always did."""
    chars: list[str] = []
    idx: list[int] = []
    for i, raw in enumerate(str(text or "")):
        for ch in unicodedata.normalize("NFKC", raw):
            cp = ord(ch)
            if _is_strip(cp) or _is_mark(cp) or (strip_md and ch in _MD):
                continue
            if ch == ZWNJ:
                if keep_zwnj:
                    chars.append(ch); idx.append(i)
                continue
            ch = _MAP.get(ch, ch)
            if casefold:
                ch = ch.casefold()
            for c in ch:
                if c.isspace():
                    if chars and chars[-1] == " ":
                        continue
                    c = " "
                chars.append(c); idx.append(i)
    # acronyms: drop quote marks between Hebrew letters (צה"ל -> צהל)
    s = "".join(chars)
    keep = [True] * len(s)
    for m in _QUOTE_IN_WORD.finditer(s):
        keep[m.start()] = False
    if not all(keep):
        chars = [c for c, k in zip(chars, keep) if k]
        idx = [j for j, k in zip(idx, keep) if k]
    # trim
    while chars and chars[0] == " ":
        chars.pop(0); idx.pop(0)
    while chars and chars[-1] == " ":
        chars.pop(); idx.pop()
    return "".join(chars), idx


def match_key(text: str, casefold: bool = False, strip_md: bool = False) -> str:
    return key_with_map(text, casefold=casefold, strip_md=strip_md)[0]


def quote_key(text: str) -> str:
    """Key used for verbatim quote checks: case kept, markdown emphasis ignored."""
    return match_key(text, strip_md=True)


def find_original(passage: str, quote: str, casefold: bool = False) -> tuple[int, int] | None:
    """Locate ``quote`` in ``passage`` by quote key; return (start, end) in the ORIGINAL passage."""
    pk, pmap = key_with_map(passage, casefold, strip_md=True)
    qk = match_key(quote, casefold, strip_md=True)
    if not qk:
        return None
    pos = pk.find(qk)
    if pos < 0:
        return None
    start, end = pmap[pos], pmap[pos + len(qk) - 1] + 1
    # extend over trailing combining marks (niqqud) that belong to the last letter
    while end < len(passage) and (_is_mark(ord(passage[end])) or _is_strip(ord(passage[end]))):
        end += 1
    return start, end


_PUNCT = re.compile(r"[^\w\s‌]+")


def _words(text: str, keep_zwnj: bool) -> str:
    t = key_with_map(text, casefold=True, keep_zwnj=keep_zwnj)[0]
    t = _PUNCT.sub(" ", t)
    return re.sub(r"\s+", " ", t).strip()


def name_key(text: str) -> str:
    """Key for names and n-gram matching: match key, case-folded, punctuation removed."""
    return _words(text, keep_zwnj=False)


# --- light morphology for the 'text_lex' column -------------------------------------------
HEB_PREFIX = set("והבלמשכ")
_AR_PREFIXES = ("وال", "بال", "کال", "فال", "لل", "ال")
_AR_LETTERS = re.compile(r"^[ؠ-يٮ-ۓیک]+$")


def variants(token: str) -> list[str]:
    """Extra index forms of one name-key token (without the token itself)."""
    out: list[str] = []
    if _HEB.match(token):
        for i in range(1, 4):
            if len(token) - i < 2 or not all(c in HEB_PREFIX for c in token[:i]):
                break
            out.append(token[i:])
    elif _AR_LETTERS.match(token):
        for p in _AR_PREFIXES:
            if token.startswith(p) and len(token) - len(p) >= 2:
                out.append(token[len(p):])
                break
        if len(token) > 4 and token[0] in "وب" and token[1:3] != "ال":
            out.append(token[1:])
        if token.endswith("ها") and len(token) > 4:          # Persian plural
            out.append(token[:-2])
    return out


def lex_tokens(text: str) -> list[str]:
    toks: list[str] = []
    for tok in _words(text, keep_zwnj=True).split():
        if ZWNJ in tok:                                   # Persian half-space: joined + split
            parts = [p for p in tok.split(ZWNJ) if p]
            toks.append("".join(parts))
            toks.extend(parts)
            for p in parts:
                toks.extend(variants(p))
            continue
        toks.append(tok)
        toks.extend(variants(tok))
    return toks


def lex_text(text: str) -> str:
    return " ".join(lex_tokens(text))


def index_text(text: str) -> str:
    """Normalised text for the main full-text column (exact word forms, joined ZWNJ words)."""
    return name_key(text)

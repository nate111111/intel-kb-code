"""Names across scripts: keys, probabilistic matching and merge rules (docs/NAMES.md).

Hebrew, Arabic, Persian and Latin spellings of one name should meet; two different people who
share a common name, or two systems that differ by a model number, should not. Everything here
works offline in pure Python (rapidfuzz is the only helper).

Keys (``keys(name)``):
  fold        the exact key (mdstore.fold): equal fold = an exact alias hit
  latin       transliteration of Hebrew/Arabic/Persian letters to Latin (several variants for
              ambiguous letters: ח = h or kh, medial ו/י = vowel or consonant, ...)
  skeleton    consonant skeleton of each latin variant: vowels, alef, ayin, hamza dropped; sound
              classes merged (k/q/c/kh/ch -> K, v/w/b -> B, f/p -> P, s/z/ts/tz/sh/sz -> S,
              t/th/tt -> T, g/j -> G, d/dh -> D, y initial only -> Y); doubled letters collapsed.
              The skeleton is also the phonetic key (it plays the role of Double Metaphone).
  tokens      skeleton per word, particles removed (Hebrew ה/ו prefixes, al-/el-, abu, bin/ben/ibn,
              bint, bat, ...) and kept as fields
  designators digits, roman numerals, Mk/Mark/v/version/model codes: they must match exactly

Matching (``Matcher.score``): Fellegi-Sunter style log2 weights per feature and entity type, with
term-frequency down-weighting of name agreement for names common in the KB (and a small bundled list
of very common given/family names). Entity type is a hard block. Corroborators (same source, a shared
neighbour, a shared id) add weight and are REQUIRED for an automatic merge (B3).

Decisions (``Matcher.resolve``):
  match      exact known alias (not a common person name without corroboration), or
             total >= match_bits AND a non-name corroborator AND the name is not common
  ambiguous  total >= review_bits -> a person reviews (kind 'alias' in the review policy)
  new        otherwise
Never-merge pairs (entities/_never_merge.yaml) and differing designators always block.

Same-name people (``Matcher.resolve_same_name``, docs/NAMES.md "Same name, different people"): a person
name spelled exactly like existing entities joins one only with a shared id or neighbour, or with a shared
source (or a rare name) and no differing description (role, place, organisation, quote wording); else the
caller gives it an id of its own (EntityStore.free_id) and the pair goes to a person.
"""
from __future__ import annotations

import itertools
import json
import math
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Iterable

import yaml
from rapidfuzz import fuzz
from rapidfuzz.distance import JaroWinkler

from . import mdstore, textnorm

# --------------------------------------------------------------------------- configuration
DEFAULTS = {
    "engine": "probabilistic",        # probabilistic | fuzzy (the old rapidfuzz-only rule)
    "match_bits": 10.0,               # total weight for an automatic merge (with a corroborator)
    "review_bits": 3.0,               # total weight to send a pair to a person
    "require_corroborator": True,     # fuzzy/cross-script merges need a non-name signal
    "common_min_entities": 2,         # a name token shared by >= this many entities is "common"
    "common_names": [],               # extra common name tokens (any script) for your material
    "llm_check": "suggest",           # suggest | merge | off: what a model's "same entity" answer may do
    "max_candidates": 10,             # blocking: most entities scored per name
    "alias_tables": [],               # optional alias lists (CSV/TSV: group,name[,lang]); off when empty.
                                      # "path" = your own table; {path, trusted, internal} = an imported list
    "never_merge_on_undo": True,      # undoing a merge also puts the pair on the never-merge list
}
CFG: dict = dict(DEFAULTS)


def configure(settings, repo: Path | None = None) -> None:
    """[names] settings (set by KB.ensure). repo: the KB repo, for relative alias table paths and
    entities/_translit.yaml."""
    global CFG
    CFG = dict(DEFAULTS)
    for k in DEFAULTS:
        v = settings.get(f"names.{k}", None) if settings is not None else None
        if v is not None:
            CFG[k] = v
    CFG["_repo"] = str(repo) if repo else ""
    am = settings.get("names.ai_merge", "shadow") if settings is not None else "shadow"
    CFG["_ai_merge_never"] = str(am).lower() == "never"       # no AI on name pairs at all (llm_check too)
    base = getattr(settings, "base_dir", None) if settings is not None else None
    CFG["_base"] = str(base) if base else ""
    if repo is not None:
        load_extra(repo)
    _ALIAS_CACHE.clear()


def engine() -> str:
    return str(CFG.get("engine", "probabilistic"))


# --------------------------------------------------------------------------- transliteration
# Hebrew (after textnorm.name_key: final letters already regular). Lists = variants.
HE = {"א": [""], "ב": ["b", "v"], "ג": ["g"], "ד": ["d"], "ה": ["h"], "ו": ["v"], "ז": ["z"],
      "ח": ["h", "kh"], "ט": ["t"], "י": ["y"], "כ": ["k", "kh"], "ל": ["l"], "מ": ["m"], "נ": ["n"],
      "ס": ["s"], "ע": [""], "פ": ["p", "f"], "צ": ["ts"], "ק": ["k"], "ר": ["r"], "ש": ["sh", "s"],
      "ת": ["t"], "'": [""], '"': [""]}
# Arabic and Persian (after name_key: ي->ی, ك->ک, ة->ه, alef variants -> ا, ؤ->و)
AR = {"ا": [""], "ب": ["b"], "ت": ["t"], "ث": ["th", "s"], "ج": ["j", "g"], "ح": ["h"], "خ": ["kh"],
      "د": ["d"], "ذ": ["dh", "z"], "ر": ["r"], "ز": ["z"], "س": ["s"], "ش": ["sh"], "ص": ["s"],
      "ض": ["d", "z"], "ط": ["t"], "ظ": ["z"], "ع": [""], "غ": ["gh", "g"], "ف": ["f", "v"], "ق": ["q", "g"],
      "ک": ["k"], "ل": ["l"], "م": ["m"], "ن": ["n"], "ه": ["h"], "و": ["w"], "ی": ["y"], "ء": [""],
      "پ": ["p"], "چ": ["ch"], "ژ": ["zh"], "گ": ["g"], "ڤ": ["v"]}
# ف is f, and also v in foreign names (Arabic has no v: Levi = ليفي); ڤ is a written v.
# Medial matres lectionis: a written vowel or a consonant. The vowel letter is kept in the Latin form
# (o/u, i, a) so two names with the same consonants but different written vowels can be told apart
# (רמון Ramon vs רימון Rimon, رامون vs ریمون); the skeleton drops vowels, so keys do not change.
_MATRES = {"ו": ["o", "v"], "י": ["i", "y"], "و": ["u", "w"], "ی": ["i", "y"]}
_MEDIAL_ALEF = {"ا": ["a"]}             # Arabic/Persian alef inside a word is a long a
_EXTRA: dict[str, list[str]] = {}       # entities/_translit.yaml additions (load_extra)
MAX_VARIANTS = 12


def load_extra(repo: Path | None) -> None:
    """KB-specific transliteration rules: entities/_translit.yaml  {letter: [latin, ...]}."""
    _EXTRA.clear()
    if repo is None:
        return
    p = Path(repo) / "entities" / "_translit.yaml"
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
        for k, v in data.items():
            _EXTRA[str(k)] = [str(x) for x in (v if isinstance(v, list) else [v])]


def script_of(text: str) -> str:
    he = sum(1 for ch in text if "֐" <= ch <= "׿")
    ar = sum(1 for ch in text if "؀" <= ch <= "ۿ")
    la = sum(1 for ch in text if ch.isascii() and ch.isalpha())
    if not (he or ar or la):
        return "other"
    best = max((he, "he"), (ar, "ar"), (la, "latin"))
    return best[1]


def lang_tag(text: str) -> str:
    sc = script_of(text)
    if sc == "ar" and any(ch in text for ch in "پچژگکی"):
        return "fa"
    return {"latin": "en"}.get(sc, sc)


def _word_variants(word: str) -> list[str]:
    """Latin spellings of one word (Hebrew/Arabic/Persian letters transliterated)."""
    if all(ch.isascii() for ch in word):
        return [word.lower()]
    opts: list[list[str]] = []
    n = len(word)
    for i, ch in enumerate(word):
        if ch in _EXTRA:
            opts.append(_EXTRA[ch]); continue
        if ch in _MATRES and 0 < i < n - 1:
            nxt = word[i + 1] if i + 1 < n else ""
            opts.append(["v"] if ch == "ו" and nxt == "ו" else _MATRES[ch]); continue
        if ch in _MATRES and i == n - 1 and i > 0:       # final ו/י/و/ی: usually a vowel
            opts.append(["", _MATRES[ch][1]]); continue
        if ch in _MEDIAL_ALEF and 0 < i < n - 1:
            opts.append(_MEDIAL_ALEF[ch]); continue
        if ch in HE:
            opts.append(HE[ch]); continue
        if ch in AR:
            opts.append(AR[ch]); continue
        opts.append([ch.lower()] if ch.isascii() else [""])
    out = []
    for combo in itertools.product(*opts):
        out.append("".join(combo))
        if len(out) >= MAX_VARIANTS:
            break
    return list(dict.fromkeys(out))


# --------------------------------------------------------------------------- skeleton
_DIGRAPHS = [("tch", "K"), ("sch", "S"), ("kh", "K"), ("ch", "K"), ("sh", "S"), ("zh", "S"), ("ts", "S"),
             ("tz", "S"), ("sz", "S"), ("th", "T"), ("dh", "D"), ("gh", "G"), ("ph", "P"), ("ck", "K"),
             ("qu", "K")]
_SINGLE = {"k": "K", "q": "K", "c": "K", "x": "KS", "v": "B", "w": "B", "b": "B", "f": "P", "p": "P",
           "s": "S", "z": "S", "t": "T", "g": "G", "j": "G", "d": "D", "l": "L", "m": "M", "n": "N",
           "r": "R", "h": "H"}


def skeleton(latin: str) -> str:
    """Consonant skeleton of one latin word: the phonetic key."""
    w = re.sub(r"[^a-z]", "", latin.lower())
    if not w:
        return ""
    out: list[str] = []
    i = 0
    first = True
    while i < len(w):
        dg = next(((d, code) for d, code in _DIGRAPHS if w.startswith(d, i)), None)
        if dg:
            out.append(dg[1]); i += len(dg[0])
        else:
            ch = w[i]
            if ch == "y":
                if first:
                    out.append("Y")
            elif ch in "aeiou":
                pass
            elif ch == "h" and i == len(w) - 1 and len(w) > 2:
                pass                                       # final silent h: Moshe/Mosheh, Fatimah
            else:
                out.append(_SINGLE.get(ch, ""))
            i += 1
        first = False
    s = "".join(out)
    return re.sub(r"(.)\1+", r"\1", s)                    # Mohammed -> MHMD


_VOWEL_CLASS = {"a": "A", "e": "E", "i": "I", "y": "I", "o": "U", "u": "U"}


def shape(latin: str) -> tuple[str, tuple]:
    """(skeleton, written vowels): the skeleton as skeleton() gives it, and for each gap between two
    consonants of it the class of the vowel written there (A, E, I, U) or None. Vowels before the
    first and after the last consonant are not kept. E (Latin e) agrees with any vowel."""
    w = re.sub(r"[^a-z]", "", latin.lower())
    codes: list[str] = []
    gaps: list = []
    pending = None
    i, first = 0, True

    def emit(code: str) -> None:
        nonlocal pending
        for c in code:
            if codes and codes[-1] == c:              # doubled consonant: one slot (as skeleton())
                pending = None
                continue
            gaps.append(pending if codes else None)
            codes.append(c)
            pending = None

    while i < len(w):
        dg = next(((d, code) for d, code in _DIGRAPHS if w.startswith(d, i)), None)
        if dg:
            emit(dg[1]); i += len(dg[0])
        else:
            ch = w[i]
            if ch == "y" and first:
                emit("Y")
            elif ch in _VOWEL_CLASS:
                if pending is None:
                    pending = _VOWEL_CLASS[ch]
            elif ch == "h" and i == len(w) - 1 and len(w) > 2:
                pass
            else:
                emit(_SINGLE.get(ch, ""))
            i += 1
        first = False
    return "".join(codes), tuple(gaps[1:])


def _vowels_agree(a: tuple, b: tuple, strict: bool) -> bool:
    """Written vowels of two equal skeletons agree. strict (same script, Hebrew or Latin): a vowel
    written on one side only is a difference too (רמון vs רימון, Cohen vs Cohn)."""
    for x, y in zip(a, b):
        if x is None or y is None:
            if strict and (x is None) != (y is None):
                return False
            continue
        if "E" in (x, y):
            continue
        if x != y:
            return False
    return True


# --------------------------------------------------------------------------- type words
# Words that name the kind of thing, not the thing: "Oren System" = "מערכת אורן" = "سامانه اورن" =
# "نظام اورين". They are left out of the matching key (word order does not matter either) and kept as
# a type class. Generic words ("" class) agree with any class; two different specific classes
# (gateway vs radar) count against a match. Not used for people.
_TYPE_WORDS_RAW = {
    "": "system systems מערכת מערכות نظام منظومة سامانه سیستم سيستم",
    "platform": "platform פלטפורמה منصة پلتفرم",
    "network": "network רשת شبكة شبکه",
    "radar": "radar מכ\"ם رادار",
    "archive": "archive ארכיון أرشيف ارشيف آرشیو",
    "gateway": "gateway portal שער פורטל بوابة درگاه پورتال",
    "ledger": "ledger פנקס",
    "mail": "mail email דואר بريد",
    "maps": "map maps מפה מפות خريطة خرائط نقشه",
    "relay": "relay ממסר",
    "billing": "billing חיוב",
    "sensor": "sensor חיישן مستشعر حسگر",
    "index": "index אינדקס فهرس",
    "store": "store storage מאגר مخزن",
    "scheduler": "scheduler מתזמן",
    "vault": "vault כספת خزنة",
    "tracker": "tracker עוקב متتبع ردیاب",
    "command": "command פיקוד قيادة فرماندهی",
    "division": "branch directorate division department dept אגף מחלקה מחלקת إدارة اداره قسم بخش مديرية",
    "unit": "unit יחידה יחידת وحدة واحد",
    "corps": "corps חיל سلاح سپاه",
    "ministry": "ministry משרד وزارة وزارت",
}
_TYPE_WORDS: dict[str, str] = {}


def type_word(word: str) -> str | None:
    """The type class of one name-key word ("" for a generic word such as system/מערכת/نظام), or
    None when it is not a type word. Hebrew ה/ו and Arabic ال prefixes are allowed."""
    if not _TYPE_WORDS:
        for cls, words in _TYPE_WORDS_RAW.items():
            for w in words.split():
                _TYPE_WORDS[textnorm.name_key(w)] = cls
    forms = [word, word.lower()]
    if word and "א" <= word[0] <= "ת":
        forms += _he_forms(word)[1:]
    if word.startswith("ال") and len(word) > 3:
        forms.append(word[2:])
    for f in forms:
        if f in _TYPE_WORDS:
            return _TYPE_WORDS[f]
    return None


# --------------------------------------------------------------------------- particles, designators
PARTICLES = {"al", "el", "ul", "abu", "abou", "bin", "ben", "ibn", "bint", "bat", "ha", "van", "von",
             "de", "der", "la", "le", "mr", "mrs", "dr", "sheikh", "sheik", "rav", "rabbi", "gen",
             "col", "maj", "capt", "lt", "sgt"}
PARTICLES_NATIVE = {"אבו", "בן", "בת", "בין", "אל", "ابو", "بن", "بنت", "ال", "ابن"}
_PARTICLE_LATIN = {"אבו": "abu", "בן": "ben", "בת": "bat", "בין": "bin", "אל": "al", "ابو": "abu", "بن": "bin",
                   "بنت": "bint", "ال": "al", "ابن": "ibn"}
GENERIC_ORG = {"ltd", "inc", "co", "corp", "company", "group", "the", "of", "and", "ministry", "unit",
               "department", "dept", "office", "division", "agency", "bureau", "authority", "directorate",
               "בעמ", "חברת", "יחידת", "משרד", "מחלקת", "אגף", "רשות", "شركة", "وزارة", "وحدة", "دائرة",
               "هيئة", "سازمان", "وزارت", "شرکت", "اداره"}
_ROMAN = re.compile(r"^(?=[ivxlc]+$)(i{1,3}|iv|v|vi{0,3}|ix|x{1,3})$")
_DESIG_WORD = re.compile(r"^(mk|mark|mod|model|v|ver|version|block|series|gen|type|no|nr|n)$")


def designators(name: str) -> tuple[str, ...]:
    """Tokens that distinguish otherwise equal names: numbers, roman numerals, model codes."""
    toks = textnorm.name_key(name).split()
    out = []
    for i, t in enumerate(toks):
        has_digit = any(ch.isdigit() for ch in t)
        if has_digit:
            out.append(re.sub(r"[^0-9a-z]", "", t) or t)
        elif i > 0 and _ROMAN.match(t) and t != "v" or (i > 0 and len(t) <= 3 and t.isupper()):
            out.append(t)
    # The same rule as the fuzzy engine (entities.designators): Roman numerals such as XI/XII, numbers
    # in any script, and the short token after Mk/Type/Model/... ("Mk 2" vs "Mk 3", "Type B" vs "Type C").
    from .entities import designators as _shared
    return tuple(sorted(set(out) | set(_shared(name or ""))))


def _he_forms(tok: str) -> list[str]:
    """A Hebrew name token and its forms without a ה/ו prefix (והאחים -> האחים, אחים). The token
    itself stays first: הרצל is a name, not ה + רצל."""
    out = [tok]
    while len(tok) > 3 and tok[0] in "הו":
        tok = tok[1:]
        out.append(tok)
    return out


@dataclass
class NameKeys:
    name: str
    fold: str
    script: str
    tokens: list[list[str]]                 # per word: skeleton variants
    particles: list[str]
    designators: tuple[str, ...]
    acronym: str
    skeletons: list[str] = field(default_factory=list)  # whole-name skeleton variants (space-joined)
    shapes: list[list[tuple]] = field(default_factory=list)  # per word: (skeleton, written vowels) variants
    core: list[int] = field(default_factory=list)       # indexes of the words that are not type words
    core_skeletons: list[str] = field(default_factory=list)  # skeleton variants without type words
    types: frozenset = frozenset()                      # specific type classes named (gateway, radar, ...)

    @property
    def main_tokens(self) -> list[str]:
        return [v[0] for v in self.tokens if v and v[0]]


def keys(name: str) -> NameKeys:
    nk = textnorm.name_key(name or "")
    words = nk.split()
    toks: list[list[str]] = []
    shapes: list[list[tuple]] = []
    core: list[int] = []
    types: set[str] = set()
    parts: list[str] = []
    for i, w in enumerate(words):
        lw = w.lower()
        if lw in PARTICLES or w in PARTICLES_NATIVE or (lw.startswith("al-") and len(lw) > 3):
            if lw.startswith("al-") and len(lw) > 3:
                parts.append("al"); w = w[3:]
            else:
                parts.append(_PARTICLE_LATIN.get(w, lw)); continue
        forms = _he_forms(w) if w and "א" <= w[0] <= "ת" else [w]
        if w.startswith("ال") and len(w) > 3:              # Arabic article attached
            parts.append("al"); forms = [w[2:]]
        if any(ch.isdigit() for ch in w):
            continue                                         # designators handled separately
        shp = list(dict.fromkeys(sh for f in forms for sh in (shape(v) for v in _word_variants(f)) if sh[0]))
        sks = list(dict.fromkeys(sh[0] for sh in shp))
        if sks:
            tw = type_word(w)
            if tw is None:
                core.append(len(toks))
            elif tw:
                types.add(tw)
            toks.append(sks)
            shapes.append(shp)
    if not core:                                         # the name is only type words: keep them all
        core = list(range(len(toks)))
    acr = "".join(v[0][0] for v in toks if v and v[0]) if len(toks) > 1 else ""
    return NameKeys(name, mdstore.fold(name or ""), script_of(name or ""), toks, parts, designators(name or ""),
                    acr, _combos(toks), shapes, core, _combos([toks[i] for i in core]), frozenset(types))


def _combos(toks: list[list[str]]) -> list[str]:
    combos = []
    for combo in itertools.product(*toks) if toks else [()]:
        combos.append(" ".join(combo))
        if len(combos) >= MAX_VARIANTS:
            break
    return [c for c in combos if c]


def ngrams(s: str, n: int = 3) -> set[str]:
    s = f" {s} "
    return {s[i:i + n] for i in range(max(1, len(s) - n + 1))}


def skeleton_sim(a: NameKeys, b: NameKeys, core: bool = False) -> float:
    """Best similarity 0..1 between any skeleton variants of two names (token order ignored).
    core: without type words (system, מערכת, نظام, سامانه, ...)."""
    sa, sb = (a.core_skeletons, b.core_skeletons) if core else (a.skeletons, b.skeletons)
    if not sa or not sb:
        return 0.0
    best = 0.0
    for x in sa:
        for y in sb:
            if x == y:
                return 1.0
            if sorted(x.split()) == sorted(y.split()):  # same words in another order
                return 1.0
            best = max(best, fuzz.token_sort_ratio(x, y) / 100.0)
    return best


def vowel_conflict(a: NameKeys, b: NameKeys, core: bool = False) -> bool:
    """True when two names have the same consonant key but different written vowels in some word, so
    the key alone cannot say they are one name: "سامانه رامون" (Ramon) vs "سامانه ریمون" (Rimon),
    "מערכת רמון" vs "מערכת רימון", "Ramon" vs "Rimon". Within one script (Hebrew or Latin) a vowel letter
    on one side only also counts; across scripts and between Arabic and Persian only two different
    written vowels do (spellings with and without vowel letters are normal there)."""
    ia = a.core if core else list(range(len(a.shapes)))
    ib = b.core if core else list(range(len(b.shapes)))
    if len(ia) != len(ib) or not ia or len(ia) > 5:
        return False
    strict = a.script == b.script and a.script in ("he", "latin")
    wa, wb = [a.shapes[i] for i in ia], [b.shapes[i] for i in ib]

    def same_key(x, y):
        return bool({s for s, _ in x} & {s for s, _ in y})

    def agree(x, y):
        return any(sx == sy and _vowels_agree(vx, vy, strict) for sx, vx in x for sy, vy in y)

    aligned = False
    for perm in itertools.permutations(range(len(wb))):
        if not all(same_key(wa[i], wb[j]) for i, j in enumerate(perm)):
            continue
        aligned = True
        if all(agree(wa[i], wb[j]) for i, j in enumerate(perm)):
            return False
    return aligned


# --------------------------------------------------------------------------- never-merge, merge log
def never_merge_path(repo: Path) -> Path:
    return Path(repo) / "entities" / "_never_merge.yaml"


def load_never_merge(repo: Path | None) -> set[frozenset]:
    """Pairs that must never merge. Each item: [a, b] where a/b are entity ids or names."""
    out: set[frozenset] = set()
    if repo is None:
        return out
    p = never_merge_path(repo)
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or []
        for pair in (data.get("pairs", []) if isinstance(data, dict) else data):
            if isinstance(pair, (list, tuple)) and len(pair) == 2:
                out.add(frozenset((_nm_key(pair[0]), _nm_key(pair[1]))))
    return out


def add_never_merge(repo: Path, a: str, b: str, by: str = "", why: str = "") -> Path:
    p = never_merge_path(repo)
    data = yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None
    data = data or {"pairs": []}
    if isinstance(data, list):
        data = {"pairs": data}
    pair = [a, b]
    if frozenset((_nm_key(a), _nm_key(b))) not in {frozenset((_nm_key(x), _nm_key(y))) for x, y in data["pairs"]}:
        data["pairs"].append(pair)
        data.setdefault("notes", []).append({"pair": pair, "by": by, "why": why})
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(yaml.safe_dump(data, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")
    return p


def _nm_key(x: str) -> str:
    x = str(x)
    return x if "/" in x else mdstore.fold(x)


def merges_path(repo: Path) -> Path:
    return Path(repo) / "entities" / "_merges.jsonl"


def log_merge(repo: Path, row: dict) -> dict:
    """Append one merge decision (reversible: kind, who, why, evidence, what changed)."""
    import datetime as dt
    row = {"id": "m-" + mdstore.sha(json.dumps(row, sort_keys=True, ensure_ascii=False, default=str)
                                    + dt.datetime.now().isoformat(), 10),
           "at": dt.datetime.now().isoformat(timespec="seconds"), **row}
    p = merges_path(repo)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        f.write(json.dumps(row, ensure_ascii=False, default=str) + "\n")
    return row


def read_merges(repo: Path) -> list[dict]:
    p = merges_path(repo)
    if not p.exists():
        return []
    out = []
    for line in p.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if line:
            try:
                out.append(json.loads(line))
            except ValueError:
                pass
    return out


# --------------------------------------------------------------------------- common names
# Very common given/family names (any script, as skeletons). A KB is small at first; this list keeps
# "Mohammed Ali" or "Avi Cohen" from merging on the name alone. Extend with [names] common_names.
_COMMON_RAW = """mohammed muhammad ahmad ahmed ali hassan hussein hussain omar umar abdullah abdallah ibrahim
mahmoud mustafa khalid yousef yusuf youssef fatima aisha mariam maryam hamid hamed reza mehdi hossein
cohen kohen levi levy mizrahi peretz biton dahan avraham abraham moshe david yosef joseph yaakov jacob
yitzhak isaac avi eli itzik shlomo daniel michael sarah rachel john smith jones brown""".split()
_COMMON_NATIVE = "מוחמד אחמד עלי חסן חוסיין כהן לוי מזרחי פרץ ביטון דהן אברהם משה דוד יוסף יעקב אבי אלי محمد احمد علي حسن حسين عمر يوسف ابراهيم محمود فاطمة حامد رضا مهدی حسین".split()


def _common_skeletons() -> set[str]:
    out = set()
    for w in _COMMON_RAW + _COMMON_NATIVE + [str(x) for x in CFG.get("common_names", [])]:
        out.update(skeleton(v) for v in _word_variants(textnorm.name_key(w)) if v)
    out.discard("")
    return out


# --------------------------------------------------------------------------- matcher
@dataclass
class Score:
    total: float
    features: dict
    corroborated: bool
    common: bool
    blocked: str = ""
    cross_script: bool = False
    name_differs: str = ""          # same key, but the names differ (written vowels): never an automatic merge
    table_trusted: bool = False     # listed together in a trusted alias table: counts as a known spelling
    suggest_only: str = ""          # e.g. only an untrusted (imported) alias table links them: a person decides


class Matcher:
    """Index of one EntityStore's names, by type. Rebuilt when the store changes."""

    def __init__(self, entities: Iterable, repo: Path | None = None):
        self.repo = repo
        self.never = load_never_merge(repo)
        self.ents: dict[str, object] = {}
        self.names: dict[str, list[NameKeys]] = {}
        self.grams: dict[str, set[str]] = {}
        self.tf: dict[tuple[str, str], int] = {}
        self.sources: dict[str, set[str]] = {}
        self.neigh: dict[str, set[str]] = {}
        self.edges: dict[str, set[tuple]] = {}      # (direction, property, other entity id) per entity
        self.common = _common_skeletons()
        self.table = alias_table()
        self.table_ents: dict[str, set[str]] = {}            # alias-table group -> entity ids
        for e in entities:
            if e.meta.get("merged_into"):
                continue
            self.ents[e.id] = e
            ks = [keys(n) for n in dict.fromkeys([e.name, *e.aliases]) if n]
            self.names[e.id] = ks
            for k in ks:
                for grp in self.table.get(k.fold, ()):
                    self.table_ents.setdefault(grp, set()).add(e.id)
            toks = set()
            for k in ks:
                for sk in dict.fromkeys(k.skeletons + k.core_skeletons):
                    for g in ngrams(sk):
                        self.grams.setdefault(g, set()).add(e.id)
                toks.update(k.main_tokens)
            for t in toks:
                self.tf[(e.type, t)] = self.tf.get((e.type, t), 0) + 1
            srcs, nb = set(), set()
            for f in e.facts:
                for ev in f.get("evidence", []) or []:
                    cite = str(ev.get("cite", ""))
                    if cite:
                        srcs.add(cite.split("@", 1)[0])
                v = f.get("value")
                if isinstance(v, str) and "/" in v:
                    nb.add(v)
                    self.edges.setdefault(e.id, set()).add(("out", f.get("property"), v))
                    self.edges.setdefault(v, set()).add(("in", f.get("property"), e.id))
            self.sources[e.id] = srcs
            self.neigh[e.id] = nb
        for e in list(self.ents.values()):          # incoming edges are neighbours too
            for v in self.neigh.get(e.id, ()):
                self.neigh.setdefault(v, set()).add(e.id)

    # ---- helpers
    def is_common(self, k: NameKeys, type_: str | None) -> bool:
        if type_ not in (None, "Person", "Thing"):
            return False
        toks = k.main_tokens
        if not toks:
            return False
        minimum = int(CFG.get("common_min_entities", 2))
        hits = 0
        for t in toks:
            if t in self.common or self.tf.get((type_ or "Person", t), 0) >= minimum:
                hits += 1
        return hits == len(toks)

    def never_merge(self, name: str, eid: str) -> bool:
        e = self.ents.get(eid)
        if not self.never:
            return False
        a = {_nm_key(name)}
        b = {eid} | ({_nm_key(n) for n in [e.name, *e.aliases]} if e else set())
        return any(frozenset((x, y)) in self.never for x in a for y in b)

    def candidates(self, k: NameKeys, type_: str | None) -> list[str]:
        counts: dict[str, int] = {}
        for sk in dict.fromkeys(k.skeletons + k.core_skeletons):
            for g in ngrams(sk):
                for eid in self.grams.get(g, ()):
                    counts[eid] = counts.get(eid, 0) + 1
        for grp in self.table.get(k.fold, ()):              # offline alias tables: same group = candidate
            for eid in self.table_ents.get(grp, ()):
                counts[eid] = counts.get(eid, 0) + 100
        ids = [eid for eid, _ in sorted(counts.items(), key=lambda x: -x[1])
               if type_ is None or self.ents[eid].type == type_]
        return ids[: int(CFG.get("max_candidates", 10))]

    # ---- scoring
    def score(self, name: str, eid: str, type_: str | None = None, context: dict | None = None) -> Score:
        e = self.ents[eid]
        k = keys(name)
        ctx = context or {}
        feats: dict[str, float] = {}
        if type_ and e.type != type_ and e.type != "Thing" and type_ != "Thing":
            return Score(-99.0, {"type": -99.0}, False, False, "different entity types")
        if self.never_merge(name, eid):
            return Score(-99.0, {"never_merge": -99.0}, False, False, "on the never-merge list")
        etype = e.type if e.type != "Thing" else (type_ or "Thing")
        core = etype != "Person"                   # type words (system, מערכת, نظام) left out of the key

        def rank(o):
            sim_o = skeleton_sim(k, o, core)
            return (sim_o, sim_o >= 0.999 and not vowel_conflict(k, o, core))
        best = max(self.names[eid], key=rank)
        if k.designators != best.designators and (k.designators or best.designators):
            return Score(-99.0, {"designators": -99.0}, False, False,
                         f"different numbers/designators ({' '.join(k.designators) or '-'} vs "
                         f"{' '.join(best.designators) or '-'})")
        cross = k.script != best.script and "other" not in (k.script, best.script)
        sim = skeleton_sim(k, best, core)
        common = self.is_common(k, e.type)
        differs = ""
        suggest = ""
        shared, trusted = table_link(self.table, [k.fold], [n.fold for n in self.names[eid]]) \
            if self.table else (set(), False)
        if k.fold == best.fold:
            w = 10.0
        elif shared and trusted:
            w = 10.0                                 # a trusted alias table: a known spelling
            feats["alias_table_trusted"] = 0.0
        elif shared and not (sim >= 0.999 and not vowel_conflict(k, best, core)):
            w = 8.0                                  # listed together in an alias table: suggests only
            feats["alias_table"] = 0.0
            suggest = "linked only by an alias table that is not trusted"
        elif sim >= 0.999 and vowel_conflict(k, best, core):
            w = 2.0                                  # same consonants, different written vowels
            feats["vowel_conflict"] = 0.0
            differs = f"same key but different written vowels ('{name}' vs '{best.name}')"
        elif sim >= 0.999:
            w = 8.0
        elif sim >= 0.9:
            w = 5.0
        elif sim >= 0.75:
            w = 2.0
        else:
            w = -6.0
        if w > 0 and common:                         # term-frequency down-weighting
            freq = max([self.tf.get((e.type, t), 0) for t in k.main_tokens] + [1])
            w -= 4.0 + math.log2(1 + freq)
        feats["name"] = round(w, 2)
        if core and k.types and best.types and not (k.types & best.types):
            feats["type_word"] = -4.0                # "Rimon Gateway" vs "Rimon Radar"
        if etype == "Person" and len(k.tokens) >= 2 and len(best.tokens) >= 2:
            sa, sb = k.tokens[-1], best.tokens[-1]
            jw = max(JaroWinkler.similarity(x, y) for x in sa for y in sb)
            feats["surname"] = 2.0 if jw >= 0.92 else -3.0
            ga, gb = k.tokens[0], best.tokens[0]
            gjw = max(JaroWinkler.similarity(x, y) for x in ga for y in gb)
            if gjw >= 0.9:
                feats["given"] = 1.0
            elif any(x[:1] == y[:1] for x in ga for y in gb) and (min(map(len, ga)) <= 1 or min(map(len, gb)) <= 1):
                feats["given"] = 0.5                     # initial vs full name
            else:
                feats["given"] = -5.0
        elif etype in ("Organization", "Project", "Product"):
            ta = " ".join(t for t in textnorm.name_key(name).split() if t not in GENERIC_ORG)
            tb = max((" ".join(t for t in textnorm.name_key(n.name).split() if t not in GENERIC_ORG)
                      for n in self.names[eid]), key=lambda x: fuzz.token_set_ratio(ta, x))
            feats["org_tokens"] = 3.0 if fuzz.token_set_ratio(ta, tb) >= 90 else 0.0
            if k.acronym and any(k.acronym == n.acronym or k.acronym.upper() == textnorm.name_key(n.name).upper()
                                 for n in self.names[eid]):
                feats["acronym"] = 4.0
        corro = False
        src = ctx.get("source")
        if src and src in self.sources.get(eid, set()):
            feats["same_source"] = 3.0; corro = True
        nb_ids = set(ctx.get("neighbour_ids") or [])
        if nb_ids and ctx.get("neighbour_dir"):
            # the same relation to the same entity (both depend on X), not any path through X:
            # "A depends on X" and "X depends on B" do not make A and B one thing
            want = {(ctx["neighbour_dir"], ctx.get("neighbour_property"), n) for n in nb_ids}
            if want & self.edges.get(eid, set()):
                feats["neighbour"] = 4.0; corro = True
        elif nb_ids & self.neigh.get(eid, set()):
            feats["neighbour"] = 4.0; corro = True
        ids = set(ctx.get("ids") or [])
        if ids and ids & set(e.meta.get("identifiers") or []):
            feats["shared_id"] = 8.0; corro = True
        if ctx.get("birth_year") and e.meta.get("birth_year"):
            feats["birth_year"] = 2.0 if str(ctx["birth_year"]) == str(e.meta["birth_year"]) else -6.0
        if etype == "Person":
            feats.update(self._kin_check(k, best))
        return Score(round(sum(feats.values()), 2), feats, corro, common, "", cross, differs,
                     bool(shared and trusted), suggest)

    @staticmethod
    def _kin_check(a: NameKeys, b: NameKeys) -> dict:
        """'Abu X' / 'bin X' name a relative of X, not X: a particle on one side only is evidence against."""
        kin = {"abu", "ibn", "bin", "ben", "bint", "bat", "umm"}
        pa, pb = kin & set(a.particles), kin & set(b.particles)
        if pa != pb and len(a.tokens) == 1 and len(b.tokens) == 1:
            return {"kin_particle": -4.0}
        return {}

    # ---- decision
    def resolve(self, name: str, type_: str | None, context: dict | None = None,
                exact_id: str | None = None, new_id: str = "") -> dict:
        """-> {'match','score','ambiguous','new_id','needs_person','why','cross_script'}"""
        out = {"match": None, "score": 0, "ambiguous": [], "new_id": new_id, "needs_person": [],
               "why": "", "cross_script": []}
        k = keys(name)
        match_bits = float(CFG.get("match_bits", 10.0))
        review_bits = float(CFG.get("review_bits", 3.0))
        need_corro = bool(CFG.get("require_corroborator", True))
        if exact_id and exact_id in self.ents:
            sc = self.score(name, exact_id, type_, context)
            if sc.blocked:
                out["needs_person"].append(f"'{name}' equals a name of {exact_id} but {sc.blocked}")
                return out
            if sc.common and not sc.corroborated:
                out["ambiguous"] = [exact_id]
                out["score"] = 100
                out["needs_person"].append(f"'{name}' is a common name; same spelling as {exact_id} "
                                           "but nothing else links them")
                return out
            out.update(match=exact_id, score=100, why="exact known name")
            return out
        scored = []
        for eid in self.candidates(k, type_):
            sc = self.score(name, eid, type_, context)
            if sc.blocked:
                continue
            scored.append((sc.total, eid, sc))
        if not scored:
            return out
        scored.sort(key=lambda x: -x[0])
        top_w, top_id, top = scored[0]
        out["score"] = int(max(0, min(100, 50 + top_w * 5)))
        if top_w >= match_bits and (top.corroborated or not need_corro or top.table_trusted) and not top.common \
                and not top.name_differs and not top.suggest_only and (len(scored) == 1 or scored[1][0] < match_bits):
            out.update(match=top_id, why=f"name weight {top_w} with {', '.join(k for k in top.features if k not in ('name',))}")
            return out
        amb = [eid for w, eid, sc in scored if w >= review_bits]
        out["ambiguous"] = amb
        for w, eid, sc in scored:
            if w >= review_bits and sc.cross_script:
                out["cross_script"].append(eid)
        if amb:
            reasons = []
            if top.common:
                reasons.append("common name")
            if not top.corroborated:
                reasons.append("no shared source, neighbour or id")
            if top.cross_script:
                reasons.append("different scripts")
            if top.name_differs:
                reasons.append(top.name_differs)
            if top.suggest_only:
                reasons.append(top.suggest_only)
            out["needs_person"].append(f"'{name}' may be {', '.join(amb)} ({'; '.join(reasons) or 'name only'})")
        return out

    def resolve_same_name(self, name: str, type_: str | None, context: dict | None, same: list[str],
                          new_id: str = "") -> dict:
        """A person name written exactly like one or more existing entities (docs/NAMES.md "Same name,
        different people"). Per entity: a shared id or neighbour joins; descriptions that differ keep
        apart (a shared source does not override them: two people can be named in one document);
        otherwise a shared source joins, a rare name joins on its known spelling, and a common name
        waits for a person. Several possible entities: the one that already holds this fact from this
        source (a re-ingest), else a shared id/neighbour, else agreeing descriptions, else a shared
        source; still several = a person decides.
        -> as resolve(), plus 'qualifier' (the new name's description) and 'same_name' (the ids)."""
        ctx = context or {}
        desc = list(ctx.get("descriptors") or [])
        out = {"match": None, "score": 0, "ambiguous": [], "new_id": new_id, "needs_person": [],
               "why": "", "cross_script": [], "same_name": list(same), "qualifier": descriptor_text(desc)}
        ok, held, qual = [], [], []
        for eid in same:
            if eid not in self.ents:
                continue
            sc = self.score(name, eid, type_, ctx)
            if sc.blocked:
                out["needs_person"].append(f"'{name}' equals a name of {eid} but {sc.blocked}")
                continue
            theirs_d = entity_descriptors(self.ents[eid], self.ents)
            rel = descriptor_relation(desc, theirs_d) if desc else "unknown"
            strong = "shared_id" in sc.features or "neighbour" in sc.features
            theirs = descriptor_text(theirs_d) or "no description"
            if strong:
                ok.append((eid, sc, rel, True))
            elif rel == "conflict":
                held.append(eid)
                out["needs_person"].append(
                    f"'{name}' ({out['qualifier']}) has the same name as {eid} ({theirs}) but the descriptions "
                    "differ: kept apart as a separate entity; a person decides")
            elif sc.corroborated or not sc.common:
                ok.append((eid, sc, rel, False))
            elif desc and rel == "agree" and self.ents[eid].meta.get("qualifier") and descriptor_relation(
                    desc, [("free", str(self.ents[eid].meta["qualifier"]))]) == "agree":
                # an entity already split off under this description (it carries it as its qualifier, and
                # its pair is with a person): the same exact name with the same description is the second
                # signal. Without it every mention would mint person/x-analyst-2, -3, ...
                qual.append((eid, sc, rel, False))
            else:
                held.append(eid)
                out["needs_person"].append(f"'{name}' is a common name; same spelling as {eid} ({theirs}) "
                                           "but nothing else links them")
        if not ok and qual:
            # the qualified entity with this description; several (split before this rule): the oldest
            # id, and the person is told about the others (they are proposed as duplicates anyway)
            qual.sort(key=lambda x: (len(x[0]), x[0]))
            eid = qual[0][0]
            out.update(match=eid, score=100, why="exact known name with the same description (qualifier)",
                       needs_person=[f"'{name}' ({out['qualifier']}) may also be {', '.join(x[0] for x in qual[1:])} "
                                     "(same name and description)"] if len(qual) > 1 else [])
            return out
        held += [x[0] for x in qual]
        if len(ok) > 1:
            fact = ctx.get("fact") or {}
            src = ctx.get("source")

            def holds(eid: str) -> bool:
                v = mdstore.fold(str(fact.get("value", "")))
                return any(f.get("property") == fact.get("property") and mdstore.fold(str(f.get("value"))) == v
                           and any(str(ev.get("cite", "")).split("@", 1)[0] == src for ev in f.get("evidence") or [])
                           for f in self.ents[eid].facts)
            for keep in (lambda x: bool(src and fact) and holds(x[0]), lambda x: x[3],
                         lambda x: x[2] == "agree", lambda x: x[1].corroborated):
                narrowed = [x for x in ok if keep(x)]
                if narrowed:
                    ok = narrowed
                if len(ok) == 1:
                    break
        if len(ok) == 1:
            eid, sc, rel, strong = ok[0]
            extra = [k for k in sc.features if k in ("same_source", "neighbour", "shared_id")]
            out.update(match=eid, score=100, needs_person=[],
                       why="exact known name" + (f" with {', '.join(extra)}" if extra else ""))
            return out
        out["ambiguous"] = [x[0] for x in ok] + held
        out["score"] = 100 if out["ambiguous"] else 0
        if len(ok) > 1:
            out["needs_person"].append(f"'{name}' may be any of {', '.join(x[0] for x in ok)} (same name; "
                                       "nothing tells them apart)")
        return out


def context_for(c: dict, side: str, store=None) -> dict:
    """Corroboration context for one side of a candidate fact: its source and the other side."""
    ctx: dict = {}
    cite = str(c.get("cite") or "")
    if cite:
        ctx["source"] = cite.split("@", 1)[0]
    other = c.get("object") if side == "subject" else c.get("subject")
    oid = None
    if store is not None and other:
        oid = store._alias.get(mdstore.fold(str(other))) if hasattr(store, "_alias") else None
        if oid:
            ctx["neighbour_ids"] = [oid]
            ctx["neighbour_dir"] = "out" if side == "subject" else "in"
            ctx["neighbour_property"] = c.get("property")
    if side == "subject" and c.get("subject_type") in (None, "Person", "Thing"):
        d = candidate_descriptors(c, side, store)         # same-name people: role, place, organisation
        if d:
            ctx["descriptors"] = d
        ctx["fact"] = {"property": c.get("property"), "value": oid or c.get("object")}
    return ctx


# --------------------------------------------------------------------------- same-name people (B1-B3)
# Two different people may share a name ("Mohammed Ali, a journalist in Cairo" and "Mohammed Ali, an
# engineer in Tehran"). What the evidence says about them (role, place, organisation, title, or the
# "Name - role" / "Name, role," / "Name is a role" wording of the quote) is their descriptor. Same name +
# descriptors that differ = two entities, unless a shared id or a shared neighbour links them; the pair
# goes to a person. A shared source alone does not join them (both can be named in one document).
DESC_GROUPS = {
    "role": {"role", "title", "job_title", "position", "rank", "occupation", "job", "jobtitle"},
    "place": {"located_in", "based_in", "lives_in", "location", "nationality", "citizen_of", "resides_in"},
    "org": {"works_for", "member_of", "employed_by", "affiliated_with", "serves_in", "belongs_to"},
}
_DESC_PROP = {p: g for g, ps in DESC_GROUPS.items() for p in ps}
_DESC_STOP = {"a", "an", "the", "of", "in", "at", "for", "and", "or", "to", "from", "with", "based", "working",
              "works", "work", "who", "is", "was", "as", "on", "by", "his", "her", "their", "its", "who", "that",
              "living", "lives", "now", "currently", "former", "formerly", "also", "known", "said", "says"}
_QUOTE_DESC = re.compile(r"^(?:\s*\(([^)\n]{2,80})\)|\s*[—–]\s*([^.;\n|]{2,120})|\s+-\s+([^.;\n|]{2,120})"
                         r"|,\s*([^,.;\n]{2,120}),|\s+(?:is|was)\s+((?:an?|the)\s+[^.;\n|]{2,120}))")


def desc_tokens(text: str) -> frozenset:
    return frozenset(t for t in re.split(r"[^\w]+", mdstore.fold(str(text))) if len(t) > 1 and t not in _DESC_STOP)


def quote_descriptor(quote: str, names_: Iterable[str]) -> str:
    """The descriptor written next to a name in a quote: "Name — role", "Name (role)", "Name, role, ...",
    "Name is a role". '' when there is none."""
    q = str(quote or "")
    low = q.lower()
    for n in sorted({str(x) for x in names_ if x}, key=len, reverse=True):
        i = low.find(n.lower())
        while i > 0 and q[i - 1].isalnum():               # inside a longer name ("Ahmed Mohammed Ali")
            i = low.find(n.lower(), i + 1)
        if i < 0:
            continue
        m = _QUOTE_DESC.match(q[i + len(n):])
        if m:
            return next(g for g in m.groups() if g).strip().rstrip(".")
    return ""


def candidate_descriptors(c: dict, side: str = "subject", store=None) -> list[tuple[str, str]]:
    """[(group, text)] that describe one side of a candidate fact: its value when the property is a
    role / place / organisation property (subject side), and the wording of its quote."""
    name = c.get(side)
    if not name:
        return []
    out: list[tuple[str, str]] = []
    grp = _DESC_PROP.get(str(c.get("property") or ""))
    if side == "subject" and grp and c.get("object"):
        v = str(c["object"])
        e = store.get(v) if (store is not None and "/" in v) else None
        out.append((grp, e.name if e is not None else v))
    q = quote_descriptor(c.get("quote", ""), [name])
    if q and all(desc_tokens(q) != desc_tokens(t) for _, t in out):
        out.append(("free", q))
    return [(g, t) for g, t in out if desc_tokens(t)]


def entity_descriptors(e, ents: dict | None = None) -> list[tuple[str, str]]:
    """[(group, text)] known about an entity: its qualifier, role / place / organisation facts, and
    the descriptors written next to its names in its evidence quotes."""
    out: list[tuple[str, str]] = []
    if e.meta.get("qualifier"):
        out.append(("free", str(e.meta["qualifier"])))
    nm = [e.name, *e.aliases]
    for f in (e.facts or [])[:60]:
        if f.get("status") == "retired":
            continue
        grp = _DESC_PROP.get(str(f.get("property") or ""))
        v = f.get("value")
        if grp and v is not None:
            o = (ents or {}).get(v) if isinstance(v, str) else None
            out.append((grp, o.name if o is not None else str(v)))
        for ev in (f.get("evidence") or [])[:3]:
            q = quote_descriptor(ev.get("quote", ""), nm)
            if q:
                out.append(("free", q))
    seen, uniq = set(), []
    for g, t in out:
        k = (g, desc_tokens(t))
        if k[1] and k not in seen:
            seen.add(k)
            uniq.append((g, t))
    return uniq


def _desc_class(g: str) -> str:
    return "role" if g in ("free", "role") else g


def descriptor_relation(new: list[tuple[str, str]], old: list[tuple[str, str]]) -> str:
    """'agree' | 'conflict' | 'unknown'. A new descriptor agrees with a known one when one's words are
    contained in the other's, or they share half their words; it conflicts when a known descriptor of
    the same kind (role/free text, place, organisation) exists and none agrees. Any conflict wins:
    a wrong merge costs more than a missed one."""
    agree = conflict = False
    for g, t in new:
        a = desc_tokens(t)
        same_kind, hit = False, False
        for g2, t2 in old:
            if not (g == g2 or "free" in (g, g2)):
                continue
            b = desc_tokens(t2)
            if a <= b or b <= a or len(a & b) / max(1, len(a | b)) >= 0.5:
                hit = True
                break
            if _desc_class(g) == _desc_class(g2):
                same_kind = True
        if hit:
            agree = True
        elif same_kind:
            conflict = True
    return "conflict" if conflict else ("agree" if agree else "unknown")


def descriptor_text(desc: list[tuple[str, str]]) -> str:
    """One short qualifier for display: the role / free text first, then place, then organisation."""
    order = {"free": 0, "role": 1, "place": 2, "org": 3}
    parts, seen = [], set()
    for g, t in sorted(desc, key=lambda x: order.get(x[0], 9)):
        k = desc_tokens(t)
        if k and not any(k <= s for s in seen):
            seen.add(k)
            parts.append(str(t).strip())
    return "; ".join(parts[:2])[:120]


def descriptor_slug(desc: list[tuple[str, str]] | str) -> str:
    """A short id part from a descriptor: up to three content words ("journalist-cairo")."""
    text = desc if isinstance(desc, str) else descriptor_text(desc)
    toks = [t for t in re.split(r"[^\w]+", mdstore.fold(text)) if len(t) > 1 and t not in _DESC_STOP]
    return mdstore.slug(" ".join(toks[:3]), 40) if toks else ""


# --------------------------------------------------------------------------- evaluation
def evaluate_pairs(rows: list[dict], resolve_fn) -> dict:
    """rows: {name_a, name_b, type?, same (1/0)} -> precision/recall of 'same' decisions.
    resolve_fn(a, b, type) -> True (merge), False (different), None (review)."""
    tp = fp = fn = tn = review = 0
    examples = {"false_merge": [], "missed": []}
    for r in rows:
        truth = str(r.get("same", "")).strip().lower() in ("1", "true", "yes", "y")
        got = resolve_fn(r["name_a"], r["name_b"], r.get("type") or None)
        if got is None:
            review += 1
            if truth:
                fn += 1
            else:
                tn += 1
            continue
        if got and truth:
            tp += 1
        elif got and not truth:
            fp += 1; examples["false_merge"].append((r["name_a"], r["name_b"]))
        elif not got and truth:
            fn += 1; examples["missed"].append((r["name_a"], r["name_b"]))
        else:
            tn += 1
    prec = tp / (tp + fp) if tp + fp else 1.0
    rec = tp / (tp + fn) if tp + fn else 1.0
    return {"pairs": len(rows), "auto_merge_precision": round(prec, 3), "auto_merge_recall": round(rec, 3),
            "to_review": review, "tp": tp, "fp": fp, "fn": fn, "tn": tn,
            "false_merges": examples["false_merge"][:10], "missed": examples["missed"][:10]}


def bcubed(pred: dict[str, str], gold: dict[str, str]) -> dict:
    """B-cubed precision/recall: pred/gold map item -> cluster id."""
    items = [i for i in gold if i in pred]
    if not items:
        return {"precision": 0.0, "recall": 0.0, "f1": 0.0, "items": 0}
    pc: dict[str, set] = {}
    gc: dict[str, set] = {}
    for i in items:
        pc.setdefault(pred[i], set()).add(i)
        gc.setdefault(gold[i], set()).add(i)
    p = sum(len(pc[pred[i]] & gc[gold[i]]) / len(pc[pred[i]]) for i in items) / len(items)
    r = sum(len(pc[pred[i]] & gc[gold[i]]) / len(gc[gold[i]]) for i in items) / len(items)
    f = 2 * p * r / (p + r) if p + r else 0.0
    return {"precision": round(p, 3), "recall": round(r, 3), "f1": round(f, 3), "items": len(items)}


# --------------------------------------------------------------------------- alias tables (optional)
_ALIAS_CACHE: dict[str, dict[str, tuple[str, ...]]] = {}
_TABLE_INFO: dict[str, dict] = {}           # table label -> {"trusted", "internal", "path"}


def table_specs() -> list[dict]:
    """[names] alias_tables as a list of {path, trusted, internal, name}. A plain string is your own
    (internal) table; a table {path = "...", trusted = false, internal = false} is an imported list
    (scripts/fetch_alias_lists.py). trusted: a hit counts as a known spelling; else it only suggests."""
    out = []
    for t in CFG.get("alias_tables") or []:
        if isinstance(t, dict):
            if not t.get("path"):
                continue
            out.append({"path": str(t["path"]), "trusted": bool(t.get("trusted", False)),
                        "internal": bool(t.get("internal", False)), "name": str(t.get("name") or "")})
        elif str(t).strip():
            out.append({"path": str(t), "trusted": False, "internal": True, "name": ""})
    return out


def _table_path(path: str) -> Path | None:
    """A table path: absolute; else relative to the KB repo; else relative to the settings folder
    (config folder), so "../offline/alias_lists/x.tsv" finds the bundle's lists."""
    p = Path(path)
    if p.is_absolute():
        return p if p.exists() else None
    for base in (CFG.get("_repo"), CFG.get("_base")):
        if base and (Path(base) / p).exists():
            return Path(base) / p
    return None


def table_info(group: str) -> dict:
    """Settings of the table an alias-table group came from ({} when unknown)."""
    return _TABLE_INFO.get(group.split(":", 1)[0], {})


def alias_table() -> dict[str, tuple[str, ...]]:
    """fold(name) -> alias-table groups ("<table label>:<group>"), from [names] alias_tables (off when
    the list is empty).

    Each file is CSV or TSV with columns group, name and optionally lang, e.g. an offline export of
    Wikidata or GeoNames labels in he/ar/fa/en (scripts/fetch_alias_lists.py): every name in one group
    is a known spelling of the same thing. Never a corroborator. Internal tables win over imported
    ones (Matcher.score); imported lists only suggest unless marked trusted."""
    specs = table_specs()
    if not specs:
        return {}
    key = json.dumps(specs, sort_keys=True) + "|" + CFG.get("_repo", "") + "|" + CFG.get("_base", "")
    if key in _ALIAS_CACHE:
        return _ALIAS_CACHE[key]
    import csv
    out: dict[str, set[str]] = {}
    for spec in specs:
        p = _table_path(spec["path"])
        if p is None:
            continue
        label = spec["name"] or p.name
        _TABLE_INFO[label] = {"trusted": spec["trusted"], "internal": spec["internal"], "path": str(p)}
        text = p.read_text(encoding="utf-8-sig")
        delim = "\t" if "\t" in text.split("\n", 1)[0] else ","
        for row in csv.reader(text.splitlines(), delimiter=delim):
            if len(row) < 2 or not row[0].strip() or row[0].strip().lower() == "group" or row[0].startswith("#"):
                continue
            fk = mdstore.fold(row[1])
            if fk:
                out.setdefault(fk, set()).add(f"{label}:{row[0].strip()}")
    res = {k: tuple(sorted(v)) for k, v in out.items()}
    _ALIAS_CACHE[key] = res
    return res


def table_link(table: dict, a_folds: Iterable[str], b_folds: Iterable[str]) -> tuple[set[str], bool]:
    """(shared alias-table groups of two sets of names, trusted?). Internal tables win: when both
    sides are in your internal tables but in no shared internal group, imported links are ignored."""
    ga = {g for f in a_folds for g in table.get(f, ())}
    gb = {g for f in b_folds for g in table.get(f, ())}
    shared = ga & gb
    if not shared:
        return set(), False
    ia = {g for g in ga if table_info(g).get("internal")}
    ib = {g for g in gb if table_info(g).get("internal")}
    if ia and ib and not (ia & ib):
        return set(), False                      # your own table keeps them apart
    return shared, any(table_info(g).get("trusted") for g in shared)


# --------------------------------------------------------------------------- aliases with language tags
def add_alias(e, name: str, lang: str | None = None) -> bool:
    """Add a name to an entity's aliases with a language tag (he, ar, fa, en; entity meta alias_lang).
    False when the name is already known."""
    if not name or mdstore.fold(name) in {mdstore.fold(a) for a in [e.name, *e.aliases]}:
        return False
    e.aliases.append(name)
    tags = dict(e.meta.get("alias_lang") or {})
    tags[name] = lang or lang_tag(name)
    e.meta["alias_lang"] = tags
    return True


def aliases_by_lang(e) -> dict[str, list[str]]:
    tags = e.meta.get("alias_lang") or {}
    out: dict[str, list[str]] = {}
    for n in [e.name, *e.aliases]:
        out.setdefault(tags.get(n) or lang_tag(n), []).append(n)
    return out


# --------------------------------------------------------------------------- reversible merges (B3)
def _snapshot(e) -> dict:
    import copy
    return copy.deepcopy(e.to_meta())


def merge_entities(store, keep_id: str, drop_id: str, by: str, why: str = "", evidence: dict | None = None) -> dict:
    """Merge drop into keep. Facts move (re-keyed to keep; same fact -> evidence added), names become
    aliases, links from other entities point to keep, drop becomes a redirect stub. Everything is
    recorded in entities/_merges.jsonl so `unmerge` can put it back."""
    from .entities import fact_id
    keep, drop = store.get(keep_id), store.get(drop_id)
    if keep is None or drop is None:
        raise ValueError(f"unknown entity: {keep_id if keep is None else drop_id}")
    if keep_id == drop_id:
        raise ValueError("cannot merge an entity into itself")
    if keep.type != drop.type and "Thing" not in (keep.type, drop.type):
        raise ValueError(f"different entity types ({keep.type} vs {drop.type}): never merged")
    for a in [drop.name, *drop.aliases, drop_id]:
        if any(frozenset((_nm_key(a), _nm_key(b))) in load_never_merge(store.repo)
               for b in [keep.name, *keep.aliases, keep_id]):
            raise ValueError(f"{keep_id} and {drop_id} are on the never-merge list")
    keep_before = _snapshot(keep)
    drop_before = _snapshot(drop)
    moved, evidence_added, aliases_added, relinked = [], [], [], []
    for n in [drop.name, *drop.aliases]:
        lang = (drop.meta.get("alias_lang") or {}).get(n)
        if add_alias(keep, n, lang):
            aliases_added.append(n)
    for f in drop.facts:
        nf = dict(f)
        nid = fact_id(keep_id, f["property"], str(f.get("value")))
        old = keep.fact(nid)
        if old is not None:
            have = {ev.get("cite") for ev in old.get("evidence", [])}
            add = [ev for ev in f.get("evidence", []) if ev.get("cite") not in have]
            old.setdefault("evidence", []).extend(add)
            evidence_added.append({"fact": nid, "cites": [ev.get("cite") for ev in add], "from": f["id"]})
            continue
        nf["id"] = nid
        nf["merged_from"] = drop_id
        nf.setdefault("former_ids", []).append(f["id"])
        keep.facts.append(nf)
        moved.append({"from": f["id"], "to": nid})
    for o in store.all():
        if o.id in (keep_id, drop_id):
            continue
        changed = False
        for f in o.facts:
            if f.get("value") == drop_id:
                old_id = f["id"]
                f["value"] = keep_id
                f["id"] = fact_id(o.id, f["property"], keep_id)
                f.setdefault("former_ids", []).append(old_id)
                relinked.append({"entity": o.id, "from": old_id, "to": f["id"]})
                changed = True
        if changed:
            store.upsert(o, by)
    store.upsert(keep, by)
    drop.facts = []
    drop.aliases = []
    drop.meta["merged_into"] = keep_id
    drop.meta["merged_by"] = by
    store.upsert(drop, by)
    row = log_merge(store.repo, {"kind": "merge", "keep": keep_id, "drop": drop_id, "by": by, "why": why,
                                 "evidence": evidence or {}, "moved": moved, "evidence_added": evidence_added,
                                 "aliases_added": aliases_added, "relinked": relinked,
                                 "keep_before": keep_before, "drop_before": drop_before})
    store.reload()
    return row


def unmerge(store, merge_id: str, by: str, why: str = "") -> dict:
    """Undo one recorded merge: drop comes back as it was, keep loses what the merge added, links
    point back. Later changes to keep's other facts stay. The pair goes on the never-merge list
    (unless [names] never_merge_on_undo = false)."""
    from .entities import Entity
    rows = read_merges(store.repo)
    row = next((r for r in rows if r.get("id") == merge_id and r.get("kind") in ("merge", "split")), None)
    if row is None:
        raise ValueError(f"no merge or split {merge_id} in entities/_merges.jsonl")
    if any(r.get("kind") == "undo" and r.get("undoes") == merge_id for r in rows):
        raise ValueError(f"{merge_id} was already undone")
    if row["kind"] == "split":
        return _unsplit(store, row, by, why)
    keep_id, drop_id = row["keep"], row["drop"]
    keep = store.get(keep_id)
    if keep is None:
        raise ValueError(f"{keep_id} no longer exists")
    moved_to = {m["to"] for m in row.get("moved", [])}
    keep.facts = [f for f in keep.facts if f["id"] not in moved_to]
    # facts applied through an AI merge after it was made (facts._merge_followup): created ones go back
    # to the restored entity, extra sources are taken off. Supersessions they caused are not reverted.
    back_facts = []
    for fu in (r for r in rows if r.get("kind") == "merge_followup" and r.get("of") == merge_id):
        f = keep.fact(fu.get("fact", "")) if fu.get("entity") == keep_id else None
        if f is None:
            continue
        if fu.get("created"):
            keep.facts.remove(f)
            back_facts.append(f)
        else:
            f["evidence"] = [ev for ev in f.get("evidence", []) if ev.get("cite") != fu.get("cite")]
    for ea in row.get("evidence_added", []):
        f = keep.fact(ea["fact"])
        if f is not None:
            f["evidence"] = [ev for ev in f.get("evidence", []) if ev.get("cite") not in set(ea["cites"])]
    added = set(row.get("aliases_added", []))
    keep.aliases = [a for a in keep.aliases if a not in added]
    tags = {k: v for k, v in (keep.meta.get("alias_lang") or {}).items() if k not in added}
    if tags:
        keep.meta["alias_lang"] = tags
    else:
        keep.meta.pop("alias_lang", None)
    store.upsert(keep, by)
    for rl in row.get("relinked", []):
        o = store.get(rl["entity"])
        f = o.fact(rl["to"]) if o else None
        if f is not None:
            f["value"] = drop_id
            f["id"] = rl["from"]
            if f.get("former_ids"):
                f["former_ids"] = [x for x in f["former_ids"] if x != rl["from"]] or None
                if not f["former_ids"]:
                    f.pop("former_ids")
            store.upsert(o, by)
    d = row["drop_before"]
    restored = Entity(d["id"], d.get("type", "Thing"), d.get("name", d["id"]), list(d.get("aliases") or []),
                      list(d.get("facts") or []),
                      {k: v for k, v in d.items() if k not in ("id", "type", "name", "aliases", "facts")})
    restored.meta.pop("merged_into", None)
    restored.meta.pop("merged_by", None)
    from .entities import fact_id
    for f in back_facts:
        nf = dict(f)
        nf["id"] = fact_id(drop_id, f["property"], str(f.get("value")))
        nf.setdefault("former_ids", []).append(f["id"])
        restored.facts.append(nf)
    store.upsert(restored, by)
    if CFG.get("never_merge_on_undo", True):
        add_never_merge(store.repo, keep_id, drop_id, by, why or f"merge {merge_id} undone")
    out = log_merge(store.repo, {"kind": "undo", "undoes": merge_id, "keep": keep_id, "drop": drop_id,
                                 "by": by, "why": why})
    store.reload()
    return out


def split_new_id(store, eid: str, new_name: str, new_type: str | None = None) -> str:
    """The id split_entity gives the new entity."""
    from .entities import entity_id
    e = store.get(eid)
    nid = entity_id(new_type or (e.type if e else "Thing"), new_name)
    if store.get(nid) is not None:
        nid = f"{nid}-{mdstore.sha(eid + new_name, 4)}"
    return nid


def split_entity(store, eid: str, fact_ids: list[str], new_name: str, by: str, why: str = "",
                 aliases: list[str] | None = None, new_type: str | None = None) -> dict:
    """Move some facts (and aliases) of one entity to a new entity: for two people that were joined
    without a recorded merge. Recorded; `unmerge <id>` joins them back."""
    from .entities import Entity, fact_id
    e = store.get(eid)
    if e is None:
        raise ValueError(f"unknown entity: {eid}")
    nid = split_new_id(store, eid, new_name, new_type)
    ne = Entity(nid, new_type or e.type, new_name)
    want = set(fact_ids)
    moved = []
    for f in list(e.facts):
        if f["id"] in want:
            e.facts.remove(f)
            nf = dict(f)
            nf["id"] = fact_id(nid, f["property"], str(f.get("value")))
            nf["split_from"] = eid
            nf.setdefault("former_ids", []).append(f["id"])
            ne.facts.append(nf)
            moved.append({"from": f["id"], "to": nf["id"]})
    missing = want - {m["from"] for m in moved}
    if missing:
        raise ValueError(f"facts not on {eid}: {', '.join(sorted(missing))}")
    moved_aliases = []
    for a in aliases or []:
        if a in e.aliases:
            e.aliases.remove(a)
            add_alias(ne, a, (e.meta.get("alias_lang") or {}).get(a))
            moved_aliases.append(a)
    ne.meta["split_from"] = eid
    store.upsert(e, by)
    store.upsert(ne, by)
    row = log_merge(store.repo, {"kind": "split", "keep": eid, "drop": nid, "by": by, "why": why,
                                 "moved": moved, "aliases_moved": moved_aliases})
    store.reload()
    return row


def _unsplit(store, row: dict, by: str, why: str) -> dict:
    e, ne = store.get(row["keep"]), store.get(row["drop"])
    if e is None or ne is None:
        raise ValueError("one side of the split no longer exists")
    back = {m["to"]: m["from"] for m in row.get("moved", [])}
    for f in list(ne.facts):
        if f["id"] in back:
            nf = dict(f)
            nf["id"] = back[f["id"]]
            nf.pop("split_from", None)
            nf["former_ids"] = [x for x in nf.get("former_ids", []) if x != nf["id"]]
            if not nf["former_ids"]:
                nf.pop("former_ids")
            e.facts.append(nf)
            ne.facts.remove(f)
    for a in row.get("aliases_moved", []):
        add_alias(e, a, (ne.meta.get("alias_lang") or {}).get(a))
        if a in ne.aliases:
            ne.aliases.remove(a)
    store.upsert(e, by)
    ne.meta["merged_into"] = e.id
    ne.meta["merged_by"] = by
    ne.facts, ne.aliases = [], []
    store.upsert(ne, by)
    out = log_merge(store.repo, {"kind": "undo", "undoes": row["id"], "keep": e.id, "drop": ne.id, "by": by,
                                 "why": why})
    store.reload()
    return out


# --------------------------------------------------------------------------- duplicates and model checks
def possible_duplicates(store, limit: int = 200) -> list[dict]:
    """Pairs of entities of one type whose names may be the same thing (any script), for `intelkb check`
    and `intelkb names duplicates`. Never-merge pairs and differing designators are left out."""
    m = Matcher(store.all(), store.repo)
    review_bits = float(CFG.get("review_bits", 3.0))
    seen: set[frozenset] = set()
    out = []
    by_fold: dict[tuple, list[str]] = {}
    for eid, ks in m.names.items():
        for k in ks:
            by_fold.setdefault((m.ents[eid].type, k.fold), []).append(eid)
    for eid, ks in m.names.items():
        e = m.ents[eid]
        for k in ks:
            # entities with exactly this name (same-name splits) always pair, also past max_candidates and
            # when a common name's weight is low: every split the resolver makes goes to a person
            twins = [i for i in by_fold.get((e.type, k.fold), []) if i != eid]
            for other in dict.fromkeys(twins + m.candidates(k, e.type)):
                pair = frozenset((eid, other))
                if other == eid or pair in seen:
                    continue
                if frozenset((_nm_key(eid), _nm_key(other))) in m.never:     # kept apart by id (same-name people)
                    continue
                sc = m.score(k.name, other, e.type)
                if sc.blocked or (sc.total < review_bits and other not in twins):
                    continue
                seen.add(pair)
                out.append({"a": eid, "b": other, "a_name": k.name, "b_name": m.ents[other].name,
                            "weight": sc.total, "cross_script": sc.cross_script, "common": sc.common,
                            "features": sc.features})
    out.sort(key=lambda r: -r["weight"])
    return out[:limit]


def model_check(llm, name: str, e) -> dict:
    """Ask the model whether name is entity e. Under B3 the answer is advice: it may suggest a match
    ([names] llm_check = suggest) or, only with llm_check = merge, decide one; it never rules a
    cross-script pair out on its own (the caller keeps the pair for a person)."""
    from . import prompts
    ans = llm.json("same_entity", prompts.SAME_ENTITY_SYSTEM,
                   prompts.as_data("names", f"NAME A: {name}\nNAME B: {e.name} (aliases: {', '.join(e.aliases)}; "
                                            f"type {e.type})"))
    return {"same": ans.get("same") is True, "reason": str(ans.get("reason", ""))[:200]}


def pair_decision(a: str, b: str, type_: str | None = None, context: dict | None = None,
                  assume_corroborated: bool = False) -> bool | None:
    """Name a vs name b alone (for `intelkb names eval`): True merge, None review, False different.
    assume_corroborated: score as if a second signal (shared source, neighbour or id) were present."""
    from .entities import Entity
    facts = [{"id": "f-eval", "property": "x", "value": "", "evidence": [{"cite": "doc-eval@v1"}]}]
    m = Matcher([Entity("x/b", type_ or "Thing", b, facts=facts if assume_corroborated else [])])
    ctx = dict(context or {})
    if assume_corroborated:
        ctx["source"] = "doc-eval"
    r = m.resolve(a, type_, ctx)
    if r["match"]:
        return True
    if r["ambiguous"]:
        return None
    return False


# --------------------------------------------------------------------------- changes as merge requests
def propose_change(kb, action: str, fn, title: str) -> dict:
    """Run fn(store) on a new branch names/<date>-<action>-<hash> and open a merge request: a person
    merges it to apply the merge, undo, split or never-merge entry. fn returns a dict for the body."""
    import datetime as dt

    from . import kblog, proposals
    from .entities import EntityStore
    from .gitops import open_merge_request
    g = kb.git
    today = dt.date.today().isoformat()
    branch = f"names/{today}-{action}-{mdstore.sha(title + dt.datetime.now().isoformat(), 6)}"
    base_commit = g.rev(g.main)
    url = None
    with g.worktree(branch) as wt:
        store = EntityStore(wt.path)
        info = fn(store) or {}
        if not wt.commit_all(f"Names: {title}"):
            return {"branch": None, "merge_request": None, "changed": False, **info}
        wt.push(branch)
        body = (f"{title}\n\n```json\n{json.dumps(info, ensure_ascii=False, indent=1, default=str)[:6000]}\n```\n\n"
                "Merge to apply. Every merge is recorded in `entities/_merges.jsonl` and can be undone with "
                "`intelkb names unmerge <id>`." + proposals.footer(proposals.describe_base(g, base_commit, branch)))
        try:
            url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                     f"[{kb.name}] names: {title}"[:200], body)
        except Exception:
            url = None
    proposals.record_branch(kb, branch, "names", base_commit, f"names: {title}", url)
    kblog.log_event(kb, "names", f"{branch}: {title}")
    return {"branch": branch, "merge_request": url, "changed": True, **info}

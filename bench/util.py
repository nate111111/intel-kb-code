"""Small helpers: UTF-8 file IO, text normalisation, numbers, statistics."""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import math
import random
import re
import sys
import unicodedata
from pathlib import Path
from typing import Any, Iterable

import yaml


def utf8_console() -> None:
    """Windows consoles default to cp1252/cp437; print UTF-8 instead of crashing."""
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass


def read_text(p: str | Path) -> str:
    return Path(p).read_text(encoding="utf-8", errors="replace")


def write_text(p: str | Path, text: str) -> Path:
    p = Path(p)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(text, encoding="utf-8", newline="\n")
    return p


def read_json(p: str | Path) -> Any:
    return json.loads(read_text(p))


def write_json(p: str | Path, obj: Any) -> Path:
    return write_text(p, json.dumps(obj, indent=1, ensure_ascii=False, default=str) + "\n")


def read_yaml(p: str | Path) -> Any:
    return yaml.safe_load(read_text(p))


def read_jsonl(p: str | Path) -> list[dict]:
    out = []
    for n, line in enumerate(read_text(p).splitlines(), 1):
        line = line.strip().lstrip("﻿")
        if not line or line.startswith("//"):
            continue
        try:
            out.append(json.loads(line))
        except json.JSONDecodeError as e:
            raise ValueError(f"{p}: line {n} is not valid JSON: {e}") from e
    return out


def write_jsonl(p: str | Path, rows: Iterable[dict]) -> Path:
    return write_text(p, "".join(json.dumps(r, ensure_ascii=False, default=str) + "\n" for r in rows))


def sha256_file(p: str | Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def sha(text: str, n: int = 12) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()[:n]


def today() -> str:
    return dt.date.today().isoformat()


def now() -> str:
    return dt.datetime.now().isoformat(timespec="seconds")


# ---------------------------------------------------------------- text normalisation

_QUOTES = {"‘": "'", "’": "'", "‚": "'", "‛": "'", "“": '"', "”": '"',
           "„": '"', "«": '"', "»": '"', "–": "-", "—": "-", "−": "-",
           " ": " ", " ": " ", " ": " ", "­": ""}
_QT = str.maketrans(_QUOTES)


def norm(text: str) -> str:
    """Normalise for quote matching: unicode NFKC, typographic quotes/dashes, case, whitespace."""
    t = unicodedata.normalize("NFKC", str(text or "")).translate(_QT).casefold()
    t = re.sub(r"[*_`#>|]+", " ", t)          # markdown decoration from extractors
    return re.sub(r"\s+", " ", t).strip()


_WORD = re.compile(r"[\w][\w\-./]*", re.U)
STOP = set("""a an the and or of to in on at by for with from as is are was were be been being it its this that
these those which who whom whose what when where why how not no yes do does did has have had will would can could
should may might must shall than then there their they them he she his her we our you your i me my also into over
under about after before between during per via such any all each other some more most very only same so if but
der die das und oder von zu im in am an auf mit für ist sind war waren ein eine einer eines dem den des nicht""".split())


def tokens(text: str, drop_stop: bool = True) -> list[str]:
    toks = [w.strip(".-/") for w in _WORD.findall(norm(text))]
    toks = [w for w in toks if w]
    return [w for w in toks if w not in STOP] if drop_stop else toks


def stem(w: str) -> str:
    """Crude suffix stripping so owns/owned/owner and system/systems meet (heuristic scoring only)."""
    for suf in ("ings", "ing", "ers", "er", "ed", "es", "s"):
        if len(w) - len(suf) >= 3 and w.endswith(suf):
            return w[: -len(suf)]
    return w


def stems(text: str) -> set[str]:
    return {stem(t) for t in tokens(text)}


def sentences(text: str) -> list[str]:
    out = []
    for block in re.split(r"\n\s*\n|\n(?=\s*[#*\-\d])", str(text or "")):   # paragraphs, headings, list items
        block = re.sub(r"\s+", " ", block).strip()
        if block:
            out += re.split(r"(?<=[.!?])\s+(?=[\"'(\[A-ZÄÖÜ0-9])", block)
    return [p.strip() for p in out if len(p.strip()) > 2]


# ---------------------------------------------------------------- numbers

_SCALE = {"thousand": 1e3, "k": 1e3, "tausend": 1e3, "million": 1e6, "mio": 1e6, "m": 1e6, "mn": 1e6,
          "billion": 1e9, "bn": 1e9, "mrd": 1e9, "milliarden": 1e9, "b": 1e9, "trillion": 1e12, "%": 1.0}
_NUM = re.compile(r"(?<![\w.])(-?\d{1,3}(?:[,\s' ]\d{3})+(?:\.\d+)?|-?\d+(?:[.,]\d+)?)\s*"
                  r"(thousand|tausend|million|mio|mn|billion|bn|mrd|milliarden|trillion|k|m|b|%)?(?![\w])",
                  re.I)


def numbers(text: str) -> list[float]:
    """All numbers in a text, with 'million'/'k'/'bn' scales applied (both raw and scaled are returned)."""
    out: list[float] = []
    for m in _NUM.finditer(str(text or "")):
        raw, scale = m.group(1), (m.group(2) or "").lower()
        s = raw.replace(" ", "").replace(" ", "").replace("'", "")
        if re.fullmatch(r"-?\d{1,3}(,\d{3})+(\.\d+)?", s):
            s = s.replace(",", "")
        elif re.fullmatch(r"-?\d+,\d+", s):
            s = s.replace(",", ".")
        try:
            v = float(s)
        except ValueError:
            continue
        out.append(v)
        if scale and scale != "%":
            out.append(v * _SCALE[scale])
    return out


def number_matches(answer: str, expected: float, rel_tol: float = 0.01) -> bool:
    for v in numbers(answer):
        if expected == 0 and abs(v) < 1e-9:
            return True
        if expected != 0 and abs(v - expected) <= abs(expected) * rel_tol:
            return True
    return False


# ---------------------------------------------------------------- statistics

def mean(xs: list[float]) -> float | None:
    xs = [x for x in xs if x is not None]
    return sum(xs) / len(xs) if xs else None


def percentile(xs: list[float], p: float) -> float | None:
    xs = sorted(x for x in xs if x is not None)
    if not xs:
        return None
    i = (len(xs) - 1) * p
    lo, hi = math.floor(i), math.ceil(i)
    return xs[lo] + (xs[hi] - xs[lo]) * (i - lo)


def bootstrap_ci(xs: list[float], n: int = 1000, seed: int = 42, alpha: float = 0.05) -> tuple[float, float] | None:
    xs = [x for x in xs if x is not None]
    if len(xs) < 2:
        return None
    rng = random.Random(seed)
    means = sorted(sum(rng.choice(xs) for _ in xs) / len(xs) for _ in range(n))
    return means[int(n * alpha / 2)], means[int(n * (1 - alpha / 2)) - 1]


def cohen_kappa(a: list, b: list) -> float | None:
    if not a or len(a) != len(b):
        return None
    labels = sorted(set(a) | set(b), key=str)
    n = len(a)
    po = sum(x == y for x, y in zip(a, b)) / n
    pe = sum((a.count(l) / n) * (b.count(l) / n) for l in labels)
    return 1.0 if pe == 1 else (po - pe) / (1 - pe)


def fmt(x: Any, pct: bool = False, digits: int = 2) -> str:
    if x is None:
        return "-"
    if isinstance(x, float):
        return f"{x * 100:.0f}%" if pct else f"{x:.{digits}f}"
    return str(x)

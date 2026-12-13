"""Markdown files with YAML frontmatter, plus small id/hash helpers."""
from __future__ import annotations

import hashlib
import re
import unicodedata
from pathlib import Path

import yaml

_FM = re.compile(r"\A---\r?\n(.*?)\r?\n---\r?\n?(.*)\Z", re.S)


def read(path: Path) -> tuple[dict, str]:
    text = Path(path).read_text(encoding="utf-8")
    m = _FM.match(text)
    if not m:
        return {}, text
    meta = yaml.safe_load(m.group(1)) or {}
    return meta, m.group(2)


def write(path: Path, meta: dict, body: str = "") -> None:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    fm = yaml.safe_dump(meta, sort_keys=False, allow_unicode=True, width=100)
    path.write_text(f"---\n{fm}---\n{body.rstrip()}\n", encoding="utf-8", newline="\n")


def _plain(text: str) -> str:
    t = unicodedata.normalize("NFKD", str(text))
    t = "".join(c for c in t if not unicodedata.combining(c)).casefold()
    t = re.sub(r"[^\w]+", " ", t)
    return re.sub(r"\s+", " ", t).strip()


def fold(text: str) -> str:
    """Normalise for matching: strip accents and diacritics, lowercase, collapse punctuation;
    Hebrew final letters, Arabic/Persian letter variants, acronym quote marks and invisible
    characters are unified too (textnorm.name_key)."""
    from .textnorm import name_key
    t = unicodedata.normalize("NFKD", str(text))
    t = "".join(c for c in t if not unicodedata.combining(c))
    return name_key(t)


def slug(text: str, max_len: int = 60) -> str:
    """File/id slug: readable (keeps Hebrew final letters), stable."""
    s = _plain(text).replace(" ", "-")
    return (s[:max_len].strip("-")) or "item"


def sha(text: str | bytes, n: int = 12) -> str:
    if isinstance(text, str):
        text = text.encode("utf-8")
    return hashlib.sha256(text).hexdigest()[:n]


def file_sha(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()[:16]

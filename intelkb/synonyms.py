"""Curated synonym and alias expansion for keyword and name search (J6).

Sources, read per KB and cached until the files change:
  1. SCHEMA.md glossary (section "Glossary", below the marker): `- **TERM**: meaning (aliases: a, b)`.
     TERM and its aliases form one group; a short meaning (an acronym's expansion, at most
     [search] synonyms_meaning_words words) joins the group too.
  2. Optional extra file, [search] synonyms_file (path inside the KB repo, e.g. "synonyms.txt"):
     one group per line, terms separated by "=" (or "|"); "#" starts a comment.
       PayGW = Payments Gateway = PG-2
       צה"ל = IDF = Israel Defense Forces

A query that contains a term (whole words, after the same normalisation as the index) gets extra
keyword queries with the term replaced by each other member of its group. Meaning-based search is
not expanded (the embedding model already handles synonyms). A configured file that is missing
or unreadable is an error: doctor fails and every search says so (no silent no-op). The number of
groups is reported at server start, by doctor and by `search --explain`.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from . import textnorm

_CACHE: dict[str, tuple[tuple, "Synonyms"]] = {}
_ALIASES = re.compile(r"\(\s*aliases?\s*:\s*(.*?)\)\s*\.?\s*$", re.I)


@dataclass
class Synonyms:
    groups: list[list[str]] = field(default_factory=list)       # original spellings
    from_glossary: int = 0
    from_file: int = 0
    error: str = ""                                              # configured file missing / unreadable
    file: str = ""

    @property
    def count(self) -> int:
        return len(self.groups)

    def summary(self) -> str:
        s = f"{self.count} groups ({self.from_glossary} from the SCHEMA.md glossary"
        s += f", {self.from_file} from {self.file})" if self.file else ")"
        return s + (f"; ERROR: {self.error}" if self.error else "")

    def expand(self, query: str, max_variants: int = 4) -> list[tuple[str, str, str]]:
        """[(variant query, matched term, replacement)] for terms of the query (normalised text)."""
        qn = textnorm.index_text(query)
        out: list[tuple[str, str, str]] = []
        seen = {qn}
        for g in self.groups:
            keys = [(t, textnorm.index_text(t)) for t in g]
            for term, key in sorted(keys, key=lambda x: -len(x[1])):       # longest term first
                if not key:
                    continue
                pat = re.compile(r"(?<!\w)" + re.escape(key) + r"(?!\w)")
                if not pat.search(qn):
                    continue
                for other, okey in keys:
                    if not okey or okey == key:
                        continue
                    v = pat.sub(okey, qn)
                    if v not in seen:
                        seen.add(v)
                        out.append((v, term, other))
                    if len(out) >= max_variants:
                        return out
                break                                    # one match per group is enough
        return out


def _glossary_groups(text: str, meaning_words: int) -> list[list[str]]:
    from .schema import glossary_entries
    out = []
    for line in glossary_entries(text):
        m = re.match(r"^-\s*\*\*(.+?)\*\*\s*:?\s*(.*)$", line)
        if not m:
            continue
        term, rest = m.group(1).strip(), m.group(2).strip()
        group = [term]
        am = _ALIASES.search(rest)
        if am:
            group += [a.strip() for a in re.split(r"[,;،]", am.group(1)) if a.strip()]
            rest = rest[: am.start()].strip()
        meaning = rest.rstrip(". ").strip()
        if meaning and meaning_words > 0 and len(meaning.split()) <= meaning_words and not re.search(r"[:;()]", meaning):
            group.append(meaning)
        group = list(dict.fromkeys(group))
        if len(group) >= 2:
            out.append(group)
    return out


def _file_groups(text: str) -> list[list[str]]:
    out = []
    for line in text.splitlines():
        line = line.split("#", 1)[0].strip()
        if not line:
            continue
        group = list(dict.fromkeys(t.strip() for t in re.split(r"\s*[=|]\s*", line) if t.strip()))
        if len(group) >= 2:
            out.append(group)
    return out


def load(settings, repo: Path) -> Synonyms:
    """The KB's synonym groups (empty when [search] synonyms = false)."""
    repo = Path(repo)
    if not settings.get("search.synonyms", True):
        return Synonyms()
    from .schema import path as schema_path
    sp = schema_path(repo)
    fname = str(settings.get("search.synonyms_file", "") or "")
    fp = (repo / fname) if fname else None
    words = int(settings.get("search.synonyms_meaning_words", 4) or 0)

    def stamp(p):
        try:
            st = p.stat()
            return (st.st_mtime_ns, st.st_size)
        except OSError:
            return None

    key = (stamp(sp), str(fp) if fp else "", stamp(fp) if fp else None, words)
    hit = _CACHE.get(str(repo))
    if hit and hit[0] == key:
        return hit[1]
    syn = Synonyms(file=fname)
    try:
        if sp.exists():
            g = _glossary_groups(sp.read_text(encoding="utf-8"), words)
            syn.groups += g
            syn.from_glossary = len(g)
    except OSError as e:
        syn.error = f"SCHEMA.md unreadable: {e}"
    if fp is not None:
        if not fp.exists():
            syn.error = f"[search] synonyms_file '{fname}' not found in the KB repo ({fp})"
        else:
            try:
                g = _file_groups(fp.read_text(encoding="utf-8"))
                syn.groups += g
                syn.from_file = len(g)
            except (OSError, UnicodeDecodeError) as e:
                syn.error = f"[search] synonyms_file '{fname}' unreadable: {e}"
    _CACHE[str(repo)] = (key, syn)
    return syn

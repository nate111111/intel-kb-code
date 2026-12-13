"""Citations: keys, verbatim quote verification, links and human-readable labels.

Citation key:  <source_id>@v<version>#<anchor>      e.g.  doc-1a2b3c4d5e@v3#p12.s4
A quote is accepted only if it appears word for word in a text or OCR segment of the
snapshot, compared on a match key (textnorm.quote_key: whitespace, quote marks, markdown
emphasis, invisible direction marks, Hebrew niqqud and final letters, Arabic/Persian letter
variants and diacritics). The ORIGINAL passage text is returned and stored as the quote. Model descriptions of
images ('vision' segments) can be read and cited as descriptions, never quoted.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field

from rapidfuzz import fuzz

from . import mdstore, textnorm
from .sources import Registry, Snapshot

KEY_RE = re.compile(r"^(doc-[0-9a-f]+)@v(\d+)#([\w.\-]+)$")


def norm(text: str) -> str:
    """Quote match key (see textnorm.quote_key)."""
    return textnorm.quote_key(text)


def make_key(source_id: str, version: int, anchor: str) -> str:
    return f"{source_id}@v{version}#{anchor}"


def parse_key(key: str) -> tuple[str, int, str]:
    m = KEY_RE.match(key.strip())
    if not m:
        raise ValueError(f"Not a citation key: {key!r} (expected doc-…@vN#anchor)")
    return m.group(1), int(m.group(2)), m.group(3)


@dataclass
class CiteResult:
    ok: bool
    key: str | None = None
    quote: str | None = None
    quote_sha: str | None = None
    label: str | None = None
    title: str | None = None
    link: str | None = None
    original_url: str | None = None
    reason: str | None = None
    suggestions: list[dict] = field(default_factory=list)

    def as_dict(self) -> dict:
        return {k: v for k, v in self.__dict__.items() if v not in (None, [])}


class Citer:
    def __init__(self, registry: Registry, web_file_url: str | None = None):
        self.reg = registry
        self.web = web_file_url or ""
        self._cache: dict[tuple[str, int], Snapshot] = {}

    def snap(self, sid: str, version: int | None = None) -> Snapshot:
        rec = self.reg.record(sid)
        if rec is None:
            raise KeyError(f"unknown source {sid}")
        v = version or rec["current_version"]
        if (sid, v) not in self._cache:
            self._cache[(sid, v)] = self.reg.snapshot(sid, v)
        return self._cache[(sid, v)]

    def link(self, snap: Snapshot, anchor: str) -> str | None:
        if not self.web:
            return None
        return self.web.replace("{path}", snap.path_in_repo).replace("{anchor}", anchor)

    def describe(self, key: str) -> dict:
        sid, v, anchor = parse_key(key)
        snap = self.snap(sid, v)
        seg = snap.segment(anchor)
        if seg is None:
            raise KeyError(f"anchor {anchor} not in {sid} v{v}")
        rec = self.reg.record(sid) or {}
        return {"key": key, "title": snap.meta.get("title"), "version": v, "label": seg.label,
                "kind": seg.kind, "text": seg.text, "link": self.link(snap, anchor),
                "original_url": (rec.get("origin") or {}).get("url"),
                "current_version": rec.get("current_version"),
                "outdated": rec.get("current_version", v) != v}

    def human(self, key: str) -> str:
        d = self.describe(key)
        return f"{d['title']} (v{d['version']}), {d['label']}"

    def verify(self, quote: str, source_id: str | None = None, anchor_hint: str | None = None,
               version: int | None = None) -> CiteResult:
        """Find the quote verbatim. source_id may be a full citation key."""
        if not quote or len(norm(quote)) < 8:
            return CiteResult(False, reason="quote too short (min 8 characters)")
        if source_id and "@" in source_id:
            source_id, version, anchor_hint = parse_key(source_id)
        sids = [source_id] if source_id else self.reg.all_ids()
        q = norm(quote)
        best: list[tuple[float, str, Snapshot, str]] = []
        for sid in sids:
            try:
                snap = self.snap(sid, version)
            except KeyError:
                return CiteResult(False, reason=f"unknown source {sid}")
            segs = snap.segments
            if anchor_hint:
                segs = sorted(segs, key=lambda g: g.anchor != anchor_hint)
            for g in segs:
                t = norm(g.text)
                if q and q in t:
                    if g.kind == "vision":
                        return CiteResult(False, reason="that text is a model description of an image, "
                                          "not source text; cite it as a description, not a quote",
                                          key=make_key(sid, snap.version, g.anchor), label=g.label)
                    key = make_key(sid, snap.version, g.anchor)
                    rec = self.reg.record(sid) or {}
                    span = textnorm.find_original(g.text, quote)
                    original = g.text[span[0]:span[1]].strip() if span else quote.strip()
                    return CiteResult(True, key=key, quote=original, quote_sha=mdstore.sha(q, 10),
                                      label=g.label, title=snap.meta.get("title"),
                                      link=self.link(snap, g.anchor),
                                      original_url=(rec.get("origin") or {}).get("url"))
                if len(q) <= 4000:
                    score = fuzz.partial_ratio(q, t)
                    if score >= 75:
                        best.append((score, g.anchor, snap, t))
        best.sort(key=lambda x: -x[0])
        sugg = []
        for score, anchor, snap, t in best[:3]:
            sugg.append({"key": make_key(snap.source_id, snap.version, anchor), "score": round(score),
                         "closest_text": _window(t, q)})
        return CiteResult(False, reason="quote not found verbatim" + ("; did you mean one of these?" if sugg else ""),
                          suggestions=sugg)


def _window(text: str, q: str, pad: int = 40) -> str:
    al = fuzz.partial_ratio_alignment(q, text)
    if al is None:
        return text[: len(q) + pad]
    s, e = max(0, al.dest_start - pad // 2), min(len(text), al.dest_end + pad // 2)
    return text[s:e]

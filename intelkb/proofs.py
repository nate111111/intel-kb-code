"""Proof attached to search hits and reads (research J3).

Every passage an agent gets back carries what is needed to audit it later without re-running the
search: the passage text hash, the snapshot version and the hash of the snapshot file, the original
file's SHA-256 (when kept) and the provenance record (source.yaml) path. The passage text is re-read
from the snapshot and, when the hit carries a quote (facts), the quote is re-verified against it.

[search] proofs = true   (false: no proof fields; the hit text is still what the index returned)
"""
from __future__ import annotations

import hashlib
from functools import lru_cache
from pathlib import Path

from . import textnorm


def _sha(text: str) -> str:
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


@lru_cache(maxsize=2048)
def _file_sha(path: str, mtime_ns: int) -> str:      # mtime in the key: a rewritten file is hashed again
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def file_sha(p: Path) -> str | None:
    try:
        return _file_sha(str(p), p.stat().st_mtime_ns)
    except OSError:
        return None


def for_key(kb, cite_key: str, quote: str | None = None, text: str | None = None) -> dict:
    """Proof for one citation key. `quote`: re-verified word for word in the passage; `text`: the
    text the caller is about to return, checked to come from the passage (index text may be a chunk)."""
    try:
        sid, rest = cite_key.split("@v", 1)
        v, anchor = rest.split("#", 1)
        v = int(v)
        anchor = anchor.split("~", 1)[0]
    except ValueError:
        return {"ok": False, "problem": f"not a citation key: {cite_key}"}
    try:
        snap = kb.citer.snap(sid, v)
    except KeyError as e:
        return {"ok": False, "key": cite_key, "problem": str(e)}
    seg = snap.segment(anchor)
    if seg is None:
        return {"ok": False, "key": cite_key, "problem": f"anchor {anchor} not in {sid} v{v}"}
    rec = kb.registry.record(sid) or {}
    ver = next((x for x in rec.get("versions") or [] if x.get("version") == v), {})
    snap_path = kb.registry.dir(sid) / f"v{v}.md"
    out = {"ok": True, "key": f"{sid}@v{v}#{anchor}", "passage_sha256": _sha(seg.text),
           "snapshot": snap.path_in_repo, "snapshot_version": v, "snapshot_sha256": file_sha(snap_path),
           "content_sha": ver.get("content_sha"), "original_sha256": ver.get("original_sha256"),
           "provenance": f"sources/{sid}/source.yaml", "current_version": rec.get("current_version"),
           "outdated": rec.get("current_version", v) != v}
    if quote:
        span = textnorm.find_original(seg.text, quote)
        out["quote_verified"] = bool(span)
        if not span:
            out["ok"] = False
            out["problem"] = "quote not found verbatim in the snapshot passage"
    if text:
        snippet = " ".join(str(text).split())[:200]
        found = bool(snippet) and (textnorm.find_original(seg.text, snippet) is not None)
        out["text_from_snapshot"] = found
        if not found:
            out["ok"] = False
            out["problem"] = out.get("problem") or "returned text not found in the snapshot passage"
    return out


def attach(kb, hits: list[dict]) -> None:
    """Add `proof` to each search hit that cites a passage (documents, facts, cards). In place."""
    for h in hits:
        cites = h.get("cites") or []
        if not cites:
            continue
        quotes = {}
        if h.get("layer") == "verified" and str(h.get("id", "")).startswith("f-"):
            hit = kb.store.find_fact(h["id"])          # the fact's own evidence quotes, by citation key
            if hit:
                quotes = {ev.get("cite"): ev.get("quote") for ev in hit[1].get("evidence") or []}
        proofs = []
        for c in cites[:5]:
            key = c.get("key") if isinstance(c, dict) else str(c)
            quote = quotes.get(key) or (h.get("quote") if h.get("layer") in ("verified", "candidate") else None)
            text = h.get("text") if h.get("layer") == "document" and len(cites) == 1 else None
            proofs.append(for_key(kb, key, quote=quote, text=text))
        h["proof"] = proofs[0] if len(proofs) == 1 else proofs

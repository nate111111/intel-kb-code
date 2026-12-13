"""Source registry and immutable snapshots (layer 1 of traceability).

KB repo layout for one source:
  sources/<source_id>/source.yaml   registry record: origin, versions, parser, OCR, ...
  sources/<source_id>/v<N>.md       immutable snapshot, one anchored segment after another

Snapshot segment format (renders as a link target on any Git server):
  <a id="p12.s4"></a>
  **[p12.s4] page 12**
  segment text ...
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

import yaml

from . import mdstore
from .parsers import Parsed, Segment

PIPELINE_VERSION = "0.1.0"
_ANCHOR = re.compile(r'^<a id="([^"]+)"></a>\n\*\*\[[^\]]+\]\s*(.*?)\*\*\n', re.M)


@dataclass
class SnapSegment:
    anchor: str
    label: str
    text: str
    kind: str = "text"     # text | ocr | vision


@dataclass
class Snapshot:
    source_id: str
    version: int
    meta: dict
    segments: list[SnapSegment] = field(default_factory=list)

    @property
    def path_in_repo(self) -> str:
        return f"sources/{self.source_id}/v{self.version}.md"

    def segment(self, anchor: str) -> SnapSegment | None:
        return next((g for g in self.segments if g.anchor == anchor), None)

    @property
    def text(self) -> str:
        return "\n\n".join(g.text for g in self.segments)


def source_id_for(origin_key: str) -> str:
    return "doc-" + mdstore.sha(origin_key, 10)


def _prefix(loc: dict, section_ids: dict) -> tuple[str, str]:
    """anchor prefix + human label for a locator"""
    img = loc.get("image")
    if "page" in loc:
        p, lab = f"p{loc['page']}", f"page {loc['page']}"
        if loc.get("section"):                       # Docling PDFs: heading path of the passage
            lab += f", {loc['section']}"
    elif "slide" in loc:
        p, lab = f"slide{loc['slide']}", f"slide {loc['slide']}"
    elif "sheet" in loc:
        p, lab = f"sheet-{mdstore.slug(loc['sheet'], 30)}", f"sheet {loc['sheet']}"
        if loc.get("table"):                         # Excel walker: table k, rows a-b
            p += f".t{loc['table']}"
            lab += f", table {loc['table']}" + (f", rows {loc['rows']}" if loc.get("rows") else "")
    elif loc.get("section"):
        sec = loc["section"]
        section_ids.setdefault(sec, len(section_ids) + 1)
        p, lab = f"sec{section_ids[sec]}", f"section {sec}"
    else:
        p, lab = "body", "body"
    if img:
        p, lab = f"{p}.img{img}", f"{lab}, image {img}"
    return p, lab


def build_segments(parsed: Parsed, max_chars: int | None = None) -> list[SnapSegment]:
    """Anchored segments. max_chars ([ingest] max_segment_chars, longdoc.py): a segment with a
    paragraph longer than this (a text dump without blank lines) becomes several segments cut at
    sentence ends, each with its own anchor and the label "..., part k of n". Segments made of
    ordinary paragraphs (Word sections) are kept whole, as before."""
    from . import longdoc
    counters: dict[str, int] = {}
    section_ids: dict[str, int] = {}
    out = []
    for seg in parsed.segments:
        p, lab = _prefix(seg.locator, section_ids)
        if seg.kind == "vision":
            lab += " (model description of the image, not source text)"
        elif seg.kind == "ocr":
            lab += " (OCR)"
        text = seg.text.strip()
        parts = longdoc.split_segment(text, max_chars) if max_chars and seg.kind != "vision" else [text]
        for k, piece in enumerate(parts, 1):
            counters[p] = counters.get(p, 0) + 1
            out.append(SnapSegment(f"{p}.s{counters[p]}", lab if len(parts) == 1 else f"{lab}, part {k} of {len(parts)}",
                                   piece, seg.kind))
    return out


def render_snapshot(snap: Snapshot) -> str:
    parts = []
    for g in snap.segments:
        parts.append(f'<a id="{g.anchor}"></a>\n**[{g.anchor}] {g.label}**\n{g.text}\n')
    return "\n".join(parts)


def parse_snapshot(path: Path) -> Snapshot:
    meta, body = mdstore.read(path)
    snap = Snapshot(meta["source_id"], int(meta["version"]), meta)
    matches = list(_ANCHOR.finditer(body))
    kinds = meta.get("segment_kinds", {})
    for i, m in enumerate(matches):
        end = matches[i + 1].start() if i + 1 < len(matches) else len(body)
        snap.segments.append(SnapSegment(m.group(1), m.group(2), body[m.end():end].strip(),
                                         kinds.get(m.group(1), "text")))
    return snap


# --------------------------------------------------------------- registry
class Registry:
    max_segment_chars: int | None = 6000     # [ingest] max_segment_chars (set by KB.registry; longdoc.py)

    def __init__(self, repo: Path):
        self.repo = Path(repo)

    def dir(self, sid: str) -> Path:
        return self.repo / "sources" / sid

    def record(self, sid: str) -> dict | None:
        p = self.dir(sid) / "source.yaml"
        return yaml.safe_load(p.read_text(encoding="utf-8")) if p.exists() else None

    def all_ids(self) -> list[str]:
        root = self.repo / "sources"
        return sorted(p.name for p in root.iterdir() if (p / "source.yaml").exists()) if root.exists() else []

    def snapshot(self, sid: str, version: int | None = None) -> Snapshot:
        rec = self.record(sid)
        if rec is None:
            raise KeyError(f"unknown source {sid}")
        v = version or rec["current_version"]
        return parse_snapshot(self.dir(sid) / f"v{v}.md")

    def find_by_origin(self, origin_key: str) -> dict | None:
        return self.record(source_id_for(origin_key))

    def save(self, origin: dict, parsed: Parsed, content_sha: str, title: str | None = None,
             extra: dict | None = None, original: dict | None = None) -> tuple[Snapshot, bool]:
        """Store a new snapshot if the content changed. Returns (snapshot, is_new_version).
        original: where the original bytes were kept (see originals.py), recorded per version."""
        sid = source_id_for(origin["key"])
        rec = self.record(sid)
        if rec and rec["versions"] and rec["versions"][-1]["content_sha"] == content_sha:
            return self.snapshot(sid), False
        version = (rec["current_version"] + 1) if rec else 1
        now = dt.datetime.now().isoformat(timespec="seconds")
        segs = build_segments(parsed, self.max_segment_chars)
        meta = {
            "source_id": sid, "version": version, "title": title or origin.get("title") or origin["key"],
            "origin": origin, "content_sha": content_sha, "ingested_at": now,
            "parser": parsed.parser, "ocr_pages": parsed.ocr_pages, "images": parsed.images,
            "pipeline_version": PIPELINE_VERSION,
            "segment_kinds": {g.anchor: g.kind for g in segs if g.kind != "text"},
        }
        if extra:
            meta.update(extra)
        from . import safety              # passages that look like instructions to an AI (safety.py)
        suspicious = safety.scan_segments(segs)
        if suspicious:
            meta["suspicious"] = suspicious
        snap = Snapshot(sid, version, meta, segs)
        mdstore.write(self.dir(sid) / f"v{version}.md", meta, render_snapshot(snap))
        if rec is None:
            rec = {"source_id": sid, "origin": origin, "versions": []}
            labels = getattr(self, "labels", None)       # permission labels for new sources (access.py)
            if labels:
                try:
                    rec.update(labels(origin) or {})
                except Exception:                         # noqa: BLE001  labels never stop an ingest
                    pass
        rec["title"] = meta["title"]
        rec["origin"] = origin
        rec["current_version"] = version
        rec["versions"].append({"version": version, "content_sha": content_sha, "ingested_at": now,
                                "parser": parsed.parser, "ocr_pages": parsed.ocr_pages,
                                "images": parsed.images, "warnings": parsed.warnings[:20],
                                "pipeline_version": PIPELINE_VERSION, **(original or {})})
        if extra:
            rec.update({k: v for k, v in extra.items() if k in ("language", "owner", "space", "url")})
        (self.dir(sid)).mkdir(parents=True, exist_ok=True)
        (self.dir(sid) / "source.yaml").write_text(
            yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
        return snap, True


def segments_from_text(text: str, locator: dict | None = None) -> Parsed:
    return Parsed([Segment(text, locator or {})], "text")


def is_imported(rec: dict | None) -> bool:
    """A page imported from an AI-built KB (importkb.py): unverified synthesis material that never
    counts toward verification or corroboration."""
    rec = rec or {}
    return bool(rec.get("imported_kb")) or (rec.get("origin") or {}).get("kind") == "imported-kb"

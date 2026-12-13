"""The shared data chunk: a manifest of every file (hash, size, path) plus a plain-text cache.

Every system in a comparison must be built on exactly the files in this manifest. The text cache
is what citations are checked against, so grounding scores never depend on a system's own parser.

Layout written by `bench corpus <folder> --out <dir>`:
  <dir>/corpus.json          manifest: corpus_hash, files[{path, sha256, size, text, chars, extractor}]
  <dir>/text/<sha256>.txt    extracted plain text, one file per distinct content
"""
from __future__ import annotations

import hashlib
import os
from dataclasses import dataclass, field
from pathlib import Path

from . import util

SKIP_NAMES = {"thumbs.db", "desktop.ini", ".ds_store"}
TEXT_EXT = {".txt", ".md", ".markdown", ".csv", ".tsv", ".json", ".jsonl", ".yaml", ".yml", ".xml", ".html",
            ".htm", ".rst", ".log", ".ini", ".toml", ".py", ".sql"}


def _skip(p: Path) -> bool:
    n = p.name.lower()
    return n in SKIP_NAMES or n.startswith("~$") or n.startswith(".~lock")


def extract_text(path: Path) -> tuple[str, str]:
    """Plain text of a file and the extractor used. Never raises."""
    ext = path.suffix.lower()
    if ext == ".pdf":
        try:
            from pypdf import PdfReader
            pages = [(pg.extract_text() or "") for pg in PdfReader(str(path)).pages]
            text = "\n\n".join(pages)
            if text.strip():
                return text, "pypdf"
        except Exception:
            pass
    if ext in TEXT_EXT:
        try:
            return path.read_bytes().decode("utf-8", errors="replace"), "raw"
        except Exception:
            return "", "error"
    try:
        from markitdown import MarkItDown
        res = MarkItDown().convert(str(path))
        text = getattr(res, "text_content", None) or getattr(res, "markdown", "") or ""
        if text.strip():
            return text, "markitdown"
    except Exception:
        pass
    try:
        data = path.read_bytes()
        if b"\x00" not in data[:4096]:
            return data.decode("utf-8", errors="replace"), "raw"
    except Exception:
        pass
    return "", "none"


def corpus_hash(files: list[dict]) -> str:
    lines = sorted(f"{f['path']}\t{f['sha256']}" for f in files)
    return hashlib.sha256("\n".join(lines).encode("utf-8")).hexdigest()


def build(folder: str | Path, out: str | Path) -> dict:
    folder, out = Path(folder).resolve(), Path(out)
    (out / "text").mkdir(parents=True, exist_ok=True)
    files = []
    for root, dirs, names in os.walk(folder):
        dirs[:] = sorted(d for d in dirs if not d.startswith("."))
        for name in sorted(names):
            p = Path(root) / name
            if _skip(p) or not p.is_file():
                continue
            digest = util.sha256_file(p)
            tfile = out / "text" / f"{digest}.txt"
            if tfile.exists():
                text, extractor = util.read_text(tfile), "cached"
            else:
                text, extractor = extract_text(p)
                util.write_text(tfile, text)
            files.append({"path": p.relative_to(folder).as_posix(), "sha256": digest, "size": p.stat().st_size,
                          "text": f"text/{digest}.txt", "chars": len(text), "extractor": extractor})
    manifest = {"corpus_hash": corpus_hash(files), "root_name": folder.name, "created": util.now(),
                "files": files, "file_count": len(files), "total_bytes": sum(f["size"] for f in files)}
    util.write_json(out / "corpus.json", manifest)
    return manifest


@dataclass
class Corpus:
    """Loaded manifest + text cache, with path resolution for citations from any system."""

    manifest: dict
    base: Path
    _text: dict[str, str] = field(default_factory=dict)
    _norm: dict[str, str] = field(default_factory=dict)

    @classmethod
    def load(cls, manifest_path: str | Path) -> "Corpus":
        p = Path(manifest_path)
        return cls(util.read_json(p), p.parent)

    @property
    def hash(self) -> str:
        return self.manifest["corpus_hash"]

    @property
    def paths(self) -> list[str]:
        return [f["path"] for f in self.manifest["files"]]

    def entry(self, path: str) -> dict | None:
        return next((f for f in self.manifest["files"] if f["path"] == path), None)

    def text(self, path: str) -> str:
        if path not in self._text:
            e = self.entry(path)
            self._text[path] = util.read_text(self.base / e["text"]) if e else ""
        return self._text[path]

    def norm_text(self, path: str) -> str:
        if path not in self._norm:
            self._norm[path] = util.norm(self.text(path))
        return self._norm[path]

    def resolve(self, ref: str | None) -> str | None:
        """Map whatever a system gives (relative path, absolute path, file:// URL, basename, a path with
        backslashes, a source id written as the file name) to a manifest path, or None."""
        if not ref:
            return None
        r = str(ref).strip()
        if r.lower().startswith("file:"):
            from urllib.parse import unquote, urlparse
            r = unquote(urlparse(r).path)
            if len(r) > 2 and r[0] == "/" and r[2] == ":":
                r = r[1:]
        r = r.replace("\\", "/").split("#")[0].strip()
        paths = self.paths
        if r in paths:
            return r
        low = r.lower()
        by_low = {p.lower(): p for p in paths}
        if low in by_low:
            return by_low[low]
        suffix = [p for p in paths if low.endswith("/" + p.lower()) or p.lower().endswith("/" + low)]
        if len(suffix) == 1:
            return suffix[0]
        base = low.rsplit("/", 1)[-1]
        named = [p for p in paths if p.lower().rsplit("/", 1)[-1] == base]
        if len(named) == 1:
            return named[0]
        stem = base.rsplit(".", 1)[0]
        stems = [p for p in paths if p.lower().rsplit("/", 1)[-1].rsplit(".", 1)[0] == stem]
        return stems[0] if len(stems) == 1 else None

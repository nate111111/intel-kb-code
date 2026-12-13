"""Bundled model files: where they are, and a check that none is missing or changed.

scripts/build_offline.ps1 downloads every model into offline/models/ and writes
offline/models/manifest.json (scripts/model_manifest.py):

  {"models": {"bge-m3":  {"dir": "bge-m3",  "repo": "Xenova/bge-m3", "files": {"onnx/model_int8.onnx":
                           {"size": 571.., "sha256": "..."}, "tokenizer.json": {...}, ...}},
              "docling": {"dir": "docling", ...},
              "hhem":    {"dir": "hhem", ...},
              "fastembed": {"dir": ".", ...}}}

Loaders get a model's folder with `models.path(s, "bge-m3")`. Before the server, the nightly run,
ingest, index or reprocess start, `startup_check` compares the files with the manifest: missing
files and size changes always; content (SHA-256) the first time a file is seen and whenever its
size or modification time changes, so a normal start does not re-hash gigabytes. A Temp clean-up
or a half-copied bundle therefore fails at start with a clear message instead of a crash at 01:00.

[models] dir = "../offline/models"; verify = "startup" | "doctor" (only `intelkb doctor`) | "off".
Caches (Hugging Face, fastembed, Docling) are pinned to the bundle folder, never %TEMP%.
"""
from __future__ import annotations

import hashlib
import json
import os
from pathlib import Path

MANIFEST = "manifest.json"
STATE = ".verified.json"           # {relpath: [size, mtime_ns, sha256]} of files already hashed OK


def models_dir(s) -> Path:
    return Path(s.resolve(s.get("models.dir", "../offline/models")))


def manifest(s) -> dict:
    p = models_dir(s) / MANIFEST
    if not p.exists():
        return {}
    try:
        return json.loads(p.read_text(encoding="utf-8")).get("models", {})
    except (OSError, ValueError):
        return {"_broken": {"error": f"{p} is not valid JSON"}}


def path(s, name: str) -> Path | None:
    """Folder of a bundled model (None if the bundle has no such model)."""
    m = manifest(s).get(name)
    if not m or "dir" not in m:
        return None
    return models_dir(s) / m["dir"]


def folder(s, name: str) -> Path:
    """A model's folder: from the bundle manifest when present, else <models.dir>/<name> (the layout
    scripts/fetch_models.py and build_offline.ps1 write). Loaders use this unless a setting overrides it."""
    return path(s, name) or (models_dir(s) / name)


def pin_caches(s) -> None:
    """Point every model cache at the bundle folder (setdefault: explicit env vars still win)."""
    d = models_dir(s)
    if not d.exists():
        return
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    os.environ.setdefault("HF_HOME", str(d / "hf_home"))
    os.environ.setdefault("FASTEMBED_CACHE_PATH", str(d))
    dl = path(s, "docling")
    if dl is not None:
        os.environ.setdefault("DOCLING_ARTIFACTS_PATH", str(dl))


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def verify(s, names: list[str] | None = None, full: bool = False) -> list[str]:
    """Problems with the bundled model files (empty = all good). full=True re-hashes every file."""
    man = manifest(s)
    if not man:
        return []
    if "_broken" in man:
        return [man["_broken"]["error"]]
    root = models_dir(s)
    state_p = root / STATE
    try:
        state = json.loads(state_p.read_text(encoding="utf-8")) if state_p.exists() else {}
    except ValueError:
        state = {}
    problems, changed = [], False
    for name, m in man.items():
        if names and name not in names:
            continue
        base = root / m.get("dir", ".")
        for rel, info in (m.get("files") or {}).items():
            f = base / rel
            key = f"{name}/{rel}"
            if not f.is_file():
                problems.append(f"{name}: missing {f}")
                continue
            st = f.stat()
            if info.get("size") is not None and st.st_size != info["size"]:
                problems.append(f"{name}: {rel} has size {st.st_size}, expected {info['size']}")
                continue
            seen = state.get(key)
            if not full and seen and seen[0] == st.st_size and seen[1] == st.st_mtime_ns and seen[2] == info.get("sha256"):
                continue
            if info.get("sha256"):
                got = _sha(f)
                if got != info["sha256"]:
                    problems.append(f"{name}: {rel} content changed (sha256 {got[:12]}…, expected {info['sha256'][:12]}…)")
                    state.pop(key, None); changed = True
                    continue
            state[key] = [st.st_size, st.st_mtime_ns, info.get("sha256")]
            changed = True
    if changed:
        try:
            state_p.write_text(json.dumps(state, indent=0), encoding="utf-8")
        except OSError:
            pass
    return problems


def startup_check(s) -> list[str]:
    pin_caches(s)
    if s.get("models.verify", "startup") != "startup":
        return []
    return verify(s)


def summary(s) -> list[tuple[str, str]]:
    """(name, 'N files, X MB, repo') per bundled model, for doctor."""
    out = []
    for name, m in manifest(s).items():
        if name.startswith("_"):
            continue
        files = m.get("files") or {}
        mb = sum(int(v.get("size") or 0) for v in files.values()) / 2**20
        out.append((name, f"{len(files)} files, {mb:.0f} MB, {m.get('repo', '')}".strip(", ")))
    return out

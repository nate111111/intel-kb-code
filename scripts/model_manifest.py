"""Write offline/models/manifest.json: every bundled model file with its size and SHA-256.

Run by scripts/build_offline.ps1 after the downloads (standard library only):
  python scripts/model_manifest.py offline/models bge-m3=bge-m3@Xenova/bge-m3 docling=docling hhem=hhem@vectara/hallucination_evaluation_model fastembed=.
Each argument is name=dir[@repo]. For "fastembed=." every file not inside another listed folder
is included. intelkb/models.py checks the files against this manifest at start.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import sys
from pathlib import Path

SKIP = {"manifest.json", ".verified.json"}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def build(root: Path, specs: list[str]) -> dict:
    root = Path(root)
    parsed = []
    for sp in specs:
        name, rest = sp.split("=", 1)
        d, _, repo = rest.partition("@")
        parsed.append((name, d, repo))
    own_dirs = {d for _, d, _ in parsed if d not in (".", "")}
    models = {}
    for name, d, repo in parsed:
        base = root / d
        if not base.is_dir():
            continue
        files = {}
        for f in sorted(base.rglob("*")):
            if (not f.is_file() or f.name in SKIP or f.name.endswith(".lock")
                    or {"hf_home", ".cache", ".locks"} & set(f.relative_to(base).parts)):
                continue
            rel = f.relative_to(base).as_posix()
            if d in (".", "") and rel.split("/", 1)[0] in own_dirs:
                continue                       # belongs to another listed model
            files[rel] = {"size": f.stat().st_size, "sha256": sha256(f)}
        if files:
            models[name] = {"dir": d or ".", "repo": repo, "files": files}
    return {"created": dt.datetime.now().isoformat(timespec="seconds"), "models": models}


if __name__ == "__main__":
    if len(sys.argv) < 3:
        print(__doc__)
        sys.exit(2)
    root = Path(sys.argv[1])
    man = build(root, sys.argv[2:])
    (root / "manifest.json").write_text(json.dumps(man, indent=1), encoding="utf-8")
    for n, m in man["models"].items():
        mb = sum(v["size"] for v in m["files"].values()) / 2**20
        print(f"  {n}: {len(m['files'])} files, {mb:.0f} MB")

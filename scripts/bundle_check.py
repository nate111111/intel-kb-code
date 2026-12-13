"""Completeness check of the offline bundle: is everything in it? (standard library only)

  python scripts/bundle_check.py offline [--skip reranker,alias_lists,security] [--repo .]

Run by scripts/build_offline.ps1 as its last check. Prints one line per item (required or
recommended, size, OK or MISSING with the usual size) and writes offline/completeness.txt, whose
first line is "RESULT: PASS" or "RESULT: FAIL". Exit code 1 when a required item is missing.
scripts/bundle_to_git.ps1 refuses a bundle without "RESULT: PASS".
"""
from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

# (name, required, kind, path(s) under offline/ or repo, usual size, skip key)
ITEMS = [
    ("Python packages (wheels)", True, "glob", "wheels/*.whl", "about 1 GB", ""),
    ("hash lock", True, "file", "requirements.lock", "100 kB", ""),
    ("pins for scanners", True, "file", "requirements.pins.txt", "20 kB", ""),
    ("model manifest", True, "file", "models/manifest.json", "50 kB", ""),
    ("model files as in the manifest", True, "models", "models", "about 2 GB", ""),
    ("BGE-M3 embeddings (int8 ONNX)", True, "file", "models/bge-m3/onnx/model_int8.onnx", "about 0.6 GB", ""),
    ("BGE-M3 sparse head", True, "file", "models/bge-m3/sparse_linear.pt", "3.5 kB", ""),
    ("re-ranker (bge-reranker-v2-m3 int8)", True, "file", "models/reranker/onnx/model_int8.onnx", "about 0.6 GB", "reranker"),
    ("claim checker HHEM", True, "file", "models/hhem/model/model.safetensors", "about 0.45 GB", ""),
    ("HHEM tokenizer (flan-t5-base)", True, "file", "models/hhem/flan-t5-base/tokenizer.json", "2.4 MB", ""),
    ("Docling layout and table models", True, "dir", "models/docling", "about 0.4 GB", ""),
    ("fastembed fallback model", True, "manifest", "fastembed", "about 0.1 GB", ""),
    ("Python installer", True, "file", "python-installer.exe", "about 27 MB", ""),
    ("Visual C++ runtime", True, "file", "vc_redist.x64.exe", "about 25 MB", ""),
    ("WinSW (optional Windows service)", True, "file", "tools/WinSW-x64.exe", "about 17 MB", ""),
    ("MinGit (only for a KB PC without Git)", False, "file", "mingit.zip", "about 40 MB", "mingit"),
    ("standard name lists (alias tables)", True, "aliases", "alias_lists", "10-200 MB", "alias_lists"),
    ("osv-scanner (offline scan)", True, "file", "security/osv/osv-scanner.exe", "about 30 MB", "security"),
    ("osv PyPI database", True, "glob", "security/osv/**/all.zip", "about 20 MB", "security"),
    ("SBOM", False, "file", "security/sbom.cdx.json", "200 kB", "security"),
    ("pip-audit report", False, "file", "security/pip-audit.txt", "10 kB", "security"),
    ("bundle manifest and versions", True, "file", "manifest.json", "2 kB", ""),
    ("versions.txt", True, "file", "versions.txt", "1 kB", ""),
]
# In the code snapshot (code.zip / the repo), not in offline/.
CODE_ITEMS = [
    ("docs", "docs/INSIDE_CHECKLIST.md"),
    ("install script", "scripts/install.ps1"),
    ("bundle unpack script", "scripts/bundle_from_git.ps1"),
    ("self-test (makes its own sample documents)", "tests/windows_selftest.py"),
    ("test data for the tests", "tests/data"),
    ("KB repo template", "kb-template"),
    ("settings example", "config/settings.example.toml"),
]


def human(n: int) -> str:
    for unit, div in (("GB", 1 << 30), ("MB", 1 << 20), ("kB", 1 << 10)):
        if n >= div:
            return f"{n / div:.1f} {unit}"
    return f"{n} B"


def _size(paths) -> int:
    return sum(p.stat().st_size for p in paths if p.is_file())


def check(off: Path, repo: Path | None = None, skip: set[str] | None = None) -> tuple[bool, list[str]]:
    off = Path(off)
    skip = skip or set()
    rows, ok = [], True
    man = {}
    try:
        man = json.loads((off / "models" / "manifest.json").read_text(encoding="utf-8")).get("models", {})
    except (OSError, ValueError):
        pass
    for name, required, kind, rel, usual, key in ITEMS:
        if key and key in skip:
            rows.append(f"SKIP     {name}: left out on purpose (-Skip...)")
            continue
        found, size, note = False, 0, ""
        if kind == "file":
            p = off / rel
            found, size = p.is_file() and p.stat().st_size > 0, (p.stat().st_size if p.is_file() else 0)
        elif kind == "glob":
            ps = [p for p in off.glob(rel) if p.is_file()]
            found, size, note = bool(ps), _size(ps), f"{len(ps)} files"
        elif kind == "dir":
            ps = [p for p in (off / rel).rglob("*") if p.is_file()] if (off / rel).is_dir() else []
            found, size, note = bool(ps), _size(ps), f"{len(ps)} files"
        elif kind == "aliases":
            mf = off / rel / "manifest.json"
            ps = [p for p in (off / rel).glob("*") if p.is_file() and p.name != "manifest.json"] if (off / rel).is_dir() else []
            found, size, note = mf.is_file() and bool(ps), _size(ps), f"{len(ps)} lists"
        elif kind == "manifest":
            m = man.get(rel)
            found = bool(m and m.get("files"))
            size = sum(f["size"] for f in m["files"].values()) if found else 0
        elif kind == "models":
            bad = []
            total = 0
            for mname, m in man.items():
                d = off / rel / m.get("dir", ".")
                for frel, info in m.get("files", {}).items():
                    p = d / frel
                    total += info.get("size", 0)
                    if not p.is_file() or p.stat().st_size != info.get("size"):
                        bad.append(f"{mname}/{frel}")
            found, size = bool(man) and not bad, total
            if bad:
                note = f"{len(bad)} files missing or wrong size: " + ", ".join(bad[:5])
        level = "required" if required else "recommended"
        if found:
            rows.append(f"OK       {name}: {human(size)}" + (f" ({note})" if note else ""))
        else:
            if required:
                ok = False
            tag = "MISSING " if required else "WARN    "
            rows.append(f"{tag} {name} ({level}): offline/{rel}, usually {usual}" + (f"; {note}" if note else ""))
    if repo is not None:
        for name, rel in CODE_ITEMS:
            p = Path(repo) / rel
            if p.exists():
                rows.append(f"OK       code: {name} ({rel})")
            else:
                ok = False
                rows.append(f"MISSING  code: {name} ({rel}) is not in the repo")
    total = _size(p for p in off.rglob("*")) if off.is_dir() else 0
    rows.append(f"Bundle size: {human(total)}")
    return ok, rows


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("offline")
    ap.add_argument("--skip", default="", help="comma list: reranker, alias_lists, security, mingit")
    ap.add_argument("--repo", default=None, help="repo root: also check the code snapshot has docs and tests")
    a = ap.parse_args()
    ok, rows = check(Path(a.offline), Path(a.repo) if a.repo else None, {x for x in a.skip.split(",") if x})
    head = "RESULT: PASS" if ok else "RESULT: FAIL (a required item is missing)"
    for r in rows:
        print("  " + r)
    print(head)
    Path(a.offline, "completeness.txt").write_text("\n".join([head] + rows) + "\n", encoding="utf-8")
    sys.exit(0 if ok else 1)

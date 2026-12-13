"""Python twin of scripts/bundle_from_git.ps1, for testing on Linux (standard library only).

  python scripts/bundle_join.py --bundle <clone of the bundle repo> --target <folder> [--verify-only]

Checks every part against bundle-manifest.json (size and SHA-256), rejoins the parts, checks each
rejoined file's SHA-256, then unpacks code.zip into --target and places offline/ under it.
Stops on the first list of mismatches with a clear message; nothing is unpacked then.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import zipfile
from pathlib import Path

from bundle_split import MANIFEST, sha256_file


class BundleError(Exception):
    pass


def verify_parts(bundle: Path) -> tuple[dict, list[str]]:
    bundle = Path(bundle)
    mf = bundle / MANIFEST
    if not mf.is_file():
        raise BundleError(f"{mf} not found: is this a clone of the bundle repo?")
    man = json.loads(mf.read_text(encoding="utf-8"))
    errs = []
    for e in man["files"]:
        for p in e["parts"]:
            f = bundle / p["name"]
            if not f.is_file():
                errs.append(f"missing part {p['name']} (of {e['path']})")
            elif f.stat().st_size != p["size"]:
                errs.append(f"wrong size {p['name']}: {f.stat().st_size}, expected {p['size']}")
            elif sha256_file(f) != p["sha256"]:
                errs.append(f"SHA-256 mismatch {p['name']}")
    return man, errs


def join(bundle: Path, out: Path, man: dict) -> list[str]:
    errs = []
    for e in man["files"]:
        dest = Path(out) / e["path"]
        dest.parent.mkdir(parents=True, exist_ok=True)
        h = hashlib.sha256()
        with open(dest, "wb") as w:
            for p in e["parts"]:
                with open(Path(bundle) / p["name"], "rb") as r:
                    for chunk in iter(lambda: r.read(4 << 20), b""):
                        h.update(chunk)
                        w.write(chunk)
        if h.hexdigest() != e["sha256"] or dest.stat().st_size != e["size"]:
            errs.append(f"rejoined file differs from the manifest: {e['path']}")
    return errs


def unpack(bundle: Path, target: Path, verify_only: bool = False) -> dict:
    bundle, target = Path(bundle), Path(target)
    man, errs = verify_parts(bundle)
    if errs:
        raise BundleError("Bundle check FAILED, nothing unpacked:\n  " + "\n  ".join(errs))
    if verify_only:
        return man
    stage = target / ".bundle-new"
    if stage.exists():
        shutil.rmtree(stage)
    errs = join(bundle, stage, man)
    if errs:
        raise BundleError("Bundle check FAILED after joining, nothing unpacked:\n  " + "\n  ".join(errs))
    with zipfile.ZipFile(stage / "code.zip") as z:
        z.extractall(target)
    if (stage / "offline").is_dir():
        if (target / "offline").exists():
            n = 1
            while (target / f"offline.old{n}").exists():
                n += 1
            (target / "offline").rename(target / f"offline.old{n}")
        (stage / "offline").rename(target / "offline")
    shutil.rmtree(stage)
    return man


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True)
    ap.add_argument("--target", required=True)
    ap.add_argument("--verify-only", action="store_true")
    a = ap.parse_args()
    try:
        m = unpack(Path(a.bundle), Path(a.target), a.verify_only)
    except BundleError as e:
        print(e, file=sys.stderr)
        sys.exit(1)
    print(f"OK: {len(m['files'])} files verified" + ("" if a.verify_only else f", unpacked into {a.target}"))

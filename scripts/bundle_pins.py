"""Write bundle-pins/: the small, committed record of a bundle build that lets the KB PC install
from inside mirrors instead of the bundle (route B; docs: INSTALL.md "Two ways in").

  python scripts/bundle_pins.py offline bundle-pins [--tool REL=URL ...] [--check-pypi]

Run by scripts/build_offline.ps1 after each build (standard library only). Writes:
  requirements.lock, requirements.pins.txt   copies of offline/ (pip --require-hashes against the inside index)
  models-manifest.json                       copy of offline/models/manifest.json (size + SHA-256 per file)
  model-revisions.json                       copy of offline/models/revisions.json (Hugging Face commits)
  model-sources.json                         where each model file lives on Hugging Face (scripts/fetch_models.py)
  tools-manifest.json                        every other file of offline/ (installers, MinGit, WinSW, alias
                                             lists, osv database ...) with size, SHA-256 and upstream name
  local-wheels.txt, wheels/                  with --check-pypi: wheels that are NOT files on PyPI (built on the
                                             build PC from source). An index mirror cannot have them, so the small
                                             ones (<= 20 MB) are kept here; install.ps1 adds them with --find-links.
Commit bundle-pins/ after each build; install.ps1 -PipIndexUrl / -HfEndpoint / -ModelMirror / -ToolsMirror read it.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import sys
import time
import urllib.request
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from fetch_models import build_sources  # noqa: E402
from make_lock import parse_wheel  # noqa: E402

LOCAL_WHEEL_MAX = 20 * 1024 * 1024
# Not in tools-manifest: they come from the index (wheels), the model mirror (models), or describe
# the bundle itself (checksums would list wheels the mirror route never has).
NOT_TOOLS = ("wheels/", "models/")
NOT_TOOL_FILES = {"checksums.txt", "checksums.txt.minisig", "requirements.lock", "requirements.pins.txt",
                  "completeness.txt", "bundle-manifest.json"}
NEEDED_WHEN = {
    "python-installer.exe": "the KB PC has no 64-bit Python 3.12",
    "mingit.zip": "the KB PC has no Git",
    "vc_redist.x64.exe": "the Visual C++ runtime is missing or older than 14.30",
    "tools/WinSW-x64.exe": "optional: the Windows service (scripts\\service.ps1)",
}


def sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def on_pypi(wheel: Path, digest: str, opener=None) -> bool | None:
    """True if this exact file (by SHA-256) is published on PyPI; None if PyPI could not be asked."""
    name, ver = parse_wheel(wheel.name)
    opener = opener or urllib.request.urlopen
    try:
        with opener(f"https://pypi.org/pypi/{name}/{ver}/json", timeout=30) as r:
            data = json.loads(r.read().decode("utf-8"))
    except Exception as e:                                  # 404: not on PyPI at all
        return False if "404" in str(e) else None
    return any(u.get("digests", {}).get("sha256") == digest for u in data.get("urls", []))


def tools_manifest(off: Path, urls: dict[str, str]) -> dict:
    tools = []
    for f in sorted(off.rglob("*")):
        if not f.is_file():
            continue
        rel = f.relative_to(off).as_posix()
        if (rel.startswith(NOT_TOOLS) or rel in NOT_TOOL_FILES or f.name in (".verified.json",)
                or rel.endswith((".download", ".part"))):
            continue
        e = {"path": rel, "size": f.stat().st_size, "sha256": sha256(f)}
        if rel in urls:
            e["url"] = urls[rel]
            e["upstream_name"] = urls[rel].rstrip("/").rsplit("/", 1)[-1]
        if rel == "mingit.zip" and (off / "mingit.version").is_file():
            e["upstream_name"] = (off / "mingit.version").read_text(encoding="utf-8").strip()
        e["needed_when"] = NEEDED_WHEN.get(rel, "optional")
        tools.append(e)
    return {"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "tools": tools}


def write(off: Path, pins: Path, urls: dict[str, str] | None = None, check_pypi: bool = False,
          opener=None, log=print) -> dict:
    off, pins = Path(off), Path(pins)
    pins.mkdir(parents=True, exist_ok=True)
    report = {"copied": [], "local_wheels": [], "too_big": [], "unknown": []}
    for name in ("requirements.lock", "requirements.pins.txt"):
        if (off / name).is_file():
            shutil.copyfile(off / name, pins / name)
            report["copied"].append(name)
    models = off / "models"
    if (models / "manifest.json").is_file():
        man = json.loads((models / "manifest.json").read_text(encoding="utf-8"))
        shutil.copyfile(models / "manifest.json", pins / "models-manifest.json")
        revs = {}
        if (models / "revisions.json").is_file():
            shutil.copyfile(models / "revisions.json", pins / "model-revisions.json")
            revs = json.loads((models / "revisions.json").read_text(encoding="utf-8"))
        src = build_sources(models, man, revs)
        (pins / "model-sources.json").write_text(json.dumps(src, indent=1) + "\n", encoding="utf-8")
        nohf = [k for k, v in src["files"].items() if "hf" not in v and "b64" not in v]
        report["copied"] += ["models-manifest.json", "model-sources.json"]
        if nohf:
            log(f"  {len(nohf)} model files have no Hugging Face source (they need -ModelMirror or the bundle): "
                + ", ".join(nohf[:5]) + (" ..." if len(nohf) > 5 else ""))
    (pins / "tools-manifest.json").write_text(json.dumps(tools_manifest(off, urls or {}), indent=1) + "\n",
                                              encoding="utf-8")
    report["copied"].append("tools-manifest.json")
    if check_pypi and (off / "wheels").is_dir():
        wdir = pins / "wheels"
        lines = ["# Wheels in the bundle that are not files on PyPI (built on the build PC from source).",
                 "# An inside PyPI mirror cannot have them: small ones are in bundle-pins/wheels/ (install.ps1",
                 "# adds them with --find-links); bring the others from offline\\wheels or upload them to the index.",
                 "# file | size | where"]
        keep = set()
        for whl in sorted((off / "wheels").glob("*.whl")):
            dg = sha256(whl)
            found = on_pypi(whl, dg, opener)
            if found:
                continue
            if found is None:
                report["unknown"].append(whl.name)
                lines.append(f"{whl.name} | {whl.stat().st_size} | could not ask PyPI (check by hand)")
                continue
            if whl.stat().st_size <= LOCAL_WHEEL_MAX:
                wdir.mkdir(parents=True, exist_ok=True)
                shutil.copyfile(whl, wdir / whl.name)
                keep.add(whl.name)
                report["local_wheels"].append(whl.name)
                lines.append(f"{whl.name} | {whl.stat().st_size} | bundle-pins/wheels/")
            else:
                report["too_big"].append(whl.name)
                lines.append(f"{whl.name} | {whl.stat().st_size} | TOO BIG to commit: bring offline\\wheels\\{whl.name}")
        if wdir.is_dir():
            for old in wdir.glob("*.whl"):                  # wheels of an earlier build (generated here)
                if old.name not in keep:
                    old.unlink()
        (pins / "local-wheels.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
        log(f"  wheels not on PyPI: {len(report['local_wheels'])} kept in bundle-pins/wheels, "
            f"{len(report['too_big'])} too big, {len(report['unknown'])} unknown (see local-wheels.txt)")
    (pins / "README.md").write_text(
        "# bundle-pins\n\nWritten by `scripts/build_offline.ps1` (`scripts/bundle_pins.py`) on the build PC. "
        "Commit this folder after each build.\n\nIt lets the KB PC install from inside mirrors instead of the "
        "3 GB bundle (route B): `install.ps1 -PipIndexUrl ... -HfEndpoint ... | -ModelMirror ... -ToolsMirror ...` "
        "checks every downloaded file against the SHA-256s here. See INSTALL.md, \"Two ways in\".\n",
        encoding="utf-8")
    return report


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("offline")
    ap.add_argument("pins")
    ap.add_argument("--tool", action="append", default=[], help="REL=URL: upstream URL of offline/REL")
    ap.add_argument("--check-pypi", action="store_true", help="find wheels that are not files on PyPI (needs internet)")
    a = ap.parse_args()
    urls = dict(t.split("=", 1) for t in a.tool if "=" in t)
    r = write(Path(a.offline), Path(a.pins), urls, a.check_pypi)
    print(f"bundle-pins written: {', '.join(r['copied'])}")

"""Python twin of scripts/bundle_to_git.ps1, for testing on Linux (standard library + git).

  python scripts/bundle_split.py --repo . --work ../intel-kb-bundle [--part-mb 90] [--batch-mb 1500] [--push]

Brings a bundle-repo working tree in line with the code snapshot (code.zip from `git archive HEAD`)
and every file under offline/: files larger than --part-mb are split into numbered parts
(files/<path>.part001, ...), smaller ones are copied to files/<path>. bundle-manifest.json records
per original file its path, size, SHA-256 and parts (each with its SHA-256). Data is committed in
batches of at most --batch-mb (a push after each), then the manifest in a last commit. Re-runs only
touch what changed; removed files are deleted in a new commit; history is never rewritten.
The manifest format is the one scripts/bundle_from_git.ps1 and scripts/bundle_join.py read.
"""
from __future__ import annotations

import argparse
import datetime as dt
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

FORMAT = 1
MANIFEST = "bundle-manifest.json"
SKIP_NAMES = {".verified.json"}           # local state of intelkb's model check, not part of the bundle
MB = 1024 * 1024


def sha256_file(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def collect(offline: Path) -> dict[str, Path]:
    """Every file under offline/ as {"offline/<rel>": path}."""
    out = {}
    for f in sorted(Path(offline).rglob("*")):
        if f.is_file() and f.name not in SKIP_NAMES and not f.name.endswith((".download", ".part")) \
                and ".cache" not in f.relative_to(offline).parts:     # HF download caches: not needed
            out["offline/" + f.relative_to(offline).as_posix()] = f
    return out


def load_manifest(work: Path) -> dict:
    p = Path(work) / MANIFEST
    if p.is_file():
        try:
            return json.loads(p.read_text(encoding="utf-8"))
        except ValueError:
            pass
    return {"files": []}


def _write_parts(src: Path, stored: Path, part_bytes: int) -> list[dict]:
    stored.parent.mkdir(parents=True, exist_ok=True)
    size = src.stat().st_size
    if size <= part_bytes:
        shutil.copyfile(src, stored)
        return [{"name": None, "size": size, "sha256": sha256_file(stored)}]
    parts, n = [], 0
    with open(src, "rb") as f:
        while True:
            n += 1
            name = stored.with_name(f"{stored.name}.part{n:03d}")
            h, left, written = hashlib.sha256(), part_bytes, 0
            with open(name, "wb") as out:
                while left:
                    chunk = f.read(min(4 << 20, left))
                    if not chunk:
                        break
                    out.write(chunk)
                    h.update(chunk)
                    left -= len(chunk)
                    written += len(chunk)
            if not written:
                name.unlink()
                break
            parts.append({"name": name, "size": written, "sha256": h.hexdigest()})
            if written < part_bytes:
                break
    return parts


def _expected_parts(size: int, part_bytes: int) -> int:
    return 1 if size <= part_bytes else -(-size // part_bytes)


def sync(sources: dict[str, Path], work: Path, part_mb: float = 90, meta: dict | None = None) -> dict:
    """Update work/files from sources. Returns {"manifest", "changed": [(relpath, size)], "removed": [relpath]}."""
    work = Path(work)
    part_bytes = int(part_mb * MB)
    old = {f["path"]: f for f in load_manifest(work).get("files", [])}
    entries, changed, removed = [], [], []
    for rel, src in sorted(sources.items()):
        size, sha = src.stat().st_size, sha256_file(src)
        o = old.get(rel)
        if (o and o.get("sha256") == sha and o.get("size") == size
                and len(o.get("parts", [])) == _expected_parts(size, part_bytes)
                and all((work / p["name"]).is_file() and (work / p["name"]).stat().st_size == p["size"]
                        for p in o["parts"])):
            entries.append(o)                                  # unchanged: not re-added
            continue
        if o:
            for p in o.get("parts", []):
                (work / p["name"]).unlink(missing_ok=True)
        stored = work / "files" / rel
        parts = []
        for p in _write_parts(src, stored, part_bytes):
            path = p["name"] or stored
            name = path.relative_to(work).as_posix()
            parts.append({"name": name, "size": p["size"], "sha256": p["sha256"]})
            changed.append((name, p["size"]))
        entries.append({"path": rel, "size": size, "sha256": sha, "parts": parts})
        if o:
            new = {p["name"] for p in parts}
            removed += [p["name"] for p in o.get("parts", []) if p["name"] not in new]
    for rel, o in old.items():
        if rel not in sources:
            for p in o.get("parts", []):
                if (work / p["name"]).exists():
                    (work / p["name"]).unlink()
                removed.append(p["name"])
    keep = {p["name"] for e in entries for p in e["parts"]}
    files_dir = work / "files"
    if files_dir.is_dir():                                     # strays, e.g. from an interrupted run
        for f in sorted(files_dir.rglob("*")):
            if f.is_file() and f.relative_to(work).as_posix() not in keep:
                removed.append(f.relative_to(work).as_posix())
                f.unlink()
        for d in sorted((d for d in files_dir.rglob("*") if d.is_dir()), key=lambda d: -len(d.parts)):
            if not any(d.iterdir()):
                d.rmdir()
    man = {"format": FORMAT, "created": dt.datetime.now().isoformat(timespec="seconds"), "part_mb": part_mb,
           **(meta or {}), "files": entries,
           "total_size": sum(e["size"] for e in entries)}
    return {"manifest": man, "changed": changed, "removed": removed}


def batches(items: list[tuple[str, int]], limit_bytes: int) -> list[list[tuple[str, int]]]:
    """Greedy batches whose sizes stay at or under limit_bytes (a single bigger item goes alone)."""
    out, cur, cur_size = [], [], 0
    for name, size in items:
        if cur and cur_size + size > limit_bytes:
            out.append(cur)
            cur, cur_size = [], 0
        cur.append((name, size))
        cur_size += size
    if cur:
        out.append(cur)
    return out


def _git(work: Path, *a: str, check: bool = True) -> subprocess.CompletedProcess:
    r = subprocess.run(["git", "-C", str(work), *a], capture_output=True, text=True)
    if check and r.returncode != 0:
        raise SystemExit(f"git {' '.join(a)} failed ({r.returncode}): {r.stderr.strip()}")
    return r


def _push(work: Path, branch: str) -> None:
    """Push unpushed commits one at a time, so no single push carries more than one batch."""
    if _git(work, "rev-parse", "--verify", "-q", "HEAD", check=False).returncode != 0:
        return                                                 # no commit yet
    has_remote = _git(work, "rev-parse", "--verify", "-q", f"refs/remotes/origin/{branch}", check=False).returncode == 0
    rng = f"origin/{branch}..HEAD" if has_remote else "HEAD"
    for sha in _git(work, "rev-list", "--reverse", rng).stdout.split():
        _git(work, "push", "origin", f"{sha}:refs/heads/{branch}")
    _git(work, "fetch", "origin", check=False)


def commit(work: Path, result: dict, batch_mb: float = 1500, push: bool = False, branch: str = "main",
           readme: str = "", extra_files: dict[str, Path] | None = None) -> list[str]:
    """Commit data batches, then the manifest; push after each commit when asked. Returns commit messages."""
    work = Path(work)
    msgs = []
    # Byte-exact parts: no line-ending conversion, set before any data is added (Windows Git defaults
    # to core.autocrlf=true, which would change text files and break the SHA-256 checks).
    _git(work, "config", "core.autocrlf", "false")
    (work / ".gitattributes").write_text("* -text\n", encoding="utf-8")
    if push:
        _push(work, branch)                                    # leftovers of an interrupted run
    bl = batches(result["changed"], int(batch_mb * MB))
    for i, b in enumerate(bl, 1):
        with tempfile.NamedTemporaryFile("w", delete=False, suffix=".txt", encoding="utf-8") as tf:
            tf.write("\n".join(n for n, _ in b) + "\n")
        _git(work, "add", "-f", f"--pathspec-from-file={tf.name}")
        Path(tf.name).unlink()
        if _git(work, "diff", "--cached", "--quiet", check=False).returncode == 1:
            m = f"bundle: data batch {i} of {len(bl)} ({sum(s for _, s in b) / MB:.0f} MB)"
            _git(work, "commit", "-q", "-m", m)
            msgs.append(m)
            if push:
                _push(work, branch)
    (work / MANIFEST).write_text(json.dumps(result["manifest"], indent=1) + "\n", encoding="utf-8")
    (work / ".gitattributes").write_text("* -text\n", encoding="utf-8")
    if readme:
        (work / "README.md").write_text(readme, encoding="utf-8")
    for name, src in (extra_files or {}).items():
        shutil.copyfile(src, work / name)
    _git(work, "add", "-A", "--", ".")
    if _git(work, "diff", "--cached", "--quiet", check=False).returncode == 1:
        m = f"bundle: manifest for code {result['manifest'].get('code_commit', '')[:12]}".rstrip()
        if result["removed"]:
            m += f", {len(result['removed'])} files removed"
        _git(work, "commit", "-q", "-m", m)
        msgs.append(m)
        if push:
            _push(work, branch)
    return msgs


def code_zip(repo: Path, dest: Path) -> str:
    """git archive HEAD as dest (a zip); returns the commit."""
    r = subprocess.run(["git", "-C", str(repo), "archive", "--format=zip", "-o", str(dest), "HEAD"],
                       capture_output=True, text=True)
    if r.returncode != 0:
        raise SystemExit(f"git archive failed: {r.stderr.strip()}")
    return subprocess.run(["git", "-C", str(repo), "rev-parse", "HEAD"], capture_output=True, text=True).stdout.strip()


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--repo", default=".")
    ap.add_argument("--work", required=True, help="bundle repo working tree (a git clone)")
    ap.add_argument("--part-mb", type=float, default=90)
    ap.add_argument("--batch-mb", type=float, default=1500)
    ap.add_argument("--branch", default="main")
    ap.add_argument("--push", action="store_true")
    a = ap.parse_args()
    repo, work = Path(a.repo).resolve(), Path(a.work).resolve()
    with tempfile.TemporaryDirectory() as td:
        cz = Path(td) / "code.zip"
        commit_sha = code_zip(repo, cz)
        src = {"code.zip": cz, **collect(repo / "offline")}
        build_date = ""
        bm = repo / "offline" / "manifest.json"
        if bm.is_file():
            build_date = json.loads(bm.read_text(encoding="utf-8-sig")).get("build_date", "")
        res = sync(src, work, a.part_mb, {"code_commit": commit_sha, "build_date": build_date})
        msgs = commit(work, res, a.batch_mb, a.push, a.branch,
                      extra_files={"bundle_from_git.ps1": repo / "scripts" / "bundle_from_git.ps1"})
    print(f"{len(res['changed'])} parts added or changed, {len(res['removed'])} removed, {len(msgs)} commits")

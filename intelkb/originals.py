"""Keep the original bytes of every source version ([sources] keep_originals).

both     local copy always, plus a Git LFS copy in the KB repo when the PC has git-lfs AND the
         Git server accepts LFS (checked once by pushing a tiny probe file to a scratch branch;
         if that fails: a warning in doctor and the digest, and local only) (default)
local    <workspace>/<kb>/originals/<sha256>.<ext>   content-addressed, never overwritten
git_lfs  <kb repo>/originals/<sha256>.<ext>          tracked by Git LFS (falls back to local if
                                                     git-lfs is missing)
none     only the text snapshot is kept

source.yaml records per version: original_sha256, original_size, original_store, original_file.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import subprocess
from pathlib import Path

LFS_RULE = "originals/** filter=lfs diff=lfs merge=lfs -text"
_lfs_ok: dict[str, bool] = {}


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for chunk in iter(lambda: fh.read(1 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def local_dir(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "originals"


DEFAULT_MODE = "both"


def mode(kb) -> str:
    return str(kb.s.get("sources.keep_originals", DEFAULT_MODE) or "none")


def _lfs_available(repo: Path) -> bool:
    key = str(repo)
    if key not in _lfs_ok:
        try:
            r = subprocess.run(["git", "lfs", "version"], cwd=repo, capture_output=True, text=True,
                               encoding="utf-8", errors="replace", timeout=20)
            _lfs_ok[key] = r.returncode == 0
        except Exception:
            _lfs_ok[key] = False
        if _lfs_ok[key]:
            subprocess.run(["git", "lfs", "install", "--local"], cwd=repo, capture_output=True, timeout=30)
            ga = repo / ".gitattributes"
            text = ga.read_text(encoding="utf-8") if ga.exists() else ""
            if LFS_RULE not in text:
                with open(ga, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(("" if not text or text.endswith("\n") else "\n") + LFS_RULE + "\n")
    return _lfs_ok[key]


def _state_path(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "lfs_state.json"


def lfs_state(kb) -> dict:
    """Result of the one-time LFS check: {"ok": bool, "checked_at", "detail"} or {} if not checked."""
    try:
        return json.loads(_state_path(kb).read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return {}


def _save_state(kb, st: dict) -> None:
    p = _state_path(kb)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, ensure_ascii=False), encoding="utf-8")


def lfs_probe(kb, force: bool = False) -> dict:
    """Does the Git server accept LFS? Checked once (cached in data/<kb>/lfs_state.json; delete the
    file or call with force=True to check again): push a tiny LFS file to a scratch branch, then
    delete the branch. Without a remote, LFS works locally and counts as ok."""
    st = lfs_state(kb)
    if st and not force:
        return st
    now = dt.datetime.now().isoformat(timespec="seconds")
    if not _lfs_available(kb.repo_path):
        st = {"ok": False, "checked_at": now, "detail": "git-lfs is not installed on this PC"}
        _save_state(kb, st)
        return st
    g = kb.git
    if not g.has_remote:
        st = {"ok": True, "checked_at": now, "detail": "no remote: LFS copies stay in the local repo"}
        _save_state(kb, st)
        return st
    branch = "intelkb/lfs-probe"
    try:
        with g.worktree(branch) as wt:
            ga = wt.path / ".gitattributes"
            text = ga.read_text(encoding="utf-8") if ga.exists() else ""
            if LFS_RULE not in text:
                with open(ga, "a", encoding="utf-8", newline="\n") as fh:
                    fh.write(("" if not text or text.endswith("\n") else "\n") + LFS_RULE + "\n")
            probe = wt.path / "originals" / ".lfs-probe.bin"
            probe.parent.mkdir(parents=True, exist_ok=True)
            probe.write_bytes(os.urandom(256))
            wt.commit_all("intelkb: LFS probe (scratch branch, deleted at once)")
            r = wt.run("push", "--force", "origin", f"{branch}:{branch}")
            ok = r.returncode == 0
            detail = "Git server accepts LFS" if ok else (r.stderr or r.stdout).strip()[-300:]
        g.run("push", "origin", "--delete", branch)
        g.run("branch", "-D", branch)
    except Exception as e:                     # never stop ingestion for this
        ok, detail = False, f"{type(e).__name__}: {e}"[:300]
    st = {"ok": ok, "checked_at": now, "detail": detail}
    _save_state(kb, st)
    return st


def lfs_warning(kb) -> str | None:
    """One line for doctor and the digest when LFS copies are wanted but not possible."""
    if mode(kb) not in ("both", "git_lfs"):
        return None
    st = lfs_state(kb)
    if st and not st.get("ok"):
        return (f"keep_originals = {mode(kb)} but Git LFS is not usable ({st.get('detail')}); originals are "
                f"kept locally only. Fix it, then delete {_state_path(kb).name} to check again.")
    return None


def _write_once(dest: Path, write) -> None:
    if not dest.exists():                          # content-addressed: never overwrite
        dest.parent.mkdir(parents=True, exist_ok=True)
        tmp = dest.with_suffix(dest.suffix + ".part")
        write(tmp)
        tmp.replace(dest)


def _store(kb, sha: str, ext: str) -> tuple[list[tuple[Path, str]], list[str]]:
    """Destinations [(path, store)] for one original, and warnings."""
    warnings = []
    m = mode(kb)
    local = (local_dir(kb) / f"{sha}{ext}", "local")
    repo = (kb.repo_path / "originals" / f"{sha}{ext}", "git_lfs")
    if m == "git_lfs":
        if _lfs_available(kb.repo_path):
            return [repo], warnings
        warnings.append("keep_originals = git_lfs but git-lfs is not installed; stored locally instead")
        return [local], warnings
    if m == "both":
        st = lfs_probe(kb)                     # checked once per KB, then cached
        return ([local, repo] if st.get("ok") else [local]), warnings
    return [local], warnings


def _record(sha: str, size: int, dests: list[tuple[Path, str]], warnings: list[str]) -> dict:
    stores = [st for _, st in dests]
    rec = {"original_sha256": sha, "original_size": size,
           "original_store": "both" if len(stores) > 1 else stores[0], "original_file": dests[0][0].name}
    if warnings:
        rec["original_warnings"] = warnings
    return rec


def keep_file(kb, path: Path) -> dict | None:
    """Copy a source file into the originals store(s). Returns the record for source.yaml."""
    if mode(kb) == "none":
        return None
    path = Path(path)
    sha = sha256_file(path)
    dests, warnings = _store(kb, sha, path.suffix.lower())
    for dest, _ in dests:
        _write_once(dest, lambda tmp: shutil.copyfile(path, tmp))
    return _record(sha, dests[0][0].stat().st_size, dests, warnings)


def keep_bytes(kb, data: bytes, ext: str) -> dict | None:
    """Store bytes (e.g. a Confluence page's storage-format body)."""
    if mode(kb) == "none":
        return None
    sha = hashlib.sha256(data).hexdigest()
    dests, warnings = _store(kb, sha, ext if ext.startswith(".") else "." + ext)
    for dest, _ in dests:
        _write_once(dest, lambda tmp: tmp.write_bytes(data))
    return _record(sha, len(data), dests, warnings)


def path_for(kb, version_rec: dict) -> Path | None:
    """Where the original of one source version is, or None."""
    name = (version_rec or {}).get("original_file")
    if not name:
        return None
    order = [kb.repo_path / "originals" / name, local_dir(kb) / name] \
        if version_rec.get("original_store") == "git_lfs" else [local_dir(kb) / name, kb.repo_path / "originals" / name]
    return next((p for p in order if p.exists()), None)


def original_path(kb, source_id: str, version: int | None = None) -> str | None:
    rec = kb.registry.record(source_id) or {}
    v = version or rec.get("current_version")
    vr = next((x for x in rec.get("versions", []) if x.get("version") == v), None)
    p = path_for(kb, vr or {})
    return str(p) if p else None


def store_size(kb) -> tuple[int, int]:
    """(files, bytes) in the local store and the repo's LFS folder."""
    n = b = 0
    for d in (local_dir(kb), kb.repo_path / "originals"):
        if d.exists():
            for p in d.iterdir():
                if p.is_file() and not p.name.endswith(".part"):
                    n += 1; b += p.stat().st_size
    return n, b

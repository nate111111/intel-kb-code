"""Backup, restore and a restore drill for the local, non-Git state of each KB.

What lives where:
  KB repo (data/<kb>/repo)          -> the Git server is its backup: restore with `git clone <git_remote>`.
                                       A KB with no git_remote is local-only: its repo IS included here.
  index (data/<kb>/index)           -> search index, run records, pending proposals, ledgers (rebuildable,
                                       but re-embedding takes time; pending records are not rebuildable)
  originals (data/<kb>/originals)   -> original source files ([sources] keep_originals); NOT rebuildable
  gaps.jsonl, usage.json, review_pending.json, queued proposals -> local logs and queues

`backup()` writes one zip per KB with a manifest (sha256 of every file). `restore()` unpacks into a
target folder and checks the manifest. `verify()` opens the restored state like the KB would:
index rows, originals named by their own hash, every source.yaml original present, a search.
`drill()` does backup -> restore into a scratch folder -> verify -> clean up, and reports PASS/FAIL.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import re
import shutil
import tempfile
import zipfile
from pathlib import Path

SKIP_DIRS = {"repo", "worktrees", "__pycache__"}
SKIP_FILES = {".write.lock", ".write.info", ".switch.lock", ".switch.info"}
MANIFEST = "intelkb-backup.json"


def _sha(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _kb_dir(s, name: str) -> Path:
    return s.resolve(s["workspace"]["root"]) / name


def _files(kb_dir: Path, include_repo: bool, include_originals: bool):
    for p in sorted(kb_dir.rglob("*")):
        if not p.is_file():
            continue
        rel = p.relative_to(kb_dir)
        top = rel.parts[0]
        if top in SKIP_DIRS and not (include_repo and top == "repo"):
            continue
        if top == "originals" and not include_originals:
            continue
        # keep_originals = "both": the repo's Git LFS copies duplicate data/<kb>/originals; zip them once
        if include_originals and top == "repo" and (rel.parts[1:2] == ("originals",)
                                                    or rel.parts[1:4] == (".git", "lfs", "objects")):
            continue
        if top == "index" and rel.parts[1:2] == ("readers",):   # per-process reader entries (indexgen.py)
            continue
        if rel.name in SKIP_FILES or rel.name.endswith(".part"):
            continue
        yield p, rel


def backup(s, names: list[str], dest: str | Path, include_originals: bool = True,
           include_repo: str = "auto") -> list[Path]:
    """One zip per KB in dest. include_repo: auto (only KBs without git_remote) | yes | no."""
    dest = Path(dest)
    dest.mkdir(parents=True, exist_ok=True)
    stamp = dt.datetime.now().strftime("%Y%m%d-%H%M%S")
    out = []
    for name in names:
        kdir = _kb_dir(s, name)
        if not kdir.exists():
            continue
        remote = s.kb(name).get("git_remote", "")
        with_repo = include_repo == "yes" or (include_repo == "auto" and not remote)
        zpath = dest / f"intelkb-{name}-{stamp}.zip"
        files = {}
        with zipfile.ZipFile(zpath, "w", zipfile.ZIP_DEFLATED, allowZip64=True) as z:
            for p, rel in _files(kdir, with_repo, include_originals):
                arc = rel.as_posix()
                try:
                    z.write(p, arc)
                except (PermissionError, OSError) as e:      # a file held open by the server (Windows)
                    raise RuntimeError(f"could not read {p} ({e}); stop the server (scripts\\stop.ps1) and retry") from e
                files[arc] = {"sha256": _sha(p), "size": p.stat().st_size}
            man = {"kb": name, "created": dt.datetime.now().isoformat(timespec="seconds"),
                   "git_remote": remote, "repo_included": with_repo, "originals_included": include_originals,
                   "profile": s.get("kb_profile.name", "custom"), "files": files,
                   "note": "KB repo: restore with git clone <git_remote> unless repo_included is true."}
            z.writestr(MANIFEST, json.dumps(man, indent=1))
        out.append(zpath)
    return out


def restore(archive: str | Path, target_root: str | Path) -> dict:
    """Unpack one KB backup into <target_root>/<kb>/ and check every file against the manifest."""
    archive, target_root = Path(archive), Path(target_root)
    with zipfile.ZipFile(archive) as z:
        man = json.loads(z.read(MANIFEST))
        name = str(man.get("kb", ""))
        if not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_.\-]{0,63}", name) or name in (".", ".."):
            raise ValueError(f"backup manifest has an unsafe KB name: {name!r}")
        kdir = target_root / name
        kdir.mkdir(parents=True, exist_ok=True)
        for info in z.infolist():
            if info.filename == MANIFEST:
                continue
            p = (kdir / info.filename).resolve()
            if kdir.resolve() not in p.parents:              # no paths outside the target
                raise RuntimeError(f"unsafe path in archive: {info.filename}")
            z.extract(info, kdir)
    bad = [arc for arc, meta in man["files"].items()
           if not (kdir / arc).exists() or _sha(kdir / arc) != meta["sha256"]]
    return {"kb": man["kb"], "dir": str(kdir), "files": len(man["files"]), "bad": bad, "manifest": man}


def verify(s, name: str, kb_dir: str | Path, repo: str | Path | None = None) -> list[tuple[bool | None, str, str]]:
    """Open restored state like the KB would. Returns (ok, check, detail) rows; ok None = skipped."""
    kdir = Path(kb_dir)
    rows: list[tuple[bool | None, str, str]] = []
    # originals: each file named by its own sha256
    od = kdir / "originals"
    if od.exists():
        files = [p for p in od.rglob("*") if p.is_file()]
        wrong = [p.name for p in files if _sha(p) != p.name.split(".")[0]]
        rows.append((not wrong, "originals named by their hash", f"{len(files)} files" + (f"; wrong: {wrong[:3]}" if wrong else "")))
    else:
        rows.append((None, "originals", "none in this backup"))
    # every source.yaml original has a file
    repo = Path(repo) if repo else (kdir / "repo")
    srcs = list((repo / "sources").glob("*/source.yaml")) if (repo / "sources").exists() else []
    if srcs and od.exists():
        import yaml
        missing = []
        for sy in srcs:
            rec = yaml.safe_load(sy.read_text(encoding="utf-8")) or {}
            for v in rec.get("versions", []):
                sha = v.get("original_sha256")
                if sha and not any(od.glob(f"{sha}*")):
                    missing.append(f"{rec.get('source_id')} v{v.get('version')}")
        rows.append((not missing, "every source's original present", f"{len(srcs)} sources" + (f"; missing: {missing[:3]}" if missing else "")))
    else:
        rows.append((None, "sources vs originals", "no repo or no originals to compare"))
    # index opens and has rows
    idx = kdir / "index"
    from .indexgen import current_path
    cur = current_path(idx) if idx.exists() else None          # index generations (indexgen.py)
    if cur is not None and (cur / "items.lance").exists():
        try:
            import lancedb
            n = lancedb.connect(str(cur)).open_table("items").count_rows()
            rows.append((n > 0, "search index opens", f"{n} rows"))
        except Exception as e:
            rows.append((False, "search index opens", f"{type(e).__name__}: {e}"[:160]))
    else:
        rows.append((None, "search index", "not in backup (rebuild with intelkb index --rebuild)"))
    # a real search against the restored workspace, with settings pointing there
    if cur is not None and (cur / "items.lance").exists() and repo.exists():
        try:
            from . import config
            from .kb import KB, Shared
            data = json.loads(json.dumps(s.data))
            data["workspace"]["root"] = str(kdir.parent)
            for k in data.get("kb", []):
                if k["name"] == name:
                    k["repo"], k["index"] = str(repo), str(idx)
                    k["git_remote"] = ""                      # never push from a drill
            s2 = config.Settings(data=data, base_dir=s.base_dir)
            kb = KB(name, Shared(s2))
            ents = len(kb.store.all())
            res = kb.searcher(log_gaps=False).search("test", 5, include_external=False)
            rows.append((True, "KB opens on restored data", f"{ents} entities; search ok ({len(res.get('results', []))} hits)"))
        except Exception as e:
            rows.append((False, "KB opens on restored data", f"{type(e).__name__}: {e}"[:200]))
    return rows


def drill(s, names: list[str], keep: bool = False) -> tuple[bool, list[str]]:
    """Backup -> restore into a scratch folder -> verify -> clean up. Returns (ok, report lines)."""
    lines, ok = [], True
    tmp = Path(tempfile.mkdtemp(prefix="intelkb-restore-test-"))
    try:
        zips = backup(s, names, tmp / "backup")
        if not zips:
            return False, ["FAIL no KB data found to back up (run init / nightly first)"]
        for z in zips:
            r = restore(z, tmp / "restored")
            good = not r["bad"]
            ok &= good
            lines.append(f"{'PASS' if good else 'FAIL'} {r['kb']}: restored {r['files']} files from {z.name}"
                         f" ({z.stat().st_size / 2**20:.1f} MB)" + (f"; hash mismatch: {r['bad'][:3]}" if r["bad"] else ""))
            repo = None if r["manifest"]["repo_included"] else s.kb_repo(r["kb"])
            for good2, what, detail in verify(s, r["kb"], r["dir"], repo):
                mark = {True: "PASS", False: "FAIL", None: "skip"}[good2]
                ok &= good2 is not False
                lines.append(f"{mark} {r['kb']}: {what} - {detail}")
            if not r["manifest"]["repo_included"]:
                lines.append(f"note {r['kb']}: KB repo restores from the Git server: git clone {r['manifest']['git_remote']}")
    finally:
        if keep:
            lines.append(f"kept scratch folder {tmp}")
        else:
            shutil.rmtree(tmp, ignore_errors=True)
    lines.append(("PASS" if ok else "FAIL") + " restore drill")
    return ok, lines

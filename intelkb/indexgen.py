"""Index generations: build a new search index beside the one in use, then switch in one step.

Layout of data/<kb>/index/ (the folder also holds run records, ledgers and queues; those stay at
its top level and are not part of a generation):

  CURRENT                 name of the generation searches read, e.g. "gen-3f2a9c1e5b-20261205T2301"
  PREVIOUS                the generation before it (kept for `intelkb index --rollback`)
  gen-<config>-<time>/    one generation: LanceDB tables + state.json + generation.json
      .building           present while the generation is being built (a "staging" generation);
                          build.json in it records what is being built, state.json is the checkpoint
  readers/<pid>-<n>.lock  one file per process that reads the index, holding an OS lock while the
                          process lives; its text names the generation that process reads
  pending_delete.json     generations that could not be deleted yet (files still open on Windows)

Why a marker file instead of a staging folder that is renamed when done: Windows refuses to rename
a folder while any file in it is open, and LanceDB may still hold one; switching the small CURRENT
file (os.replace, retried) is atomic on every OS.

A full generation is built when the index has to be rebuilt anyway: the embedding model, its files
or the index settings changed (chunk size, overlap, index format), or `intelkb index --rebuild`.
Ordinary nightly and poll updates write into the current generation, under the KB write lock.
"""
from __future__ import annotations

import datetime as dt
import hashlib
import json
import os
import shutil
import stat
import threading
import time
from pathlib import Path

CURRENT = "CURRENT"
PREVIOUS = "PREVIOUS"
BUILDING = ".building"
BUILDFILE = "build.json"
GENFILE = "generation.json"
READERS = "readers"
PENDING = "pending_delete.json"
PREFIX = "gen-"
LEGACY = "."                      # tables directly in index/ (layout before generations)
LOCK_OFFSET = 1 << 20             # Windows: lock a byte far past the text, so others can still read it

_reg_guard = threading.Lock()
_reg_count = 0


def sha(obj) -> str:
    return hashlib.sha256(json.dumps(obj, sort_keys=True, default=str).encode("utf-8")).hexdigest()


# ------------------------------------------------------------------ pointer files
def read_pointer(root: Path, name: str = CURRENT) -> str | None:
    p = Path(root) / name
    for _ in range(20):                         # Windows: a reader may race the writer's os.replace
        try:
            v = p.read_text(encoding="utf-8").strip()
            return v or None
        except FileNotFoundError:
            return None
        except PermissionError:
            time.sleep(0.05)
    return None


def write_pointer(root: Path, value: str, name: str = CURRENT) -> None:
    root = Path(root)
    tmp = root / f".{name}.{os.getpid()}.tmp"
    tmp.write_text(value + "\n", encoding="utf-8")
    last = None
    for _ in range(100):                        # Windows: os.replace fails while another process has it open
        try:
            os.replace(tmp, root / name)
            return
        except PermissionError as e:
            last = e
            time.sleep(0.05)
    tmp.unlink(missing_ok=True)
    raise last or PermissionError(f"could not switch {name}")


def pointer_mtime(root: Path) -> int:
    try:
        return (Path(root) / CURRENT).stat().st_mtime_ns
    except OSError:
        return 0


def gen_dir(root: Path, name: str | None) -> Path | None:
    if not name:
        return None
    return Path(root) if name == LEGACY else Path(root) / name


def has_legacy_tables(root: Path) -> bool:
    return (Path(root) / "items.lance").exists() or (Path(root) / "state.json").exists()


def current_path(root: Path) -> Path | None:
    """Folder of the generation searches read (None: no index yet). Used by backup/restore checks."""
    root = Path(root)
    name = read_pointer(root)
    if name:
        d = gen_dir(root, name)
        return d if d and d.exists() else None
    return root if has_legacy_tables(root) else None


def generations(root: Path) -> list[Path]:
    root = Path(root)
    return sorted((p for p in root.glob(PREFIX + "*") if p.is_dir()), key=lambda p: p.name)


def is_building(d: Path) -> bool:
    return (Path(d) / BUILDING).exists()


def new_name(config_id: str) -> str:
    return f"{PREFIX}{config_id[:10]}-{dt.datetime.now().strftime('%Y%m%dT%H%M%S%f')[:-3]}"


def read_json(p: Path) -> dict:
    try:
        return json.loads(Path(p).read_text(encoding="utf-8"))
    except Exception:
        return {}


# ------------------------------------------------------------------ OS locks (reader registry)
def _lock(fh) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(LOCK_OFFSET)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _unlock(fh) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(LOCK_OFFSET)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


class Reader:
    """This process's entry in readers/: an OS-locked file naming the generation it reads.
    A crashed process loses its lock, so its entry is recognised as stale and removed."""

    def __init__(self, root: Path):
        global _reg_count
        with _reg_guard:
            _reg_count += 1
            n = _reg_count
        d = Path(root) / READERS
        d.mkdir(parents=True, exist_ok=True)
        self.path = d / f"{os.getpid()}-{n}.lock"
        self.fh = open(self.path, "a+b")
        _lock(self.fh)
        self.gen = None

    def set(self, gen: str | None) -> None:
        if gen == self.gen:
            return
        self.gen = gen
        try:
            self.fh.seek(0)
            self.fh.truncate()
            self.fh.write(json.dumps({"gen": gen, "pid": os.getpid(),
                                      "at": dt.datetime.now().isoformat(timespec="seconds")}).encode())
            self.fh.flush()
        except OSError:
            pass

    def close(self) -> None:
        try:
            _unlock(self.fh)
            self.fh.close()
            self.path.unlink(missing_ok=True)
        except OSError:
            pass


def live_reader_gens(root: Path, exclude: Path | None = None) -> set[str]:
    """Generations named by processes that are still alive; stale entries are removed."""
    d = Path(root) / READERS
    out: set[str] = set()
    if not d.exists():
        return out
    for p in d.glob("*.lock"):
        if exclude is not None and p == exclude:
            continue
        try:
            fh = open(p, "a+b")
        except OSError:
            continue
        try:
            if _lock(fh):                       # nobody holds it: the owner is gone
                _unlock(fh)
                fh.close()
                try:
                    p.unlink()
                except OSError:
                    pass
                continue
            fh.seek(0)
            data = fh.read(4096)
            fh.close()
            try:
                g = json.loads(data.decode("utf-8") or "{}").get("gen")
            except ValueError:
                g = None
            if g:
                out.add(g)
        except OSError:
            try:
                fh.close()
            except OSError:
                pass
    return out


# ------------------------------------------------------------------ deletion (deferred on Windows)
def _rm_onerror(func, path, exc):
    try:
        os.chmod(path, stat.S_IWRITE)
        func(path)
    except OSError:
        raise


def _pending(root: Path) -> list[str]:
    return list(read_json(Path(root) / PENDING).get("gens", []))


def _save_pending(root: Path, names: list[str]) -> None:
    p = Path(root) / PENDING
    if names:
        p.write_text(json.dumps({"gens": sorted(set(names))}, indent=1), encoding="utf-8")
    else:
        p.unlink(missing_ok=True)


def delete_generation(root: Path, name: str, protect: set[str] | None = None) -> bool:
    """Delete a generation folder now, or list it for later if it is in use or a file is still open."""
    root = Path(root)
    if not name or name == LEGACY:
        return False
    protect = protect or set()
    if name in protect:
        _save_pending(root, _pending(root) + [name])
        return False
    d = root / name
    try:
        if d.exists():
            shutil.rmtree(d, onerror=_rm_onerror)
        _save_pending(root, [g for g in _pending(root) if g != name])
        return True
    except OSError:
        _save_pending(root, _pending(root) + [name])
        return False


def process_pending(root: Path, keep: set[str], own_reader: Path | None = None) -> list[str]:
    """Retry deletions listed in pending_delete.json (at every index open and after a switch)."""
    root = Path(root)
    names = _pending(root)
    if not names:
        return []
    busy = live_reader_gens(root, exclude=own_reader) | set(keep)
    done = []
    for n in names:
        if n in busy:
            continue
        if delete_generation(root, n):
            done.append(n)
    return done


def delete_legacy_tables(root: Path) -> bool:
    """After the first generation build, remove the pre-generation tables at the top of index/."""
    root = Path(root)
    ok = True
    for name in ("items.lance", "vectors.lance"):
        p = root / name
        if p.exists():
            try:
                shutil.rmtree(p, onerror=_rm_onerror)
            except OSError:
                ok = False
    if ok:
        (root / "state.json").unlink(missing_ok=True)
    return ok


# ------------------------------------------------------------------ disk stats
def folder_stats(d: Path) -> dict:
    files = n = 0
    versions = {}
    d = Path(d)
    if not d.exists():
        return {"files": 0, "bytes": 0}
    for p in d.rglob("*"):
        if p.is_file():
            files += 1
            try:
                n += p.stat().st_size
            except OSError:
                pass
    for t in d.glob("*.lance"):
        vdir = t / "_versions"
        if vdir.exists():
            versions[t.stem] = sum(1 for _ in vdir.glob("*.manifest"))
    return {"files": files, "bytes": n, "versions": versions}


def artifact_hashes(d: Path, max_bytes: int = 64 << 20) -> dict:
    """sha256 of each file (size only for very large files), relative paths; for generation.json."""
    out = {}
    d = Path(d)
    for p in sorted(d.rglob("*")):
        if not p.is_file() or p.name in (GENFILE, BUILDING, BUILDFILE):
            continue
        rel = p.relative_to(d).as_posix()
        size = p.stat().st_size
        if size <= max_bytes:
            h = hashlib.sha256()
            with open(p, "rb") as f:
                for chunk in iter(lambda: f.read(1 << 20), b""):
                    h.update(chunk)
            out[rel] = {"size": size, "sha256": h.hexdigest()}
        else:
            out[rel] = {"size": size}
    return out

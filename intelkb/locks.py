"""Per-KB write lock, shared by threads and by separate processes (nightly task, poll task, server).

The lock file is <workspace>/<kb>/.write.lock. It is held with an OS file lock (msvcrt on
Windows, fcntl elsewhere), so a crashed process releases it automatically. Inside one process
the lock is re-entrant per thread, so nightly() can call propose_and_route() without deadlock.
"""
from __future__ import annotations

import datetime as dt
import os
import threading
import time
from contextlib import contextmanager
from pathlib import Path


class LockBusy(RuntimeError):
    pass


_local: dict[str, tuple[threading.RLock, list]] = {}
_guard = threading.Lock()


def _os_lock(fh) -> bool:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_NBLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_EX | fcntl.LOCK_NB)
        return True
    except OSError:
        return False


def _os_unlock(fh) -> None:
    try:
        if os.name == "nt":
            import msvcrt
            fh.seek(0)
            msvcrt.locking(fh.fileno(), msvcrt.LK_UNLCK, 1)
        else:
            import fcntl
            fcntl.flock(fh.fileno(), fcntl.LOCK_UN)
    except OSError:
        pass


@contextmanager
def write_lock(path: Path, timeout: float = 600.0, what: str = ""):
    """Hold the KB write lock. timeout=0: fail at once (LockBusy) if another process has it."""
    path = Path(path)
    key = str(path.resolve())
    with _guard:
        rlock, state = _local.setdefault(key, (threading.RLock(), [0, None]))
    end = time.monotonic() + timeout
    got = rlock.acquire(timeout=timeout) if timeout > 0 else rlock.acquire(blocking=False)
    if not got:
        raise LockBusy(f"KB is busy (another thread holds {path.name})")
    try:
        if state[0] == 0:                     # first holder in this process: take the OS lock
            path.parent.mkdir(parents=True, exist_ok=True)
            fh = open(path, "a+", encoding="utf-8")
            while not _os_lock(fh):
                if time.monotonic() >= end:
                    fh.close()
                    holder = _holder(path)
                    raise LockBusy(f"KB is busy: {holder or 'another process holds the write lock'}")
                time.sleep(0.5)
            state[1] = fh
            try:
                path.with_suffix(".info").write_text(
                    f"pid {os.getpid()} since {dt.datetime.now().isoformat(timespec='seconds')} {what}".strip(),
                    encoding="utf-8")
            except OSError:
                pass
        state[0] += 1
        try:
            yield
        finally:
            state[0] -= 1
            if state[0] == 0 and state[1] is not None:
                _os_unlock(state[1])
                state[1].close()
                state[1] = None
    finally:
        rlock.release()


def _holder(path: Path) -> str:
    try:
        return path.with_suffix(".info").read_text(encoding="utf-8").strip()
    except OSError:
        return ""


def kb_lock_path(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / ".write.lock"


@contextmanager
def kb_write_lock(kb, timeout: float | None = None, what: str = ""):
    t = float(kb.s.get("concurrency.lock_timeout_s", 600)) if timeout is None else timeout
    if what not in ("poll", "migrate"):     # data format guard (migrations/); poll must still pull a merge
        from .migrations import check
        check(kb, "write")
    with write_lock(kb_lock_path(kb), t, what):
        yield

"""Parse each file in its own process, with a time limit and a memory cap (fix F5).

A crafted or broken PDF can make a parser hang or eat all memory (pypdf has had several such
CVEs). The nightly run must survive that: each file is parsed in a child process started with
"spawn" (the same on Windows and Linux). The parent watches the child's memory with psutil (Windows
has no rlimit) and kills it when it passes `[ingest] parse_max_mb` or runs longer than
`parse_timeout_s`. The file is then quarantined: listed in data/<kb>/quarantine.json and in the
morning digest, retried on the next nights, and skipped after `parse_max_attempts` failures until
the file changes (a new content hash resets it).

[ingest] parse_isolation = true | false (in-process, for debugging); parse_reuse_worker = true; parse_timeout_s = 300;
         parse_max_mb = 2048; parse_max_attempts = 3
"""
from __future__ import annotations

import atexit
import datetime as dt
import importlib
import json
import multiprocessing as mp
import os
import threading
import time
import traceback
from pathlib import Path


class ParseFailed(RuntimeError):
    """Parsing timed out, used too much memory or crashed in the child process."""


def _child(conn, target: str, args: tuple, kwargs: dict) -> None:
    """One-shot child (kept for callers that want a fresh process)."""
    try:
        mod, fn = target.split(":", 1)
        res = getattr(importlib.import_module(mod), fn)(*args, **kwargs)
        conn.send(("ok", res))
    except BaseException as e:                      # noqa: BLE001 - report everything to the parent
        try:
            conn.send(("error", f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=5)}"))
        except Exception:
            pass
    finally:
        conn.close()


def _worker(conn) -> None:
    """A reusable child: runs tasks one after another until the pipe closes or it is told to stop.
    Spawn cost (interpreter start + parser imports, ~0.4 s) is paid once per worker, not per file."""
    while True:
        try:
            task = conn.recv()
        except (EOFError, OSError):
            break
        if task is None:
            break
        target, args, kwargs = task
        try:
            mod, fn = target.split(":", 1)
            res = getattr(importlib.import_module(mod), fn)(*args, **kwargs)
            msg = ("ok", res)
        except BaseException as e:                  # noqa: BLE001
            msg = ("error", f"{type(e).__name__}: {e}\n{traceback.format_exc(limit=5)}")
        try:
            conn.send(msg)
        except Exception:
            break
    try:
        conn.close()
    except Exception:
        pass


def _tree_rss_mb(proc) -> float:
    try:
        rss = proc.memory_info().rss
        for c in proc.children(recursive=True):
            try:
                rss += c.memory_info().rss
            except Exception:
                pass
        return rss / 2**20
    except Exception:
        return 0.0


class _Worker:
    def __init__(self):
        import psutil

        ctx = mp.get_context("spawn")
        self.conn, child = ctx.Pipe(duplex=True)
        self.proc = ctx.Process(target=_worker, args=(child,), daemon=True)
        self.proc.start()
        child.close()
        self.ps = psutil.Process(self.proc.pid)
        self.tasks = 0

    def alive(self) -> bool:
        return self.proc.is_alive()

    def kill(self) -> None:
        try:
            for c in self.ps.children(recursive=True):
                try:
                    c.kill()
                except Exception:
                    pass
        except Exception:
            pass
        try:
            self.proc.kill()
            self.proc.join(5)
        except Exception:
            pass
        try:
            self.conn.close()
        except Exception:
            pass

    def stop(self) -> None:
        try:
            self.conn.send(None)
            self.proc.join(3)
        except Exception:
            pass
        if self.proc.is_alive():
            self.kill()


_POOL: list[_Worker] = []          # idle workers
_POOL_LOCK = threading.Lock()
MAX_TASKS_PER_WORKER = 200          # recycle now and then (parsers may leak)
_atexit_registered = False


def _take_worker() -> _Worker:
    global _atexit_registered
    with _POOL_LOCK:
        while _POOL:
            w = _POOL.pop()
            if w.alive():
                return w
            w.kill()
        if not _atexit_registered:
            atexit.register(shutdown_pool)
            _atexit_registered = True
    return _Worker()


def _give_back(w: _Worker, max_mb: float, max_idle: int) -> None:
    """Return a healthy worker to the pool; recycle one that grew too big or ran many tasks."""
    if (not w.alive() or w.tasks >= MAX_TASKS_PER_WORKER
            or (max_mb and _tree_rss_mb(w.ps) > 0.75 * max_mb)):
        w.stop()
        return
    with _POOL_LOCK:
        if len(_POOL) < max(1, max_idle):
            _POOL.append(w)
            return
    w.stop()


def shutdown_pool() -> None:
    """Stop every idle worker (called at exit; tests may call it)."""
    with _POOL_LOCK:
        ws = list(_POOL)
        _POOL.clear()
    for w in ws:
        w.stop()


def run_isolated(target: str, args: tuple = (), kwargs: dict | None = None,
                 timeout_s: float = 300, max_mb: float = 2048, poll_s: float = 0.2,
                 reuse: bool = True, max_workers: int = 2):
    """Call "module:function"(*args) in a separate process; return its result or raise ParseFailed.

    reuse=True (default) runs it in a reusable worker from a small pool: the same limits apply per
    task (timeout, memory cap, crash); a worker that breaks a limit is killed and replaced, so the
    next file starts in a fresh process. reuse=False spawns a one-shot process (old behaviour)."""
    if not reuse:
        return _run_once(target, args, kwargs, timeout_s, max_mb, poll_s)
    w = _take_worker()
    start, msg, broken = time.monotonic(), None, None
    try:
        w.conn.send((target, args, kwargs or {}))
        while True:
            if w.conn.poll(poll_s):
                try:
                    msg = w.conn.recv()
                except (EOFError, OSError):
                    msg = None
                break
            if not w.alive():
                if w.conn.poll(0.5):
                    try:
                        msg = w.conn.recv()
                    except (EOFError, OSError):
                        msg = None
                break
            mb = _tree_rss_mb(w.ps)
            if max_mb and mb > max_mb:
                broken = f"memory cap: used {mb:.0f} MB > {max_mb:.0f} MB"
                break
            if timeout_s and time.monotonic() - start > timeout_s:
                broken = f"timeout: still running after {timeout_s:.0f} s"
                break
    except Exception as e:                       # pipe broke while sending
        broken = broken or f"parser process failed: {type(e).__name__}"
    if broken or msg is None:
        w.kill()
        if broken:
            raise ParseFailed(broken)
        raise ParseFailed(f"parser process ended without a result (exit code {w.proc.exitcode})")
    w.tasks += 1
    _give_back(w, max_mb, max_workers)
    status, payload = msg
    if status == "error":
        raise ParseFailed(f"parser error: {payload.splitlines()[0] if payload else 'unknown'}")
    return payload


def _run_once(target: str, args: tuple = (), kwargs: dict | None = None,
              timeout_s: float = 300, max_mb: float = 2048, poll_s: float = 0.2):
    import psutil

    ctx = mp.get_context("spawn")
    parent, child = ctx.Pipe(duplex=False)
    p = ctx.Process(target=_child, args=(child, target, args, kwargs or {}), daemon=True)
    p.start()
    child.close()
    ps = psutil.Process(p.pid)
    start, msg = time.monotonic(), None
    try:
        while True:
            if parent.poll(poll_s):
                try:
                    msg = parent.recv()
                except EOFError:
                    msg = None
                break
            if not p.is_alive():
                if parent.poll(0.5):
                    try:
                        msg = parent.recv()
                    except EOFError:
                        msg = None
                break
            mb = _tree_rss_mb(ps)
            if max_mb and mb > max_mb:
                raise ParseFailed(f"memory cap: used {mb:.0f} MB > {max_mb:.0f} MB")
            if timeout_s and time.monotonic() - start > timeout_s:
                raise ParseFailed(f"timeout: still running after {timeout_s:.0f} s")
    finally:
        if p.is_alive():
            try:
                for c in ps.children(recursive=True):
                    c.kill()
            except Exception:
                pass
            p.kill()
        p.join(5)
        parent.close()
    if msg is None:
        raise ParseFailed(f"parser process ended without a result (exit code {p.exitcode})")
    status, payload = msg
    if status == "error":
        raise ParseFailed(f"parser error: {payload.splitlines()[0] if payload else 'unknown'}")
    return payload


# ------------------------------------------------------------------ quarantine
def _qpath(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "quarantine.json"


def load_quarantine(kb) -> dict:
    p = _qpath(kb)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except (OSError, ValueError):
        return {}


def _save(kb, q: dict) -> None:
    p = _qpath(kb)
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(q, indent=1, ensure_ascii=False), encoding="utf-8")
    os.replace(tmp, p)


def skip_reason(kb, key: str, sha: str) -> str | None:
    """Why this file should not be parsed tonight (None = parse it)."""
    e = load_quarantine(kb).get(key)
    if not e or e.get("sha") != sha:
        return None                                  # never failed, or the file changed: try again
    if e.get("attempts", 0) >= int(kb.s.get("ingest.parse_max_attempts", 3)):
        return f"quarantined after {e['attempts']} failed attempts: {e.get('error', '')}"
    return None


def record_failure(kb, key: str, sha: str, path: str, error: str) -> dict:
    q = load_quarantine(kb)
    e = q.get(key) if (q.get(key) or {}).get("sha") == sha else None
    e = e or {"sha": sha, "path": path, "attempts": 0, "first": dt.datetime.now().isoformat(timespec="seconds")}
    e["attempts"] += 1
    e["error"] = error[:300]
    e["last"] = dt.datetime.now().isoformat(timespec="seconds")
    q[key] = e
    _save(kb, q)
    return e


def clear(kb, key: str) -> None:
    q = load_quarantine(kb)
    if q.pop(key, None) is not None:
        _save(kb, q)


def digest_lines(kb) -> list[str]:
    q = load_quarantine(kb)
    if not q:
        return []
    mx = int(kb.s.get("ingest.parse_max_attempts", 3))
    out = []
    for e in sorted(q.values(), key=lambda e: e.get("last", ""), reverse=True)[:20]:
        state = "skipped until the file changes" if e.get("attempts", 0) >= mx else f"retry {e.get('attempts', 0)}/{mx}"
        out.append(f"- `{e.get('path')}`: {e.get('error', '')[:120]} ({state})")
    return out


# ------------------------------------------------------------------ the entry point used by the pipeline
def parse_file(kb, path: Path, key: str, sha: str):
    """parsers.parse(path) in a child process (or in-process if [ingest] parse_isolation = false).
    Raises ParseFailed (and quarantines the file) on timeout, memory cap or crash."""
    s = kb.s
    reason = skip_reason(kb, key, sha)
    if reason:
        raise ParseFailed(reason)
    try:
        if s.get("ingest.parse_isolation", True):
            parsed = run_isolated("intelkb.isolate:_parse_in_child", (str(path), s),
                                  timeout_s=float(s.get("ingest.parse_timeout_s", 300)),
                                  max_mb=float(s.get("ingest.parse_max_mb", 2048)),
                                  reuse=bool(s.get("ingest.parse_reuse_worker", True)),
                                  max_workers=max(1, int(s.get("limits.cpu_threads", 2) or 1)))
        else:
            parsed = _parse_in_child(str(path), s)
    except ParseFailed as e:
        record_failure(kb, key, sha, str(path), str(e))
        raise
    clear(kb, key)
    return parsed


def _parse_in_child(path: str, s):
    """Runs in the child: parse, then strip and flag hidden text (hidden.py)."""
    from . import hidden, parsers, rtlfix

    parsed = parsers.parse(Path(path), s)
    if s.get("safety.strip_hidden_text", True):
        hidden.apply(parsed, Path(path), rtlfix.mode_of(s))
    return parsed


def _test_hold_memory(mb: int, seconds: float) -> int:
    """Test helper: allocate `mb` MB and hold it (tests/test_ops_fixes.py checks the memory cap)."""
    block = bytearray(mb * 2**20)
    for i in range(0, len(block), 4096):            # touch every page so it counts as resident
        block[i] = 1
    time.sleep(seconds)
    return len(block)

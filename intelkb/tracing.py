"""Langfuse tracing without the Langfuse SDK: events go to the public ingestion API with httpx.

Settings ([langfuse]): host, public_key_env, secret_key_env, enabled = auto | on | off,
sample_rate, include_text, flush_every, trace_mcp_tools.

- enabled = "auto": on when `host` and both key environment variables are set.
- Every LLM call is a *generation* (model, prompt version, input/output or only their hashes,
  latency, token usage, error), grouped under the current *trace* (one per job: nightly run,
  document ingest, review batch, wiki refresh, MCP tool call, eval run). A trace opened inside
  another trace becomes a *span* of the outer one.
- Non-blocking: events go to a queue; a background thread sends batches. Failures never break
  the pipeline; the first failure is logged once, later ones are counted. Flushed at exit.

Usage:
    with tracing.trace("ingest", kb="main", source_id="doc-1"):
        ...                     # LLM calls inside are recorded as generations of this trace
    tracing.generation("facts", model=..., input=..., output=..., start=t0, end=t1, usage={...})
"""
from __future__ import annotations

import atexit
import contextlib
import contextvars
import datetime as dt
import functools
import hashlib
import logging
import os
import queue
import random
import threading
import time
import uuid
from typing import Any

import httpx

log = logging.getLogger("intelkb.tracing")

# current trace: {"trace_id", "span_id" (or None at the top), "sampled", "meta"}
_ctx: contextvars.ContextVar[dict | None] = contextvars.ContextVar("intelkb_trace", default=None)


def _now(t: float | None = None) -> str:
    return dt.datetime.fromtimestamp(t if t is not None else time.time(), dt.timezone.utc).isoformat(
        timespec="milliseconds").replace("+00:00", "Z")


def _id() -> str:
    return str(uuid.uuid4())


def _clean(v: Any, limit: int = 20000) -> Any:
    """JSON-safe, bounded copy of metadata/input/output."""
    if v is None or isinstance(v, (bool, int, float)):
        return v
    if isinstance(v, str):
        return v if len(v) <= limit else v[:limit] + f"... [{len(v) - limit} more chars]"
    if isinstance(v, dict):
        return {str(k): _clean(x, limit) for k, x in list(v.items())[:200]}
    if isinstance(v, (list, tuple, set)):
        return [_clean(x, limit) for x in list(v)[:200]]
    return _clean(str(v), limit)


class Tracer:
    def __init__(self) -> None:
        self.enabled = False
        self.host = ""
        self.auth: tuple[str, str] | None = None
        self.sample_rate = 1.0
        self.include_text = True
        self.flush_every = 20
        self.trace_mcp_tools = True
        self.transport: httpx.BaseTransport | None = None     # tests inject httpx.MockTransport
        self._q: queue.Queue = queue.Queue(maxsize=10000)
        self._thread: threading.Thread | None = None
        self._lock = threading.Lock()
        self._client: httpx.Client | None = None
        self.sent = 0
        self.failures = 0
        self.dropped = 0
        self._warned = False
        self._wake = threading.Event()
        self.local_dir = None
        self.local_keep_days = 30.0

    # ------------------------------------------------------------------ setup
    def configure(self, settings, transport: httpx.BaseTransport | None = None) -> "Tracer":
        g = settings.get
        mode = str(g("langfuse.enabled", "auto")).lower()
        host = str(g("langfuse.host", "") or "").rstrip("/")
        from . import secrets as _sec
        _s = settings if hasattr(settings, "get") else None
        pk = _sec.get(_s, str(g("langfuse.public_key_env", "LANGFUSE_PUBLIC_KEY") or "")) or ""
        sk = _sec.get(_s, str(g("langfuse.secret_key_env", "LANGFUSE_SECRET_KEY") or "")) or ""
        if mode in ("off", "false", "0", "no"):
            on = False
        elif mode in ("on", "true", "1", "yes"):
            on = bool(host)
            if not (pk and sk):
                log.warning("langfuse enabled = on but the key environment variables are not set")
        else:  # auto
            on = bool(host and pk and sk)
        self.flush()
        # local fallback (fix F10): no Langfuse server -> the same events go to JSONL files on disk
        self.local_dir = None
        if not on and mode not in ("off", "false", "0", "no") and bool(g("langfuse.local_jsonl", False)):
            try:
                self.local_dir = settings.resolve(g("workspace.root", "../data")) / "traces"
                self.local_keep_days = float(g("langfuse.local_keep_days", 30))
                on = True
            except Exception:
                self.local_dir = None
        self.enabled, self.host = on, host
        self.auth = (pk, sk) if pk or sk else None
        self.sample_rate = float(g("langfuse.sample_rate", 1.0))
        self.include_text = bool(g("langfuse.include_text", True))
        self.flush_every = max(1, int(g("langfuse.flush_every", 20)))
        self.trace_mcp_tools = bool(g("langfuse.trace_mcp_tools", True))
        if transport is not None:
            self.transport = transport
        self._client = None
        return self

    def status(self) -> dict:
        return {"enabled": self.enabled, "host": self.host,
                "local_dir": str(self.local_dir) if getattr(self, "local_dir", None) else "", "sent": self.sent, "failures": self.failures,
                "dropped": self.dropped}

    # ------------------------------------------------------------------ text handling
    def text(self, v: Any) -> Any:
        """Prompt/response text, or only its hash and length when include_text = false."""
        if v is None:
            return None
        if self.include_text:
            return _clean(v)
        s = v if isinstance(v, str) else repr(v)
        return {"sha256": hashlib.sha256(s.encode("utf-8", "replace")).hexdigest()[:16], "chars": len(s)}

    # ------------------------------------------------------------------ events
    def _put(self, type_: str, body: dict) -> None:
        if not self.enabled:
            return
        ev = {"id": _id(), "type": type_, "timestamp": _now(), "body": body}
        try:
            self._q.put_nowait(ev)
        except queue.Full:
            self.dropped += 1
            return
        self._ensure_thread()
        if self._q.qsize() >= self.flush_every:
            self._wake.set()

    def _ensure_thread(self) -> None:
        if self._thread and self._thread.is_alive():
            return
        with self._lock:
            if self._thread and self._thread.is_alive():
                return
            self._thread = threading.Thread(target=self._worker, name="intelkb-langfuse", daemon=True)
            self._thread.start()

    def _worker(self) -> None:
        while True:
            self._wake.wait(timeout=2.0)
            self._wake.clear()
            try:
                self._send_all()
            except Exception:              # never let the worker die
                pass

    def _drain(self, n: int = 100) -> list[dict]:
        batch = []
        while len(batch) < n:
            try:
                batch.append(self._q.get_nowait())
            except queue.Empty:
                break
        return batch

    def _send_all(self) -> None:
        with self._lock:
            while True:
                batch = self._drain()
                if not batch:
                    return
                self._post(batch)

    def _write_local(self, batch: list[dict]) -> None:
        """One JSON line per event in <workspace>/traces/traces-YYYY-MM-DD-<pid>.jsonl (one file per
        process and day, so several processes never share a file); old days are deleted."""
        import json as _json

        d = self.local_dir
        d.mkdir(parents=True, exist_ok=True)
        day = dt.date.today().isoformat()
        f = d / f"traces-{day}-{os.getpid()}.jsonl"
        with open(f, "a", encoding="utf-8") as fh:
            for ev in batch:
                fh.write(_json.dumps(ev, ensure_ascii=False, default=str) + "\n")
        self.sent += len(batch)
        if getattr(self, "_pruned", None) != day:
            self._pruned = day
            cutoff = time.time() - self.local_keep_days * 86400
            for old in d.glob("traces-*.jsonl"):
                try:
                    if old.stat().st_mtime < cutoff:
                        old.unlink()
                except OSError:
                    pass

    def _post(self, batch: list[dict]) -> None:
        if getattr(self, "local_dir", None) is not None:
            try:
                self._write_local(batch)
            except Exception as e:
                self.failures += 1
                if not self._warned:
                    self._warned = True
                    log.warning("local trace file failed (%s: %s)", type(e).__name__, str(e)[:200])
            return
        try:
            if self._client is None:
                self._client = httpx.Client(timeout=10, transport=self.transport)
            r = self._client.post(f"{self.host}/api/public/ingestion", json={"batch": batch}, auth=self.auth)
            if r.status_code >= 400:
                raise httpx.HTTPStatusError(f"HTTP {r.status_code}", request=r.request, response=r)
            self.sent += len(batch)
        except Exception as e:
            self.failures += 1
            if not self._warned:
                self._warned = True
                log.warning("Langfuse tracing failed (%s: %s); the KB keeps working, later failures "
                            "are only counted", type(e).__name__, str(e)[:200])

    def flush(self, timeout: float = 5.0) -> None:
        """Send everything queued now (called at exit and by tests)."""
        if not self.enabled and self._q.empty():
            return
        t_end = time.time() + timeout
        while not self._q.empty() and time.time() < t_end:
            try:
                self._send_all()
            except Exception:
                break

    # ------------------------------------------------------------------ public API
    @contextlib.contextmanager
    def trace(self, name: str, **meta):
        """A trace for one job; nested inside another trace it becomes a span of that trace."""
        parent = _ctx.get()
        if not self.enabled:
            yield None
            return
        t0 = time.time()
        if parent is None:
            sampled = random.random() < self.sample_rate
            cur = {"trace_id": _id(), "span_id": None, "sampled": sampled, "meta": meta}
            if sampled:
                self._put("trace-create", {"id": cur["trace_id"], "name": name, "timestamp": _now(t0),
                                           "metadata": _clean(meta), "tags": ["intelkb", name]})
        else:
            cur = {"trace_id": parent["trace_id"], "span_id": _id(), "sampled": parent["sampled"],
                   "meta": {**parent["meta"], **meta}}
        token = _ctx.set(cur)
        err = None
        try:
            yield cur
        except BaseException as e:
            err = f"{type(e).__name__}: {e}"
            raise
        finally:
            _ctx.reset(token)
            if cur["sampled"] and cur["span_id"]:
                body = {"id": cur["span_id"], "traceId": cur["trace_id"], "name": name, "startTime": _now(t0),
                        "endTime": _now(), "metadata": _clean(meta)}
                if parent and parent.get("span_id"):
                    body["parentObservationId"] = parent["span_id"]
                if err:
                    body.update(level="ERROR", statusMessage=err[:500])
                self._put("span-create", body)
            elif cur["sampled"] and err:
                self._put("event-create", {"id": _id(), "traceId": cur["trace_id"], "name": f"{name} failed",
                                           "level": "ERROR", "statusMessage": err[:500], "startTime": _now()})

    def generation(self, name: str, *, model: str | None = None, prompt_version: str | None = None,
                   input: Any = None, output: Any = None, start: float | None = None, end: float | None = None,
                   usage: dict | None = None, error: str | None = None, metadata: dict | None = None) -> None:
        """Record one LLM call. Outside any trace a one-off trace is created for it."""
        if not self.enabled:
            return
        cur = _ctx.get()
        if cur is None:
            if random.random() >= self.sample_rate:
                return
            tid = _id()
            self._put("trace-create", {"id": tid, "name": f"llm:{name}", "timestamp": _now(start),
                                       "metadata": _clean(metadata or {}), "tags": ["intelkb", "llm"]})
            cur = {"trace_id": tid, "span_id": None, "sampled": True, "meta": {}}
        if not cur["sampled"]:
            return
        body = {"id": _id(), "traceId": cur["trace_id"], "name": name, "startTime": _now(start),
                "endTime": _now(end), "model": model, "version": prompt_version,
                "input": self.text(input), "output": self.text(output),
                "metadata": _clean({**cur["meta"], **(metadata or {}), "prompt_version": prompt_version})}
        if cur.get("span_id"):
            body["parentObservationId"] = cur["span_id"]
        if usage:
            u = {"input": usage.get("prompt_tokens", usage.get("input")),
                 "output": usage.get("completion_tokens", usage.get("output")),
                 "total": usage.get("total_tokens", usage.get("total")), "unit": "TOKENS"}
            body["usage"] = {k: v for k, v in u.items() if v is not None}
        if error:
            body.update(level="ERROR", statusMessage=str(error)[:500])
        self._put("generation-create", body)

    def event(self, name: str, **meta) -> None:
        cur = _ctx.get()
        if not self.enabled or cur is None or not cur["sampled"]:
            return
        body = {"id": _id(), "traceId": cur["trace_id"], "name": name, "startTime": _now(),
                "metadata": _clean(meta)}
        if cur.get("span_id"):
            body["parentObservationId"] = cur["span_id"]
        self._put("event-create", body)

    def wrap_tool(self, fn):
        """Decorator for MCP tools: each call is a trace 'mcp:<tool>' (or a span inside one)."""
        @functools.wraps(fn)
        def inner(*a, **k):
            if not (self.enabled and self.trace_mcp_tools):
                return fn(*a, **k)
            args = {n: v for n, v in k.items() if n not in ("answer", "quote")} if k else {}
            with self.trace(f"mcp:{fn.__name__}", tool=fn.__name__, kb=k.get("kb"), args=args):
                return fn(*a, **k)
        return inner


def traced(name: str, meta=None):
    """Decorator: run the function inside trace(name, **meta(*args, **kwargs))."""
    def deco(fn):
        @functools.wraps(fn)
        def inner(*a, **k):
            if not TRACER.enabled:
                return fn(*a, **k)
            try:
                m = meta(*a, **k) if meta else {}
            except Exception:
                m = {}
            with TRACER.trace(name, **m):
                return fn(*a, **k)
        return inner
    return deco


TRACER = Tracer()
atexit.register(lambda: TRACER.flush(3.0))

# module-level shortcuts
configure = TRACER.configure
trace = TRACER.trace
generation = TRACER.generation
event = TRACER.event
flush = TRACER.flush
status = TRACER.status


def current() -> dict | None:
    return _ctx.get()


def reachable(settings) -> tuple[bool | None, str]:
    """For doctor: None when tracing is off, else (reachable, detail)."""
    t = TRACER if TRACER.host else Tracer().configure(settings)
    if t.enabled and getattr(t, "local_dir", None) is not None:
        return True, f"no Langfuse server: traces written to {t.local_dir} (local_jsonl)"
    if not t.enabled:
        return None, "off (set [langfuse] host and the key env vars to turn it on)"
    try:
        r = httpx.get(f"{t.host}/api/public/health", timeout=10)
        return r.status_code < 500, f"{t.host} HTTP {r.status_code}"
    except Exception as e:
        return False, f"{t.host} {type(e).__name__}"

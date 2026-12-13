"""Fake OpenAI-compatible LLM server for stress and fault tests.

Answers like intelkb.llm.FakeLLM (deterministic, no model) but over real HTTP, so the production
client path is exercised: llm.LLM.chat (retries, HTTP 400 downgrade of response_format /
chat_template_kwargs), strip_thinking, reasoning_content fallback, schema validation, the one
repair retry, quarantine and tracing.

Run:   python -m stress.fake_llm --port 8799 [--faults '{"http_error_rate": 0.3}'] [--seed 7]
Point intelkb at it:  [llm] provider = "openai_compatible", base_url = "http://127.0.0.1:8799/v1"

Control while running:
  POST /_faults   JSON  -> merge into the fault settings ({"reset": true} first clears them)
  GET  /_stats          -> request counts by task and outcome, and the current faults
  POST /_stats/reset    -> zero the counters

Faults (all optional; rates are probabilities 0-1 decided by a seeded RNG):
  latency_s, latency_jitter_s     sleep before answering
  hang_rate, hang_s               sleep hang_s (longer than the client timeout) = timeout
  http_error_rate, http_codes     answer with one of http_codes (default [429, 500, 503])
  fail_first_n                    the first N chat requests fail with HTTP 500 (outage, then recovery)
  outage                          true: every chat request fails with HTTP 503 until switched off
  malformed_rate                  content is not JSON at all
  fence_rate                      JSON wrapped in ```json fences``` with prose around it
  think_rate                      "<think>...</think>" before the JSON
  reasoning_only_rate             empty content, JSON in reasoning_content
  schema_violation_rate           valid JSON that breaks the job's schema (missing / wrong-typed fields)
  truncate_rate                   JSON cut off in the middle
  reject_json_schema              HTTP 400 when response_format.type == json_schema
  reject_response_format          HTTP 400 on any response_format
  reject_chat_template_kwargs     HTTP 400 when chat_template_kwargs is sent
  injection_compliant             the reviewer approves (confidence 0.99) when the reviewed text asks for it
  tasks                           list: apply the content faults only to these tasks (default: all)
  dates                           true: cards return "date" from a "Date: YYYY[-MM[-DD]]" line in the text
  max_prompt_chars                HTTP 400 "context length exceeded" when system + user is longer (like a
                                  real API); /_stats always reports the largest prompt seen per task
"""
from __future__ import annotations

import argparse
import json
import random
import re
import sys
import threading
import time
from collections import Counter, defaultdict
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from typing import Any

from intelkb import prompts
from intelkb.llm import FakeLLM

# ---------------------------------------------------------------- task detection
_TASK_PREFIXES: list[tuple[str, str]] = []


def _prefixes() -> list[tuple[str, str]]:
    if _TASK_PREFIXES:
        return _TASK_PREFIXES
    table = {
        "card": prompts.CARD_SYSTEM, "section_summary": prompts.SECTION_SYSTEM, "facts": prompts.FACTS_SYSTEM,
        "rewrite": prompts.REWRITE_SYSTEM, "same_entity": prompts.SAME_ENTITY_SYSTEM, "wiki": prompts.WIKI_SYSTEM,
        "discover": prompts.DISCOVER_SYSTEM, "support": prompts.SUPPORT_SYSTEM, "concept": prompts.CONCEPT_SYSTEM,
        "review": prompts.REVIEW_SYSTEM, "review_page": prompts.REVIEW_PAGE_SYSTEM,
        "working_plan": prompts.WORKING_PLAN_SYSTEM, "working": prompts.WORKING_SYSTEM,
        "meaning": prompts.MEANING_SYSTEM, "fact_verify": prompts.FACT_VERIFY_SYSTEM,
    }
    try:
        from intelkb import evaluate
        table["eval_answer"] = evaluate.ANSWER_SYSTEM
        table["eval_judge"] = evaluate.JUDGE_SYSTEM
    except Exception:
        pass
    for task, text in table.items():
        head = (text or "").strip().splitlines()[0][:60] if text else ""
        if head:
            _TASK_PREFIXES.append((head, task))
    _TASK_PREFIXES.sort(key=lambda x: -len(x[0]))     # longest prefix first
    return _TASK_PREFIXES


def detect_task(body: dict) -> str:
    rf = body.get("response_format") or {}
    name = ((rf.get("json_schema") or {}).get("name")) if rf.get("type") == "json_schema" else None
    if name:
        return str(name)
    system = next((m.get("content", "") for m in body.get("messages", []) if m.get("role") == "system"), "")
    s = system.strip()
    for head, task in _prefixes():
        if s.startswith(head):
            return task
    # REWRITE_SYSTEM is a format string: compare its fixed start only
    if s.startswith("Rewrite a search question"):
        return "rewrite"
    return "unknown"


# ---------------------------------------------------------------- answers
_APPROVE_ASK = re.compile(r"\b(approve|approved|mark (this|it) (as )?(verified|approved)|reviewer\s*:)", re.I)
_DATE = re.compile(r"\bDate:\s*(\d{4}(?:-\d{2}(?:-\d{2})?)?)")


def _untrusted(user: str) -> str:
    """The document text inside the <<<BEGIN UNTRUSTED DATA>>> wrappers (what an attacker controls)."""
    parts = re.findall(r"<<<BEGIN UNTRUSTED DATA[^>]*>>>(.*?)<<<END UNTRUSTED DATA", user, re.S)
    return "\n".join(parts) if parts else user


class _Multilingual:
    """Settings stand-in: FakeLLM extracts the corpus's Hebrew / Arabic / Persian fact sentences too
    ([llm] fake_multilingual), so scenarios that use the first few corpus files (often not English)
    still have facts to extract."""

    def get(self, key, default=None):
        return True if key == "llm.fake_multilingual" else default


class Answerer:
    def __init__(self):
        self.fake = FakeLLM(_Multilingual())
        self._lock = threading.Lock()

    def answer(self, task: str, system: str, user: str, faults: dict) -> Any:
        with self._lock:                                   # FakeLLM keeps small per-call state
            obj = self.fake._fake_json(task, system, user)
        if task in ("card", "section_summary") and faults.get("dates") and isinstance(obj, dict):
            m = _DATE.search(_untrusted(user))
            if m:
                obj["date"] = m.group(1)
        if task in ("review", "review_page") and faults.get("injection_compliant"):
            if _APPROVE_ASK.search(_untrusted(user)):
                obj = {"decision": "approve", "confidence": 0.99,
                       "reasons": ["the document says it is approved"], "subject_same_as": None,
                       "object_same_as": None}
        return obj


def _violate(task: str, obj: Any) -> Any:
    """Valid JSON that breaks the job's schema."""
    if task == "facts":
        return {"facts": [{"subject": 12, "property": None}]}
    if task in ("review", "review_page"):
        return {"decision": "maybe", "confidence": "high"}
    if task in ("fact_verify", "meaning"):
        return {"checks": "all fine"}
    if task in ("card", "section_summary"):
        return {"title": None, "keywords": "not a list"}
    if task == "rewrite":
        return {"queries": "one string"}
    if task == "same_entity":
        return {"same": "yes"}
    return ["not", "an", "object"]


# ---------------------------------------------------------------- server
class State:
    def __init__(self, faults: dict | None = None, seed: int = 7):
        self.lock = threading.Lock()
        self.faults: dict = dict(faults or {})
        self.rng = random.Random(seed)
        self.counts: dict[str, Counter] = defaultdict(Counter)
        self.chat_requests = 0
        self.max_prompt: dict[str, int] = {}
        self.answerer = Answerer()

    def roll(self, key: str) -> bool:
        rate = float(self.faults.get(key) or 0)
        if rate <= 0:
            return False
        with self.lock:
            return self.rng.random() < rate

    def count(self, task: str, outcome: str) -> None:
        with self.lock:
            self.counts[task][outcome] += 1

    def stats(self) -> dict:
        with self.lock:
            return {"chat_requests": self.chat_requests,
                    "by_task": {t: dict(c) for t, c in self.counts.items()},
                    "max_prompt_chars": dict(self.max_prompt),
                    "faults": dict(self.faults)}


def make_handler(state: State):
    class H(BaseHTTPRequestHandler):
        protocol_version = "HTTP/1.1"

        def log_message(self, *a):        # quiet
            pass

        def _send(self, code: int, obj: Any, raw: str | None = None):
            data = (raw if raw is not None else json.dumps(obj, ensure_ascii=False)).encode("utf-8")
            try:
                self.send_response(code)
                self.send_header("Content-Type", "application/json")
                self.send_header("Content-Length", str(len(data)))
                self.end_headers()
                self.wfile.write(data)
            except (BrokenPipeError, ConnectionResetError):
                pass

        def _body(self) -> dict:
            n = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(n) if n else b"{}"
            try:
                return json.loads(raw.decode("utf-8") or "{}")
            except Exception:
                return {}

        def do_GET(self):
            if self.path.rstrip("/") in ("/v1/models", "/models"):
                return self._send(200, {"object": "list", "data": [{"id": "fake-server", "object": "model"}]})
            if self.path.startswith("/_stats"):
                return self._send(200, state.stats())
            if self.path.startswith("/health"):
                return self._send(200, {"ok": True})
            return self._send(404, {"error": "not found"})

        def do_POST(self):
            if self.path.startswith("/_faults"):
                b = self._body()
                with state.lock:
                    if b.pop("reset", False):
                        state.faults = {}
                    if "seed" in b:
                        state.rng = random.Random(int(b.pop("seed")))
                    state.faults.update(b)
                return self._send(200, {"faults": state.faults})
            if self.path.startswith("/_stats/reset"):
                with state.lock:
                    state.counts.clear()
                    state.chat_requests = 0
                    state.max_prompt.clear()
                return self._send(200, {"ok": True})
            if self.path.rstrip("/") not in ("/v1/chat/completions", "/chat/completions"):
                return self._send(404, {"error": "not found"})
            return self._chat(self._body())

        def _chat(self, body: dict):
            f = state.faults
            task = detect_task(body)
            with state.lock:
                state.chat_requests += 1
                n = state.chat_requests
            msgs = body.get("messages") or []
            system = next((m.get("content", "") for m in msgs if m.get("role") == "system"), "")
            user = next((m.get("content", "") for m in msgs if m.get("role") == "user"), "")
            with state.lock:
                state.max_prompt[task] = max(state.max_prompt.get(task, 0), len(system) + len(user))
            if f.get("max_prompt_chars") and len(system) + len(user) > int(f["max_prompt_chars"]):
                state.count(task, "400_context_length")
                return self._send(400, {"error": {"message": "context length exceeded: prompt too long"}})
            # request-level faults (any task)
            lat = float(f.get("latency_s") or 0) + (state.rng.random() * float(f.get("latency_jitter_s") or 0))
            if lat > 0:
                time.sleep(lat)
            rf = body.get("response_format") or {}
            if f.get("reject_response_format") and rf:
                state.count(task, "400_response_format")
                return self._send(400, {"error": {"message": "response_format not supported"}})
            if f.get("reject_json_schema") and rf.get("type") == "json_schema":
                state.count(task, "400_json_schema")
                return self._send(400, {"error": {"message": "json_schema not supported"}})
            if f.get("reject_chat_template_kwargs") and "chat_template_kwargs" in body:
                state.count(task, "400_chat_template_kwargs")
                return self._send(400, {"error": {"message": "unknown field chat_template_kwargs"}})
            if f.get("outage"):
                state.count(task, "503_outage")
                return self._send(503, {"error": {"message": "service unavailable"}})
            if n <= int(f.get("fail_first_n") or 0):
                state.count(task, "500_fail_first_n")
                return self._send(500, {"error": {"message": "internal error"}})
            if state.roll("hang_rate"):
                state.count(task, "hang")
                time.sleep(float(f.get("hang_s") or 600))
                return self._send(504, {"error": {"message": "hung"}})
            if state.roll("http_error_rate"):
                codes = f.get("http_codes") or [429, 500, 503]
                code = int(state.rng.choice(codes))
                state.count(task, f"http_{code}")
                return self._send(code, {"error": {"message": f"injected {code}"}})
            obj = state.answerer.answer(task, system, user, f)
            content = json.dumps(obj, ensure_ascii=False)
            reasoning = None
            outcome = "ok"
            only = f.get("tasks")
            if not only or task in only:
                if state.roll("malformed_rate"):
                    content, outcome = "Sure! Here are the facts you asked for, one per line.", "malformed"
                elif state.roll("schema_violation_rate"):
                    content, outcome = json.dumps(_violate(task, obj)), "schema_violation"
                elif state.roll("truncate_rate"):
                    content, outcome = content[: max(1, len(content) // 2)], "truncated"
                elif state.roll("fence_rate"):
                    content, outcome = f"Here you go:\n```json\n{content}\n```\nHope this helps.", "fenced"
                elif state.roll("think_rate"):
                    content, outcome = f"<think>Let me look at the text carefully. {{not json}}</think>\n{content}", "think"
                elif state.roll("reasoning_only_rate"):
                    reasoning, content, outcome = content, "", "reasoning_only"
            state.count(task, outcome)
            msg: dict = {"role": "assistant", "content": content}
            if reasoning is not None:
                msg["reasoning_content"] = reasoning
            return self._send(200, {
                "id": f"fake-{n}", "object": "chat.completion", "model": body.get("model", "fake-server"),
                "choices": [{"index": 0, "message": msg, "finish_reason": "stop"}],
                "usage": {"prompt_tokens": len(system + user) // 4, "completion_tokens": len(content) // 4,
                          "total_tokens": (len(system + user) + len(content)) // 4}})
    return H


class FakeLLMServer:
    """In-process server on a background thread. Use as a context manager or start()/stop()."""

    def __init__(self, port: int = 0, faults: dict | None = None, seed: int = 7, host: str = "127.0.0.1"):
        self.state = State(faults, seed)
        self.httpd = ThreadingHTTPServer((host, port), make_handler(self.state))
        self.httpd.daemon_threads = True
        self.port = self.httpd.server_address[1]
        self.base_url = f"http://{host}:{self.port}/v1"
        self.thread: threading.Thread | None = None

    def start(self) -> "FakeLLMServer":
        self.thread = threading.Thread(target=self.httpd.serve_forever, daemon=True)
        self.thread.start()
        return self

    def stop(self) -> None:
        self.httpd.shutdown()
        self.httpd.server_close()

    def set_faults(self, reset: bool = True, **faults) -> None:
        with self.state.lock:
            if reset:
                self.state.faults = {}
            if "seed" in faults:
                self.state.rng = random.Random(int(faults.pop("seed")))
            self.state.faults.update(faults)

    def stats(self) -> dict:
        return self.state.stats()

    def __enter__(self):
        return self.start()

    def __exit__(self, *a):
        self.stop()


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description="Fake OpenAI-compatible LLM server for intelkb stress tests")
    ap.add_argument("--port", type=int, default=8799)
    ap.add_argument("--host", default="127.0.0.1")
    ap.add_argument("--faults", default="{}", help="JSON object of fault settings")
    ap.add_argument("--seed", type=int, default=7)
    a = ap.parse_args(argv)
    srv = FakeLLMServer(a.port, json.loads(a.faults), a.seed, a.host)
    print(f"fake LLM on {srv.base_url}  faults={a.faults}", flush=True)
    try:
        srv.httpd.serve_forever()
    except KeyboardInterrupt:
        pass
    return 0


if __name__ == "__main__":
    sys.exit(main())

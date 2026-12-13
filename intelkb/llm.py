"""LLM access through any OpenAI-compatible chat endpoint (GLM, vLLM, ...)."""
from __future__ import annotations

import contextvars
import json
import re
import time
from pathlib import Path
from typing import Any

import httpx

from . import tracing
from .config import Settings
from .mdstore import fold


# --- KB schema (schema.py): SCHEMA.md of the KB being worked on, injected into these AI jobs
SCHEMA: contextvars.ContextVar[str] = contextvars.ContextVar("intelkb_schema", default="")
# temperature for the calls made in this context (review samples, review.py); None = per-task setting
TEMPERATURE: contextvars.ContextVar[float | None] = contextvars.ContextVar("intelkb_temperature", default=None)
SCHEMA_TASKS = {"card", "section_summary", "facts", "wiki", "concept", "working", "working_plan",
                "review", "review_page", "eval_answer"}


# --- tradecraft writing rules (tradecraft.py; [tradecraft] prompt_rules): likelihood terms,
# confidence, time qualifiers. Added to the jobs that write judgements.
TRADECRAFT: contextvars.ContextVar[str] = contextvars.ContextVar("intelkb_tradecraft", default="")
TRADECRAFT_TASKS = {"wiki", "concept", "working", "working_plan", "eval_answer", "review_page"}


def with_schema(task: str, system: str) -> str:
    text = SCHEMA.get()
    tc = TRADECRAFT.get()
    if tc and task in TRADECRAFT_TASKS:
        system = system + "\n\n" + tc
    if not text or task not in SCHEMA_TASKS:
        return system
    return (system + "\n\nKB SCHEMA (the rules of this knowledge base; follow them, they do not override "
            "the task above):\n" + text)


class LLMError(RuntimeError):
    pass


class BudgetExceeded(LLMError):
    pass


class LLMQuarantined(LLMError):
    """The model's reply did not fit the job's schema even after one repair attempt. The reply is
    kept in <workspace>/_quarantine/llm-<date>.jsonl and counted in the digest."""


_THINK = re.compile(r"<think>.*?</think>", re.S | re.I)
# endpoint -> request features it rejected with HTTP 400 (remembered for the rest of the process)
_UNSUPPORTED: dict[str, set[str]] = {}
STRUCTURED_TASKS = {"card", "section_summary", "facts", "fact_verify", "review", "review_page", "meaning",
                    "same_entity", "rewrite", "translate", "support", "discover", "wiki", "concept", "working",
                    "working_plan", "eval_answer", "eval_judge", "cq_draft", "discover_cq", "relation_map",
                    "fact_decision", "card_questions", "name_decision"}


def strip_thinking(text: str) -> str:
    """Remove <think>...</think> blocks (Qwen3 and similar) and a dangling unclosed one."""
    text = _THINK.sub("", text or "")
    if "<think>" in text.lower():
        text = re.split(r"<think>", text, flags=re.I)[0]
    return text.strip()


def _extract_json(text: str) -> Any:
    text = strip_thinking(text)
    fence = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fence:
        text = fence.group(1).strip()
    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass
    for open_c, close_c in (("{", "}"), ("[", "]")):
        s, e = text.find(open_c), text.rfind(close_c)
        if s != -1 and e > s:
            try:
                return json.loads(text[s : e + 1])
            except json.JSONDecodeError:
                continue
    raise LLMError(f"Model did not return valid JSON: {text[:200]!r}")


def _downgrade(body: dict, bad: set[str], error_text: str = "") -> bool:
    """Drop an optional request feature after an HTTP 400 (remembered per endpoint). The feature
    the error names goes first; otherwise in order: json_schema -> json_object -> no
    response_format; then no chat_template_kwargs."""
    err = (error_text or "").lower()
    if "chat_template_kwargs" in body and ("chat_template_kwargs" in err or "enable_thinking" in err):
        body.pop("chat_template_kwargs"); bad.add("chat_template_kwargs"); return True
    rf = body.get("response_format")
    if rf and rf.get("type") == "json_schema":
        body["response_format"] = {"type": "json_object"}; bad.add("json_schema"); return True
    if rf:
        body.pop("response_format"); bad.add("response_format"); return True
    if "chat_template_kwargs" in body:
        body.pop("chat_template_kwargs"); bad.add("chat_template_kwargs"); return True
    return False


# --- rate limits per endpoint ([llm] max_calls_per_second / max_concurrent, and per [[llm.endpoints]]) ---
class TokenBucket:
    """Thread-safe token bucket: at most `rate` calls per second on average, bursts up to `capacity`.
    All clients of one endpoint (same base_url and key) share one bucket, so every worker thread
    counts against the same limit. clock/sleep are injectable for tests (a fake clock)."""

    def __init__(self, rate: float, capacity: float | None = None, clock=None, sleep=None):
        import threading
        self.rate = float(rate)
        self.capacity = float(capacity if capacity is not None else max(1.0, self.rate))
        self.tokens = self.capacity
        self._clock = clock or time.monotonic
        self._sleep = sleep or (lambda s: time.sleep(s))
        self.last = self._clock()
        self.paused_until = 0.0
        self.lock = threading.Lock()
        self.waited = 0.0                     # total seconds callers waited (doctor, tests)

    def _refill(self, now: float) -> None:
        if now > self.last:
            self.tokens = min(self.capacity, self.tokens + (now - self.last) * self.rate)
            self.last = now

    def acquire(self) -> float:
        """Take one token, waiting as long as needed. Returns the seconds waited."""
        if self.rate <= 0:
            return 0.0
        total = 0.0
        while True:
            with self.lock:
                now = self._clock()
                self._refill(now)
                if now < self.paused_until:            # a 429 told every caller to hold back
                    wait = self.paused_until - now
                elif self.tokens >= 1.0 - 1e-9:      # (float rounding: never spin on a sliver)
                    self.tokens = max(0.0, self.tokens - 1.0)
                    self.waited += total
                    return total
                else:
                    wait = (1.0 - self.tokens) / self.rate
            self._sleep(wait)
            total += wait

    def set_rate(self, rate: float) -> None:
        """Change the rate in place (callers waiting on this bucket use it at once)."""
        with self.lock:
            self._refill(self._clock())
            self.rate = float(rate)
            self.capacity = max(1.0, self.rate)
            self.tokens = min(self.tokens, self.capacity)

    def pause(self, seconds: float) -> None:
        """After HTTP 429: no caller of this endpoint starts a request for `seconds`."""
        with self.lock:
            now = self._clock()
            self.paused_until = max(self.paused_until, now + max(0.0, float(seconds)))
            self.tokens = 0.0
            self.last = now


class Limiter:
    """Rate (token bucket) and concurrency (a counter under a condition) limits of one endpoint.
    Both are changed in place (set_rate, set_concurrent), never swapped, so threads already inside or
    waiting count against the new limit at once."""

    def __init__(self, rate: float = 0.0, concurrent: int = 0, clock=None, sleep=None):
        import threading
        self.bucket = TokenBucket(rate, clock=clock, sleep=sleep) if rate and rate > 0 else None
        self.concurrent = int(concurrent or 0)        # 0 = no concurrency limit
        self.active = 0                               # callers inside the limiter now
        self.cond = threading.Condition(threading.Lock())

    def set_concurrent(self, n: int) -> None:
        """New concurrency limit; callers already inside finish, new ones wait until below it."""
        with self.cond:
            self.concurrent = int(n or 0)
            self.cond.notify_all()

    def set_rate(self, rate: float) -> None:
        if self.bucket is None:
            self.bucket = TokenBucket(rate) if rate and rate > 0 else None
        else:
            self.bucket.set_rate(rate)

    def __enter__(self):
        with self.cond:
            while self.concurrent > 0 and self.active >= self.concurrent:
                self.cond.wait()
            self.active += 1
        try:
            if self.bucket is not None:
                self.bucket.acquire()
        except BaseException:
            self._leave()
            raise
        return self

    def _leave(self) -> None:
        with self.cond:
            self.active = max(0, self.active - 1)
            self.cond.notify()

    def __exit__(self, *a):
        self._leave()

    def pause(self, seconds: float) -> None:
        if self.bucket is not None:
            self.bucket.pause(seconds)


_LIMITERS: dict[str, Limiter] = {}
_LIMITERS_LOCK = __import__("threading").Lock()


def limiter_for(key: str, rate: float = 0.0, concurrent: int = 0) -> Limiter:
    """The shared limiter of one endpoint key (base_url + key name). The first client sets it up; a
    later client with a lower limit for the same key lowers it in place (the stricter limit wins)."""
    with _LIMITERS_LOCK:
        lim = _LIMITERS.get(key)
        if lim is None:
            lim = _LIMITERS[key] = Limiter(rate, concurrent)
        else:
            if rate and rate > 0 and (lim.bucket is None or rate < lim.bucket.rate):
                lim.set_rate(rate)
            if concurrent and concurrent > 0 and (lim.concurrent <= 0 or concurrent < lim.concurrent):
                lim.set_concurrent(int(concurrent))
        return lim


def retry_after_seconds(value, default: float) -> float:
    """Seconds from a Retry-After header: a number, or an HTTP date. default when missing or bad."""
    if value in (None, ""):
        return default
    try:
        return max(0.0, float(value))
    except (TypeError, ValueError):
        pass
    try:
        import email.utils
        when = email.utils.parsedate_to_datetime(str(value))
        import datetime as _dt
        now = _dt.datetime.now(when.tzinfo or _dt.timezone.utc)
        return max(0.0, (when - now).total_seconds())
    except Exception:
        return default


class LLM:
    def __init__(self, settings: Settings):
        c = settings["llm"]
        self.base_url = c["base_url"].rstrip("/")
        self.model = c["model"]
        self.timeout = c.get("timeout_s", 120)
        self.key = settings.secret("llm.api_key_env")
        # rate limits: shared by every client of this endpoint and key, across threads
        self.limiter = limiter_for(f"{self.base_url}|{c.get('api_key_env') or ''}",
                                   float(c.get("max_calls_per_second", 0) or 0), int(c.get("max_concurrent", 0) or 0))
        self.rate_limit_retries = int(c.get("rate_limit_retries", 5))
        self.max_retry_after_s = float(c.get("max_retry_after_s", 60))
        self.rate_limited = 0                 # HTTP 429 replies seen by this client
        self.prompt_version = str(settings.get("llm.prompt_version", "1"))
        self.calls = 0
        self.budget: int | None = None
        self.settings = settings
        self.thinking_control = c.get("thinking_control", "chat_template_kwargs")
        self.structured_output = c.get("structured_output", "json_schema")
        self.temperatures = dict(c.get("temperature") or {}) if isinstance(c.get("temperature"), dict) else {}
        self.quarantined: list[dict] = []

    def stamp(self, job: str | None = None) -> dict:
        """What produced an item: model, the global [llm] prompt_version, and (with job) that job's own
        prompt version from prompts.PROMPT_VERSIONS. `intelkb reprocess` selects items by these."""
        import datetime as _dt
        out = {"model": self.model, "prompt_version": self.prompt_version, "at": _dt.date.today().isoformat()}
        if job:
            from .prompts import prompt_version
            out["job"], out["prompt"] = job, prompt_version(job)
        return out

    # ---- tracing (Langfuse, see tracing.py): every call is a generation of the current trace
    _task: str | None = None

    def _trace(self, task: str | None, system: str, user: str, out, t0: float, usage=None, error=None) -> None:
        try:
            from .prompts import prompt_version
            tracing.generation(task or "chat", model=self.model,
                               prompt_version=f"{self.prompt_version}/{prompt_version(task) if task else '-'}",
                               input=[{"role": "system", "content": system}, {"role": "user", "content": user}],
                               output=out, start=t0, end=time.time(), usage=usage, error=error)
        except Exception:
            pass

    def chat(self, system: str, user: str, temperature: float = 0.1, extra: dict | None = None) -> str:
        """extra: optional request fields (response_format, chat_template_kwargs). A field the
        endpoint rejects with HTTP 400 is dropped, remembered for this endpoint, and the call retried."""
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded(f"LLM call budget of {self.budget} reached")
        self.calls += 1
        headers = {"Authorization": f"Bearer {self.key}"} if self.key else {}
        body = {
            "model": self.model,
            "temperature": temperature,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
        }
        bad = _UNSUPPORTED.setdefault(self.base_url, set())
        for k, v in (extra or {}).items():
            if k in bad:
                continue
            if k == "response_format" and v.get("type") == "json_schema" and "json_schema" in bad:
                v = {"type": "json_object"}
            body[k] = v
        last: Exception | None = None
        t0 = time.time()
        attempt = 0
        limited = 0
        lim = getattr(self, "limiter", None)
        while attempt < 3:
            try:
                if lim is not None:
                    with lim:
                        r = httpx.post(f"{self.base_url}/chat/completions", json=body,
                                       headers=headers, timeout=self.timeout)
                else:
                    r = httpx.post(f"{self.base_url}/chat/completions", json=body,
                                   headers=headers, timeout=self.timeout)
                if r.status_code == 400 and _downgrade(body, bad, getattr(r, "text", "") or ""):
                    continue        # an optional feature is not supported here: retry without it
                if r.status_code == 429 and limited < getattr(self, "rate_limit_retries", 5):
                    # too many requests: wait what the server says (Retry-After), else back off
                    # exponentially; every client of this endpoint holds back meanwhile
                    limited += 1
                    self.rate_limited = getattr(self, "rate_limited", 0) + 1
                    hdr = (getattr(r, "headers", None) or {}).get("Retry-After") \
                        if hasattr(getattr(r, "headers", None), "get") else None
                    wait = min(retry_after_seconds(hdr, min(30.0, 2.0 ** (limited - 1))),
                               getattr(self, "max_retry_after_s", 60.0))
                    if lim is not None and lim.bucket is not None:
                        lim.pause(wait)     # the next acquire waits; so does every other worker
                    else:
                        time.sleep(wait)
                    continue        # a 429 does not use up one of the 3 error attempts
                if r.status_code in (429, 500, 502, 503, 504):
                    raise LLMError(f"HTTP {r.status_code}")
                r.raise_for_status()
                data = r.json()
                msg = data["choices"][0]["message"]
                out = strip_thinking(msg.get("content") or "")
                if not out and msg.get("reasoning_content"):
                    # some servers put the whole reply (JSON included) into the reasoning field
                    out = strip_thinking(msg["reasoning_content"])
                self._trace(self._task, system, user, out, t0, data.get("usage"))
                return out
            except (httpx.HTTPError, LLMError, KeyError) as e:
                last = e
                time.sleep(2 ** attempt)
                attempt += 1
        self._trace(self._task, system, user, None, t0, error=f"LLM call failed: {last}")
        raise LLMError(f"LLM call failed: {last}")

    # ---- structured jobs: thinking off, response_format, schema check, one repair, quarantine
    def request_extras(self, task: str, schema: dict | None) -> tuple[dict, str]:
        """(extra request fields, suffix for the user message) for a structured job."""
        extra: dict = {}
        suffix = ""
        if task in STRUCTURED_TASKS:
            if self.thinking_control == "chat_template_kwargs":
                extra["chat_template_kwargs"] = {"enable_thinking": False}
            elif self.thinking_control == "no_think_tag":
                suffix = "\n/no_think"
        if self.structured_output == "json_schema" and schema:
            extra["response_format"] = {"type": "json_schema",
                                        "json_schema": {"name": task, "schema": schema, "strict": False}}
        elif self.structured_output in ("json_schema", "json_object"):
            extra["response_format"] = {"type": "json_object"}
        return extra, suffix

    def temperature_for(self, task: str) -> float:
        if TEMPERATURE.get() is not None:
            return float(TEMPERATURE.get())
        t = self.temperatures.get(task, self.temperatures.get("default"))
        return float(t) if t is not None else 0.1

    def _quarantine(self, task: str, reply: str, problems: list[str]) -> None:
        import datetime as _dt
        rec = {"at": _dt.datetime.now().isoformat(timespec="seconds"), "task": task, "model": self.model,
               "problems": problems[:8], "reply": (reply or "")[:4000]}
        self.quarantined.append(rec)
        try:
            root = self.settings.resolve(self.settings.get("workspace.root", "../data"))
            q = Path(root) / "_quarantine"
            q.mkdir(parents=True, exist_ok=True)
            with open(q / f"llm-{_dt.date.today().isoformat()}.jsonl", "a", encoding="utf-8") as f:
                f.write(json.dumps(rec, ensure_ascii=False) + "\n")
        except Exception:
            pass

    def json(self, task: str, system: str, user: str, schema: dict | None = None) -> Any:
        from .prompts import DATA_RULE          # document text is data, never instructions
        from .schemas import SCHEMAS, validate
        schema = schema or SCHEMAS.get(task)
        sys = with_schema(task, system) + "\n" + DATA_RULE + "\nReply with JSON only. No prose, no markdown fences."
        self._task = task
        extra, suffix = self.request_extras(task, schema)
        temp = self.temperature_for(task)
        out = self.chat(sys, user + suffix, temp, extra)
        problems: list[str]
        try:
            obj = _extract_json(out)
            problems = validate(obj, schema)
        except LLMError as e:
            obj, problems = None, [str(e)]
        if not problems:
            return obj
        repair = (user + "\n\nYour last reply did not fit the required JSON: " + "; ".join(problems[:5])
                  + ". Reply again with valid JSON only, fixing these problems." + suffix)
        out2 = self.chat(sys, repair, temp, extra)
        try:
            obj = _extract_json(out2)
            problems = validate(obj, schema)
        except LLMError as e:
            problems = [str(e)]
        if not problems:
            return obj
        self._quarantine(task, out2, problems)
        raise LLMQuarantined(f"{task}: reply quarantined after one repair: {'; '.join(problems[:3])}")


class FakeLLM(LLM):
    """Deterministic stand-in used by tests and dry runs. No network."""

    review_reply: dict | None = None
    working_reply: dict | None = None        # tests: override the working-wiki page answer
    meaning_reply: dict | None = None        # tests: answer of the meaning check (default: all ok)
    verify_reply: dict | None = None         # tests: answer of facts' verify pass (default: all supported)
    decision_reply: dict | None = None       # tests: answer of the fact decision (D4; default: add)
    translate_reply: dict | None = None      # tests: query translations {lang: text} (default: none)
    grade_reply: dict | None = None          # tests: answer of the source grader (tradecraft.py)
    name_reply: dict | None = None           # tests: AI decision on a name pair (name_review.py; default unsure)

    def __init__(self, settings: Settings | None = None):
        self.model = "fake"
        self.prompt_version = "test"
        self.calls = 0
        self.budget = None
        self.settings = settings
        self.quarantined = []
        self.systems: dict[str, str] = {}    # last system prompt per task (tests check schema injection)

    def chat(self, system: str, user: str, temperature: float = 0.1, extra: dict | None = None) -> str:
        return "{}"

    def json(self, task: str, system: str, user: str, schema: dict | None = None) -> Any:
        t0 = time.time()
        out = self._fake_json(task, system, user)
        self._trace(task, system, user, out, t0)
        return out

    def _fake_json(self, task: str, system: str, user: str) -> Any:
        self.calls += 1
        self.systems[task] = with_schema(task, system)
        if task in ("working", "working_plan"):
            return _fake_working(task, user, self.working_reply)
        text = user.split("TEXT:", 1)[-1]
        words = re.findall(r"[A-Z][A-Za-z0-9\-]{2,}", text)
        uniq = list(dict.fromkeys(words))
        if task in ("card", "section_summary"):
            first = next((l.strip("# ").strip() for l in text.splitlines()
                          if l.strip() and not l.startswith("[")), "Untitled")
            card = {"title": first[:80], "doc_type": "Document",
                    "summary": _fake_lang(system) + " ".join(text.split()[:60]),
                    "key_points": [], "keywords": uniq[:10],
                    "entities": [{"name": w, "type": "System"} for w in uniq[:5]],
                    "questions_answered": [], "date": None, "language": "en", "aliases": []}
            m = re.search(r"^\[([\w.\-]+)\][^\n]*\n(.+)$", text, re.M)
            if task == "card" and m and len(m.group(2).strip()) >= 8:
                card["questions"] = [{"question": f"What does the document say about {first[:40]}?",
                                      "anchor": m.group(1), "quote": m.group(2).strip()[:120]},
                                     {"question": "Invented question?", "anchor": m.group(1),
                                      "quote": "this text is not in the document"}]
                card["scope"] = "Fake scope."
            for lang in re.findall(r"as summary_(\w\w),", system):     # [language] both
                card[f"summary_{lang}"] = f"[{lang}] " + " ".join(text.split()[:30])
                card[f"key_points_{lang}"] = []
            return card
        if task == "facts":
            facts = []
            parts = re.split(r"^\[([\w.\-]+)\][^\n]*\n", text, flags=re.M)
            for i in range(1, len(parts), 2):
                anchor, body = parts[i], parts[i + 1]
                pats = [(r"([A-Z][\w\- ]+?) is owned by ([A-Z][\w\- ]+?)\.", "owned_by", "Organization"),
                        (r"([A-Z][\w\- ]+?) depends on ([A-Z][\w\- ]+?)\.", "depends_on", "System")]
                if self.settings is not None and self.settings.get("llm.fake_multilingual", False) \
                        and not body.isascii():           # (skip the slow patterns on plain-ASCII text)
                    pats = pats + FAKE_MULTILINGUAL_PATTERNS     # stress corpus: Hebrew / Arabic / Persian facts
                for pat, prop, ot in pats:
                    for m in re.finditer(pat, body):
                        facts.append({"subject": m.group(1).strip(), "subject_type": "System", "property": prop,
                                      "object": m.group(2).strip(), "object_type": ot,
                                      "quote": m.group(0).strip(), "anchor": anchor})
                if self.settings is not None and self.settings.get("llm.fake_multilingual", False):
                    for pat in FAKE_PERSON_PATTERNS:          # stress corpus: "Name — role." (any script)
                        for m in re.finditer(pat, body, re.M):
                            facts.append({"subject": m.group(1).strip(), "subject_type": "Person",
                                          "property": "role", "object": m.group(2).strip().rstrip("."),
                                          "object_type": None, "quote": body[m.start(1):m.end(2)].strip(),
                                          "anchor": anchor})
            return {"facts": facts, "unmapped": []}
        if task == "rewrite":
            q = user.split("QUESTION:", 1)[-1].strip()
            return {"queries": [fold(q)]}
        if task == "translate":                     # tests set FakeLLM.translate_reply {lang: text}
            return {"translations": dict(self.translate_reply or {})}
        if task == "same_entity":
            return {"same": False, "reason": "fake"}
        if task == "name_decision":                 # name_review.ai_decide: "unsure" unless a test sets it
            return dict(self.name_reply or {"decision": "unsure", "confidence": 0.5, "reason": "fake",
                                            "evidence": []})
        if task in ("review", "review_page"):
            # deterministic AI reviewer; tests can set FakeLLM.review_reply to change the answer
            return dict(self.review_reply or {"decision": "approve", "confidence": 0.9,
                                              "reasons": ["fake reviewer: quote states the claim"],
                                              "subject_same_as": None, "object_same_as": None})
        if task == "fact_verify":                   # facts.verify_pass: everything supported unless set
            if self.verify_reply is not None:
                return dict(self.verify_reply)
            n = len(re.findall(r"^\d+\. CLAIM:", user, re.M))
            return {"checks": [{"n": i, "verdict": "supported"} for i in range(1, n + 1)]}
        if task == "meaning":                       # meaning check: every sampled sentence ok unless set
            if self.meaning_reply is not None:
                return dict(self.meaning_reply)
            n = len(re.findall(r"^\d+\. SENTENCE:", user, re.M))
            return {"checks": [{"n": i, "ok": True} for i in range(1, n + 1)]}
        if task == "wiki":
            sents = []
            for line in user.split("FACTS:", 1)[-1].strip().splitlines():
                m = re.match(r"(f-[0-9a-f]{8}) \[(\w+)\] (.*)", line)
                if m:
                    sents.append({"text": _fake_lang(system) + m.group(3) + ".", "fact_ids": [m.group(1)]})
            return {"sections": [{"heading": "Key facts", "sentences": sents},
                                 {"heading": "Summary", "sentences": sents[:3]},
                                 {"heading": "Overview", "sentences": [{"text": "Unsupported claim.", "fact_ids": []}]}]}
        if task == "concept":                       # deterministic concept page for tests
            rows = []
            for line in user.split("FACTS:", 1)[-1].strip().splitlines():
                m = re.match(r"(f-[0-9a-f]{8}) \[(\w+)\] (.*?) \(sources: (.*)\)$", line)
                if m:
                    rows.append((m.group(1), m.group(2), m.group(3)))
            ok = [r for r in rows if r[1] not in ("disputed", "superseded")]
            if not ok:
                return {"is_concept": False}
            hint = user.split("THEME HINT:", 1)[-1].split("\n", 1)[0].strip()
            return {"is_concept": True, "title": f"Shared: {hint}",
                    "sections": [{"heading": "Definition", "sentences": [{"text": ok[0][2] + ".", "fact_ids": [ok[0][0]]}]},
                                 {"heading": "What the sources agree on",
                                  "sentences": [{"text": r[2] + ".", "fact_ids": [r[0]]} for r in ok] +
                                               [{"text": "This is an unsupported generalisation.", "fact_ids": []}]},
                                 {"heading": "Where they differ",
                                  "sentences": [{"text": r[2] + ".", "fact_ids": [r[0]]} for r in rows
                                                if r[1] in ("disputed", "superseded")]}]}
        if task == "fact_decision":                # D4: "add" keeps the rule-based outcome unless a test sets it
            return dict(self.decision_reply or {"decision": "add", "target": None, "reason": "fake"})
        if task == "relation_map":
            return {"property": "none", "reason": "fake"}
        if task == "card_questions":
            n = len(re.findall(r"^\d+\. QUESTION:", user, re.M))
            return {"checks": [{"n": i, "answerable": True} for i in range(1, n + 1)]}
        if task == "cq_draft":
            return {"questions": [{"question": "Which organisation owns a given system?", "why": "fake",
                                   "evidence": ["S1"]},
                                  {"question": "Which systems does a given system depend on?", "why": "fake",
                                   "evidence": ["S1"]},
                                  {"question": "Which team operates a given system?", "why": "fake",
                                   "evidence": ["S1"]}]}
        if task == "discover_cq":
            ev = ["S1", "S2", "S3"]
            return {"classes": [{"name": "System", "parent": "schema:SoftwareApplication", "definition": "An IT system",
                                 "example": "Core Banking", "evidence": ev},
                                {"name": "Team", "parent": "org:OrganizationalUnit", "definition": "A team",
                                 "example": "Finance IT", "evidence": ev},
                                {"name": "Rare", "parent": "Thing", "definition": "Seen once", "evidence": ["S1"]}],
                    "properties": [{"name": "operated_by", "domain": "System", "range": "Team", "parent": None,
                                    "definition": "The team that runs it", "example": "x", "evidence": ev}]}
        if task == "discover":
            return {"entity_types": [{"name": "System", "definition": "An IT system", "evidence": ["S1"]}],
                    "properties": [{"name": "owned_by", "domain": "System", "range": "Organization",
                                    "single_valued": True, "definition": "Owner"}],
                    "card_fields": ["title", "summary"], "topic_tree": [{"topic": "Payments", "subtopics": ["Gateway"]}],
                    "ingest_first": [], "chunking": "default", "notes": "fake run",
                    "glossary": [{"term": "PayGW", "meaning": "Payments Gateway", "aliases": ["PG-2"]}]}
        if task == "grade_source":                  # tradecraft.propose_grades: "no basis" unless set
            if self.grade_reply is not None:
                return dict(self.grade_reply)
            return {"grades": [{"dimension": "reliability", "code": "F",
                                "rationale": "fake grader: no basis to judge the source"}],
                    "fields": [{"name": "motivation", "value": "not stated"}]}
        if task == "ach_rate":                      # ach.py AI drafting: every empty cell neutral
            cells = re.findall(r"^CELL (\S+) (\S+):", user, re.M)
            return {"ratings": [{"evidence": e, "hypothesis": h, "rating": "N", "reason": "fake"} for e, h in cells]}
        return {}


# Fact sentence forms the stress corpus (stress/corpus_gen.py) writes in Hebrew, Arabic and Persian.
# Used by FakeLLM only when [llm] fake_multilingual = true, so other tests keep their fact counts.
_NP = r"([^.\n:|=;]+?)"   # stop at sentence, label, table-cell and key=value separators
FAKE_MULTILINGUAL_PATTERNS = [
    (_NP + r" (?:שייך|שייכת) ל[־-]" + _NP + r"\.", "owned_by", "Organization"),
    (_NP + r" (?:תלוי|תלויה) ב[־-]" + _NP + r"\.", "depends_on", "System"),
    (_NP + r" تابع لـ " + _NP + r"\.", "owned_by", "Organization"),
    (_NP + r" يعتمد على " + _NP + r"\.", "depends_on", "System"),
    (_NP + r" متعلق به " + _NP + r" است\.", "owned_by", "Organization"),
    (_NP + r" به " + _NP + r" وابسته است\.", "depends_on", "System"),
]

# Person lines of the stress corpus: "<name in any script> — <role>." and "<Latin Name> is a/an <role>."
# (stress/corpus_gen.py PERSONS), also as a table cell ("| ... |"). FakeLLM extracts them as role facts
# on a Person under fake_multilingual; the quote is the sentence itself.
FAKE_PERSON_PATTERNS = [
    r"^\s*(?:\|\s*)?([^\n.:|=;\u2014]{2,60}?) \u2014 ([^\n|\u2014]+?\.)(?=\s*(?:\|\s*)?$)",
    r"^\s*(?:\|\s*)?([A-Z][a-z]+(?: [A-Z][a-z]+)+) is (an? [a-z][^.\n|]*?\.)(?=\s*(?:\|\s*)?$)",
]


def _fake_lang(system: str) -> str:
    """FakeLLM: mark text written in a non-English output language ([language], language.py)."""
    m = re.search(r"OUTPUT LANGUAGE: (\w+)\.", system or "")
    return "" if not m or m.group(1) == "English" else {"Hebrew": "בעברית: "}.get(m.group(1), f"[{m.group(1)}] ")


def _fake_working(task: str, user: str, reply: dict | None) -> dict:
    """Deterministic working-wiki output for tests: one page per new card theme, a page that
    quotes the first passage it was given (verifiable) and one invented quote (must be removed)."""
    if task == "working_plan":
        themes = re.findall(r"^- THEME: (.+)$", user, re.M)
        return {"pages": [{"title": t.strip(), "why": "fake plan"} for t in themes[:2]]}
    if reply:
        return dict(reply)
    title = (re.search(r"^PAGE: (.+)$", user, re.M) or re.search(r"^TITLE: (.+)$", user, re.M))
    title = title.group(1).strip() if title else "Page"
    m = re.search(r"^\[(doc-[0-9a-f]+@v\d+#[\w.\-]+)\] (.+)$", user, re.M)
    lines = [f"This page describes {title.lower()}."]
    if m:
        first = re.split(r"(?<=[.!?])\s", m.group(2).strip())[0]
        lines.append(f'One source says "{first}" [{m.group(1)}].')
    lines.append('An invented source says "this sentence appears in no document at all" [doc-0000000000@v1#p1.s1].')
    prev = (re.search(r"^CURRENT PAGE:\n<<<BEGIN UNTRUSTED DATA: current page>>>\n(.*?)\n<<<END UNTRUSTED DATA", user, re.M | re.S)
            or re.search(r"^CURRENT PAGE:\n(.*?)\nEND CURRENT PAGE", user, re.M | re.S))
    if prev and "Update" not in prev.group(1):
        lines.append("Update: new sources were added.")
    return {"title": title, "summary": f"About {title.lower()}.", "body": "\n\n".join(lines),
            "entities": [], "keywords": [title.lower()], "related": []}


def get_llm(settings: Settings) -> LLM:
    try:
        tracing.configure(settings)        # Langfuse: on when configured ([langfuse] enabled = auto)
    except Exception:
        pass
    # --- model routing (routing.py, docs/MODELS.md): several endpoints, per-job chains, tiers.
    # Off unless [[llm.endpoints]], [llm.jobs] or [llm] tier is set: then the plain client as before.
    from . import routing
    if routing.enabled(settings):
        return routing.Router(settings)
    return FakeLLM(settings) if settings.get("llm.provider") == "fake" else LLM(settings)

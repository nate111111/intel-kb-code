"""Model routing: several endpoints, one chain per AI job, tier presets (docs/MODELS.md).

Settings ([llm] in settings.toml):

    [llm]
    tier = "small"                      # "" | tiny | small | medium | glm-flash   (TIERS below)

    [[llm.endpoints]]                   # any number; the plain [llm] base_url/model is endpoint "main"
    name = "small"
    base_url = "http://qwen.internal/v1"
    model = "qwen3-8b"
    api_key_env = "INTELKB_SMALL_KEY"
    json_schema = true                  # capabilities: constrained decoding supported
    thinking = true                     # model has a thinking mode that structured jobs switch off
    context_tokens = 32768
    max_output = 4096
    vision = false

    [llm.jobs]                          # job -> chain, tried left to right
    default = ["api:main"]
    review = ["api:main", "agents"]
    judge = ["agents", "api:main"]

Chain items:
  api:<name>  call that endpoint. It is skipped when the prompt does not fit its context_tokens; on a
              failed call (network, HTTP, a quarantined reply) the next item is tried.
  agents      the agent work queue (agentjobs.py): the job is written to data/<kb>/jobs/ and the
              pipeline goes on (JobDeferred); a later run picks up the result an agent submitted.
              Jobs that wait longer than [agent_jobs] max_wait_hours fall through to the next item.
              Interactive jobs (query_rewrite, query_translate) never wait for agents.
  off         the job is not run (JobOff): callers treat it like a failed call (cards/facts: the
              file is retried next run; review: the item goes to a person; rewrite: no rewrites).

Without [[llm.endpoints]], [llm.jobs] or a tier, nothing here is used: get_llm returns the plain
single-endpoint client exactly as before.
"""
from __future__ import annotations

import hashlib
import json
from dataclasses import dataclass, field
from typing import Any

from .config import Settings
from .llm import (LLM, BudgetExceeded, FakeLLM, LLMError, LLMQuarantined, with_schema)


class JobDeferred(BudgetExceeded):
    """The job went to the agent work queue; its result arrives in a later run. Subclass of
    BudgetExceeded so every place that already stops cleanly on a budget stop also stops here
    (the item is retried later, never decided without its result)."""

    def __init__(self, job: str, job_id: str):
        super().__init__(f"{job}: waiting for an agent (job {job_id})")
        self.job, self.job_id = job, job_id


class JobOff(LLMError):
    """The job's chain ends in "off" (or every route failed or was skipped)."""


# ---- job names ---------------------------------------------------------------------------------
# internal task name (llm.json(task, ...)) -> job name used in [llm.jobs]
TASK_JOB = {"section_summary": "card", "rewrite": "query_rewrite", "translate": "query_translate",
            "support": "review", "eval_judge": "judge", "working_plan": "working",
            "same_entity": "same_entity", "card_questions": "card_question_check"}
JOBS = ["card", "facts", "fact_verify", "fact_decision", "same_entity", "review", "review_page", "meaning",
        "wiki", "concept", "working", "query_rewrite", "query_translate", "doc_summary", "judge",
        "eval_answer", "discover", "card_question_check", "review_second", "review_sample", "name_decision",
        "grade_source", "ach_rate"]
# review_sample: review samples 2..k (E2), only when [llm.jobs] review_sample is set (else they follow "review")
INTERACTIVE = {"query_rewrite", "query_translate"}      # a person/agent waits: never "agents"


def job_for(task: str) -> str:
    return TASK_JOB.get(task, task)


# ---- tiers -------------------------------------------------------------------------------------
# A tier is a bundle of settings for one size of model, applied on top of the defaults and BELOW
# settings.toml (like [kb_profile]), so any value you set yourself still wins. "" = no tier.
TIERS: dict[str, dict] = {
    # ~1-4B models: tiny chunks, no long pages; writing jobs go to agents, review stays human.
    "tiny": {
        "llm": {"max_input_chars": 12000, "context_tokens": 8192,
                "jobs": {"default": ["api:main"], "wiki": ["agents", "off"], "concept": ["agents", "off"],
                         "working": ["off"], "review": ["agents", "off"], "review_page": ["agents", "off"],
                         "meaning": ["agents", "off"], "judge": ["agents", "off"],
                         "eval_answer": ["agents", "off"], "discover": ["off"], "query_rewrite": ["off"]}},
        "facts": {"chunk_tokens": 700, "verify_pass": True},
        "ingest": {"section_card_threshold_chars": 8000},
        "review": {"self_consistency_k": 1},
        "search": {"multi_query": 0},
    },
    # ~7-14B (Qwen3-8B class): small chunks, verify pass on, k=3 review samples; judging to agents.
    "small": {
        "llm": {"max_input_chars": 24000, "context_tokens": 32768,
                "jobs": {"default": ["api:main"], "judge": ["agents", "api:main"],
                         "concept": ["api:main", "agents"], "review_page": ["api:main", "agents"]}},
        "facts": {"chunk_tokens": 1000, "verify_pass": True},
        "ingest": {"section_card_threshold_chars": 20000},
        "review": {"self_consistency_k": 3},
    },
    # ~30B-class (one tier below GLM 5.3 Flash): defaults close to the shipped settings.
    "medium": {
        "llm": {"max_input_chars": 40000, "context_tokens": 65536,
                "jobs": {"default": ["api:main"], "judge": ["agents", "api:main"]}},
        "facts": {"chunk_tokens": 1500, "verify_pass": True},
        "ingest": {"section_card_threshold_chars": 30000},
        "review": {"self_consistency_k": 3},
    },
    # GLM 5.3 Flash or better: larger chunks, k=1 (sampling adds little), everything on the API.
    "glm-flash": {
        "llm": {"max_input_chars": 60000, "context_tokens": 131072,
                "jobs": {"default": ["api:main"]}},
        "facts": {"chunk_tokens": 2000, "verify_pass": True},
        "ingest": {"section_card_threshold_chars": 40000},
        "review": {"self_consistency_k": 1},
    },
}


def tier_name(defaults: dict, user: dict | None, overrides: dict | None) -> str:
    for src in (overrides, user, defaults):
        t = ((src or {}).get("llm") or {}).get("tier")
        if t:
            return str(t)
    return ""


def enabled(s: Settings) -> bool:
    return bool(s.get("llm.endpoints") or s.get("llm.jobs") or s.get("llm.tier"))


# ---- endpoints ---------------------------------------------------------------------------------
@dataclass
class Endpoint:
    name: str
    base_url: str
    model: str
    api_key_env: str | None = None
    json_schema: bool = True
    thinking: bool = True
    context_tokens: int = 32768
    max_output: int = 4096
    vision: bool = False
    timeout_s: int = 120
    max_calls_per_second: float = 0.0              # 0 = no limit; shared by all workers (llm.TokenBucket)
    max_concurrent: int = 0                        # 0 = no limit: requests in flight at once
    extra: dict = field(default_factory=dict)      # thinking_control / structured_output overrides


CAP_KEYS = {"name", "base_url", "model", "api_key_env", "json_schema", "thinking", "context_tokens",
            "max_output", "vision", "timeout_s", "max_calls_per_second", "max_concurrent"}


def endpoints(s: Settings) -> dict[str, Endpoint]:
    c = s.get("llm") or {}
    out: dict[str, Endpoint] = {}
    if c.get("base_url"):
        out["main"] = Endpoint(
            "main", c["base_url"], c.get("model", ""), c.get("api_key_env"),
            json_schema=c.get("structured_output", "json_schema") == "json_schema",
            thinking=c.get("thinking_control", "chat_template_kwargs") != "none",
            context_tokens=int(c.get("context_tokens", 32768)), max_output=int(c.get("max_output", 4096)),
            vision=bool(c.get("vision", False)), timeout_s=int(c.get("timeout_s", 120)),
            max_calls_per_second=float(c.get("max_calls_per_second", 0) or 0),
            max_concurrent=int(c.get("max_concurrent", 0) or 0))
    for e in c.get("endpoints") or []:
        ep = Endpoint(**{k: v for k, v in e.items() if k in CAP_KEYS})
        ep.extra = {k: v for k, v in e.items() if k in ("thinking_control", "structured_output", "temperature")}
        out[ep.name] = ep
    return out


def chain(s: Settings, job: str) -> list[str]:
    jobs = s.get("llm.jobs") or {}
    ch = jobs.get(job) or jobs.get("default") or ["api:main"]
    return [str(x) for x in ch]


class EndpointLLM(LLM):
    """The plain client, configured from one endpoint and its capabilities."""

    def __init__(self, s: Settings, ep: Endpoint):
        llm = dict(s.get("llm") or {})
        llm.update(base_url=ep.base_url, model=ep.model, api_key_env=ep.api_key_env, timeout_s=ep.timeout_s,
                   max_calls_per_second=ep.max_calls_per_second, max_concurrent=ep.max_concurrent)
        so = ep.extra.get("structured_output", llm.get("structured_output", "json_schema"))
        if so == "json_schema" and not ep.json_schema:
            so = "json_object"                 # capability says no constrained decoding
        llm["structured_output"] = so
        tc = ep.extra.get("thinking_control", llm.get("thinking_control", "chat_template_kwargs"))
        llm["thinking_control"] = tc if ep.thinking else "none"
        if isinstance(ep.extra.get("temperature"), dict):
            llm["temperature"] = ep.extra["temperature"]
        super().__init__(Settings(data={**s.data, "llm": llm}, base_dir=s.base_dir))
        self.endpoint = ep

    def request_extras(self, task, schema):
        extra, suffix = super().request_extras(task, schema)
        if self.endpoint.max_output:
            extra["max_tokens"] = int(self.endpoint.max_output)
        return extra, suffix


def est_tokens(text: str) -> int:
    return int(len(text) / 3.5) + 1


def fits(ep: Endpoint, system: str, user: str) -> bool:
    return est_tokens(system) + est_tokens(user) + int(ep.max_output or 0) + 200 <= int(ep.context_tokens)


def clamp_settings(s: Settings, eps: dict[str, Endpoint]) -> dict:
    """Shrink chunk and prompt sizes so card and extraction prompts fit the smallest API endpoint
    those jobs may use (never grows a value). Returns what changed (for doctor)."""
    changed: dict = {}

    def ctx_for(*jobs):
        names = {it.split(":", 1)[1] for j in jobs for it in chain(s, j) if it.startswith("api:")}
        cands = [eps[n] for n in names if n in eps]
        return min(cands, key=lambda e: e.context_tokens - e.max_output) if cands else None

    ep = ctx_for("card")
    if ep:
        room = max(1000, ep.context_tokens - ep.max_output - 2000)       # system prompt + ontology
        cap = int(room * 3.5 * 0.85)
        cur = int(s.get("llm.max_input_chars", 60000))
        if cap < cur:
            s.data.setdefault("llm", {})["max_input_chars"] = cap
            changed["llm.max_input_chars"] = (cur, cap)
            thr = int(s.get("ingest.section_card_threshold_chars", 40000))
            if thr > cap:
                s.data.setdefault("ingest", {})["section_card_threshold_chars"] = cap
                changed["ingest.section_card_threshold_chars"] = (thr, cap)
    ep = ctx_for("facts")
    if ep:
        room = max(400, ep.context_tokens - ep.max_output - 3000)        # ontology + worked example
        cur = int(s.get("facts.chunk_tokens", 1500))
        if room < cur:
            s.data.setdefault("facts", {})["chunk_tokens"] = room
            changed["facts.chunk_tokens"] = (cur, room)
    return changed


# ---- the router --------------------------------------------------------------------------------
class Router(LLM):
    """Drop-in for LLM: llm.json(task, ...) follows the job's chain. Counts API calls against the
    nightly budget like the plain client (agent jobs do not count)."""

    def __init__(self, s: Settings, clients: dict[str, LLM] | None = None):
        self.settings = s
        self.eps = endpoints(s)
        self.clients: dict[str, LLM] = dict(clients or {})
        main = self.eps.get("main")
        self.model = main.model if main else (next(iter(self.eps.values())).model if self.eps else "router")
        self.prompt_version = str(s.get("llm.prompt_version", "1"))
        self.calls = 0
        self.budget = None
        self.quarantined: list[dict] = []
        self.deferred: list[dict] = []              # jobs sent to agents this process (digest)
        self.route_log: list[tuple[str, str, str]] = []   # (job, route, outcome) - tests and doctor
        self.clamped = clamp_settings(s, self.eps)
        self._task = None

    # one client per endpoint, made on first use
    def client(self, name: str) -> LLM:
        if name not in self.clients:
            if name not in self.eps:
                raise JobOff(f"unknown endpoint '{name}' in [llm.jobs]")
            self.clients[name] = (FakeLLM(self.settings) if self.settings.get("llm.provider") == "fake"
                                  else EndpointLLM(self.settings, self.eps[name]))
        return self.clients[name]

    def for_job(self, name: str) -> "JobClient":
        return JobClient(self, name)

    def stamp(self, job: str | None = None) -> dict:
        out = super().stamp(job)
        last = getattr(self, "_last_model", None)
        if last:
            out["model"] = last
        return out

    def chat(self, system: str, user: str, temperature: float = 0.1, extra: dict | None = None) -> str:
        for it in chain(self.settings, "default"):
            if it.startswith("api:"):
                return self._api(it[4:], lambda c: c.chat(system, user, temperature, extra))
        raise JobOff("no API endpoint for plain chat")

    def _api(self, name: str, fn):
        if self.budget is not None and self.calls >= self.budget:
            raise BudgetExceeded(f"LLM call budget of {self.budget} reached")
        c = self.client(name)
        before = c.calls
        c.budget = None
        try:
            return fn(c)
        finally:
            self.calls += max(1, c.calls - before)
            q = getattr(c, "quarantined", None)
            if q:
                self.quarantined += q
                q.clear()

    def json(self, task: str, system: str, user: str, schema: dict | None = None, job: str | None = None) -> Any:
        from .prompts import DATA_RULE
        from .schemas import SCHEMAS
        job = job or job_for(task)
        schema = schema or SCHEMAS.get(task)
        problems: list[str] = []
        for it in chain(self.settings, job):
            if it == "off":
                self.route_log.append((job, it, "off"))
                raise JobOff(f"{job}: switched off in [llm.jobs]")
            if it == "agents":
                if job in INTERACTIVE:
                    self.route_log.append((job, it, "skipped: interactive"))
                    continue
                from . import agentjobs
                if not agentjobs.enabled(self.settings):
                    self.route_log.append((job, it, "skipped: [agent_jobs] enabled = false"))
                    problems.append("agents: [agent_jobs] enabled = false")
                    continue
                full_sys = (with_schema(task, system) + "\n" + DATA_RULE
                            + "\nReply with JSON only. No prose, no markdown fences.")
                got = agentjobs.request(self.settings, job, task, full_sys, user, schema)
                if got.status == "done":
                    self.route_log.append((job, it, "done"))
                    self._last_model = got.model
                    return got.result
                if got.status == "waiting":
                    self.route_log.append((job, it, "deferred"))
                    self.deferred.append({"job": job, "id": got.job_id})
                    raise JobDeferred(job, got.job_id)
                self.route_log.append((job, it, got.status))       # expired / failed: next item
                problems.append(f"agents: {got.status}")
                continue
            if it.startswith("api:"):
                name = it[4:]
                ep = self.eps.get(name)
                if ep is None:
                    problems.append(f"{name}: unknown endpoint")
                    continue
                if not fits(ep, system, user):
                    self.route_log.append((job, it, "skipped: context"))
                    problems.append(f"{name}: prompt larger than context_tokens")
                    continue
                try:
                    out = self._api(name, lambda c: c.json(task, system, user, schema))
                    self.route_log.append((job, it, "ok"))
                    self._last_model = ep.model
                    return out
                except JobDeferred:
                    raise
                except BudgetExceeded:
                    raise
                except (LLMError, LLMQuarantined) as e:
                    self.route_log.append((job, it, f"failed: {type(e).__name__}"))
                    problems.append(f"{name}: {e}")
                    continue
            else:
                problems.append(f"unknown route '{it}'")
        raise JobOff(f"{job}: no route succeeded ({'; '.join(problems[:3]) or 'empty chain'})")


class JobClient:
    """llm.for_job(name): every call of this client counts as that job (chain, stamp)."""

    def __init__(self, router: Router, job: str):
        self.router, self.job = router, job
        self.model = router.model
        self.settings = router.settings

    def json(self, task, system, user, schema=None):
        return self.router.json(task, system, user, schema, job=self.job)

    def stamp(self, job=None):
        return self.router.stamp(job or self.job)

    def __getattr__(self, name):
        return getattr(self.router, name)


def for_job(llm, name: str):
    """A client for job `name` from any client: the router's, else the client itself."""
    return llm.for_job(name) if isinstance(llm, Router) else llm


def describe(s: Settings) -> list[str]:
    """Lines for doctor / `intelkb models`."""
    if not enabled(s):
        return [f"single endpoint: {s.get('llm.model')} at {s.get('llm.base_url')}, "
                f"max_calls_per_second={s.get('llm.max_calls_per_second', 0) or 'no limit'}"]
    eps = endpoints(s)
    out = [f"tier: {s.get('llm.tier') or '(none)'}"]
    for e in eps.values():
        out.append(f"endpoint {e.name}: {e.model} ctx={e.context_tokens} out={e.max_output} "
                   f"json_schema={e.json_schema} thinking={e.thinking} vision={e.vision} "
                   f"max_calls_per_second={e.max_calls_per_second or 'no limit'} "
                   f"max_concurrent={e.max_concurrent or 'no limit'}")
    from . import agentjobs
    out.append(f"agent jobs: {'on' if agentjobs.enabled(s) else 'off'} ([agent_jobs] enabled)")
    for j in JOBS:
        out.append(f"job {j}: {' -> '.join(chain(s, j))}")
    return out


def problems(s: Settings) -> list[str]:
    """Settings that would silently do nothing or fail (doctor FAIL/WARN lines)."""
    if not enabled(s):
        return []
    from . import agentjobs
    out: list[str] = []
    eps = endpoints(s)
    if not eps:
        out.append("no API endpoint: set [llm] base_url or add [[llm.endpoints]]")
    names = [e.get("name") for e in (s.get("llm.endpoints") or []) if isinstance(e, dict)]
    if len(names) != len(set(names)) or "main" in names:
        out.append("[[llm.endpoints]] names must be unique and not 'main' (main is the plain [llm] endpoint)")
    jobs = s.get("llm.jobs") or {}
    for j, ch in jobs.items():
        if j != "default" and j not in JOBS:
            out.append(f"[llm.jobs] {j}: unknown job (known: {', '.join(JOBS)})")
        for it in ch if isinstance(ch, list) else [ch]:
            it = str(it)
            if it.startswith("api:") and it[4:] not in eps:
                out.append(f"[llm.jobs] {j}: endpoint '{it[4:]}' is not defined")
            elif it not in ("agents", "off") and not it.startswith("api:"):
                out.append(f"[llm.jobs] {j}: unknown route '{it}' (use api:<name>, agents or off)")
    uses_agents = any("agents" in chain(s, j) for j in JOBS if j not in INTERACTIVE)
    if uses_agents and not agentjobs.enabled(s):
        out.append("some jobs route to 'agents' but [agent_jobs] enabled = false: those routes are skipped")
    if s.get("review.second_reviewer", False):
        first = [it for it in chain(s, "review") if it.startswith("api:")]
        second = [it for it in chain(s, "review_second") if it.startswith("api:")]
        m1 = {eps[i[4:]].model for i in first if i[4:] in eps}
        m2 = {eps[i[4:]].model for i in second if i[4:] in eps}
        if not second and "agents" not in chain(s, "review_second"):
            out.append("[review] second_reviewer = true but [llm.jobs] review_second has no route")
        elif m2 and m2 <= m1:
            out.append("[review] second_reviewer uses the same model as the first reviewer; "
                       "set [llm.jobs] review_second to an endpoint of another model family")
    return out


def job_key(job: str, task: str, system: str, user: str) -> str:
    return hashlib.sha256(json.dumps([job, task, system, user], ensure_ascii=False).encode()).hexdigest()[:24]


__all__ = ["Router", "JobClient", "JobDeferred", "JobOff", "TIERS", "endpoints", "chain", "for_job",
           "job_for", "enabled", "describe", "problems", "clamp_settings", "job_key"]

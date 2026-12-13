"""Review policy: who approves each kind of change (auto rule, AI reviewer, or a person).

Settings ([review] in settings.toml):
  preset = "shadow" (default) | "balanced" | "strict" | "ai_first"
  [review.kinds]  per-kind override: "auto" | "ai" | "shadow" | "human"

"shadow" means the AI reviewer checks the change exactly as under "ai", but nothing is applied on
its say-so: the item goes to a person like "human", and the merge request shows the AI's verdict
next to it. The person's decision is logged under the same id, so `intelkb review-audit` measures
agreement on every item. Start here; switch a kind to "ai" once the audit says it is safe.

"ai" means the AI reviewer (the KB's LLM, separate prompt) checks the change. It approves,
rejects or escalates with a confidence. Low confidence, escalations and a deterministic audit
sample go to a person via the usual merge request. AI-approved facts get status
`ai_verified` and `verified_by: ai:<model>`; a person approving them later makes them
`verified` / `single_source`.

Every decision is appended to review/decisions.jsonl in the KB repo, one JSON object per line:
  {id, kind, item, decision, by, confidence, reasons, at, audit}
  by: "ai:<model>" | "human:<name>" | "auto"
Human decisions on items an AI also decided (audits, escalations) use the same id, so the two
can be compared (intelkb review-audit).
"""
from __future__ import annotations

import contextvars
import datetime as dt
import json
import logging
import os
import subprocess
import time
from dataclasses import dataclass, field
from pathlib import Path

from . import mdstore, prompts
from .entities import EntityStore, fact_id

log = logging.getLogger("intelkb.review")

KINDS = ("add_source", "new_fact", "new_entity", "alias", "dispute", "supersede", "retire",
         "wiki_page", "concept_page", "comparison", "finding", "ontology", "schema")
MODES = ("auto", "ai", "shadow", "human")
_RANK = {"auto": 0, "ai": 1, "shadow": 2, "human": 3}

PRESETS: dict[str, dict[str, str]] = {
    "strict": {k: "human" for k in KINDS} | {"add_source": "auto"},
    "balanced": {"add_source": "auto", "new_fact": "ai", "new_entity": "ai", "alias": "ai", "dispute": "human",
                 "supersede": "ai", "retire": "human", "wiki_page": "ai", "concept_page": "ai",
                 "comparison": "auto",   # tables built mechanically from approved facts, no LLM text
                 "finding": "ai", "ontology": "human", "schema": "human"},
    "ai_first": {k: "ai" for k in KINDS} | {"add_source": "auto", "comparison": "auto", "ontology": "human",
                                            "schema": "human"},
}
# shadow: the AI reviews what it would review under balanced, but a person decides everything.
# add_source stays automatic (as in strict); comparison tables go to a person (as in strict).
PRESETS["shadow"] = {k: ("shadow" if v == "ai" else v) for k, v in PRESETS["balanced"].items()} | \
    {"comparison": "human"}
DEFAULT_PRESET = "shadow"


def uses_ai(m: str) -> bool:
    """The AI reviewer looks at items in this mode."""
    return m in ("ai", "shadow")


def ai_says(v: "Verdict") -> str:
    """One line for a merge request: what the AI reviewer thought."""
    return (f"AI says: {v.decision} {v.confidence:.2f} - " + "; ".join(v.reasons))[:300]
# kinds that change or merge what is already approved: under [review] ai_scope = "additive" the AI
# never approves these on its own (they go to shadow: the AI advises, a person decides)
NON_ADDITIVE = {"alias", "supersede", "dispute", "retire"}
# kinds switched back from "ai" to shadow by the audit (data/<kb>/review_fallback.json, set per KB)
FALLBACK: contextvars.ContextVar[dict] = contextvars.ContextVar("intelkb_review_fallback", default={})
REVIEW_PROMPT_VERSION = "review-1"   # = prompts.PROMPT_VERSIONS["review"]; reviews record the latter
_warned = False


# ------------------------------------------------------------------ policy
def mode(s, kind: str) -> str:
    """auto | ai | human for one kind of change, from [review] preset + overrides."""
    global _warned
    preset = str(s.get("review.preset", DEFAULT_PRESET))
    base = dict(PRESETS.get(preset, PRESETS[DEFAULT_PRESET]))
    if preset == "strict":
        # today's behaviour: auto-merge only what [curator] auto_merge lists; wiki per [wiki] review
        base["add_source"] = "auto" if "add_source" in (s.get("curator.auto_merge") or []) else "human"
        for k in ("wiki_page", "concept_page", "comparison"):
            base[k] = "human" if s.get("wiki.review", "human") == "human" else "auto"
    over = s.get("review.kinds") or {}
    m = str(over.get(kind, base.get(kind, "human")))
    if m not in MODES:
        m = "human"
    if m == "ai" and kind in FALLBACK.get() and s.get("review.auto_fallback", True):
        m = "shadow"                    # the audit found the AI unsafe for this kind: back to shadow
    if kind in ("ontology", "schema") and m != "human" and not _warned:
        log.warning("REVIEW POLICY: %s changes are set to '%s' - they will NOT be checked by a person.", kind, m)
        _warned = True
    return m


def strictest(modes) -> str:
    return max(modes, key=lambda m: _RANK[m]) if modes else "human"


def audited(item_id: str, rate: float) -> bool:
    """Deterministic audit sample: the same item is always in or out."""
    if rate <= 0:
        return False
    return int(mdstore.sha(item_id, 8), 16) % 10000 < int(rate * 10000)


# ------------------------------------------------------------------ local state (not in git)
def _state_dir(kb) -> Path:
    return kb.s.kb_index(kb.name).parent


class _Lock:
    """Cross-process lock via an exclusively created file; stale after 60 s."""

    def __init__(self, path: Path):
        self.path = path

    def __enter__(self):
        self.path.parent.mkdir(parents=True, exist_ok=True)
        for _ in range(200):
            try:
                fd = os.open(self.path, os.O_CREAT | os.O_EXCL | os.O_WRONLY)
                os.close(fd)
                return self
            except FileExistsError:
                try:
                    if time.time() - self.path.stat().st_mtime > 60:
                        self.path.unlink()
                        continue
                except FileNotFoundError:
                    continue
                time.sleep(0.05)
        return self                     # give up waiting; better a lost count than a hang

    def __exit__(self, *a):
        try:
            self.path.unlink()
        except FileNotFoundError:
            pass


def _read_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        return default


def _write_json(p: Path, data) -> None:
    p.parent.mkdir(parents=True, exist_ok=True)
    tmp = p.with_name(f"{p.name}.{os.getpid()}.tmp")
    tmp.write_text(json.dumps(data, ensure_ascii=False, indent=0), encoding="utf-8")
    os.replace(tmp, p)


def update_json(p: Path, fn, default):
    with _Lock(p.with_name(p.name + ".lock")):
        data = _read_json(p, default)
        out = fn(data)
        _write_json(p, data if out is None else out)
        return data if out is None else out


def _budget_left(kb) -> int:
    limit = int(kb.s.get("review.max_ai_reviews_per_night", 500))
    d = _read_json(_state_dir(kb) / "review_budget.json", {})
    return limit - int(d.get(dt.date.today().isoformat(), 0))


def _spend(kb, n: int) -> None:
    today = dt.date.today().isoformat()
    update_json(_state_dir(kb) / "review_budget.json", lambda d: {today: int(d.get(today, 0)) + n}, {})


# ------------------------------------------------------------------ decision log (in the KB repo)
def decisions_path(repo: Path) -> Path:
    return Path(repo) / "review" / "decisions.jsonl"


def log_decisions(repo: Path, rows: list[dict]) -> None:
    if not rows:
        return
    p = decisions_path(repo)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8", newline="\n") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False, sort_keys=False) + "\n")


def decision_row(item_id: str, kind: str, item: str, decision: str, by: str, confidence: float | None,
                 reasons: list[str], audit: bool = False, shadow: bool = False, verdict: "Verdict | None" = None,
                 **extra) -> dict:
    row = {"id": item_id, "kind": kind, "item": item, "decision": decision, "by": by,
           "confidence": confidence, "reasons": reasons, "at": dt.datetime.now().isoformat(timespec="seconds"),
           "audit": audit}
    if shadow:
        row["shadow"] = True       # the AI's verdict was only advice; a person decided
    if verdict is not None:        # E2: calibrated score inputs; E7: second reviewer
        if verdict.score is not None:
            row["score"] = verdict.score
        if len(verdict.samples) > 1:
            row["samples"] = verdict.samples
        if verdict.second is not None:
            row["second"] = {"by": verdict.second.by, "decision": verdict.second.decision,
                             "confidence": verdict.second.confidence}
    row.update({k: v for k, v in extra.items() if v is not None})
    return row


def pending_path(kb) -> Path:
    return _state_dir(kb) / "review_pending.json"


# ------------------------------------------------------------------ AI reviewer
@dataclass
class Verdict:
    decision: str                   # approve | reject | escalate
    confidence: float
    reasons: list[str]
    by: str
    subject_same_as: str | None = None
    object_same_as: str | None = None
    score: float | None = None      # E2: weakest of sample agreement, confidence, claim checker (0-1)
    samples: list[str] = field(default_factory=list)   # decisions of the k samples
    second: "Verdict | None" = None  # E7: verdict of the second reviewer

    def as_review(self) -> dict:
        out = {"by": self.by, "decision": self.decision, "confidence": self.confidence,
               "reasons": self.reasons[:5], "prompt_version": prompts.prompt_version("review"),
               "at": dt.date.today().isoformat()}
        if self.score is not None:
            out["score"] = self.score
        if len(self.samples) > 1:
            out["samples"] = self.samples
        if self.second is not None:
            out["second"] = {"by": self.second.by, "decision": self.second.decision,
                             "confidence": self.second.confidence}
        return out


def _verdict(ans, by: str) -> Verdict:
    ans = ans if isinstance(ans, dict) else {}
    d = str(ans.get("decision", "escalate")).lower()
    if d not in ("approve", "reject", "escalate"):
        d = "escalate"
    try:
        c = max(0.0, min(1.0, float(ans.get("confidence", 0))))
    except (TypeError, ValueError):
        c = 0.0
    reasons = ans.get("reasons") or []
    if isinstance(reasons, str):
        reasons = [reasons]
    return Verdict(d, c, [str(r)[:300] for r in reasons][:5], by,
                   ans.get("subject_same_as") or None, ans.get("object_same_as") or None)


def _onto_text(onto, c: dict) -> str:
    lines = []
    p = onto.props.get(c["property"])
    if p is not None:
        lines.append(f"property {c['property']}: {p.comment} (subject {'/'.join(p.domain) or 'any'} -> "
                     f"{'/'.join(p.range) or ('value' if p.kind == 'data' else 'any')}, "
                     f"{'single-valued' if p.functional else 'multi-valued'})")
    else:
        lines.append(f"property {c['property']}: NOT IN THE ONTOLOGY")
    for t in (c.get("subject_type"), c.get("object_type")):
        if t:
            lines.append(f"class {t}: {onto.classes[t]}" if onto.is_class(t) else f"class {t}: NOT IN THE ONTOLOGY")
    return "\n".join(lines) or "(no definitions)"


def combine(vs: list[Verdict], c: dict | None = None) -> Verdict:
    """E2: one verdict from k samples. Decision = majority (a tie escalates); confidence = mean of
    the majority; score = the weakest of: share of samples that agree, that confidence, and the
    claim checker's score of the quote (approvals only). Rule checks that fail make the score 0."""
    c = c or {}
    counts: dict[str, int] = {}
    for v in vs:
        counts[v.decision] = counts.get(v.decision, 0) + 1
    top = max(counts.values())
    leaders = [d for d, n in counts.items() if n == top]
    d = leaders[0] if len(leaders) == 1 else "escalate"
    maj = [v for v in vs if v.decision == d] or vs
    conf = round(sum(v.confidence for v in maj) / len(maj), 3)
    agreement = round(len([v for v in vs if v.decision == d]) / len(vs), 3)
    parts = [agreement, conf]
    ms = c.get("meaning_score")
    if d == "approve" and isinstance(ms, (int, float)):
        parts.append(float(ms))
    score = round(min(parts), 3)
    if d == "approve" and quality_flags(c):
        score = 0.0
    first = maj[0]
    out = Verdict(d, conf, first.reasons, first.by, first.subject_same_as, first.object_same_as,
                  score=score, samples=[v.decision for v in vs])
    return out


def review_fact(llm, store: EntityStore, onto, c: dict, plan: "Plan", k: int = 1,
                temperature: float = 0.7) -> Verdict:
    """The AI reviewer's verdict on one candidate. k > 1: k samples (the 2nd..kth at `temperature`)
    combined by combine() (E2: agreement across samples predicts correctness better than stated
    confidence)."""
    by = f"ai:{getattr(llm, 'model', 'llm')}"
    existing = []
    if plan.subject_id and store.get(plan.subject_id):
        e = store.get(plan.subject_id)
        for f in e.live_facts()[:30]:
            existing.append(f"{f['id']} {f['property']} = {f['value']} [{f['status']}]")
    similar = []
    for side, ids in (("subject", plan.subject_ambiguous), ("object", plan.object_ambiguous)):
        for i in ids:
            e = store.get(i)
            if e:
                similar.append(f"{side} may be {i}: {e.name} (aliases: {', '.join(e.aliases)}; type {e.type})")
    clash = [f"{f['id']} {f['property']} = {f['value']} [{f['status']}] as of {plan.clash_dates.get(f['id'])}"
             for f in plan.clashes]
    claim = (f"CLAIM: {c['subject']} ({c.get('subject_type')}) {c['property'].replace('_', ' ')} {c['object']}"
             f" ({c.get('object_type') or 'literal'})\n"
             f"QUOTE: \"{c['quote']}\"\nSOURCE: {c.get('source_title')} [{c['cite']}], as of {c.get('as_of')} "
             f"({c.get('as_of_source')})")
    user = (f"KIND: {plan.fact_kind}\n" + prompts.as_data("proposed change", claim) +
            f"\n\nONTOLOGY:\n{_onto_text(onto, c)}\n\n"
            "EXISTING FACTS ON THE SUBJECT:\n" + prompts.as_data("existing facts", "\n".join(existing) or "(none)") +
            "\n\nCONFLICTING FACTS:\n" + prompts.as_data("conflicting facts", "\n".join(clash) or "(none)") +
            "\n\nSIMILAR EXISTING ENTITIES:\n" + prompts.as_data("similar entities", "\n".join(similar) or "(none)"))
    from .llm import BudgetExceeded, TEMPERATURE
    vs: list[Verdict] = []
    k = max(1, int(k or 1))
    sampler = sample_client(llm)
    for i in range(k):
        u = user if i == 0 else user + f"\n\n(Independent check {i + 1} of {k}: decide afresh.)"
        tok = TEMPERATURE.set(float(temperature)) if i > 0 else None
        try:
            ans = (llm if i == 0 else sampler).json("review", prompts.REVIEW_SYSTEM, u)
            v = _verdict(ans, by)
        except BudgetExceeded:                   # budget stops and agent-queue waits propagate
            raise
        except Exception as e:
            v = Verdict("escalate", 0.0, [f"AI review failed: {type(e).__name__}"], by)
        finally:
            if tok is not None:
                TEMPERATURE.reset(tok)
        vs.append(v)
    by_model = getattr(llm, "_last_model", None)          # routing.Router: the model that answered
    out = combine(vs, c)
    if by_model:
        out.by = f"ai:{by_model}"
    return out


def sample_client(llm):
    """Client for review samples 2..k: [llm.jobs] review_sample when it is set (e.g. a cheaper,
    faster endpoint with a higher rate limit), else the reviewer itself."""
    from .routing import Router, for_job
    s = getattr(llm, "settings", None)
    router = getattr(llm, "router", llm)
    if isinstance(router, Router) and s is not None and (s.get("llm.jobs") or {}).get("review_sample"):
        return for_job(router, "review_sample")
    return llm


def review_page(llm, title: str, body: str, facts_text: str) -> Verdict:
    by = f"ai:{getattr(llm, 'model', 'llm')}"
    try:
        ans = llm.json("review_page", prompts.REVIEW_PAGE_SYSTEM,
                       f"PAGE: {title}\n\n" + prompts.as_data("generated page", body[:20000]) +
                       "\n\nFACTS:\n" + prompts.as_data("cited facts", facts_text[:20000]))
    except Exception as e:
        from .llm import BudgetExceeded
        from .routing import JobDeferred
        if isinstance(e, JobDeferred):           # the page goes to a person now; no AI verdict yet
            return Verdict("escalate", 0.0, [f"AI review waiting for an agent (job {e.job_id})"], by)
        if isinstance(e, BudgetExceeded):
            raise
        return Verdict("escalate", 0.0, [f"AI review failed: {type(e).__name__}"], by)
    v = _verdict(ans, by)
    v.score = v.confidence
    return v


# ------------------------------------------------------------------ planning facts
@dataclass
class Plan:
    """What applying one candidate would change, and who must approve it."""
    cand: dict
    fact_kind: str                          # add_source | new_fact | dispute | supersede
    kinds: set[str]
    subject_id: str
    value: str
    fid: str
    subject_ambiguous: list[str] = field(default_factory=list)
    object_ambiguous: list[str] = field(default_factory=list)
    clashes: list[dict] = field(default_factory=list)
    clash_dates: dict = field(default_factory=dict)
    mode: str = "human"
    verdict: Verdict | None = None
    audit: bool = False
    route: str = "human"                    # main | human | rejected | deferred
    why: str = ""
    row: dict | None = None                 # decision-log row, written once the plan is final
    decision_why: str | None = None         # D4: the fixed fact decision differs from the rules -> a person
    name_notes: list[str] = field(default_factory=list)   # name_review: AI merges and notes on name pairs

    @property
    def item(self) -> str:
        c = self.cand
        return f"{c['subject']} {c['property']} {c['object']} | \"{c['quote'][:200]}\" [{c['cite']}]"


def _merged(store: EntityStore, c: dict, side: str, res: dict) -> dict:
    """A name the AI merged into an existing entity (name_review, [names] ai_merge = "earned"): plan
    the fact on that entity."""
    if res.get("match"):
        return res
    for nm in c.get("name_merges") or []:
        if nm.get("side") == side and store.get(nm.get("keep")) is not None:
            return {**res, "match": nm["keep"], "score": 100, "ambiguous": [], "needs_person": []}
    return res


def plan_candidate(store: EntityStore, onto, c: dict, s) -> Plan:
    from .facts import clash_outcome, outcome, same_value
    merge = s.get("facts.fuzzy_merge_threshold", 92)
    rev = s.get("facts.fuzzy_review_threshold", 80)
    kinds: set[str] = set()
    from . import names
    s_res = _merged(store, c, "subject",
                    store.resolve(c["subject"], c.get("subject_type"), merge, rev, names.context_for(c, "subject", store)))
    sid = s_res["match"] or s_res["new_id"]
    if not s_res["match"]:
        kinds.add("new_entity")
        if s_res["ambiguous"] or s_res.get("needs_person"):
            kinds.add("alias")
    prop = onto.props.get(c["property"])
    is_obj = (prop is not None and prop.kind == "object") or bool(c.get("object_type"))
    o_amb: list[str] = []
    if is_obj:
        o_res = _merged(store, c, "object",
                        store.resolve(c["object"], c.get("object_type"), merge, rev, names.context_for(c, "object", store)))
        value = o_res["match"] or o_res["new_id"]
        if not o_res["match"]:
            kinds.add("new_entity")
            if o_res["ambiguous"] or o_res.get("needs_person"):
                kinds.add("alias"); o_amb = o_res["ambiguous"]
    else:
        value = c["object"]
    fid = fact_id(sid, c["property"], value)
    ent = store.get(sid)
    fact_kind, clashes, dates = "new_fact", [], {}
    same = same_value(ent, c["property"], value, fid) if ent is not None else None
    decision_why = None
    if same is not None:
        fact_kind, fid = "add_source", same["id"]
    else:
        if ent is not None and onto.functional(c["property"]):
            clashes = [f for f in ent.live_facts() if f["property"] == c["property"] and f["value"] != value]
            if clashes:
                fact_kind, _, dates = clash_outcome(c, clashes, s, store.repo)
        if c.get("decision") and ent is not None:       # D4: the fixed decision per new fact
            fact_kind, targets, decision_why = outcome(c, ent, fact_kind, clashes)
            if fact_kind == "add_source":
                fid = targets[0]["id"]
            elif fact_kind in ("supersede", "dispute"):
                clashes = targets
                dates = {f["id"]: dates.get(f["id"]) for f in clashes}
    kinds.add(fact_kind)
    plan = Plan(c, fact_kind, kinds, sid, value, fid, s_res["ambiguous"] if not s_res["match"] else [], o_amb,
                clashes, dates)
    plan.decision_why = decision_why
    return plan


# ------------------------------------------------------------------ E2/E3: score threshold and audits
def calibration_path(kb) -> Path:
    return _state_dir(kb) / "review_calibration.json"


def fallback_path(kb) -> Path:
    return _state_dir(kb) / "review_fallback.json"


def activate(kb) -> None:
    """Per-KB review state for this context: kinds the audit switched back to shadow (E3)."""
    FALLBACK.set(_read_json(fallback_path(kb), {}) or {})


def threshold(kb, kind: str) -> tuple[float, str]:
    """(score an AI decision needs, where it came from). [review] min_score = "auto": the threshold
    `intelkb review-calibrate` (also run nightly) set from shadow data for this kind, else
    ai_min_confidence; a number: that number for every kind."""
    ms = kb.s.get("review.min_score", "auto")
    if str(ms) == "auto":
        cal = (_read_json(calibration_path(kb), {}) or {}).get("kinds", {}).get(kind) or {}
        if isinstance(cal.get("threshold"), (int, float)):
            return float(cal["threshold"]), "calibrated"
        return float(kb.s.get("review.ai_min_confidence", 0.8)), "ai_min_confidence (not calibrated yet)"
    return float(ms), "min_score"


def _cited_sources(store: EntityStore) -> set[str]:
    out = set()
    for e in store.all():
        for f in e.live_facts():
            for ev in f.get("evidence") or []:
                out.add(str(ev.get("cite", "")).split("@")[0])
    return out


def _week() -> str:
    y, w, _ = dt.date.today().isocalendar()
    return f"{y}-W{w:02d}"


def _audits_this_week(kb) -> dict:
    return (_read_json(_state_dir(kb) / "review_audits.json", {}) or {}).get(_week(), {})


def _count_audits(kb, by_kind: dict[str, int]) -> None:
    if not by_kind:
        return
    wk = _week()

    def upd(d):
        cur = d.get(wk, {})
        for k, n in by_kind.items():
            cur[k] = int(cur.get(k, 0)) + n
        return {wk: cur}                       # older weeks are dropped
    update_json(_state_dir(kb) / "review_audits.json", upd, {})


def audit_reasons(kb, p: "Plan", v: Verdict, t: float, rate: float, new_sources: set[str] | None,
                  week_counts: dict) -> list[str]:
    """E3: why an AI-approved item still goes to a person: the fixed random sample, a score just
    above the threshold, a source the KB has no approved fact from yet, or too few audits of this
    kind this week."""
    s = kb.s
    out = []
    if audited(p.fid, rate):
        out.append("random audit sample")
    margin = float(s.get("review.audit_borderline_margin", 0.1))
    if margin > 0 and v.score is not None and round(v.score - t, 6) < margin:
        out.append(f"borderline score {v.score:.2f} (threshold {t:.2f})")
    if new_sources is not None and str(p.cand.get("cite", "")).split("@")[0] not in new_sources:
        out.append("first fact from this source")
    need = int(s.get("review.audit_min_per_week", 10))
    if need > 0 and int(week_counts.get(p.fact_kind, 0)) < need:
        out.append(f"weekly audit minimum ({need}) for {p.fact_kind}")
    return out


def mr_note(s, note: str) -> str:
    """E5: what a merge request shows. With [review] show_ai_verdict = "after_first_call" (default)
    the AI's verdict is hidden from people deciding in the merge request; `intelkb review-session`
    shows it only after the reviewer's own call."""
    if not note or str(s.get("review.show_ai_verdict", "after_first_call")) == "always":
        return note
    hidden = "AI verdict hidden until your own call (intelkb review-session)"
    parts = []
    for part in note.split(" | "):
        if "AI says:" in part:
            part = part.split("AI says:", 1)[0] + hidden
        elif part.startswith(("AI approve", "AI reject", "AI escalate")):
            part = hidden
        parts.append(part)
    return " | ".join(dict.fromkeys(parts))


def decide(kb, cands: list[dict], force_human: dict[str, list[str]] | None = None,
           write_log: bool = True) -> list[Plan]:
    """Route each candidate: main (auto or AI-approved), human (merge request), rejected or deferred
    (LLM budget ran out, or the review waits for an agent job; tried again next run). Writes the
    decisions to the decision log unless write_log is False (then the caller writes plan.row once
    the plan is final)."""
    s, store, onto, llm = kb.s, kb.store, kb.ontology, kb.shared.llm
    force_human = force_human or {}
    rate = float(s.get("review.audit_rate", 0.1))
    on_reject = s.get("review.on_ai_reject", "drop")
    k = max(1, int(s.get("review.self_consistency_k", 3)))
    temp = float(s.get("review.sample_temperature", 0.7))
    scope = str(s.get("review.ai_scope", "additive"))
    second_on = bool(s.get("review.second_reviewer", False))
    budget = _budget_left(kb)
    used = 0
    plans: list[Plan] = []
    from .llm import BudgetExceeded
    from .routing import JobDeferred, for_job
    llm2 = for_job(llm, "review_second") if second_on else None
    new_sources: set[str] | None = None
    week = dict(_audits_this_week(kb))
    audits: dict[str, int] = {}

    def second(c, p, v):                        # E7: the second reviewer (another model family)
        nonlocal used
        if llm2 is None:
            return
        v.second = review_fact(llm2, store, onto, c, p, 1)
        used += 1

    for c in cands:
        if c.get("flags") or c.get("status") not in (None, "candidate"):
            continue
        if "decision" not in c:                      # D4: one short call when the entity has comparable facts
            from .facts import decide_fact
            try:
                d = decide_fact(llm, store, onto, c, s, s.get("facts.fuzzy_merge_threshold", 92),
                                s.get("facts.fuzzy_review_threshold", 80))
            except BudgetExceeded:
                d = None
            if d:
                c["decision"] = d
        p = plan_candidate(store, onto, c, s)
        notes: list[str] = []
        if "alias" in p.kinds:                   # name pairs: the AI decides too (shadow; earned: may merge)
            from . import name_review
            try:
                nr = name_review.review_alias_pairs(kb, store, c, p, llm, k, temp, budget - used)
            except JobDeferred:
                nr = {"calls": 0, "merged": [], "notes": ["name pairs: AI decision waits for an agent"]}
            except BudgetExceeded:
                p.route, p.why = "deferred", "LLM budget reached"
                plans.append(p)
                break
            used += nr["calls"]
            notes = nr["merged"] + nr["notes"]
            if c.get("name_merges"):
                p = plan_candidate(store, onto, c, s)        # now planned on the existing entity
        p.name_notes = notes
        if p.decision_why:
            force_human = {**force_human, c["id"]: [p.decision_why]}
        p.mode = strictest([mode(s, kk) for kk in p.kinds])
        pre = ""
        if c["id"] in force_human:
            p.mode, p.why = "human", "; ".join(force_human[c["id"]])
        if p.mode != "human":                     # from an imported AI-built KB page (importkb.py): a person decides
            from .sources import is_imported
            if is_imported(kb.registry.record(str(c.get("cite", "")).split("@", 1)[0])):
                p.mode, p.why = "human", "from an imported AI-built KB page (unverified material)"
        if p.mode != "human":                     # safety.py: hidden instructions, or about the KB itself
            from . import safety
            sf = safety.candidate_flags(kb, c)
            if sf:
                p.mode, p.why = "human", "safety: " + "; ".join(sf)
        # Y3: claim checker (nli.py) or the verify pass doubts the fact -> no approval without a person
        qf = quality_flags(c)
        if qf and p.mode in ("auto", "ai"):
            p.mode, p.why = "human", "; ".join(qf)
        # E6: the AI approves on its own only additive, cited facts; the rest: AI advises, a person decides
        if p.mode == "ai" and scope == "additive":
            bad = sorted(p.kinds & NON_ADDITIVE)
            if bad or not (c.get("quote") and c.get("cite")):
                p.mode = "shadow"
                pre = (f"{', '.join(bad)}: " if bad else "no quote: ") + "stays with a person ([review] ai_scope) - "
        if p.mode == "auto":
            p.route = "main"
            p.row = decision_row(p.fid, p.fact_kind, p.item, "approve", "auto", None,
                                 [f"auto rule for {', '.join(sorted(p.kinds))}"])
        elif p.mode == "shadow":
            # AI advises, a person decides: always to the merge request, verdict shown after the first call
            p.route = "human"
            if used >= budget:
                p.why = pre + "shadow mode: AI review budget for today reached; no AI advice"
            else:
                try:
                    v = review_fact(llm, store, onto, c, p, k, temp)
                    used += 1
                    second(c, p, v)
                except JobDeferred as e:
                    p.route, p.why = "deferred", str(e)
                    plans.append(p)
                    continue
                except BudgetExceeded:
                    p.route, p.why = "deferred", "LLM budget reached"
                    plans.append(p)
                    break
                p.verdict, p.audit = v, True
                p.why = pre + ai_says(v)
                p.row = decision_row(p.fid, p.fact_kind, p.item, v.decision, v.by, v.confidence, v.reasons,
                                     audit=True, shadow=True, verdict=v)
        elif p.mode == "ai":
            if used >= budget:
                p.route, p.why = "human", "AI review budget for today reached"
            else:
                try:
                    v = review_fact(llm, store, onto, c, p, k, temp)
                    used += 1
                except JobDeferred as e:
                    p.route, p.why = "deferred", str(e)
                    plans.append(p)
                    continue
                except BudgetExceeded:
                    p.route, p.why = "deferred", "LLM budget reached"
                    plans.append(p)
                    break
                p.verdict = v
                t, _src = threshold(kb, p.fact_kind)
                sc = v.score if v.score is not None else v.confidence
                if v.decision == "approve" and sc >= t:
                    merge = (v.subject_same_as or v.object_same_as) and scope == "additive"
                    try:
                        second(c, p, v)
                    except JobDeferred as e:
                        p.route, p.why = "deferred", str(e)
                        plans.append(p)
                        continue
                    except BudgetExceeded:
                        p.route, p.why = "deferred", "LLM budget reached"
                        plans.append(p)
                        break
                    v2 = v.second
                    if merge:
                        p.route, p.why = "human", "AI suggests a name is an existing entity (merge): a person decides"
                    elif v2 is not None and not (v2.decision == "approve" and v2.confidence >= t):
                        p.route = "human"
                        p.why = f"second reviewer disagrees ({v2.by}: {v2.decision} {v2.confidence:.2f}) - " + ai_says(v)
                    else:
                        if new_sources is None and s.get("review.audit_new_sources", True):
                            new_sources = _cited_sources(store)
                        why = audit_reasons(kb, p, v, t, rate, new_sources, week)
                        p.audit = bool(why)
                        p.route = "human" if p.audit else "main"
                        p.why = (f"audit ({', '.join(why)}) - " + ai_says(v)) if p.audit else "AI-approved"
                        if p.audit:
                            week[p.fact_kind] = int(week.get(p.fact_kind, 0)) + 1
                            audits[p.fact_kind] = audits.get(p.fact_kind, 0) + 1
                elif v.decision == "reject" and sc >= t:
                    p.route = "rejected" if on_reject == "drop" else "human"
                    p.why = "AI rejected: " + "; ".join(v.reasons)[:200]
                else:
                    p.route = "human"
                    p.why = (f"AI {v.decision} with score {sc:.2f} (needs {t:.2f}): " + "; ".join(v.reasons))[:250]
                p.row = decision_row(p.fid, p.fact_kind, p.item, v.decision if sc >= t else "escalate",
                                     v.by, v.confidence, v.reasons, p.audit, verdict=v)
        else:
            p.route = "human"
            p.why = p.why or f"policy: {', '.join(sorted(kk for kk in p.kinds if mode(s, kk) == 'human'))} -> person"
        if qf and p.route == "human" and not (p.why or "").startswith(qf[0][:20]):
            p.why = ((p.why + "; ") if p.why else "") + "; ".join(qf)
        if p.name_notes:
            p.why = "; ".join(p.name_notes) + (" - " + p.why if p.why else "")
        plans.append(p)
    if used:
        _spend(kb, used)
    _count_audits(kb, audits)
    if write_log:
        log_decisions(kb.repo_path, [p.row for p in plans if p.row])
    return plans


def approval_for(p: Plan) -> dict | None:
    """What promote() writes on facts applied to main for this plan."""
    if p.route != "main":
        return None
    if p.verdict is not None:
        return {"kind": p.fact_kind, "status": "ai_verified", "verified_by": p.verdict.by,
                "review": p.verdict.as_review(),
                "subject_same_as": p.verdict.subject_same_as, "object_same_as": p.verdict.object_same_as}
    return {"kind": p.fact_kind, "status": "ai_verified", "verified_by": "auto",
            "review": {"by": "auto", "decision": "approve", "confidence": None,
                       "reasons": [f"auto rule for {', '.join(sorted(p.kinds))}"], "prompt_version": None,
                       "at": dt.date.today().isoformat()}}


CAND_KEYS = ("id", "subject", "subject_type", "property", "object", "object_type", "quote", "cite",
             "source_title", "as_of", "as_of_source", "meaning_score", "meaning_flag", "verify")


def remember_pending(kb, plans: list[Plan], branch: str) -> None:
    """Items now waiting for a person; used for the backlog, the review screen (review_screen.py) and
    to log the human decision later."""
    today = dt.date.today().isoformat()
    new = {p.fid: {"kind": p.fact_kind, "item": p.item, "branch": branch, "since": today, "audit": p.audit,
                   "ai": p.verdict.as_review() if p.verdict else None, "why": p.why,
                   "cand": {kk: p.cand.get(kk) for kk in CAND_KEYS if p.cand.get(kk) is not None},
                   "subject_id": p.subject_id, "fact_kind": p.fact_kind}
           for p in plans}
    if new:
        update_json(pending_path(kb), lambda d: d.update(new), {})


# ------------------------------------------------------------------ human decisions after merges
def _branch_on_remote(repo: Path, branch: str) -> bool | None:
    r = subprocess.run(["git", "ls-remote", "--heads", "origin", branch], cwd=repo, capture_output=True,
                       text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0:
        return None
    return bool(r.stdout.strip())


def record_human(kb, stamped: dict[str, str]) -> int:
    """Log human decisions: approvals (facts stamped from a merge) and rejections (a merged branch
    no longer contains the fact, or the branch was deleted without merging). Returns rows written."""
    pend = _read_json(pending_path(kb), {})
    if not pend:
        return 0
    rows, done = [], []
    store = kb.store
    merged = set(kb.git.merged_branches()) if pend else set()
    remote_cache: dict[str, bool | None] = {}
    for fid, it in pend.items():
        if fid in stamped:
            rows.append(decision_row(fid, it["kind"], it["item"], "approve", f"human:{stamped[fid]}", None,
                                     ["merged"], it.get("audit", False)))
            done.append(fid)
            continue
        br = it.get("branch", "")
        present = store.find_fact(fid) is not None
        if br in merged:
            if not present:
                rows.append(decision_row(fid, it["kind"], it["item"], "reject", "human:unknown", None,
                                         ["removed or changed before merging"], it.get("audit", False)))
                done.append(fid)
            continue
        if br and kb.git.has_remote:
            if br not in remote_cache:
                remote_cache[br] = _branch_on_remote(kb.repo_path, br)
            if remote_cache[br] is False and not present:
                rows.append(decision_row(fid, it["kind"], it["item"], "reject", "human:unknown", None,
                                         ["merge request closed without merging"], it.get("audit", False)))
                done.append(fid)
    if done:
        log_decisions(kb.repo_path, rows)
        update_json(pending_path(kb), lambda d: [d.pop(f, None) for f in done] and None, {})
    return len(rows)


# ------------------------------------------------------------------ backlog for the digest
def backlog(kb, usage: dict[str, int] | None = None) -> list[str]:
    from . import usage as usage_mod
    usage = usage if usage is not None else usage_mod.load(kb)
    pend = _read_json(pending_path(kb), {})
    L = []
    if pend:
        by_kind: dict[str, int] = {}
        for it in pend.values():
            by_kind[it["kind"]] = by_kind.get(it["kind"], 0) + 1
        oldest = min(it.get("since", dt.date.today().isoformat()) for it in pend.values())
        age = (dt.date.today() - dt.date.fromisoformat(oldest)).days
        L.append(f"Waiting for a person: **{len(pend)}** ("
                 + ", ".join(f"{k} {n}" for k, n in sorted(by_kind.items())) + f"); oldest {age} days")
    else:
        L.append("Waiting for a person: 0")
    rows = []
    for e in kb.store.all():
        for f in e.facts:
            if f.get("status") == "ai_verified":
                rows.append((usage.get(f["id"], 0), f["id"], e.name, f["property"], f.get("value"), f.get("verified_by")))
    rows.sort(key=lambda r: (-r[0], r[1]))
    if rows:
        L.append(f"Approved without a person (ai_verified): **{len(rows)}**; most used by agents:")
        L += [f"  - `{fid}` {name} {prop} {val} - used {n}x ({by})" for n, fid, name, prop, val, by in rows[:10]]
    return L


# ------------------------------------------------------------------ pages: shadow advice and human decisions
def page_decision(kb, kind: str, key: str, title: str, body: str, facts_text: str, meta: dict | None = None):
    """Review one generated page by the policy. Returns (route, note, row):
    route 'main' | 'human'; note = what the merge request shows; row = decision-log row or None."""
    m = mode(kb.s, kind)
    if m == "auto":
        return "main", "", None
    if m == "human":
        return "human", "", None
    min_conf, rate = float(kb.s.get("review.ai_min_confidence", 0.8)), float(kb.s.get("review.audit_rate", 0.1))
    v = review_page(kb.shared.llm, title, body, facts_text)
    iid = f"{kind}:{key}"
    if m == "shadow":
        return "human", ai_says(v), decision_row(iid, kind, title, v.decision, v.by, v.confidence, v.reasons,
                                                  audit=True, shadow=True)
    audit = audited(f"{kind}:{key}:{(meta or {}).get('facts_hash', '')}", rate)
    ok = v.decision == "approve" and v.confidence >= min_conf and not audit
    row = decision_row(iid, kind, title, v.decision if v.confidence >= min_conf else "escalate", v.by,
                       v.confidence, v.reasons, audit)
    note = "" if ok else (("audit sample - " if audit else "") + ai_says(v))
    return ("main" if ok else "human"), note, row


def record_pages_human(kb, pages: dict, decision: str, who: str) -> int:
    """A person merged (approve) or closed (reject) a merge request of pages the AI also judged.
    pages: {item id: {"kind", "title"}} as stored with the branch record."""
    rows = [decision_row(iid, it.get("kind", "wiki_page"), it.get("title", iid), decision, f"human:{who}", None,
                         ["merged" if decision == "approve" else "merge request closed without merging"],
                         audit=True) for iid, it in (pages or {}).items()]
    log_decisions(kb.repo_path, rows)
    return len(rows)


# ------------------------------------------------------------------ meaning check (cited sentences)
_FID = __import__("re").compile(r"f-[0-9a-f]{8}")
_FOOTREF = __import__("re").compile(r"\[\^([\w\-]+)\]")
_FOOTDEF = __import__("re").compile(r"^\[\^([\w\-]+)\]:\s*(.*)$")
_STOP_HEADINGS = ("## facts used", "## evidence", "## links", "## sources", "## עובדות בשימוש", "## notes", "## הערות")


def cited_sentences(body: str) -> list[tuple[str, list[str]]]:
    """(sentence, fact ids) for every sentence that cites facts, inline [f-...] or as a footnote
    [^n] whose definition names fact ids. Headings, lists of facts and link lines are skipped."""
    from .answers import SENT_RE
    notes: dict[str, list[str]] = {}
    for line in body.splitlines():
        m = _FOOTDEF.match(line.strip())
        if m:
            notes[m.group(1)] = _FID.findall(m.group(2))
    out = []
    skip = False
    for line in body.splitlines():
        t = line.strip()
        low = t.lower()
        if low.startswith("#"):
            skip = low.startswith(_STOP_HEADINGS)
            continue
        if skip or not t or _FOOTDEF.match(t) or low.startswith(("links:", "|", "- `f-")):
            continue
        for sent in SENT_RE.split(t):
            ids = _FID.findall(sent) + [f for k in _FOOTREF.findall(sent) for f in notes.get(k, [])]
            if ids:
                out.append((sent.strip(), list(dict.fromkeys(ids))))
    return out


def meaning_check(kb, kind: str, key: str, body: str, store: EntityStore | None = None,
                  rate: float | None = None) -> dict:
    """Does each cited sentence say what its facts say (no overstatement, no added numbers or
    qualifiers)? Checks a deterministic sample ([review] meaning_check_rate) in one LLM call.
    Returns {"checked": n, "flagged": [{"sentence", "fact_ids", "problem"}], "rows": [...]}"""
    from .entities import fact_sentence
    from . import nli
    store = store or kb.store
    eng = nli.engine(kb.s)
    if eng == "off":
        return {"checked": 0, "flagged": [], "rows": []}
    scorer = nli.get_scorer(kb.s) if eng in ("hhem", "fake") else None
    if scorer is not None:
        return _meaning_check_nli(kb, kind, key, body, store, scorer)
    rate = float(kb.s.get("review.meaning_check_rate", 0.2)) if rate is None else rate
    sents = [(t, ids) for t, ids in cited_sentences(body) if audited(f"meaning:{key}:{mdstore.sha(t, 12)}", rate)]
    out: dict = {"checked": 0, "flagged": [], "rows": []}
    if not sents:
        return out
    blocks = []
    for n, (t, ids) in enumerate(sents, 1):
        facts = []
        for fid in ids:
            hit = store.find_fact(fid)
            if hit:
                e, f = hit
                q = ((f.get("evidence") or [{}])[0]).get("quote", "")
                facts.append(f"{fid}: {fact_sentence(e, f, store)} | quote: \"{q[:300]}\"")
            else:
                facts.append(f"{fid}: (unknown fact)")
        blocks.append(f"{n}. SENTENCE: {t}\n   FACTS:\n   " + "\n   ".join(facts))
    by = f"ai:{getattr(kb.shared.llm, 'model', 'llm')}"
    try:
        ans = kb.shared.llm.json("meaning", prompts.MEANING_SYSTEM,
                                 prompts.as_data("cited sentences and their facts", "\n".join(blocks)))
    except Exception as e:
        from .llm import BudgetExceeded
        from .routing import JobDeferred
        if isinstance(e, BudgetExceeded) and not isinstance(e, JobDeferred):
            raise
        return out                                  # failed, or waiting for an agent: not checked
    checks = {int(c.get("n", 0)): c for c in (ans.get("checks") or []) if isinstance(c, dict)} \
        if isinstance(ans, dict) else {}
    out["checked"] = len(sents)
    for n, (t, ids) in enumerate(sents, 1):
        c = checks.get(n, {})
        ok = c.get("ok", True) is not False
        problem = str(c.get("problem") or "")[:200]
        if not ok:
            out["flagged"].append({"sentence": t, "fact_ids": ids, "problem": problem})
        out["rows"].append(decision_row(f"meaning:{key}:{mdstore.sha(t, 12)}", "meaning", f"{kind} {key}: {t[:200]}",
                                        "approve" if ok else "reject", by, None,
                                        [problem] if problem else ["sentence matches its facts"]))
    return out


def quality_flags(c: dict) -> list[str]:
    """Doubts about a candidate from extraction: claim-checker score below the threshold
    (nli.py) or the verify pass found the quote only partly supports it."""
    out = []
    if c.get("meaning_flag"):
        out.append(str(c["meaning_flag"]))
    if c.get("property_mapping") in ("similar", "llm"):
        out.append(f"relation name '{c.get('property_mapped_from')}' mapped to '{c.get('property')}' "
                   f"({c['property_mapping']}): check the meaning")
    if c.get("verify") == "partial":
        out.append("verify pass: quote only partly supports this" + (f" ({c['verify_reason']})" if c.get("verify_reason") else ""))
    return out


_CITE_MARK = __import__("re").compile(r"\[\^[\w\-]+\]|\[f-[0-9a-f]{8}\]|\[doc-[^\]]+\]")


def _meaning_check_nli(kb, kind: str, key: str, body: str, store: EntityStore, scorer) -> dict:
    """Claim checker on EVERY cited sentence (cheap on CPU): premise = the quotes of its cited facts,
    hypothesis = the sentence without citation marks. Below [meaning] threshold -> flagged."""
    from . import nli
    out: dict = {"checked": 0, "flagged": [], "rows": []}
    sents = cited_sentences(body)
    pairs, keep = [], []
    for t, ids in sents:
        quotes = []
        for fid in ids:
            hit = store.find_fact(fid)
            if hit:
                quotes += [ev.get("quote", "") for ev in (hit[1].get("evidence") or [])[:2]]
        if quotes:
            pairs.append((" ".join(q for q in quotes if q), _CITE_MARK.sub("", t).strip()))
            keep.append((t, ids))
    if not pairs:
        return out
    try:
        scores = scorer.score(pairs)
    except Exception:
        return out
    thr = nli.threshold(kb.s)
    by = f"nli:{getattr(scorer, 'name', 'nli')}"
    out["checked"] = len(keep)
    for (t, ids), sc in zip(keep, scores):
        ok = sc >= thr
        problem = "" if ok else f"claim checker {sc:.2f} < {thr:.2f}: the cited facts may not say this"
        if not ok:
            out["flagged"].append({"sentence": t, "fact_ids": ids, "problem": problem})
        out["rows"].append(decision_row(f"meaning:{key}:{mdstore.sha(t, 12)}", "meaning", f"{kind} {key}: {t[:200]}",
                                        "approve" if ok else "reject", by, round(float(sc), 3),
                                        [problem] if problem else ["sentence matches its facts"]))
    return out


def remove_sentences(body: str, sentences: list[str]) -> str:
    """Drop flagged sentences from a page (an AI-approved page must not overstate its facts)."""
    for t in sentences:
        body = body.replace(" " + t, "").replace(t + " ", "").replace(t, "")
    return "\n".join(l for l in body.splitlines() if l.strip() not in (".",)) + ("\n" if body.endswith("\n") else "")

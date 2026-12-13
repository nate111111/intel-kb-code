"""Model tiers and routing, the agent work queue, and review items E2, E3, E5, E6, E7.
Run: python -m pytest -q tests/test_routing_review.py   (no network, fake LLM)."""
from __future__ import annotations

import asyncio
import datetime as dt
import json

import pytest

from intelkb import agentjobs, config, evaluate, review, review_screen, routing
from intelkb.config import Settings
from intelkb.llm import FakeLLM, LLMError
from test_review import CLASH, ONE_DOC, decisions, make_env

NO_EXTRA_AUDITS = "audit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0"


# ------------------------------------------------------------------ tiers
def test_tier_bundles_sizes_below_user_settings(tmp_path):
    s = config.load(overrides={"llm": {"tier": "small"}})
    assert s.get("llm.tier") == "small" and s.get("facts.chunk_tokens") == 1000
    assert s.get("review.self_consistency_k") == 3 and routing.enabled(s)
    assert routing.chain(s, "judge") == ["agents", "api:main"] and routing.chain(s, "card") == ["api:main"]
    st = tmp_path / "settings.toml"
    st.write_text('[llm]\ntier = "tiny"\n[facts]\nchunk_tokens = 900\n', encoding="utf-8")
    s2 = config.load(st)
    assert s2.get("facts.chunk_tokens") == 900                    # your own value wins over the tier
    assert routing.chain(s2, "wiki") == ["agents", "off"]
    with pytest.raises(ValueError, match="Unknown \\[llm\\] tier"):
        config.load(overrides={"llm": {"tier": "huge"}})
    plain = config.load()
    assert not routing.enabled(plain) and not plain.get("llm.tier")


def _router(extra_llm: dict | None = None, jobs: dict | None = None, **top) -> routing.Router:
    s = config.load(overrides={"llm": {"provider": "openai_compatible", "context_tokens": 4000, "max_output": 500,
                                       "endpoints": [{"name": "big", "base_url": "http://big/v1", "model": "big-1",
                                                      "context_tokens": 100000}],
                                       "jobs": jobs or {}, **(extra_llm or {})}, **top})
    return routing.Router(s, clients={})


class _Client:
    def __init__(self, name, fail=False):
        self.name, self.fail, self.calls, self.budget, self.quarantined, self.seen = name, fail, 0, None, [], []

    def json(self, task, system, user, schema=None):
        self.calls += 1
        self.seen.append(task)
        if self.fail:
            raise LLMError("down")
        return {"by": self.name}


def test_router_chain_fallback_context_and_off():
    r = _router(jobs={"default": ["api:main", "api:big"], "discover": ["off"]})
    r.clients = {"main": _Client("main", fail=True), "big": _Client("big")}
    assert r.json("facts", "sys", "short text") == {"by": "big"}
    assert ("facts", "api:main", "failed: LLMError") in r.route_log and r.calls == 2
    r.clients["main"].fail = False
    assert r.json("facts", "sys", "x" * 20000) == {"by": "big"}      # does not fit main's 4000 tokens
    assert ("facts", "api:main", "skipped: context") in r.route_log
    with pytest.raises(routing.JobOff):
        r.json("discover", "sys", "x")
    # the card prompt is shrunk to fit the smallest endpoint the card job may use
    assert r.clamped.get("llm.max_input_chars") and r.settings.get("llm.max_input_chars") < 60000
    r.budget = r.calls
    from intelkb.llm import BudgetExceeded
    with pytest.raises(BudgetExceeded):
        r.json("facts", "sys", "short")


def test_router_agents_off_is_skipped_and_reported():
    r = _router(jobs={"judge": ["agents", "api:main"]})
    r.clients = {"main": _Client("main")}
    assert r.json("eval_judge", "sys", "x") == {"by": "main"}
    assert ("judge", "agents", "skipped: [agent_jobs] enabled = false") in r.route_log
    assert any("agent_jobs" in p for p in routing.problems(r.settings))
    bad = _router(jobs={"card": ["api:nope"], "x": ["weird"]})
    probs = " ".join(routing.problems(bad.settings))
    assert "endpoint 'nope' is not defined" in probs and "unknown job" in probs


# ------------------------------------------------------------------ agent work queue
J1, J2, J3 = "a" * 24, "b" * 24, "c" * 24          # job ids have the routing.job_key form (24 hex)

def test_agent_queue_claim_submit_check_and_expiry(tmp_path, monkeypatch):
    s = config.load(overrides={"agent_jobs": {"enabled": True, "max_attempts": 2}})
    q = agentjobs.Queue(tmp_path / "jobs", s)
    schema = {"type": "object", "required": ["facts"], "properties": {"facts": {"type": "array"}}}
    got = q.get(J1, "facts", "facts", "do it", "TEXT: Core Banking is owned by Finance IT.", schema)
    assert got.status == "waiting" and q.status()["pending"]["total"] == 1
    rec = q.claim(["facts"], "worker-1")
    assert rec and rec["agent"] == "worker-1" and q.claim(None, "worker-2") is None    # nobody else gets it
    bad = q.submit(J1, {"facts": [{"quote": "Core Banking is owned by Treasury."}]}, "worker-1")
    assert not bad["ok"] and "quote not found" in bad["problems"][0] and bad["attempts_left"] == 1
    assert not q.submit(J1, {"nope": 1}, "worker-1")["ok"]                          # schema; now failed
    assert q.get(J1, "facts", "facts", "", "", None).status == "failed"
    q.get(J2, "facts", "facts", "do it", "TEXT: Core Banking is owned by Finance IT.", schema)
    q.claim(None, "w")
    ok = q.submit(J2, '```json\n{"facts": [{"quote": "Core Banking is owned by Finance IT."}]}\n```', "w", "glm-5.3-flash")
    assert ok["ok"]
    done = q.get(J2, "facts", "facts", "", "", None)
    assert done.status == "done" and done.model == "glm-5.3-flash" and done.result["facts"]
    # an expired lease goes back to the queue; a job nobody does fails after max_wait_hours
    q.get(J3, "card", "card", "s", "u", None)
    r3 = q.claim(None, "slow")
    r3["lease_until"] = "2000-01-01T00:00:00"
    q._write("claimed", r3)
    assert q.reclaim() == 1 and q.find(J3)[0] == "pending"
    r3 = q.find(J3)[1]
    r3["created"] = "2000-01-01T00:00:00"
    q._write("pending", r3)
    assert q.get(J3, "card", "card", "s", "u", None).status == "expired"


def test_router_defers_to_agents_then_uses_result(tmp_path):
    s = config.load(overrides={"agent_jobs": {"enabled": True}, "llm": {"jobs": {"judge": ["agents", "off"]}}})
    agentjobs.CURRENT.set(tmp_path / "jobs")
    r = routing.Router(s)
    with pytest.raises(routing.JobDeferred) as ei:
        r.json("eval_judge", "grade it", "QUESTION: q\nANSWER: a", {"type": "object"})
    q = agentjobs.Queue(tmp_path / "jobs", s)
    rec = q.claim(["judge"], "claude-worker")
    assert rec["id"] == ei.value.job_id and "grade it" in agentjobs.prompt_for(rec)["system"]
    assert q.submit(rec["id"], {"score": 2, "reason": "ok"}, "claude-worker", "glm-5.3-flash")["ok"]
    assert r.json("eval_judge", "grade it", "QUESTION: q\nANSWER: a", {"type": "object"}) == {"score": 2, "reason": "ok"}
    assert r.stamp("judge")["model"] == "glm-5.3-flash"


def _fake_agent(kb, n=50):
    """A stand-in for a Claude-led worker: take every job and answer it like the fake model."""
    q = agentjobs.Queue(agentjobs.jobs_dir(kb.s, kb.name), kb.s)
    fake, done = FakeLLM(kb.s), 0
    for _ in range(n):
        rec = q.claim(None, "worker")
        if not rec:
            break
        _r = q.submit(rec["id"], fake._fake_json(rec["task"], rec["system"], rec["user"]), "worker", "glm"); assert _r["ok"], (rec["task"], _r)
        done += 1
    return done


def test_pipeline_waits_for_agents_then_resumes(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC,
                     "[agent_jobs]\nenabled = true\n[llm.jobs]\ncard = [\"agents\"]\nfacts = [\"agents\"]")
    assert isinstance(kb.shared.llm, routing.Router)
    log = nightly(kb, ignore_window=True)
    assert log.agent_jobs and not log.merge_requests and not log.failed, log.failed
    assert _fake_agent(kb) >= 1
    log2 = nightly(kb, ignore_window=True)
    assert not log2.failed, log2.failed
    if not log2.merge_requests:                  # facts were queued after the card: one more round
        assert _fake_agent(kb) >= 1
        log2 = nightly(kb, ignore_window=True)
    assert log2.merge_requests, log2
    q = agentjobs.Queue(agentjobs.jobs_dir(kb.s, kb.name), kb.s)
    assert not q.deferred_sources() and q.status()["done"]["total"] >= 2


def test_mcp_job_tools_only_when_enabled(tmp_path, monkeypatch):
    from intelkb import server
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC)
    names = {t.name for t in asyncio.run(server.build(s).list_tools())}
    assert "next_job" not in names and "report_wrong_fact" in names and len(names) == 16   # classic tools
    s.data.setdefault("agent_jobs", {})["enabled"] = True
    srv = server.build(s)
    names = {t.name for t in asyncio.run(srv.list_tools())}
    assert {"next_job", "submit_job", "job_status"} <= names and len(names) == 19
    from test_review import _call
    assert _call(srv, "next_job", {"agent": "w"})["job_id"] is None


# ------------------------------------------------------------------ E2: samples, score, calibration
def test_combine_samples_into_score():
    V = review.Verdict
    v = review.combine([V("approve", 0.9, ["a"], "ai:m"), V("approve", 0.8, ["b"], "ai:m"),
                        V("reject", 0.7, ["c"], "ai:m")], {"meaning_score": 0.95})
    assert v.decision == "approve" and v.samples == ["approve", "approve", "reject"]
    assert v.confidence == 0.85 and v.score == 0.667                  # 2 of 3 samples agree: the weakest
    assert review.combine([V("approve", 0.9, [], "x"), V("reject", 0.9, [], "x")]).decision == "escalate"
    low = review.combine([V("approve", 0.95, [], "x")], {"meaning_score": 0.4})
    assert low.score == 0.4                                            # the claim checker doubts it
    assert review.combine([V("approve", 0.95, [], "x")], {"verify": "partial"}).score == 0.0


def _pairs_rows(n_ok, n_bad, score, kind="new_fact", start=0, at="2026-12-01T10:00:00", shadow=True):
    rows = []
    for i in range(start, start + n_ok + n_bad):
        rows.append({"id": f"x{i}", "kind": kind, "item": "i", "decision": "approve", "by": "ai:m",
                     "confidence": score, "score": score, "reasons": [], "at": at, "audit": True, "shadow": shadow})
        rows.append({"id": f"x{i}", "kind": kind, "item": "i", "by": "human:N", "confidence": None, "reasons": [],
                     "decision": "reject" if i - start < n_bad else "approve", "at": at, "audit": True})
    return rows


def test_calibrate_sets_threshold_from_shadow_data(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\ncalibrate_min_items = 50")
    rows = _pairs_rows(60, 6, 0.6) + _pairs_rows(200, 0, 0.95, start=1000)
    f = tmp_path / "d.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    out = evaluate.calibrate(kb, f)
    nf = out["kinds"]["new_fact"]
    assert nf["threshold"] == 0.95 and nf["false_approvals"] == 0 and nf["upper_bound"] <= 0.02
    assert review.threshold(kb, "new_fact") == (0.95, "calibrated")
    assert review.threshold(kb, "alias")[1].startswith("ai_min_confidence")
    kb.s.data["review"]["min_score"] = 0.7
    assert review.threshold(kb, "new_fact") == (0.7, "min_score")


# ------------------------------------------------------------------ E3: stricter rule to leave shadow
def test_agreement_statistics():
    allapp = [("approve", "approve")] * 95 + [("approve", "reject")] * 5
    assert evaluate.kappa(allapp) == 0.0 and evaluate.scott_pi(allapp) < 0   # misleading when all approve
    assert evaluate.gwet_ac1(allapp) > 0.89                                     # AC1 stays meaningful
    assert 0.0098 < evaluate.upper_bound(0, 300) < 0.0101                       # 0 in 300: up to 1%
    assert 0.029 < evaluate.upper_bound(0, 100) < 0.031
    assert evaluate.upper_bound(3, 3) == 1.0 and evaluate.upper_bound(0, 0) is None


def test_leave_shadow_needs_two_periods_and_300_rejections():
    today = dt.date(2026, 12, 20)
    rule = {"metric": "ac1", "min_agreement": 0.8, "min_rejected": 300, "max_false_approve": 0.02,
            "periods": 2, "period_days": 14, "min_pairs_per_period": 50}

    def pairs(n_app, n_rej, day, fa=0):
        return ([{"ai": "approve", "human": "approve", "at": f"{day}T10:00:00"}] * n_app
                + [{"ai": "reject", "human": "reject", "at": f"{day}T10:00:00"}] * (n_rej - fa)
                + [{"ai": "approve", "human": "reject", "at": f"{day}T10:00:00"}] * fa)
    good = pairs(200, 150, "2026-12-15") + pairs(200, 150, "2026-12-01")
    res = evaluate.leave_shadow(good, rule, today)
    assert res["ok"], res["why_not"]
    one = evaluate.leave_shadow(pairs(200, 300, "2026-12-15"), rule, today)
    assert not one["ok"] and "decisions" in one["why_not"][0]          # only one period of data
    leaky = evaluate.leave_shadow(pairs(200, 150, "2026-12-15", fa=5) + pairs(200, 150, "2026-12-01"), rule, today)
    assert not leaky["ok"] and "upper bound" in leaky["why_not"][-1]


def test_fallback_to_shadow_when_audits_fail(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review.kinds]\nnew_fact = \"ai\"")
    today = dt.date.today().isoformat() + "T09:00:00"
    rows = _pairs_rows(20, 10, 0.9, at=today, shadow=False)
    f = kb.repo_path / "review" / "decisions.jsonl"
    f.parent.mkdir(parents=True, exist_ok=True)
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n", encoding="utf-8")
    assert review.mode(s, "new_fact") == "ai"
    fb = evaluate.update_fallback(kb)
    assert "new_fact" in fb and review.mode(s, "new_fact") == "shadow"
    assert "switched back to shadow" in evaluate.review_audit_md(evaluate.review_audit(kb))
    kb.s.data["review"]["auto_fallback"] = False
    assert review.mode(s, "new_fact") == "ai"


def test_extra_audits_borderline_new_source_weekly(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC,
                     "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 1")
    monkeypatch.setattr(FakeLLM, "review_reply", {"decision": "approve", "confidence": 0.85, "reasons": ["ok"]})
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    whys = " ".join(v["why"] for v in pend.values())
    assert "borderline score 0.85" in whys and "first fact from this source" in whys
    assert "weekly audit minimum" in whys


# ------------------------------------------------------------------ E6: AI approves only additive facts
def test_ai_scope_additive_keeps_supersede_with_person(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\n" + NO_EXTRA_AUDITS)
    log = nightly(kb, ignore_window=True)
    assert log.ai_approved and log.merge_requests and not [x for x in log.ai_approved if "Supersedes" in x]
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert any(v["kind"] == "supersede" and "ai_scope" in v["why"] for v in pend.values())


# ------------------------------------------------------------------ E7: second reviewer
def test_second_reviewer_must_agree(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC,
                     "[review]\npreset = \"balanced\"\nsecond_reviewer = true\n" + NO_EXTRA_AUDITS +
                     "\n[[llm.endpoints]]\nname = \"other\"\nbase_url = \"http://other/v1\"\nmodel = \"other-family\"\n"
                     "[llm.jobs]\nreview_second = [\"api:other\"]")

    class Skeptic(FakeLLM):
        def _fake_json(self, task, system, user):
            if task == "review":
                self.calls += 1
                return {"decision": "reject", "confidence": 0.9, "reasons": ["second model: not stated"]}
            return super()._fake_json(task, system, user)
    kb.shared.llm.clients["other"] = Skeptic(s)
    log = nightly(kb, ignore_window=True)
    assert not log.ai_approved and log.merge_requests
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert pend and all("second reviewer disagrees" in v["why"] for v in pend.values() if v["kind"] == "new_fact")
    rows = [r for r in decisions(kb) if r.get("second")]
    assert rows and rows[0]["second"]["decision"] == "reject"
    assert not routing.problems(s)                        # another model: no warning


# ------------------------------------------------------------------ E5: review screen
def test_mr_note_hides_ai_verdict():
    s = Settings(data={"review": {}}, base_dir=None)
    assert review.mr_note(s, "AI says: approve 0.90 - fine") == "AI verdict hidden until your own call (intelkb review-session)"
    assert review.mr_note(s, "safety: odd text | AI says: approve 0.9").startswith("safety: odd text | AI verdict hidden")
    s.data["review"]["show_ai_verdict"] = "always"
    assert review.mr_note(s, "AI says: approve 0.90") == "AI says: approve 0.90"


def test_review_session_evidence_first_then_ai(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review_screen]\ndouble_review_rate = 0.0\n"
                     "counter_evidence_rate = 1.0")
    log = nightly(kb, ignore_window=True)                       # shadow: everything waits for a person
    body = (kb.s.kb_index(kb.name) / "pending")
    mr = next(body.glob("*.md")).read_text(encoding="utf-8")
    assert "AI says" not in mr and "AI verdict hidden" in mr
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    facts_ = [f for f, v in pend.items() if v["kind"] == "new_fact"]
    assert len(facts_) >= 2
    batch = review_screen.pick_batch(kb, "Nate")
    assert {f for f, _ in batch} == set(pend)
    answers = iter(["a", "y", "r", "y", "1"] + ["s"] * 20)
    said: list[str] = []
    res = review_screen.run_session(kb, "Nate", ask=lambda _p: next(answers), say=said.append)
    text = "\n".join(said)
    assert text.index("Quote:") < text.index("AI said:")          # evidence before the AI's verdict
    assert "The KB also holds" in text
    assert res["decided"] == 2 and len(res["approved"]) == 1 and len(res["rejected"]) == 1
    rows = [r for r in decisions(kb) if r.get("via") == "review-session"]
    assert {r["first_call"] for r in rows} == {"approve", "reject"}
    rej = next(r for r in rows if r["decision"] == "reject")
    assert rej["reason_code"] == "not_in_quote" and rej["by"] == "human:Nate"
    left = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert res["rejected"][0] not in left and res["approved"][0] not in left
    assert res.get("branches", {}).get("rebuilt") or res.get("branches", {}).get("redundant")
    a = evaluate.review_audit(kb)["kinds"]["new_fact"]
    assert a["changed_after_ai"] == 0


def test_review_session_time_limit_and_double_review(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review_screen]\ndouble_review_rate = 1.0")
    nightly(kb, ignore_window=True)
    t = iter([0, 0, 0, 10_000] + [10_000] * 50)
    res = review_screen.run_session(kb, "Nate", ask=lambda _p: "a" if _p.strip().startswith("Your") else "y",
                                    say=lambda _x: None, clock=lambda: next(t))
    assert res["decided"] == 1 and res["stopped"] == "time limit"
    fid = res["approved"][0]
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert fid in pend and pend[fid]["screen"] == {"Nate": "approve"}      # waits for a second person
    assert fid not in {f for f, _ in review_screen.pick_batch(kb, "Nate")}
    assert fid in {f for f, _ in review_screen.pick_batch(kb, "Dana")}
    it = pend[fid]
    review_screen.record(kb, fid, it, "Dana", "reject", "reject", "wrong_value", 3.0, "s2")
    left = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert left[fid]["people_disagree"] and left[fid]["settled"]
    a = evaluate.review_audit(kb)["kinds"]["new_fact"]
    assert a["double_reviewed"] == 1 and a["people_agree"] == 0.0


def test_agent_queue_submit_only_by_claimer_and_safe_ids(tmp_path, monkeypatch):
    """Results only for a claimed job from the agent that holds it; job ids must have the hash form;
    a claim that hits a locked file (Windows PermissionError) skips that job."""
    s = config.load(overrides={"agent_jobs": {"enabled": True}})
    q = agentjobs.Queue(tmp_path / "jobs", s)
    q.get(J1, "judge", "judge", "s", "u", None)
    r = q.submit(J1, {"score": 1}, "mallory")
    assert not r["ok"] and "not claimed" in r["problems"][0]           # pending: refused
    assert q.find(J1)[0] == "pending"
    q.claim(None, "worker")
    r = q.submit(J1, {"score": 1}, "mallory")
    assert not r["ok"] and "another agent" in r["problems"][0]
    assert not q.submit(J1, {"score": 1}, "")["ok"]
    for bad in ("../../etc/passwd", "..\\..\\x", "A" * 24, "a" * 23, "", None):
        r = q.submit(bad, {"score": 1}, "worker")
        assert not r["ok"] and "bad job id" in r["problems"][0]
    with pytest.raises(ValueError):
        q._p("pending", "../x")
    assert q.submit(J1, {"score": 1}, "worker")["ok"]
    # a locked pending file: claim moves on instead of failing
    q.get(J2, "judge", "judge", "s", "u", None)
    real = agentjobs.os.replace

    def locked(a, b):
        if str(a).endswith(f"{J2}.json") and "pending" in str(a):
            raise PermissionError("in use")
        return real(a, b)
    monkeypatch.setattr(agentjobs.os, "replace", locked)
    assert q.claim(None, "worker") is None
    monkeypatch.setattr(agentjobs.os, "replace", real)
    assert q.claim(None, "worker")["id"] == J2


def test_job_tools_bind_to_token_agent(tmp_path, monkeypatch):
    from intelkb import agents, server
    from test_review import _call
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC)
    s.data.setdefault("agent_jobs", {})["enabled"] = True
    srv = server.build(s)
    q = agentjobs.Queue(agentjobs.jobs_dir(s, kb.name), s)
    q.get(J1, "judge", "judge", "s", "u", None)
    tok = agents.CURRENT.set(agents.Identity("kb-worker", "agent", ("read", "propose"), "tok-1"))
    try:
        with pytest.raises(Exception) as ei:
            asyncio.run(srv.call_tool("next_job", {"agent": "someone-else"}))
        assert "does not match" in str(ei.value)
        got = _call(srv, "next_job", {"agent": "kb-worker"})
        assert got["job_id"] == J1 and q.find(J1)[1]["agent"] == "kb-worker"
        with pytest.raises(Exception):
            asyncio.run(srv.call_tool("submit_job", {"job_id": J1, "result": {"score": 1}, "agent": "x"}))
        assert _call(srv, "submit_job", {"job_id": J1, "result": {"score": 1}, "agent": "kb-worker"})["ok"]
    finally:
        agents.CURRENT.reset(tok)

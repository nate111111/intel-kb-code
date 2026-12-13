"""Review policy tests: AI reviewer, audits, escalation, strict mode, supersession, history, usage.
Run: python -m pytest -q tests/test_review.py   (no network, fake LLM, fake embeddings)."""
from __future__ import annotations

import asyncio
import datetime as dt
import json
import os
import subprocess
import threading


from intelkb import config, review, usage
from intelkb.llm import FakeLLM


def _ts(day: str) -> float:
    return dt.datetime.fromisoformat(day + "T12:00:00").timestamp()


def make_env(tmp_path, monkeypatch, docs: dict[str, tuple[str, str | None]], extra: str = ""):
    """docs: file name -> (text, modified date or None)."""
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "remote.git")], check=True)
    d = tmp_path / "docs"; d.mkdir()
    for name, (text, day) in docs.items():
        p = d / name
        p.write_text(text, encoding="utf-8")
        if day:
            os.utime(p, (_ts(day), _ts(day)))
    st = tmp_path / "settings.toml"
    st.write_text(f'''[workspace]
root = "{(tmp_path / 'data').as_posix()}"
[[kb]]
name = "t"
git_remote = "{(tmp_path / 'remote.git').as_posix()}"
web_file_url = "https://git/x/{{path}}#{{anchor}}"
[git]
provider = "none"
[llm]
provider = "fake"
[embeddings]
mode = "fake"
[ocr]
mode = "none"
[vision]
mode = "off"
[confluence]
mode = "off"
[search]
sources = ["kb"]
multi_query = 0
[schedule]
priority = "normal"
{extra}
''', encoding="utf-8")
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "intelkb-bot")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "bot@x")
    monkeypatch.setattr(FakeLLM, "review_reply", None)
    s = config.load(st)
    from intelkb.kb import KB, Shared
    kb = KB("t", Shared(s)).ensure()
    (kb.repo_path / "sources.yaml").write_text(f'folders:\n  - path: "{d.as_posix()}"\n', encoding="utf-8")
    return s, kb


def decisions(kb) -> list[dict]:
    p = review.decisions_path(kb.repo_path)
    return [json.loads(x) for x in p.read_text(encoding="utf-8").splitlines()] if p.exists() else []


def all_facts(store):
    return {(e.id, f["property"], str(f["value"])): f for e in store.all() for f in e.facts}


def human_merge(tmp_path, branch: str, name: str = "Nate"):
    human = tmp_path / "human"
    if not human.exists():
        subprocess.run(["git", "clone", "-q", str(tmp_path / "remote.git"), str(human)], check=True)
    env = {**os.environ, "GIT_AUTHOR_NAME": name, "GIT_COMMITTER_NAME": name}
    run = lambda *a: subprocess.run(["git", *a], cwd=human, check=True, capture_output=True, env=env)
    run("fetch", "-q", "origin"); run("checkout", "-q", "main"); run("pull", "-q", "origin", "main")
    run("merge", "-q", "--no-ff", f"origin/{branch}", "-m", "approve")
    run("push", "-q", "origin", "main")


ONE_DOC = {"notes.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n\n"
                        "Payments Gateway depends on Core Banking.\n", "2026-01-10")}


def test_balanced_ai_approves_to_main(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    log = nightly(kb, ignore_window=True)
    assert not log.merge_requests, log.merge_requests
    assert len(log.ai_approved) >= 2
    kb.reload()
    fs = [f for f in all_facts(kb.store).values()]
    assert fs and all(f["status"] == "ai_verified" for f in fs)
    assert all(f["verified_by"] == "ai:fake" and f["review"]["confidence"] == 0.9 for f in fs)
    assert all(f["evidence"][0]["as_of"] == "2026-01-10" and f["evidence"][0]["as_of_source"] == "file_mtime"
               for f in fs)
    rows = decisions(kb)
    assert rows and {r["by"] for r in rows} == {"ai:fake"} and all(r["decision"] == "approve" for r in rows)
    assert set(rows[0]) == {"id", "kind", "item", "decision", "by", "confidence", "reasons", "at", "audit",
                            "score", "samples"}                   # E2: score and the k=3 sample decisions
    digest = next((kb.repo_path / "digests").glob("*.md")).read_text(encoding="utf-8")
    assert "Review backlog" in digest and "ai_verified" in digest
    from intelkb import curator
    assert not [i for i in curator.check(kb) if i.get("severity") != "warning"]
    # a person later approving an ai_verified fact upgrades it
    e = next(e for e in kb.store.all() if any(f["property"] == "owned_by" for f in e.facts))
    f = next(f for f in e.facts if f["property"] == "owned_by")
    f["verified_by"] = "pending-review"
    kb.store.upsert(e)
    curator.stamp_approvals(kb)
    kb.reload()
    f2 = next(f for f in kb.store.get(e.id).facts if f["property"] == "owned_by")
    assert f2["status"] == "single_source" and f2["verified_by"] != "pending-review"


def test_low_confidence_escalates_then_human_decision_logged(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly, poll
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    monkeypatch.setattr(FakeLLM, "review_reply", {"decision": "approve", "confidence": 0.5, "reasons": ["unsure"]})
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests and not log.ai_approved
    rows = decisions(kb)
    assert rows and all(r["decision"] == "escalate" for r in rows)
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert pend and all("score 0.50" in v["why"] for v in pend.values())
    human_merge(tmp_path, log.merge_requests[0]["branch"])
    res = poll(kb)
    assert res["changed"] and res["stamped"] > 0
    rows = decisions(kb)
    human = [r for r in rows if r["by"] == "human:Nate"]
    assert human and all(r["decision"] == "approve" for r in human)
    assert {r["id"] for r in human} <= {r["id"] for r in rows if r["by"] == "ai:fake"}
    assert not json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    kb.reload()
    assert all(f["status"] in ("single_source", "verified") for f in all_facts(kb.store).values())


def test_audit_sample_goes_to_person(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 1.0")
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests and not log.ai_approved
    rows = decisions(kb)
    assert rows and all(r["audit"] is True and r["decision"] == "approve" for r in rows)
    assert review.audited("f-12345678", 0.0) is False
    hits = sum(review.audited(f"f-{i:08x}", 0.1) for i in range(2000))
    assert 120 < hits < 280                      # about 10 %, deterministic


def test_strict_is_old_behaviour(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"strict\"")
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests and not log.ai_approved
    assert not [r for r in decisions(kb) if r["by"].startswith("ai:")]
    kb.reload()
    assert not all_facts(kb.store)               # nothing on main until a person merges
    assert review.mode(s, "new_fact") == "human" and review.mode(s, "add_source") == "auto"


def test_rejected_by_ai_stays_candidate(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    monkeypatch.setattr(FakeLLM, "review_reply", {"decision": "reject", "confidence": 0.95, "reasons": ["no"]})
    log = nightly(kb, ignore_window=True)
    assert log.ai_rejected and not log.merge_requests and not log.ai_approved
    kb.reload()
    assert not all_facts(kb.store)
    assert all(r["decision"] == "reject" for r in decisions(kb))


CLASH = {"notes.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n", "2025-01-15"),
         "other.md": ("# Core Banking 2026\n\nCore Banking is owned by Treasury.\n", "2026-06-01")}


def test_supersede_when_newer(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\nai_scope = \"any\"")
    log = nightly(kb, ignore_window=True)
    assert not log.disputes and log.supersessions, (log.disputes, log.supersessions)
    kb.reload()
    e = kb.store.get("sys/core-banking")
    owned = {f["value"]: f for f in e.facts if f["property"] == "owned_by"}
    old, new = owned["org/finance-it"], owned["org/treasury"]
    assert old["status"] == "superseded" and old["superseded_by"] == new["id"]
    assert old["valid_until"] == "2026-06-01" and new["status"] == "ai_verified"
    assert [f["id"] for f in e.live_facts() if f["property"] == "owned_by"] == [new["id"]]
    assert {r["kind"] for r in decisions(kb)} >= {"supersede"}


def test_dispute_when_same_date(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    same = {k: (v[0], "2026-06-01") for k, v in CLASH.items()}
    s, kb = make_env(tmp_path, monkeypatch, same, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    log = nightly(kb, ignore_window=True)
    assert log.disputes and not log.supersessions and log.merge_requests


def test_dispute_when_handling_is_dispute(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n[facts]\nchange_handling = \"dispute\"")
    log = nightly(kb, ignore_window=True)
    assert log.disputes and not log.supersessions


def test_partial_dates_and_outcome():
    from intelkb.facts import clash_outcome, date_span, norm_date
    assert norm_date("2026-3-5") == "2026-03-05" and norm_date("March 2026") is None
    assert date_span("2026-02") == (dt.date(2026, 2, 1), dt.date(2026, 2, 28))
    s = config.load()
    old = {"id": "f-1", "evidence": [{"as_of": "2025", "as_of_source": "document"}]}
    c = {"as_of": "2025-06-01", "as_of_source": "document"}
    assert clash_outcome(c, [old], s)[0] == "dispute"           # inside the year 2025: unclear
    c = {"as_of": "2026-01-02", "as_of_source": "document"}
    assert clash_outcome(c, [old], s)[:2] == ("supersede", "new_newer")
    c = {"as_of": "2026-01-02", "as_of_source": "ingested"}
    assert clash_outcome(c, [old], s)[0] == "dispute"           # ingest dates are not trusted


def _call(srv, name, args):
    res = asyncio.run(srv.call_tool(name, args))
    blocks = res[0] if isinstance(res, tuple) else res
    if isinstance(blocks, dict):
        return blocks.get("result", blocks)
    content = getattr(blocks, "content", blocks)
    sc = getattr(blocks, "structured_content", None) or getattr(blocks, "structuredContent", None)
    if sc is not None:
        return sc.get("result", sc)
    texts = [getattr(b, "text", "") for b in content]
    if len(texts) == 1:
        return json.loads(texts[0])
    return [json.loads(t) for t in texts]


def test_history_hidden_by_default_and_usage(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    from intelkb.server import build
    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\nai_scope = \"any\"")
    nightly(kb, ignore_window=True)
    srv = build(s)
    ent = _call(srv, "get_entity", {"entity_id_or_name": "sys/core-banking"})
    vals = [f["value"] for f in ent["facts"] if f["property"] == "owned_by"]
    assert vals == ["org/treasury"]
    ent = _call(srv, "get_entity", {"entity_id_or_name": "sys/core-banking", "include_history": True})
    assert sorted(f["value"] for f in ent["facts"] if f["property"] == "owned_by") == ["org/finance-it", "org/treasury"]
    ff = _call(srv, "find_facts", {"property": "owned_by"})
    ff = ff if isinstance(ff, list) else [ff]
    assert [f["value"] for f in ff] == ["org/treasury"]
    fid = ff[0]["id"]
    _call(srv, "explain_fact", {"fact_id": fid})
    u = usage.load(kb)
    assert u[fid] >= 3                           # get_entity x2, find_facts, explain_fact
    ans = _call(srv, "verify_answer", {"answer": f"Core Banking is owned by Finance IT [{ent['facts'][0]['id']}]."})
    assert isinstance(ans, dict)


def test_agent_proposal_goes_through_policy(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    from intelkb.server import build
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    kb.reload()
    sid = kb.registry.all_ids()[0]
    srv = build(s)
    out = _call(srv, "propose_change", {"agent": "t3", "subject": "Payments Gateway", "subject_type": "System",
                                        "property": "owned_by", "value": "Finance IT", "value_type": "Organization",
                                        "quote": "Core Banking is owned by Finance IT.", "source": sid})
    assert out["ok"] and "ai_verified" in out["result"], out


def test_usage_counts_and_mr_order(tmp_path, monkeypatch):
    from intelkb import curator
    from intelkb.facts import Proposal
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC)
    ts = [threading.Thread(target=usage.record, args=(kb, ["f-aaaaaaaa", "f-bbbbbbbb", "not-a-fact"]))
          for _ in range(8)]
    [t.start() for t in ts]; [t.join() for t in ts]
    usage.record(kb, ["f-bbbbbbbb"] * 3)          # duplicates in one call count once
    u = usage.load(kb)
    assert u == {"f-aaaaaaaa": 8, "f-bbbbbbbb": 9}
    props = [Proposal("new_fact", "sys/a", "f-aaaaaaaa", "A"), Proposal("new_fact", "sys/b", "f-bbbbbbbb", "B"),
             Proposal("new_fact", "sys/c", "f-cccccccc", "C")]
    body = curator.mr_body(props, kb.store, kb.citer, "h", usage=u, notes={"f-cccccccc": "policy"})
    assert body.index("`f-bbbbbbbb`") < body.index("`f-aaaaaaaa`") < body.index("`f-cccccccc`")
    assert "Used by agents: 9 times" in body and "Why you see this: policy" in body


def test_policy_settings():
    s = config.load(overrides={"review": {"preset": "balanced", "kinds": {"ontology": "ai", "dispute": "bogus"}}})
    assert review.mode(s, "ontology") == "ai"           # allowed, with a loud warning
    assert review.mode(s, "dispute") == "human"         # invalid values fall back to a person
    assert review.strictest(["auto", "ai"]) == "ai" and review.strictest(["ai", "human"]) == "human"


def test_low_claim_checker_score_blocks_ai_approval(tmp_path, monkeypatch):
    """Y3: a fact the claim checker (nli.py) doubts goes to a person, even when the AI reviewer approves."""
    from intelkb import nli
    from intelkb.pipeline import nightly

    class Low:
        name = "low"

        def score(self, pairs):
            return [0.1 for _ in pairs]
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nli.set_scorer(Low())
    try:
        log = nightly(kb, ignore_window=True)
    finally:
        nli.set_scorer(None)
    assert not log.ai_approved and log.merge_requests
    assert any("claim checker" in x for x in log.to_person)

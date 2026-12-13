"""Integration scenarios across features built by different agents (review, synthesis, search,
revert, backup, reprocess, profiles). Each test runs a realistic chain end to end.
Run: python -m pytest -q tests/test_integration.py   (no network, fake LLM, fake embeddings)."""
from __future__ import annotations

import json
import subprocess

from intelkb import config, curator, review
from intelkb.answers import verify_answer
from intelkb.llm import FakeLLM

from test_review import CLASH, ONE_DOC, all_facts, decisions, human_merge, make_env

HEBREW_DOC = {
    "notes.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n\n"
                 "Payments Gateway depends on Core Banking.\n", "2026-01-10"),
    "סקירה.md": ("# סקירת מערכות\n\nהמערכת הוקמה בירושלים בשנת 2019.\n\n"
                 "צוות התשלומים אחראי על שער התשלומים.\n", "2026-02-01"),
}


def _search(kb, q, layers=None):
    kb.reload()
    kb.index.sync(kb.repo_path, kb.store)
    return kb.searcher().search(q, 10, layers, include_external=False)["results"]


# (a) + (g): shadow nightly -> MR with AI verdicts -> person merges -> poll stamps -> audit counts;
# Hebrew documents searchable with a prefix and citable without niqqud
def test_shadow_cycle_with_hebrew(tmp_path, monkeypatch):
    from intelkb.evaluate import review_audit
    from intelkb.pipeline import nightly, poll
    s, kb = make_env(tmp_path, monkeypatch, HEBREW_DOC)
    assert s.get("review.preset") == "shadow"
    log = nightly(kb, ignore_window=True)
    assert log.merge_requests and not log.ai_approved and not log.failed, log.failed
    mr = log.merge_requests[0]
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert pend and all(v["why"].startswith("AI says:") for v in pend.values())
    human_merge(tmp_path, mr["branch"])
    res = poll(kb)
    assert res["changed"] and res["stamped"] > 0
    kb.reload()
    facts = all_facts(kb.store)
    assert facts and all(f["status"] in ("single_source", "verified") for f in facts.values())
    assert all(f["verified_by"] == "Nate" for f in facts.values())
    a = review_audit(kb)["kinds"]["new_fact"]
    assert a["shadow"] >= 1 and a["agreement"] == 1.0
    # Hebrew: prefix form found by the base word, quote without niqqud verifies
    hits = _search(kb, "ירושלים")
    assert any("בירושלים" in (h.get("text") or "") for h in hits), [h.get("text") for h in hits][:3]
    r = kb.citer.verify("צוות התשלומים אחראי על שער התשלומים.")
    assert r.ok, r.reason
    r2 = kb.citer.verify("צֶוֶות התשלומים אחראי על שער התשלומים.")      # niqqud typed in the quote
    assert r2.ok and r2.quote == "צוות התשלומים אחראי על שער התשלומים."
    # an agent answer citing the approved fact passes verify_answer
    fid = next(f["id"] for f in facts.values() if f["property"] == "depends_on")
    ans = verify_answer(kb, f"Payments Gateway depends on Core Banking [{fid}].")
    assert ans["ok"], ans
    assert not [i for i in curator.check(kb) if i.get("severity") != "warning"]


# (b) + (c): balanced preset -> supersession on main -> revert branch merged by a person -> poll
def test_balanced_supersede_then_revert_merged(tmp_path, monkeypatch):
    from intelkb import revert
    from intelkb.pipeline import nightly, poll
    s, kb = make_env(tmp_path, monkeypatch, CLASH, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\nai_scope = \"any\"")
    log = nightly(kb, ignore_window=True)
    assert log.supersessions and log.ai_approved and not log.merge_requests
    kb.reload()
    owned = {f["value"]: f for f in kb.store.get("sys/core-banking").facts if f["property"] == "owned_by"}
    assert owned["org/finance-it"]["status"] == "superseded" and owned["org/treasury"]["status"] == "ai_verified"
    res = revert.run(kb, "ai", kinds=["supersede"])
    assert res["branch"].startswith("revert/")
    human_merge(tmp_path, res["branch"])
    poll(kb)
    kb.reload()
    owned = {f["value"]: f for f in kb.store.get("sys/core-banking").facts if f["property"] == "owned_by"}
    statuses = {v: f["status"] for v, f in owned.items()}
    assert "retired" in statuses.values(), statuses
    assert [f for f in owned.values() if f["status"] in ("ai_verified", "single_source", "verified")], statuses
    assert "] revert |" in (kb.repo_path / "log.md").read_text(encoding="utf-8")
    assert not [i for i in curator.check(kb) if i.get("severity") != "warning"]


# (d): a finding cites an approved fact; a newer source supersedes it; the next night flags the finding
def test_finding_goes_stale_after_supersession(tmp_path, monkeypatch):
    from intelkb import synthesis
    from intelkb.pipeline import nightly
    docs = {"notes.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n", "2025-01-15")}
    s, kb = make_env(tmp_path, monkeypatch, docs,
                     "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\nai_scope = \"any\"\n[review.kinds]\nfinding = \"auto\"\n"
                     "[answers]\ncitation_level = \"sentence\"")
    nightly(kb, ignore_window=True)
    kb.reload()
    fid = next(f["id"] for f in all_facts(kb.store).values() if f["property"] == "owned_by")
    res = synthesis.propose_finding(kb, "agent-1", "Owner of Core Banking", "Who owns Core Banking?",
                                    f"Core Banking is owned by Finance IT [{fid}].")
    assert res["ok"], res
    kb.reload()
    assert any(f["status"] == "accepted" for f in synthesis.list_findings(kb))
    # a newer document changes the owner
    newer = tmp_path / "docs" / "other.md"
    newer.write_text("# Core Banking 2026\n\nCore Banking is owned by Treasury.\n", encoding="utf-8")
    import os
    import datetime as dt
    t = dt.datetime(2026, 6, 1, 12).timestamp()
    os.utime(newer, (t, t))
    log = nightly(kb, ignore_window=True)
    assert log.supersessions
    kb.reload()
    stale = synthesis.list_findings(kb, stale_only=True)
    assert len(stale) == 1 and "superseded" in " ".join(stale[0]["why"])
    digest = sorted((kb.repo_path / "digests").glob("*.md"))[-1].read_text(encoding="utf-8")
    assert "Stale findings" in digest


# (e): an agent proposal arriving while the nightly run holds the KB is queued, then routed by the next run
def test_agent_proposal_queued_during_nightly_and_routed(tmp_path, monkeypatch):
    from intelkb import proposals
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    extra = tmp_path / "docs" / "q.md"
    extra.write_text("# Q\n\nCore Banking depends on Card Switch.\n", encoding="utf-8")
    nightly(kb, ignore_window=True)                       # ingests q.md (fact may already be extracted)
    kb.reload()
    reg = kb.citer.registry if hasattr(kb.citer, "registry") else kb.registry
    sid = next(i for i in reg.all_ids() if "q.md" in str((reg.record(i).get("origin") or {}).get("key", "")))
    res = curator.agent_proposal(kb, "a1", "Core Banking", "System", "depends_on", "Card Switch",
                                 "Core Banking depends on Card Switch.", sid)
    assert res["ok"], res
    out = proposals.enqueue(kb, "a1", res)
    assert out["status"] == "queued" and list(proposals.queue_dir(kb).glob("*.json"))
    nightly(kb, ignore_window=True)                       # the run opens/routes queued proposals at its end
    assert not list(proposals.queue_dir(kb).glob("*.json"))
    kb.reload()
    assert any(f["property"] == "depends_on" and f["value"] == "sys/card-switch"
               for f in all_facts(kb.store).values())


# (f): the pilot profile keeps the working wiki off; full turns it on
def test_working_wiki_follows_profile(tmp_path, monkeypatch):
    from intelkb.pipeline import nightly
    monkeypatch.setenv("INTELKB_PROFILE", "pilot")
    s, kb = make_env(tmp_path / "p", monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    assert not s.get("working_wiki.enabled")
    nightly(kb, ignore_window=True)
    assert not (kb.repo_path / "wiki" / "working" / "overview.md").exists()
    monkeypatch.setenv("INTELKB_PROFILE", "full")
    s2, kb2 = make_env(tmp_path / "f", monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    assert s2.get("working_wiki.enabled")
    log = nightly(kb2, ignore_window=True)
    assert (kb2.repo_path / "wiki" / "working" / "overview.md").exists(), log.working_pages


# (h): a real night of data (incl. Hebrew and originals) survives backup -> restore -> verify
def test_backup_restore_after_real_night(tmp_path, monkeypatch):
    from intelkb import backup
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, HEBREW_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    ok, lines = backup.drill(s, ["t"])
    assert ok, "\n".join(lines)


# (i): bumping the fact-extraction prompt version makes reprocess pick the sources; identical output = no-op
def test_reprocess_after_prompt_bump(tmp_path, monkeypatch):
    from intelkb import prompts, reprocess
    from intelkb.pipeline import nightly
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    kb.reload()
    before = {k: dict(f) for k, f in all_facts(kb.store).items()}
    old = prompts.PROMPT_VERSIONS["facts"]
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "facts", old.rsplit("-", 1)[0] + "-99")
    plan = reprocess.run(kb, "facts", dry_run=True)
    assert plan, "reprocess found nothing after a prompt version bump"
    reprocess.run(kb, "facts")
    kb.reload()
    after = all_facts(kb.store)
    assert set(after) == set(before)                    # same facts, nothing duplicated or lost
    assert "] reprocess |" in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_doctor_flags_unbuilt_options(tmp_path, monkeypatch, capsys):
    from intelkb import doctor
    s, kb = make_env(tmp_path, monkeypatch, ONE_DOC, "[writes]\nmode = \"append_only\"")
    assert doctor.run(s, [kb]) is False
    out = capsys.readouterr().out
    assert "writes.mode" in out and "not implemented" in out
    s2 = config.load(overrides={})
    assert s2.get("git.raw_layers") == "direct"

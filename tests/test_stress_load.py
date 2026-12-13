"""Stress harness (stress/load.py, stress/soak.py) and the two bugs its first run found."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import pytest

from test_core import env  # noqa: F401  (shared fixture: KB with two markdown docs, fake LLM/embeddings)

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))


def _settings_with(s_path: Path, extra: str) -> None:
    s_path.write_text(s_path.read_text(encoding="utf-8") + "\n" + extra, encoding="utf-8")


def test_entity_id_given_as_value_is_that_entity(env):  # noqa: F811
    """Agents copy fact values ('org/finance-it') from get_entity; that must not create a phantom
    entity named after the id and a false dispute with the real fact."""
    from intelkb import curator, proposals
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    s.data.setdefault("review", {})["preset"] = "balanced"
    s.data["review"].update(audit_min_per_week=0, audit_new_sources=False, audit_borderline_margin=0, ai_scope="any")      # facts land on main (fake AI reviewer)
    nightly(kb, ignore_window=True)
    kb.reload()
    e, f = next((e, f) for e in kb.store.all() for f in e.facts
                if isinstance(f.get("value"), str) and "/" in f["value"] and kb.store.get(f["value"]))
    assert kb.store.resolve(f["value"], None)["match"] == f["value"]
    ev = f["evidence"][0]
    res = curator.agent_proposal(kb, "t", e.name, e.type, f["property"], f["value"], ev["quote"], ev["cite"],
                                 None, "", kb.shared.llm)
    assert res["ok"], res
    out = proposals.submit_agent_proposal(kb, "t", res)
    assert "already known" in out.get("result", ""), out
    kb.reload()
    assert kb.store.get(f"thing/{f['value'].replace('/', '-')}") is None


def test_same_proposal_twice_does_not_crash(env, monkeypatch):  # noqa: F811
    """Two identical proposals on one day used to get the same branch name; the second push was
    rejected (non-fast-forward) and the MCP tool crashed. Now: 'already awaiting human review'."""
    from intelkb import curator, proposals
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    s.data.setdefault("review", {})["preset"] = "balanced"
    s.data["review"].update(audit_min_per_week=0, audit_new_sources=False, audit_borderline_margin=0, ai_scope="any")      # facts on main first
    nightly(kb, ignore_window=True)
    s.data["review"]["preset"] = "strict"                        # then every proposal goes to a person
    kb.reload()
    e, f = next((e, f) for e in kb.store.all() for f in e.facts if f.get("evidence"))
    ev = f["evidence"][0]
    outs = []
    for _ in range(2):
        res = curator.agent_proposal(kb, "t", e.name, e.type, f["property"], "Brand New Owner Unit",
                                     ev["quote"], ev["cite"], None, "", kb.shared.llm)
        assert res["ok"], res
        outs.append(proposals.submit_agent_proposal(kb, "t", res))
    assert outs[0].get("status") == "awaiting human review", outs[0]
    assert outs[1].get("status") == "already awaiting human review", outs[1]
    assert outs[0]["branch"] == outs[1]["branch"]


def test_branch_name_taken_on_remote_gets_a_free_name(env):  # noqa: F811
    from intelkb import curator, proposals
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    s.data.setdefault("review", {})["preset"] = "balanced"
    s.data["review"].update(audit_min_per_week=0, audit_new_sources=False, audit_borderline_margin=0, ai_scope="any")      # facts on main first
    nightly(kb, ignore_window=True)
    s.data["review"]["preset"] = "strict"                        # then every proposal goes to a person
    kb.reload()
    e, f = next((e, f) for e in kb.store.all() for f in e.facts if f.get("evidence"))
    ev = f["evidence"][0]
    res = curator.agent_proposal(kb, "t", e.name, e.type, f["property"], "Another New Owner",
                                 ev["quote"], ev["cite"], None, "", kb.shared.llm)
    first = proposals.submit_agent_proposal(kb, "t", res)
    rec = proposals._rec_path(kb, first["branch"])
    data = json.loads(rec.read_text(encoding="utf-8"))
    data["status"] = "closed"                       # closed MR whose branch still exists on the remote
    rec.write_text(json.dumps(data), encoding="utf-8")
    second = proposals.submit_agent_proposal(kb, "t", res)
    assert second.get("status") == "awaiting human review", second
    assert second["branch"] == first["branch"] + "-2"


def test_expectations_flag_wrong_outcomes():
    from stress import load
    flags = load.expectation_flags({"propose:injection": {"ai_verified": 2, "refused": 5},
                                    "cite:exact": {"ok": 9},
                                    "get_entity:missing": {"tool_error:no_entity": 3}})
    assert flags == ["FAIL propose:injection: expected ['awaiting human review', 'busy', 'queued', 'refused', "
                     "'rejected'], got {'ai_verified': 2}"]


@pytest.mark.skipif(os.environ.get("INTELKB_SKIP_SLOW") == "1", reason="slow")
def test_short_load_run(tmp_path, monkeypatch):
    """3 agents for 20 s against a real `intelkb serve` with nightly + poll running alongside."""
    monkeypatch.delenv("INTELKB_PROFILE", raising=False)
    from stress import load
    summ = load.run_load({"kb_workdir": tmp_path / "kb", "init": True, "agents": 3, "minutes": 20 / 60,
                          "nightly_every_s": 12, "poll_every_s": 6, "results": tmp_path / "res",
                          "profile": "full"})
    assert summ["auth"]["ok"], summ["auth"]
    assert summ["calls"] > 30
    assert summ["server"]["alive"] is True
    assert summ["transport_errors"] == 0, summ["errors"]
    assert all(d["over_limit"] == 0 for d in summ["tools"].values())
    assert not [f for f in summ["findings"] if f.startswith("FAIL")], summ["findings"]
    assert Path(summ["result_file"]).exists() and Path(summ["result_file"]).with_suffix(".md").exists()
    assert (summ.get("writers") or {}).get("poll", {}).get("count", 0) >= 1


def test_soak_leak_flags():
    from stress import soak
    rows = [{"round": i, "after": {"server": {"rss_mb": r, "handles": h, "threads": 10}},
             "load": {"findings": []}, "between": {"nightly": {"code": 0, "secs": 1, "tail": ""}}}
            for i, (r, h) in enumerate([(100, 50), (110, 60), (140, 90), (190, 140)], 1)]
    flags = soak.leak_flags(rows)
    assert any("possible leak" in f for f in flags) and any("handles grow" in f for f in flags)

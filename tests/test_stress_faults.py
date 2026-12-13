"""Quick subset of the fault-injection stress test (stress/fake_llm.py, stress/faults.py), plus
regression tests for the bugs it found:
- a document whose snapshot was saved but whose card/facts failed was skipped for ever
- future-dated evidence (clock skew) superseded real values
- doctor did not notice a damaged search index
- disk full crashed nightly with a traceback
"""
from __future__ import annotations

import datetime as dt
import json

import httpx
import pytest

from intelkb import config, prompts
from intelkb.llm import LLM, LLMQuarantined
from stress import faults
from stress.fake_llm import FakeLLMServer, detect_task


@pytest.fixture(scope="module")
def srv():
    with FakeLLMServer(seed=1) as s:
        yield s


def _llm(srv, **llm):
    s = config.load(overrides={"llm": {"provider": "openai_compatible", "base_url": srv.base_url,
                                       "model": "x", "timeout_s": 3, **llm}})
    return LLM(s)


USER = "TEXT:\n[sec1.s1] A\nCore Banking is owned by Finance IT.\n"


def test_fake_server_answers_like_fakellm(srv):
    srv.set_faults()
    out = _llm(srv).json("facts", prompts.FACTS_SYSTEM, USER)
    assert out["facts"][0]["subject"] == "Core Banking"
    r = httpx.get(srv.base_url + "/models", timeout=5)
    assert r.json()["data"][0]["id"] == "fake-server"


def test_task_detection_without_response_format():
    body = {"messages": [{"role": "system", "content": prompts.REVIEW_SYSTEM + "\nmore"}, {"role": "user", "content": "x"}]}
    assert detect_task(body) == "review"
    body["response_format"] = {"type": "json_schema", "json_schema": {"name": "facts"}}
    assert detect_task(body) == "facts"


@pytest.mark.parametrize("fault", ["think_rate", "fence_rate", "reasoning_only_rate"])
def test_recoverable_reply_formats(srv, fault):
    srv.set_faults(**{fault: 1.0})
    assert _llm(srv).json("facts", prompts.FACTS_SYSTEM, USER)["facts"]
    srv.set_faults()


def test_schema_violation_is_quarantined(srv, tmp_path):
    srv.set_faults(schema_violation_rate=1.0)
    llm = _llm(srv)
    llm.settings = config.load(overrides={"workspace": {"root": str(tmp_path)}, "llm": {"base_url": srv.base_url,
                                                                                         "model": "x"}})
    with pytest.raises(LLMQuarantined):
        llm.json("facts", prompts.FACTS_SYSTEM, USER)
    assert list((tmp_path / "_quarantine").glob("llm-*.jsonl"))
    assert srv.stats()["by_task"]["facts"]["schema_violation"] >= 2
    srv.set_faults()


def test_400_downgrade_keeps_json_mode_when_only_template_kwargs_rejected(srv):
    from intelkb import llm as llm_mod
    llm_mod._UNSUPPORTED.pop(srv.base_url, None)
    srv.set_faults(reject_chat_template_kwargs=True)
    assert _llm(srv).json("facts", prompts.FACTS_SYSTEM, USER)["facts"]
    bad = llm_mod._UNSUPPORTED.get(srv.base_url, set())
    assert "chat_template_kwargs" in bad and "response_format" not in bad and "json_schema" not in bad
    srv.set_faults()


def test_future_dates_never_supersede():
    from intelkb import facts
    s = config.load(overrides={"facts": {"change_handling": "supersede_if_newer"}})
    future = (dt.date.today() + dt.timedelta(days=400)).isoformat()
    old = {"id": "f-1", "evidence": [{"as_of": "2024-01-01", "as_of_source": "document"}]}
    kind, _, _ = facts.clash_outcome({"as_of": future, "as_of_source": "file_mtime"}, [old], s)
    assert kind == "dispute"
    kind, direction, _ = facts.clash_outcome({"as_of": "2025-06-01", "as_of_source": "document"}, [old], s)
    assert (kind, direction) == ("supersede", "new_newer")


def test_document_is_finished_after_llm_outage(srv, tmp_path):
    """Regression: the snapshot was saved before the card; after an outage the document stayed
    'unchanged' for ever and never got a card or facts."""
    r = faults.scenario_llm_outage(tmp_path, None, srv, n=2)
    by = {c["check"]: c for c in r["checks"]}
    assert by["every source carded after recovery"]["ok"], by["every source carded after recovery"]
    assert by["every source has candidates after recovery"]["ok"]


def test_dates_and_injection_scenarios(srv, tmp_path):
    for fn in (faults.scenario_dates, faults.scenario_injection):
        r = fn(tmp_path, None, srv)
        assert r["ok"], json.dumps([c for c in r["checks"] if not c["ok"]], ensure_ascii=False)


def test_corrupt_index_detected_by_doctor(srv, tmp_path):
    r = faults.scenario_corrupt_index(tmp_path, None, srv, n=2)
    assert r["ok"], json.dumps([c for c in r["checks"] if not c["ok"]], ensure_ascii=False)


def test_long_document_is_split_and_progresses(srv, tmp_path):
    """The 10 MB trap (here 0.3 MB): a text without blank lines is split into normal-size parts,
    never one giant prompt (the fake server rejects prompts like a real API), and its facts
    progress night by night under [ingest] max_fact_calls_per_doc_per_night until done."""
    r = faults.scenario_long_document(tmp_path, None, srv, mb=0.3, cap=25)
    assert r["ok"], json.dumps([c for c in r["checks"] if not c["ok"]], ensure_ascii=False)
    assert r["evidence"]["nights"] >= 3 and r["evidence"]["largest_segment"] <= 6000

"""LLM output hardening, extraction recipe, verify pass, claim checker, Excel walker, Docling mapping.
Run: python -m pytest -q tests/test_extraction_parsing.py   (no network, fake LLM)."""
from __future__ import annotations

import json
from types import SimpleNamespace

import httpx
import pytest

from intelkb import config, nli, schemas
from intelkb.llm import LLM, LLMQuarantined, _UNSUPPORTED, _extract_json, strip_thinking


# ------------------------------------------------------------------ LLM hardening
def _llm(tmp_path, extra=""):
    st = tmp_path / "s.toml"
    st.write_text(f'[workspace]\nroot = "{(tmp_path / "data").as_posix()}"\n[llm]\nbase_url = "http://llm.test/v1"\n'
                  f'model = "m"\n{extra}', encoding="utf-8")
    return LLM(config.load(st))


class _Resp:
    def __init__(self, code, payload):
        self.status_code, self._p = code, payload

    def json(self):
        return self._p

    def raise_for_status(self):
        if self.status_code >= 400:
            raise httpx.HTTPStatusError("bad", request=None, response=None)


def _reply(content=None, reasoning=None):
    return _Resp(200, {"choices": [{"message": {"content": content, "reasoning_content": reasoning}}]})


def test_strip_thinking_and_reasoning_fallback(tmp_path, monkeypatch):
    assert strip_thinking("<think>hmm {no}</think>\n{\"a\": 1}") == '{"a": 1}'
    assert _extract_json("<think>x</think>```json\n{\"a\": 2}\n```") == {"a": 2}
    llm = _llm(tmp_path)
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _reply("", '<think>..</think>{"same": true, "reason": "r"}'))
    assert llm.json("same_entity", "SYS", "U") == {"same": True, "reason": "r"}


def test_thinking_off_and_schema_sent_then_downgraded_on_400(tmp_path, monkeypatch):
    _UNSUPPORTED.clear()
    llm = _llm(tmp_path)
    bodies = []

    def post(url, json=None, **k):
        bodies.append(dict(json))
        if json.get("response_format", {}).get("type") == "json_schema":
            return _Resp(400, {})
        return _reply('{"queries": ["a"]}')
    monkeypatch.setattr(httpx, "post", post)
    assert llm.json("rewrite", "SYS", "QUESTION: x") == {"queries": ["a"]}
    assert bodies[0]["chat_template_kwargs"] == {"enable_thinking": False}
    assert bodies[0]["response_format"]["type"] == "json_schema"
    assert bodies[1]["response_format"] == {"type": "json_object"}
    bodies.clear()
    llm.json("rewrite", "SYS", "QUESTION: y")                 # remembered: json_object straight away
    assert bodies[0]["response_format"] == {"type": "json_object"}
    _UNSUPPORTED.clear()
    t = _llm(tmp_path, 'thinking_control = "no_think_tag"\nstructured_output = "none"\n')
    extra, suffix = t.request_extras("facts", schemas.SCHEMAS["facts"])
    assert extra == {} and suffix.strip() == "/no_think"


def test_repair_then_quarantine(tmp_path, monkeypatch):
    _UNSUPPORTED.clear()
    llm = _llm(tmp_path)
    replies = iter(['{"facts": [{"subject": "A"}]}', '{"facts": [{"quote": "q long enough", "subject": "A", '
                                                     '"property": "p", "object": "B"}]}'])
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _reply(next(replies)))
    assert llm.json("facts", "SYS", "TEXT")["facts"][0]["object"] == "B"       # repaired
    monkeypatch.setattr(httpx, "post", lambda *a, **k: _reply("not json at all"))
    with pytest.raises(LLMQuarantined):
        llm.json("facts", "SYS", "TEXT")
    assert llm.quarantined and llm.quarantined[0]["task"] == "facts"
    q = list((tmp_path / "data" / "_quarantine").glob("llm-*.jsonl"))
    assert q and json.loads(q[0].read_text(encoding="utf-8").splitlines()[0])["task"] == "facts"
    assert llm.temperature_for("facts") == 0.1


def test_schema_validator():
    assert schemas.validate({"facts": []}, schemas.SCHEMAS["facts"]) == []
    errs = schemas.validate({"checks": [{"n": 1, "verdict": "maybe"}]}, schemas.SCHEMAS["fact_verify"])
    assert errs and "not one of" in errs[0]
    assert schemas.validate({"decision": "approve", "confidence": True}, schemas.SCHEMAS["review"])


# ------------------------------------------------------------------ extraction recipe
def _snap_env(tmp_path, text, extra=""):
    from intelkb.cite import Citer
    from intelkb.llm import FakeLLM
    from intelkb.ontology import load as load_onto
    from intelkb.parsers import Parsed, Segment
    from intelkb.sources import Registry
    st = tmp_path / "s.toml"
    st.write_text(f'[workspace]\nroot = "{(tmp_path / "data").as_posix()}"\n[llm]\nprovider = "fake"\n{extra}',
                  encoding="utf-8")
    s = config.load(st)
    reg = Registry(tmp_path / "kb")
    snap, _ = reg.save({"key": "file:a", "kind": "file", "title": "A"},
                       Parsed([Segment(text, {"section": "Systems > Core"})], "text"), "h", "A")
    onto = load_onto(config.REPO_ROOT / "kb-template" / "ontology" / "core.ttl")
    return FakeLLM(s), snap, onto, Citer(reg)


def test_extract_prompt_recipe_and_snap(tmp_path):
    from intelkb import facts
    llm, snap, onto, citer = _snap_env(tmp_path, "Core Banking is owned by Finance IT. It runs nightly.")
    data = facts.extract(llm, snap, onto, citer)
    assert [c["object"] for c in data["candidates"]] == ["Finance IT"]
    user_sys = llm.systems["facts"]
    assert "Work evidence first" in user_sys
    span = facts.snap_quote("Core Banking is owned by Finance  IT", "Core Banking is owned by Finance IT. It runs.")
    assert span and span.startswith("Core Banking is owned by Finance")
    assert facts.snap_quote("Something else entirely", "Core Banking is owned by Finance IT.") is None


def test_verify_pass_drops_and_flags(tmp_path, monkeypatch):
    from intelkb import facts
    from intelkb.llm import FakeLLM
    text = "Core Banking is owned by Finance IT. Payments Gateway depends on Core Banking."
    llm, snap, onto, citer = _snap_env(tmp_path, text)
    monkeypatch.setattr(FakeLLM, "verify_reply", {"checks": [{"n": 1, "verdict": "not_supported", "reason": "x"},
                                                             {"n": 2, "verdict": "partial", "reason": "scope"}]})
    data = facts.extract(llm, snap, onto, citer)
    assert len(data["candidates"]) == 1 and data["candidates"][0]["verify"] == "partial"
    assert any("verify pass: not supported" in r["reason"] for r in data["rejected"])
    from intelkb.review import quality_flags
    assert "partly supports" in quality_flags(data["candidates"][0])[0]


def test_claim_checker_scores_facts_and_flags(tmp_path):
    from intelkb import facts
    llm, snap, onto, citer = _snap_env(tmp_path, "Core Banking is owned by Finance IT.")

    class Low:
        name = "low"

        def score(self, pairs):
            return [0.1 for _ in pairs]
    nli.set_scorer(Low())
    try:
        c = facts.extract(llm, snap, onto, citer)["candidates"][0]
    finally:
        nli.set_scorer(None)
    assert c["meaning_score"] == 0.1 and "claim checker" in c["meaning_flag"]


def test_fake_scorer_catches_negation_and_number_flips():
    f = nli.FakeScorer()
    prem = "The unit has 40 staff and is not part of the ministry."
    good, num, neg = f.score([(prem, "The unit has 40 staff."), (prem, "The unit has 45 staff."),
                              ("The unit is part of the ministry.", "The unit is not part of the ministry.")])
    assert good > 0.5 and num < 0.5 and neg < 0.5


def test_calibrate_threshold():
    rows = [{"premise": "", "hypothesis": "", "label": y, "score": sc}
            for sc, y in [(0.9, 1), (0.8, 1), (0.7, 1), (0.6, 1), (0.4, 0), (0.3, 0), (0.55, 1), (0.2, 0)]]
    res = nli.calibrate(rows)
    assert res["true_unsupported_share"] == 0.375
    assert 0.4 < res["chosen"]["threshold"] <= 0.55 and res["chosen"]["recall_unsupported"] == 1.0


def test_meaning_check_uses_scorer_on_every_sentence(tmp_path):
    from intelkb import review
    store = SimpleNamespace(find_fact=lambda fid: (None, {"evidence": [{"quote": "The unit has 40 staff."}]}))
    kb = SimpleNamespace(s=config.load(overrides={"meaning": {"threshold": 0.5}}), shared=None)
    body = "The unit has 40 staff [f-00000001]. The unit has 90 staff [f-00000002].\n"
    nli.set_scorer(nli.FakeScorer())
    try:
        out = review.meaning_check(kb, "wiki_page", "t", body, store=store)
    finally:
        nli.set_scorer(None)
    assert out["checked"] == 2 and len(out["flagged"]) == 1 and "90" in out["flagged"][0]["sentence"]
    assert out["rows"][0]["by"].startswith("nli:")


# ------------------------------------------------------------------ parsers
def test_xlsx_walker_merged_headers(tmp_path):
    from openpyxl import Workbook

    from intelkb.parsers import parse
    wb = Workbook(); ws = wb.active; ws.title = "Units"
    ws.append(["Unit", "Staff", "Staff"]); ws.merge_cells("B1:C1")
    ws.append(["Unit", "2025", "2026"])
    ws.append(["Alpha", 10, 12])
    ws.append(["Beta", 7, 9])
    ws.append([]); ws.append(["Notes", "Value"]); ws.append(["budget", "1.2M"])
    wb.save(tmp_path / "u.xlsx")
    res = parse(tmp_path / "u.xlsx", config.load())
    assert res.parser == "xlsx-walker" and len(res.segments) == 2
    t1 = res.segments[0]
    assert t1.locator == {"sheet": "Units", "table": 1, "rows": "3-4"}
    assert "Alpha: Staff / 2025 = 10; Staff / 2026 = 12" in t1.text
    assert "| Unit | Staff / 2025 | Staff / 2026 |" in t1.text
    assert res.segments[1].locator["table"] == 2 and "budget: Value = 1.2M" in res.segments[1].text
    from intelkb.sources import _prefix
    assert _prefix(t1.locator, {})[0] == "sheet-units.t1"


def test_docling_mapping_with_fake_document(tmp_path):
    from intelkb.parsers import _docling_segments

    class Item(SimpleNamespace):
        pass

    def it(label, page, **kw):
        return Item(label=SimpleNamespace(value=label), prov=[SimpleNamespace(page_no=page)], **kw)

    class DF:
        columns = ["Name", "Owner"]

        def itertuples(self, index=False):
            return iter([("Core Banking", "Finance IT"), ("Payments", "Treasury")])

    table = it("table", 2)
    table.export_to_dataframe = lambda doc=None: DF()
    items = [it("page_header", 1, text="CONFIDENTIAL"), it("title", 1, text="Annual review"),
             it("section_header", 1, text="Systems", level=1), it("text", 1, text="Core Banking is owned by Finance IT."),
             it("list_item", 1, text="Payments depends on Core Banking."), table,
             it("section_header", 2, text="Budget", level=1), it("text", 2, text="The budget grew in 2026.")]
    doc = SimpleNamespace(iterate_items=lambda: [(i, 0) for i in items], pages={1: None, 2: None})
    s = config.load(overrides={"ocr": {"mode": "none"}, "vision": {"mode": "off"}})
    segs, parser, ocr_n, imgs, warns = _docling_segments(doc, tmp_path / "x.pdf", s)
    assert parser == "docling-pdf"
    texts = [g.text for g in segs]
    assert not any("CONFIDENTIAL" in t for t in texts)
    sys_seg = next(g for g in segs if "Core Banking is owned" in g.text)
    assert sys_seg.locator == {"page": 1, "section": "Annual review > Systems"}
    assert "- Payments depends on Core Banking." in sys_seg.text
    tab = next(g for g in segs if g.text.startswith("Table"))
    assert "Core Banking: Owner = Finance IT" in tab.text and tab.locator["page"] == 2
    assert any(g.locator.get("section") == "Annual review > Budget" for g in segs)


def test_pdf_falls_back_to_pypdf_without_docling_models(tmp_path):
    from intelkb.parsers import docling_status
    s = config.load(overrides={"parsers": {"docling_artifacts": str(tmp_path / "none")}})
    ok, why = docling_status(s)
    assert not ok and ("not installed" in why or "missing" in why)
    assert docling_status(config.load(overrides={"parsers": {"pdf": "pypdf"}}))[0] is False

"""The AI does the name-matching work in shadow, then earns trust (name_review.py, docs/NAMES.md section 7).
Run: python -m pytest -q tests/test_name_review.py   (no network, fake LLM)."""
from __future__ import annotations

import datetime as dt
import json

import pytest

from intelkb import evaluate, facts, name_review, names, review
from intelkb.entities import Entity, entity_id, fact_id
from intelkb.llm import FakeLLM
from test_review import decisions, make_env

# earned AI name merges need the alias review kind out of shadow (name_review.mode) and ai_merge = earned
EARNED = '[review.kinds]\nalias = "ai"\n[names]\nai_merge = "earned"'
NO_AUDITS = "audit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0"


@pytest.fixture(autouse=True)
def _reset(monkeypatch):
    monkeypatch.setattr(FakeLLM, "name_reply", None)
    yield
    names.configure(None)


def _env(tmp_path, monkeypatch, extra=""):
    s, kb = make_env(tmp_path, monkeypatch, {}, extra)
    oren = Entity("system/oren-system", "System", "Oren System", facts=[
        {"id": fact_id("system/oren-system", "depends_on", "system/ledger"), "property": "depends_on",
         "value": "system/ledger", "status": "verified", "evidence": [{"cite": "doc-aaa@v1#p1.s1", "quote": "q"}]}])
    kb.store.upsert(oren)
    kb.store.upsert(Entity("system/ledger", "System", "Ledger"))
    kb.store.reload()
    return s, kb


def _cand(subject, cid="c1", cite="doc-bbb@v1#p1.s1"):
    return {"id": cid, "subject": subject, "subject_type": "System", "property": "depends_on",
            "object": "Core Banking", "object_type": "System", "quote": f"{subject} depends on Core Banking.",
            "cite": cite, "quote_sha": "0" * 16, "source_title": "notes", "status": "candidate", "as_of": "2026-01-01"}


def _name_rows(kb):
    return [r for r in decisions(kb) if str(r["id"]).startswith("name:")]


# ------------------------------------------------------------------ recording
def test_ai_decides_alias_pairs_in_shadow_and_person_call_is_paired(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.9, "reason": "same system",
                                                "evidence": ["same consonants RN", "both System"]})
    before = kb.shared.llm.calls
    plans = review.decide(kb, [_cand("Orren System"), _cand("מערכת אורן", "c2")])
    assert all("alias" in p.kinds for p in plans)
    rows = _name_rows(kb)
    assert {r["kind"] for r in rows} == {"alias", "name_cross_script"}           # same script / other script
    r = next(r for r in rows if r["kind"] == "alias")
    new_id = entity_id("System", "Orren System")
    assert r["id"] == name_review.pair_id(new_id, "system/oren-system") == name_review.pair_id("system/oren-system", new_id)
    assert r["by"] == "ai:fake" and r["shadow"] and r["name_decision"] == "merge" and r["decision"] == "approve"
    assert r["evidence"] == ["same consonants RN", "both System"] and r["samples"] == ["approve"] * 3   # E2: k=3
    assert sorted(r["pair"]) == r["pair"] and "system/oren-system" in r["pair"]
    assert all(p.subject_id != "system/oren-system" for p in plans)              # shadow: nothing changes
    assert not plans[0].cand.get("name_merges")
    # the merge request line names the pair; the AI's call stays hidden (E5)
    info = plans[0].cand["_name_ai"]["subject"]["system/oren-system"]
    eid, flags = facts._pick(kb.store, kb.store.resolve("Orren System", "System"), "Orren System", None,
                             plans[0].cand["_name_ai"]["subject"])
    assert any(info["item"] in f and "AI says" not in f for f in flags)
    # a second planning run reuses the decision: no new name calls, no new rows
    seen = []
    orig = FakeLLM._fake_json
    monkeypatch.setattr(FakeLLM, "_fake_json", lambda self, t, sy, u: (seen.append(t), orig(self, t, sy, u))[1])
    review.decide(kb, [_cand("Orren System")])
    assert len(_name_rows(kb)) == 2 and "name_decision" not in seen and "review" in seen
    assert kb.shared.llm.calls > before
    # pending, then the person keeps them apart: paired under the same id
    assert {p["id"] for p in name_review.pending(kb.repo_path)} == {x["id"] for x in rows}
    name_review.record_human_by_item(kb.repo_path, r["id"], "apart", "Nate", "two different systems")
    assert r["id"] not in {p["id"] for p in name_review.pending(kb.repo_path)}
    a = evaluate.review_audit(kb)["kinds"]["alias"]
    assert a["audited_pairs"] == 1 and a["names"]["wrong_merges"] == 1 and a["names"]["kept_apart_by_people"] == 1
    assert a["names"]["weighted_error"] == 5.0                                      # wrong merge x5
    au = name_review.audit(kb)
    assert au["kinds"]["alias"]["wrong_merges"] == 1 and au["modes"]["alias"] == "shadow" and au["pending"] == 1


def test_never_switches_the_ai_off_and_strict_preset_too(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, '[names]\nai_merge = "never"')
    review.decide(kb, [_cand("Orren System")])
    assert _name_rows(kb) == []
    assert names.CFG.get("_ai_merge_never")                                         # llm_check off as well

    class L:
        calls = 0

        def json(self, *a):
            L.calls += 1
            return {"same": True, "reason": "x"}
    facts._pick(kb.store, kb.store.resolve("Orren System", "System"), "Orren System", L())
    assert L.calls == 0
    kb.s.data["names"]["ai_merge"] = "shadow"
    kb.s.data["review"]["preset"] = "strict"                                         # no AI advice at all
    assert name_review.mode(kb.s, "alias") == "never"
    kb.s.data["review"]["preset"] = "shadow"
    kb.s.data["names"]["ai_merge"] = {"default": "shadow", "alias": "earned"}         # per kind
    assert name_review.mode(kb.s, "alias") == "shadow"            # shadow preset: earned stays shadow
    kb.s.data["review"].setdefault("kinds", {})["alias"] = "ai"   # explicit opt-in for the alias kind
    assert name_review.mode(kb.s, "alias") == "earned" and name_review.mode(kb.s, "name_merge") == "shadow"
    kb.s.data["review"]["kinds"] = {}
    kb.s.data["review"]["preset"] = "balanced"                    # balanced gives alias to the AI
    assert name_review.mode(kb.s, "alias") == "earned"
    kb.s.data["review"]["preset"] = "strict"
    assert name_review.mode(kb.s, "alias") == "never"
    kb.s.data["review"]["preset"] = "shadow"


# ------------------------------------------------------------------ audit stats
def _rows(kind, n_ok_merge, n_ok_apart, n_wrong_merge, day, shadow=True, start=0, missed=0):
    out, i = [], start
    spec = ([("approve", "approve")] * n_ok_merge + [("reject", "reject")] * n_ok_apart
            + [("approve", "reject")] * n_wrong_merge + [("reject", "approve")] * missed)
    for ai, hu in spec:
        iid = f"name:{kind}{i:06d}"
        out.append({"id": iid, "kind": kind, "item": "pair", "decision": ai, "by": "ai:m", "confidence": 0.95,
                    "score": 0.95, "reasons": [], "at": f"{day}T10:00:00", "audit": True, "shadow": shadow,
                    "name_decision": name_review.FROM_REVIEW[ai]})
        out.append({"id": iid, "kind": kind, "item": "pair", "decision": hu, "by": "human:N", "confidence": None,
                    "reasons": [], "at": f"{day}T11:00:00", "audit": True})
        i += 1
    return out


def _write(kb, rows):
    p = review.decisions_path(kb.repo_path)
    p.parent.mkdir(parents=True, exist_ok=True)
    with open(p, "a", encoding="utf-8") as f:
        for r in rows:
            f.write(json.dumps(r, ensure_ascii=False) + "\n")


def test_audit_reports_wrong_merges_weighted(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[names]\nwrong_merge_weight = 10.0")
    day = dt.date.today().isoformat()
    _write(kb, _rows("name_cross_script", 6, 2, 1, day, missed=1))
    a = evaluate.review_audit(kb)["kinds"]["name_cross_script"]
    nm = a["names"]
    assert nm["wrong_merges"] == 1 and nm["missed_merges"] == 1 and nm["kept_apart_by_people"] == 3
    assert nm["wrong_merge_share_of_kept_apart"] == round(1 / 3, 3)
    assert nm["weighted_error"] == round((10 * 1 + 1) / 10, 3)
    md = evaluate.review_audit_md(evaluate.review_audit(kb))
    assert "## Name pairs" in md and "| name_cross_script | 10 |" in md


# ------------------------------------------------------------------ graduation, AI merges, undo, fallback
def _graduate(kb, kind="alias"):
    today = dt.date.today()
    rows = (_rows(kind, 100, 160, 0, (today - dt.timedelta(days=2)).isoformat())
            + _rows(kind, 100, 160, 0, (today - dt.timedelta(days=16)).isoformat(), start=10000))
    _write(kb, rows)
    return name_review.update_earned(kb)


def test_graduation_lets_the_ai_merge_undoably_then_fallback(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS + "\nfallback_min_audits = 1\n"
                 + EARNED)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.95, "reason": "same system",
                                                "evidence": ["RN"]})
    assert not name_review.may_merge(kb, "alias")
    st = _graduate(kb)
    assert "alias" in st["kinds"] and name_review.may_merge(kb, "alias")
    assert "name_cross_script" not in st["kinds"]                  # each kind earns trust on its own
    c = _cand("Orren System")
    [p] = review.decide(kb, [c])
    assert c["name_merges"][0]["keep"] == "system/oren-system"
    assert p.subject_id == "system/oren-system" and "alias" not in p.kinds
    assert any(n.startswith("AI merged 'Orren System'") for n in p.name_notes)
    row = [r for r in _name_rows(kb) if r.get("acted")][-1]
    assert row["acted"] == "merged" and not row.get("shadow")
    # applying it: a recorded, undoable merge, the fact lands on the existing entity
    props = facts.promote(kb.store, kb.ontology, [dict(c)], None, settings=kb.s)
    m = [r for r in names.read_merges(kb.repo_path) if r.get("kind") == "merge"][-1]
    assert m["keep"] == "system/oren-system" and m["evidence"]["ai_merge"] and m["by"] == "ai:fake"
    assert any("AI merged" in f and m["id"] in f for pr in props for f in pr.flags)
    kb.store.reload()
    oren = kb.store.get("system/oren-system")
    assert "Orren System" in oren.aliases and any(f["property"] == "depends_on" and f["value"] != "system/ledger"
                                                  for f in oren.facts)
    lines = name_review.digest_lines(kb)
    assert any("AI merges" in x for x in lines) and any(m["id"] in x for x in lines)
    # a person undoes it: the fact goes back with the name, and the call counts as a wrong merge
    names.unmerge(kb.store, m["id"], "human:Nate", "different system")
    kb.store.reload()
    stub = kb.store.get(m["drop"])
    assert stub is not None and not stub.meta.get("merged_into") and stub.facts
    assert "Orren System" not in kb.store.get("system/oren-system").aliases
    assert len([f for f in kb.store.get("system/oren-system").facts if f["property"] == "depends_on"]) == 1
    name_review.record_human(kb.repo_path, m["keep"], m["drop"], "apart", "Nate", "undo")
    a = evaluate.review_audit(kb)["kinds"]["alias"]
    assert a["recent_audits"]["pairs"] == 1 and a["recent_audits"]["false_approve_rate"] == 1.0
    st = name_review.update_earned(kb)                             # fallback: back to shadow
    assert "alias" not in st["kinds"] and "alias" in st["fallback"]
    assert not name_review.may_merge(kb, "alias")


def test_shadow_mode_never_merges_even_when_earned(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.99, "reason": "x"})
    _graduate(kb)
    assert not name_review.may_merge(kb, "alias")                  # ai_merge = shadow (default)
    c = _cand("Orren System")
    review.decide(kb, [c])
    assert not c.get("name_merges")


def test_earned_merge_below_threshold_or_in_audit_sample_goes_to_a_person(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS + "\n" + EARNED)
    _graduate(kb)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.6, "reason": "maybe"})
    c = _cand("Orren System")
    review.decide(kb, [c])
    assert not c.get("name_merges")
    r = [x for x in _name_rows(kb) if x.get("not_merged")][-1]
    assert "below" in r["not_merged"] and r["shadow"]
    kb.s.data["review"]["audit_rate"] = 1.0                        # every pair in the audit sample
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.95, "reason": "x"})
    c2 = _cand("Orrren System", "c9")
    review.decide(kb, [c2])
    assert not c2.get("name_merges")
    r2 = [x for x in _name_rows(kb) if x.get("audit_reason")][-1]
    assert r2["audit_reason"] == "random audit sample" and not r2.get("shadow")


# ------------------------------------------------------------------ hard blocks still win
def test_hard_blocks_win_over_an_earned_ai_merge(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS + "\n" + EARNED)
    kb.store.upsert(Entity("system/ramon-system", "System", "Ramon System", facts=[
        {"id": "f-r1", "property": "depends_on", "value": "system/ledger", "status": "verified",
         "evidence": [{"cite": "doc-ccc@v1#p1.s1", "quote": "q"}]}]))
    kb.store.reload()
    _graduate(kb)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.99, "reason": "same"})
    # different written vowels (Ramon vs Rimon): the pair reaches the AI, but no AI merge
    c = _cand("Rimon System", "c5", cite="doc-ccc@v1#p2.s1")
    [p] = review.decide(kb, [c])
    assert "alias" in p.kinds and not c.get("name_merges")
    r = [x for x in _name_rows(kb) if x.get("not_merged")][-1]
    assert "written vowels" in r["not_merged"]
    m = kb.store.matcher()
    assert name_review.hard_block(m, "Oren System Mk 2", "system/oren-system", "System").startswith("different numbers")
    # the never-merge list added after the AI decided: promote does not merge
    c2 = _cand("Orren System", "c6")
    review.decide(kb, [c2])
    assert c2.get("name_merges")
    names.add_never_merge(kb.repo_path, "Orren System", "system/oren-system", "human:Nate", "two systems")
    kb.store.reload()
    props = facts.promote(kb.store, kb.ontology, [dict(c2)], None, settings=kb.s)
    assert any("not applied" in f for pr in props for f in pr.flags)
    assert not [r for r in names.read_merges(kb.repo_path) if r.get("kind") == "merge"]
    assert "Orren System" not in kb.store.get("system/oren-system").aliases


# ------------------------------------------------------------------ duplicates, split, CLI-level calls, eval
def test_duplicates_shadow_and_earned_merge(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS)
    kb.store.upsert(Entity("system/mrkt-avrn", "System", "מערכת אורן"))
    kb.store.reload()
    res = name_review.shadow_duplicates(kb)
    assert res["decided"] >= 1 and not res["merged"]
    r = [x for x in _name_rows(kb) if x["kind"] == "name_cross_script"]
    assert r and r[0]["shadow"] and r[0]["name_decision"] == "unsure"
    assert name_review.shadow_duplicates(kb)["decided"] == 0      # decided once
    # earned for cross-script pairs: the AI merges them (undoable)
    kb2_s, kb2 = _env(tmp_path / "b", monkeypatch, "[review]\n" + NO_AUDITS + "\n" + EARNED)
    kb2.store.upsert(Entity("system/mrkt-avrn", "System", "מערכת אורן"))
    kb2.store.reload()
    _graduate(kb2, "name_cross_script")
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.95, "reason": "same"})
    res = name_review.shadow_duplicates(kb2)
    assert res["merged"] and "unmerge" in res["merged"][0]
    mrow = [x for x in names.read_merges(kb2.repo_path) if x.get("kind") == "merge"][-1]
    assert mrow["evidence"]["ai_merge"] and mrow["evidence"]["kind"] == "name_cross_script"


def test_split_shadow_and_person_calls(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.8, "reason": "one system"})
    fid = kb.store.get("system/oren-system").facts[0]["id"]
    new_id = names.split_new_id(kb.store, "system/oren-system", "Oren Legacy")
    row = name_review.shadow_split(kb, "system/oren-system", "Oren Legacy", new_id, [fid])
    assert row["kind"] == "name_split" and row["name_decision"] == "merge"
    name_review.record_human(kb.repo_path, "system/oren-system", new_id, "apart", "Nate", "split", kind="name_split")
    a = evaluate.review_audit(kb)["kinds"]["name_split"]
    assert a["names"]["wrong_merges"] == 1
    with pytest.raises(ValueError):
        name_review.record_human_by_item(kb.repo_path, "name:unknown", "merge", "Nate")
    with pytest.raises(ValueError):
        name_review.record_human(kb.repo_path, "a/x", "a/y", "maybe", "Nate")


def test_cli_decide_pending_and_merge_logs_the_person(tmp_path, monkeypatch, capsys):
    from intelkb.cli import _names_cmd
    s, kb = _env(tmp_path, monkeypatch)
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "apart", "confidence": 0.9, "reason": "no"})
    review.decide(kb, [_cand("Orren System")])

    class A:
        action, args, type, why, by, alias, corroborated, direct, ai, show_ai, limit = \
            "pending", [], None, "", "human:Nate", [], False, True, False, False, None
    assert _names_cmd(A, kb) == 0
    out = json.loads(capsys.readouterr().out)
    assert len(out) == 1 and "ai" not in out[0]                    # AI's call hidden by default (E5)
    A.show_ai = True
    _names_cmd(A, kb)
    assert json.loads(capsys.readouterr().out)[0]["ai"] == "apart"
    item = out[0]["id"]
    # the person merges the two entities with the names command: logged as "merge" for that pair
    new_id = entity_id("System", "Orren System")
    kb.store.upsert(Entity(new_id, "System", "Orren System"))
    kb.store.reload()
    A.action, A.args = "merge", ["system/oren-system", new_id]
    assert _names_cmd(A, kb) == 0
    capsys.readouterr()
    hum = [r for r in _name_rows(kb) if r["id"] == item and r["by"] == "human:Nate"]
    assert hum and hum[0]["name_decision"] == "merge" and hum[0]["kind"] == "alias"
    a = evaluate.review_audit(kb)["kinds"]["alias"]
    assert a["names"]["missed_merges"] == 1


def test_names_eval_with_the_ai(tmp_path, monkeypatch):
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.9, "reason": "x"})
    rows = [{"name_a": "Hamid Xerxes", "name_b": "חמיד קסרקסס", "type": "Person", "same": "1"},
            {"name_a": "Oren System", "name_b": "Orren System", "type": "System", "same": "0"},
            {"name_a": "Oren System", "name_b": "Oren System", "type": "System", "same": "1"}]
    res = name_review.eval_pairs_ai(rows, FakeLLM(), 1, 5.0)
    assert res["kinds"]["name_cross_script"]["agree"] == 1
    al = res["kinds"]["alias"]
    assert al["wrong_merges"] == 1 and al["agree"] == 1 and al["weighted_error"] == round(5 / 2, 3)
    assert al["wrong_merge_examples"] == [("Oren System", "Orren System")]


def test_shadow_preset_caps_earned_and_common_person_names_need_a_second_signal(tmp_path, monkeypatch):
    """Shadow preset + ai_merge = earned: the AI still only advises. And an earned merge of a common
    person name needs B3's second signal (shared source, neighbour or id), like an automatic merge."""
    s, kb = _env(tmp_path, monkeypatch, "[review]\n" + NO_AUDITS + '\n[names]\nai_merge = "earned"')
    monkeypatch.setattr(FakeLLM, "name_reply", {"decision": "merge", "confidence": 0.99, "reason": "same"})
    _graduate(kb)
    assert name_review.mode(kb.s, "alias") == "shadow" and not name_review.may_merge(kb, "alias")
    c = _cand("Orren System")
    review.decide(kb, [c])
    assert not c.get("name_merges")
    # common person names
    kb.store.upsert(Entity("person/mohammed-ali", "Person", "Mohammed Ali", facts=[
        {"id": "f-p1", "property": "member_of", "value": "org/x", "status": "verified",
         "evidence": [{"cite": "doc-ppp@v1#p1.s1", "quote": "q"}]}]))
    kb.store.reload()
    m = kb.store.matcher()
    why = name_review.hard_block(m, "Mohammed Ali", "person/mohammed-ali", "Person")
    assert why.startswith("common name without a second signal")
    assert name_review.hard_block(m, "Mohammed Ali", "person/mohammed-ali", "Person", {"source": "doc-ppp"}) == ""
    assert name_review.hard_block(m, "Mohammed Ali", "person/mohammed-ali", "Person", corroborated=True) == ""
    assert name_review.hard_block(m, "Orren System", "system/oren-system", "System") == ""   # not a person

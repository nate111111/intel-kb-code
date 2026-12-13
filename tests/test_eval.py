"""Pilot measurement tests: per-layer eval, expect_text, compare, answers, review audit, stats."""
from __future__ import annotations

import json

import yaml

from intelkb import evaluate
from test_core import env  # noqa: F401  (shared fixture: KB with two markdown docs, fake LLM/embeddings)


def _questions(tmp, items):
    p = tmp / "questions.yaml"
    p.write_text(yaml.safe_dump(items, sort_keys=False), encoding="utf-8")
    return p


QS = [
    {"q": "Who owns Core Banking?", "type": "single_fact", "expect_text": ["owned by Finance IT"]},
    {"q": "Payments Gateway depends", "expect_any": ["sys/payments-gateway"]},
    {"q": "What is the cafeteria menu?", "answerable": False},
]


def test_score_question_ranks_and_text():
    results = [{"id": "x", "layer": "document", "text": "nothing here"},
               {"id": "doc-abc@v1#sec1.s1~0", "layer": "document", "text": "Core  Banking is OWNED by Finance IT."}]
    sc = evaluate.score_question(results, {"expect_text": ["owned by finance it"]}, 10)
    assert sc["rank"] == 2 and sc["hit@5"] and not sc["hit@1"] and sc["rr"] == 0.5 and sc["recall"] == 1.0
    sc = evaluate.score_question(results, {"expect_any": ["doc-abc", "missing"]}, 10)
    assert sc["rank"] == 2 and sc["recall"] == 0.5
    assert evaluate.score_question(results, {}, 10) == {"scored": False}


def test_eval_per_layer_report_and_compare(env, tmp_path):  # noqa: F811
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    nightly(kb, ignore_window=True)
    qf = _questions(tmp_path, QS)
    r1 = evaluate.run(kb, qf, k=10, label="baseline", out_dir=tmp_path / "r1")
    names = set(r1["summary"])
    assert {"verified", "wiki", "wiki+facts", "document", "cards", "fused", "fused-no-rewrite",
            "fused-no-vectors"} <= names
    assert "fused+rag" not in names                       # Confluence RAG is off in the fixture
    doc = {q["id"]: q for q in r1["per_question"]["document"]}
    assert doc["q1"]["score"]["hit@10"]                   # the passage holds the text
    assert doc["q3"]["score"] == {"scored": False} and doc["q3"]["type"] == "unanswerable"
    assert r1["summary"]["document"]["scored"] == 2
    assert r1["findings"] and (tmp_path / "r1" / "report.md").exists()
    saved = json.loads((tmp_path / "r1" / "results.json").read_text(encoding="utf-8"))
    assert saved["label"] == "baseline"
    md = (tmp_path / "r1" / "report.md").read_text(encoding="utf-8")
    assert "## What this means" in md and "| document |" in md

    r2 = evaluate.run(kb, qf, k=10, label="after", configs=["document", "fused"], out_dir=tmp_path / "r2",
                      compare=tmp_path / "r1")
    assert set(r2["summary"]) == {"document", "fused"}
    assert set(r2["compare"]["configs"]) == {"document", "fused"}
    assert "Compared with baseline" in (tmp_path / "r2" / "report.md").read_text(encoding="utf-8")
    sig = r2["compare"]["significance"]["document"]          # H2: paired test on the same questions
    assert sig["n"] == 2 and "hit10_p" in sig and "verdict" in sig
    # H1: the question set is measured against the pilot plan (about 60)
    assert r1["plan"]["target"] == 60 and r1["plan"]["questions"] == 3 and r1["plan"]["missing"] > 0
    assert any("planned" in f for f in r1["findings"]) and "Question set vs plan" in md


def test_plan_status_and_setting():
    qs = [{"type": "single_fact"}] * 10 + [{"type": "contradiction"}] * 2 + [{"type": "other"}]
    st = evaluate.plan_status(qs)
    assert st["types"]["single_fact"]["missing"] == 0 and st["types"]["contradiction"]["missing"] == 4
    assert st["types"]["other"] == {"have": 1, "target": 0, "missing": 0}
    small = evaluate.plan_status(qs, {"single_fact": 5, "contradiction": 2})
    assert small["missing"] == 0 and small["target"] == 7


def test_paired_significance_detects_big_change():
    def rows(hits):
        return [{"id": f"q{i}", "score": {"scored": True, "hit@10": h, "rr": 1.0 if h else 0.0}}
                for i, h in enumerate(hits)]
    sig = evaluate.paired_significance(rows([False] * 30), rows([True] * 25 + [False] * 5))
    assert sig["hit10_gained"] == 25 and sig["hit10_p"] < 0.001 and "unlikely to be chance" in sig["verdict"]
    sig = evaluate.paired_significance(rows([True, False]), rows([False, True]))
    assert "may be chance" in sig["verdict"]


def test_eval_answers_graded(env, tmp_path):  # noqa: F811
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    nightly(kb, ignore_window=True)
    qf = _questions(tmp_path, QS)
    r = evaluate.run(kb, qf, k=5, configs=["document", "wiki"], answers=True, out_dir=tmp_path / "a")
    doc = {q["id"]: q for q in r["per_question"]["document"]}
    a = doc["q1"]["answer"]
    assert a["citations"] >= 1 and a["citation_resolution"] == 1.0
    wiki_q3 = {q["id"]: q for q in r["per_question"]["wiki"]}["q3"]["answer"]
    assert wiki_q3["says_no_answer"] and wiki_q3["judge"]["score"] == 2
    assert "answers_verify_ok" in r["summary"]["document"]


def _dec(i, kind, by, decision, conf=None, audit=False, at="2026-12-01T10:00:00"):
    return {"id": i, "kind": kind, "item": f"item {i}", "decision": decision, "by": by, "confidence": conf,
            "reasons": "r", "at": at, "audit": audit}


def test_review_audit_agreement_kappa(env, tmp_path):  # noqa: F811
    s, kb, tmp = env
    missing = evaluate.review_audit(kb, tmp_path / "none.jsonl")
    assert missing["decisions"] == 0 and "note" in missing
    rows = []
    # new_fact: 60 audited, 59 agree, one false approval
    for n in range(60):
        rows.append(_dec(f"n{n}", "new_fact", "ai:glm", "approve", 0.95, audit=True))
        rows.append(_dec(f"n{n}", "new_fact", "human:Nate", "reject" if n == 0 else "approve",
                         at="2026-12-02T10:00:00"))
    # alias: 10 audited, half disagree
    for n in range(10):
        rows.append(_dec(f"a{n}", "alias", "ai:glm", "approve" if n % 2 else "reject", 0.6, audit=True))
        rows.append(_dec(f"a{n}", "alias", "human:Nate", "approve", at="2026-12-02T10:00:00"))
    rows.append(_dec("e1", "dispute", "ai:glm", "escalate", 0.4))
    f = tmp_path / "decisions.jsonl"
    f.write_text("\n".join(json.dumps(r) for r in rows) + "\n\nnot json\n", encoding="utf-8")
    a = evaluate.review_audit(kb, f)
    nf = a["kinds"]["new_fact"]
    assert nf["audited_pairs"] == 60 and nf["agreement"] == round(59 / 60, 3)
    assert nf["false_approve_rate"] == round(1 / 60, 3) and nf["false_approve_examples"][0]["id"] == "n0"
    assert nf["recommendation"].startswith("keep ai")
    al = a["kinds"]["alias"]
    assert al["agreement"] == 0.5 and al["recommendation"].startswith("need more audits")
    assert a["kinds"]["dispute"]["escalated"] == 1
    assert evaluate.kappa([("approve", "approve"), ("reject", "reject")]) == 1.0
    assert evaluate.kappa([("approve", "reject"), ("reject", "approve")]) == -1.0
    assert "| new_fact |" in evaluate.review_audit_md(a)


def test_stats_runs_usage_gaps(env, tmp_path):  # noqa: F811
    from intelkb.pipeline import nightly
    s, kb, tmp = env
    empty = evaluate.stats(kb)
    assert empty["runs"] == 0 and "note" in empty
    nightly(kb, ignore_window=True)
    st = evaluate.stats(kb)
    assert st["runs"] == 1 and st["documents_ingested"] == 2 and st["candidate_facts_per_document"]
    data = s.kb_index(kb.name).parent
    pend = json.loads((data / "review_pending.json").read_text(encoding="utf-8"))
    assert isinstance(st["facts_by_status"], dict) and st["review_backlog"]["open"] == len(pend) > 0
    fid = "f-0000abcd"                 # facts are still in a merge request; usage counts any id
    (data / "usage.json").write_text(json.dumps({fid: 3}), encoding="utf-8")
    (data / "gaps.jsonl").write_text(json.dumps({"at": "2099-01-01T00:00:00", "query": "Menu"}) + "\n"
                                     + json.dumps({"at": "2099-01-01T00:00:00", "query": "menu "}) + "\n",
                                     encoding="utf-8")
    st = evaluate.stats(kb)
    assert st["usage"]["total_uses"] == 3 and st["gaps"]["distinct_queries"] == 1

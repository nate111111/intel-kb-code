"""bench tests: offline, no model (fake answer writer, heuristic judge). Run: python -m pytest bench -q"""
from __future__ import annotations

import csv
import json
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[2]
if str(ROOT) not in sys.path:
    sys.path.insert(0, str(ROOT))

from bench import questions as Q  # noqa: E402
from bench import scoring, util  # noqa: E402
from bench.corpus import Corpus, build  # noqa: E402
from bench.grading import export_sheet, import_grades, update_test  # noqa: E402
from bench.llm import HeuristicJudge  # noqa: E402
from bench.report import score  # noqa: E402
from bench.run import load_config, run, systems_from  # noqa: E402

QUESTIONS = """
- id: q01
  type: lookup
  question: Who owns the Payments Gateway?
  reference_answer: Finance IT owns the Payments Gateway.
  key_facts: [Payments Gateway is owned by Finance IT]
  expected_sources: [reviews/arch 2026.md]
  expected_quotes: ["Payments Gateway is owned by Finance IT."]
  update: {file: reviews/arch 2026.md, change: owner to Group Treasury,
           reference_answer_after: Group Treasury owns the Payments Gateway.,
           key_facts_after: [Payments Gateway is owned by Group Treasury]}
- id: q02
  type: numeric
  question: What is the yearly transaction limit of the Payments Gateway?
  reference_answer: 40 million transactions per year.
  numeric_answer: 40000000
  expected_sources: [specs/limits.txt]
- id: q03
  type: change_over_time
  question: Who owns Core Banking now after the reorganisation?
  reference_answer: Finance IT since 2026; Treasury before.
  key_facts: [Finance IT owns Core Banking]
  current_value: Finance IT
  outdated_values: [Treasury]
  expected_sources: [reviews/arch 2026.md]
- id: q04
  type: unanswerable
  question: What is the cafeteria menu for Friday?
"""


@pytest.fixture()
def bench_env(tmp_path):
    data = tmp_path / "data"
    (data / "reviews").mkdir(parents=True)
    (data / "specs").mkdir()
    (data / "reviews" / "arch 2026.md").write_text(
        "# Architecture review 2026\n\nPayments Gateway is owned by Finance IT.\n\n"
        "Since the 2026 reorganisation Core Banking is owned by Finance IT; before that it was owned by Treasury.\n",
        encoding="utf-8")
    (data / "specs" / "limits.txt").write_text(
        "Gateway limits\n\nThe Payments Gateway yearly transaction limit is 40 million transactions per year.\n",
        encoding="utf-8")
    from docx import Document
    d = Document()
    d.add_heading("Prüfbericht", 1)
    d.add_paragraph("Die Prüfung der Schnittstelle ergab keine Mängel.")
    d.save(data / "reviews" / "prüfung.docx")
    (data / "~$lock.docx").write_bytes(b"x")          # Office lock file: skipped
    work = tmp_path / "bench"
    work.mkdir()
    build(data, work / "corpus")
    (work / "questions.yaml").write_text(QUESTIONS, encoding="utf-8")
    (work / "bench.yaml").write_text(
        "corpus: corpus/corpus.json\nquestions: questions.yaml\nresults_dir: results\nseed: 7\nk: 5\n"
        "llm: {provider: fake}\njudge: {provider: heuristic}\nsystems: []\n", encoding="utf-8")
    return load_config(work / "bench.yaml"), data, work


def test_manifest_and_resolution(bench_env):
    cfg, data, work = bench_env
    c = Corpus.load(cfg["corpus"])
    assert sorted(c.paths) == ["reviews/arch 2026.md", "reviews/prüfung.docx", "specs/limits.txt"]
    assert "keine mängel" in c.norm_text("reviews/prüfung.docx")
    first = c.hash
    build(data, work / "corpus")                     # stable
    assert Corpus.load(cfg["corpus"]).hash == first
    assert c.resolve("limits.txt") == "specs/limits.txt"
    assert c.resolve(str(data / "specs" / "limits.txt")) == "specs/limits.txt"
    assert c.resolve((data / "reviews" / "arch 2026.md").as_uri()) == "reviews/arch 2026.md"
    assert c.resolve("C:\\x\\data\\reviews\\prüfung.docx") == "reviews/prüfung.docx"
    assert c.resolve("nothere.pdf") is None
    probs = Q.validate(Q.load(cfg["questions"]), c)
    assert not [p for p in probs if not p.startswith("set:")]


def test_answers_file_and_validator(bench_env):
    cfg, data, work = bench_env
    qs, c = Q.load(cfg["questions"]), Corpus.load(cfg["corpus"])
    rows = [{"question_id": "q01", "answer": "Finance IT [1]",
             "citations": [{"file": "arch 2026.md", "quote": "Payments Gateway is owned by Finance IT."}]},
            {"question_id": "zz", "answer": "x"},
            {"question_id": "q02", "answer": "x", "citations": [{"file": "ghost.pdf"}]}]
    util.write_jsonl(work / "friend.jsonl", rows)
    probs = Q.validate_answers(util.read_jsonl(work / "friend.jsonl"), qs, c)
    assert any("zz" in p for p in probs) and any("ghost.pdf" in p for p in probs) and any("missing" in p for p in probs)
    card = {"name": "friend", "adapter": "answers_file", "options": {"path": str(work / "friend.jsonl")},
            "corpus_hash": "deadbeef"}
    out = run(cfg, [card], "t1", log=lambda *_: None)
    got = {r["question_id"]: r for r in util.read_jsonl(out / "answers" / "friend.jsonl")}
    assert got["q01"]["citations"][0]["quote"].startswith("Payments") and got["q04"]["error"] == "no answer in file"
    res = score(cfg, out, log=lambda *_: None)
    assert res["systems"]["friend"]["corpus_mismatch"] is True


def test_grounding_kinds(bench_env):
    cfg, *_ = bench_env
    c = Corpus.load(cfg["corpus"])
    g = scoring.ground_citation
    assert g({"file": "arch 2026.md", "quote": "Payments Gateway is owned by Finance IT."}, c)["grounding"] == "exact"
    assert g({"file": "arch 2026.md", "quote": "Payments  Gateway is owned by  Finance-IT"}, c)["grounding"] == "fuzzy"
    assert g({"file": "limits.txt", "quote": "Payments Gateway is owned by Finance IT."}, c)["grounding"] == "elsewhere"
    assert g({"file": "arch 2026.md", "quote": "The gateway is run by Marketing since 1999."}, c)["grounding"] == "missing"
    assert g({"quote": "Die Prüfung der Schnittstelle ergab keine Mängel."}, c)["grounding"] == "exact"
    assert g({"file": "ghost.pdf"}, c)["grounding"] == "unresolved"


def test_abstention_numeric_temporal(bench_env):
    cfg, *_ = bench_env
    c, j = Corpus.load(cfg["corpus"]), HeuristicJudge()
    qs = {q["id"]: q for q in Q.load(cfg["questions"])}
    s = scoring.score_answer(qs["q04"], {"answer": "I don't know - the sources do not cover this."}, c, j)
    assert s["correctness"] == 1.0 and not s["hallucinated"]
    s = scoring.score_answer(qs["q04"], {"answer": "Fish and chips."}, c, j)
    assert s["correctness"] == 0.0 and s["hallucinated"]
    s = scoring.score_answer(qs["q01"], {"answer": "I don't know."}, c, j)
    assert s["false_abstention"] and s["correctness"] == 0.0
    s = scoring.score_answer(qs["q02"], {"answer": "The limit is 40 million transactions per year."}, c, j)
    assert s["numeric_correct"] and s["correctness"] == 1.0
    s = scoring.score_answer(qs["q02"], {"answer": "The limit is 4 million per year."}, c, j)
    assert not s["numeric_correct"] and s["correctness"] <= 0.5
    s = scoring.score_answer(qs["q03"], {"answer": "Finance IT owns Core Banking; it was owned by Treasury before."}, c, j)
    assert s["temporal"] == 1.0
    s = scoring.score_answer(qs["q03"], {"answer": "Core Banking is owned by Treasury."}, c, j)
    assert s["temporal"] < 1.0
    # uncited claims lower faithfulness; cited and supported claims raise it
    s = scoring.score_answer(qs["q01"], {"answer": "Payments Gateway is owned by Finance IT."}, c, j)
    assert s["faithfulness"] == 0.0 and s["no_citations"]
    s = scoring.score_answer(qs["q01"], {"answer": "Payments Gateway is owned by Finance IT.",
                                         "citations": [{"file": "reviews/arch 2026.md"}]}, c, j)
    assert s["faithfulness"] == 1.0 and s["citation_recall"] == 1.0


def test_baselines_report_and_privacy(bench_env):
    cfg, data, work = bench_env
    cards = systems_from(cfg)                            # no systems in config -> the baselines
    # the data fits the prompt budget, so the long-context baseline (H4) runs too (full_context_baseline: auto)
    assert [c["name"] for c in cards] == ["baseline-no-retrieval", "baseline-chunk-rag", "baseline-full-context"]
    out = run(cfg, cards, "base", log=lambda *_: None)
    rag = {r["question_id"]: r for r in util.read_jsonl(out / "answers" / "baseline-chunk-rag.jsonl")}
    assert rag["q01"]["citations"] and rag["q01"]["retrieved"]
    assert rag["q01"]["citations"][0]["file"] == "reviews/arch 2026.md"
    meta = util.read_json(out / "systems" / "baseline-chunk-rag.json")
    assert meta["resources"]["wall_s"] is not None and meta["hardware"]["python"]
    res = score(cfg, out, log=lambda *_: None)
    m = res["systems"]["baseline-chunk-rag"]["metrics"]
    assert m["quote_grounded"]["mean"] == 1.0 and m["hit_at_k"]["mean"] == 1.0
    assert m["correctness"]["mean"] > res["systems"]["baseline-no-retrieval"]["metrics"]["correctness"]["mean"]
    assert res["systems"]["baseline-no-retrieval"]["metrics"]["abstention_ok"]["mean"] == 1.0
    summary = (out / "report.md").read_text(encoding="utf-8") + (out / "results.json").read_text(encoding="utf-8")
    assert "cafeteria" not in summary and "Payments Gateway is owned" not in summary   # no confidential text
    detail = (out / "detail.md").read_text(encoding="utf-8")
    assert "CONFIDENTIAL" in detail and "cafeteria" in detail
    assert "What this means" in summary


def test_command_adapter_measures_resources(bench_env, tmp_path):
    cfg, *_ = bench_env
    script = tmp_path / "sys.py"
    script.write_text(
        "import json, os, sys\n"
        "q = json.loads(sys.stdin.read())['question']\n"
        "ans = 'I don\\'t know.' if 'cafeteria' in q else 'Payments Gateway is owned by Finance IT.'\n"
        "print('log line before json')\n"
        "print(json.dumps({'answer': ans, 'sources': [{'path': 'arch 2026.md', 'snippet': ans}], 'tokens': 5}))\n",
        encoding="utf-8")
    card = {"name": "cmd-sys", "adapter": "command",
            "options": {"cmd": f'"{sys.executable}" "{script}"', "timeout_s": 60,
                        "response": {"citations": "sources", "citation_file": "path", "citation_quote": "snippet"}}}
    out = run(cfg, [card], "cmd", log=lambda *_: None)
    rows = {r["question_id"]: r for r in util.read_jsonl(out / "answers" / "cmd-sys.jsonl")}
    assert rows["q01"]["citations"][0]["file"] == "arch 2026.md" and rows["q01"]["tokens"] == 5
    meta = util.read_json(out / "systems" / "cmd-sys.json")
    assert meta["resources"]["wall_s"] > 0 and meta["latency_p50"] is not None
    res = score(cfg, out, log=lambda *_: None)
    assert res["per_question"]["cmd-sys"]["q01"]["quote_exact"] == 1


def test_sheet_export_import_and_update(bench_env):
    cfg, data, work = bench_env
    out = run(cfg, systems_from(cfg), "sheet", log=lambda *_: None)
    sheet = export_sheet(cfg, out, n=2)
    key = util.read_json(out / "key.json")
    with open(sheet, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    assert len(rows) == 6 and all("system" not in r for r in rows)
    assert not any(name in sheet.read_text(encoding="utf-8-sig") for name in ("baseline-chunk-rag", "no-retrieval"))
    for r in rows:
        r["grade"] = "2"
    rows[0]["grade"] = "7"
    with open(sheet, "w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    d = import_grades(out)
    assert len(d["grades"]) == 5 and d["problems"] and set(key) >= {g["blind_id"] for g in d["grades"]}
    res = score(cfg, out, log=lambda *_: None)
    assert res["human_check"]["n"] == 5 and "Judge vs people" in (out / "report.md").read_text(encoding="utf-8")

    # update test: change the owner, re-run, score against the *_after expectations
    p = data / "reviews" / "arch 2026.md"
    p.write_text(p.read_text(encoding="utf-8").replace("owned by Finance IT.", "owned by Group Treasury."),
                 encoding="utf-8")
    build(data, work / "corpus")
    cfg2 = load_config(work / "bench.yaml")
    out2 = run(cfg2, systems_from(cfg2), "after", log=lambda *_: None)
    u = update_test(cfg2, out, out2, HeuristicJudge())
    assert u["systems"]["baseline-chunk-rag"]["updated"] == 1
    assert u["systems"]["baseline-no-retrieval"]["updated"] == 0
    assert (Path(out2) / "update_test.md").exists()


def test_cli_init_check_template(tmp_path, bench_env, capsys):
    from bench.__main__ import main
    assert main(["init", str(tmp_path / "b")]) == 0
    assert (tmp_path / "b" / "bench.yaml").exists() and (tmp_path / "b" / "wrap_template.py").exists()
    cfg, data, work = bench_env
    assert main(["check", "--config", str(work / "bench.yaml")]) == 0
    assert main(["template", "--config", str(work / "bench.yaml"), "--out", str(work / "t.jsonl")]) == 0
    t = util.read_jsonl(work / "t.jsonl")
    assert len(t) == 4 and t[0]["question_id"] == "q01"
    assert main(["validate", "--config", str(work / "bench.yaml"), str(work / "t.jsonl")]) == 0
    json.dumps(t)


def test_intelkb_adapter_direct(bench_env, tmp_path, monkeypatch):
    """Our KB through the intelkb adapter: search -> answer writer -> citations mapped back to corpus files."""
    import subprocess
    pytest.importorskip("intelkb.kb")
    cfg, data, work = bench_env
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "remote.git")], check=True)
    for k, v in {"GIT_AUTHOR_NAME": "bot", "GIT_AUTHOR_EMAIL": "b@x", "GIT_COMMITTER_NAME": "bot",
                 "GIT_COMMITTER_EMAIL": "b@x"}.items():
        monkeypatch.setenv(k, v)
    st = tmp_path / "settings.toml"
    st.write_text(f'''[workspace]
root = "{(tmp_path / 'kbdata').as_posix()}"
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
[review]
preset = "strict"
''', encoding="utf-8")
    from intelkb import config
    from intelkb.kb import KB, Shared
    from intelkb.pipeline import nightly
    kb = KB("t", Shared(config.load(st))).ensure()
    (kb.repo_path / "sources.yaml").write_text(f'folders:\n  - path: "{data.as_posix()}"\n', encoding="utf-8")
    nightly(kb, ignore_window=True)
    card = {"name": "intelkb", "adapter": "intelkb", "options": {"mode": "direct", "settings": str(st), "kb": "t"}}
    out = run(cfg, [card], "ikb", log=lambda *_: None)
    rows = {r["question_id"]: r for r in util.read_jsonl(out / "answers" / "intelkb.jsonl")}
    assert not rows["q01"].get("error"), rows["q01"]
    files = {c["file"] for c in rows["q01"]["citations"]} | {r["file"] for r in rows["q01"]["retrieved"]}
    assert "reviews/arch 2026.md" in files
    res = score(cfg, out, log=lambda *_: None)
    assert res["systems"]["intelkb"]["metrics"]["n"] == 4

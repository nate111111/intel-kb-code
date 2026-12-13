"""Import of AI-built KBs (intelkb/importkb.py, docs/IMPORT_KB.md): dry-run report, import as unverified
synthesis sources in their own search layer, no corroboration from imported pages, based_on resolution,
seeds, re-import idempotence, facts from imported pages go to a person, and the bench adapter.

Fixtures: tests/data/import_kb/old-wiki (an "AI-built KB" in Hebrew and English with front matter, wiki
links, links to raw files, a FAQ page, nested folders and a docx) and tests/data/import_raw/raw (the raw
files those pages summarise)."""
from __future__ import annotations

import json
import shutil
import subprocess
import sys
from pathlib import Path

import pytest
import yaml

from intelkb import importkb, tradecraft
from intelkb.pipeline import RunLog, ingest_file, poll

from test_review import human_merge, make_env

DATA = Path(__file__).resolve().parent / "data"
LABEL = "old-wiki"


def _env(tmp_path, monkeypatch, extra: str = ""):
    shutil.copytree(DATA / "import_raw", tmp_path / "import_raw")
    shutil.copytree(DATA / "import_kb", tmp_path / "import_kb")
    s, kb = make_env(tmp_path, monkeypatch, {}, '[ingest]\nparse_isolation = false\n'
                     '[import_kb]\nfront_matter = { sources = ["derived_from"] }\nseeds = ["all"]\n' + extra)
    log = RunLog(kb.name)
    for p in sorted((tmp_path / "import_raw" / "raw").iterdir()):
        ingest_file(kb, p, log)
    assert len(log.ingested) == 3, log.failed
    kb.git.commit_all("raw ingest")
    kb.git.push_main()
    kb.reload()
    return s, kb, tmp_path / "import_kb" / LABEL


def _raw_sid(kb, name: str) -> str:
    for sid in kb.registry.all_ids():
        rec = kb.registry.record(sid)
        if (rec.get("origin") or {}).get("path", "").endswith(name):
            return sid
    raise KeyError(name)


def _import_and_merge(tmp_path, kb, folder):
    res = importkb.run(kb, folder, LABEL)
    assert res["branch"], res
    human_merge(tmp_path, res["branch"])
    poll(kb)
    kb.reload()
    return res


def test_dry_run_report_first_run(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch)
    res = importkb.run(kb, folder, LABEL)              # first run of a label: dry run
    assert res["dry_run"] and res["first_run_dry"] and "note" in res
    assert not importkb.imported_sources(kb.registry)
    rep = json.loads(Path(res["report_json"]).read_text(encoding="utf-8"))
    md = Path(res["report_md"]).read_text(encoding="utf-8")
    assert rep["files"] == 7                          # .obsidian skipped
    assert rep["by_type"][".md"]["count"] == 5 and rep["by_type"][".docx"]["count"] == 1
    assert rep["by_type"][".json"]["count"] == 1
    assert rep["max_depth"] == 2 and rep["folders"] >= 3
    assert {"title", "aliases", "sources", "derived_from", "tags"} <= set(rep["front_matter_keys"])
    assert {"wiki", "markdown", "front_matter", "url", "path"} <= set(rep["link_styles"])
    assert rep["internal_links"] >= 5
    rr = rep["raw_refs"]
    # core-banking (path), limits.md (front matter mapped from derived_from, and the docx path), Hebrew name,
    # data.json (file name)
    assert rr["resolved"] >= 5 and {"path", "name"} <= set(rr["by_method"]), rr
    assert any("ghost-report.pdf" in u["ref"] for u in rep["unresolved"])
    assert any("intranet.example" in u["ref"] for u in rep["unresolved"])
    assert rep["qa_pairs"] == 3
    assert "Dry run" in md and "Unresolved references" in md and "ghost-report.pdf" in md
    assert "raw references" in res["summary"]
    # seeds written, nothing applied
    seeds = res["report"]["seeds"]
    assert set(seeds) == {"aliases", "topics", "questions", "eval"}
    assert not (kb.repo_path / "aliases").exists()
    assert yaml.safe_load((kb.repo_path / "wiki" / "_tree.yaml").read_text(encoding="utf-8")).get("topics") in ([], None)


def test_seeds_output(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch)
    res = importkb.run(kb, folder, LABEL, dry_run=True)
    seeds = res["report"]["seeds"]
    csv_text = Path(seeds["aliases"]).read_text(encoding="utf-8")
    assert "trusted = false" in csv_text and "group,name,lang" in csv_text
    rows = [ln.split(",") for ln in csv_text.splitlines() if ln and not ln.startswith(("#", "group"))]
    names = {r[1]: r[2] for r in rows}
    assert names.get("CBS") == "en" and names.get("ליבה בנקאית") == "he" and "Core Banking" in names
    assert names.get("מערכת הסליקה") == "he"
    from intelkb import names as names_mod                         # loads as an alias table
    p = tmp_path / "cand.csv"
    p.write_text(csv_text, encoding="utf-8")
    names_mod.CFG["alias_tables"] = [{"path": str(p), "trusted": False}]
    try:
        names_mod._ALIAS_CACHE.clear()
        tab = names_mod.alias_table()
        assert tab and any("cand.csv" in g for gs in tab.values() for g in gs)
    finally:
        names_mod.CFG["alias_tables"] = []
        names_mod._ALIAS_CACHE.clear()
    tree = yaml.safe_load(Path(seeds["topics"]).read_text(encoding="utf-8"))
    titles = {t["title"] for t in tree["topics"]}
    assert {"systems", "מערכות", "notes"} <= titles
    sysnode = next(t for t in tree["topics"] if t["title"] == "systems")
    assert sysnode["subtopics"][0]["title"] == "payments" and "Core Banking" in sysnode["keywords"]
    hints = Path(seeds["questions"]).read_text(encoding="utf-8")
    assert "Core Banking" in hints and "Risks" in hints and "question in the page" in hints
    ev = yaml.safe_load(Path(seeds["eval"]).read_text(encoding="utf-8"))
    assert len(ev) == 3 and all(q["frozen"] is False and q["heldout"] is False for q in ev)
    who = next(q for q in ev if q["q"] == "Who owns Core Banking?")
    assert "Finance IT" in who["reference_answer"]
    from intelkb.evaluate import load_questions                    # eval/questions format
    assert len(load_questions(Path(seeds["eval"]))) == 3
    # the hints feed questions-draft
    from intelkb import questions
    from intelkb.llm import FakeLLM
    seen = {}
    orig = FakeLLM._fake_json

    def spy(self, task, system, user):
        if task == "cq_draft":
            seen["user"] = user
        return orig(self, task, system, user)
    monkeypatch.setattr(FakeLLM, "_fake_json", spy)
    questions.draft(kb, 5, propose=False, hints=hints)
    assert "OUTLINE OF AN EXISTING AI-BUILT KB" in seen["user"] and "Core Banking" in seen["user"]


def test_import_unverified_layer_and_based_on(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch)
    importkb.run(kb, folder, LABEL, dry_run=True)
    res = _import_and_merge(tmp_path, kb, folder)
    c = res["report"]["import"]
    assert c["new"] == 7 and c["failed"] == 0
    imp = importkb.imported_sources(kb.registry, LABEL)
    assert len(imp) == 7
    core = next(r for r in imp.values() if r["imported_kb"]["rel_path"] == "systems/core-banking.md")
    assert core["source_class"] == "synthesis" and core["source_info_manual"] is True
    assert core["origin"]["kind"] == "imported-kb" and core["origin"]["key"] == f"imported-kb:{LABEL}:systems/core-banking.md"
    assert [b["source_id"] for b in core["based_on"]] == [_raw_sid(kb, "core-banking-review.md")]
    assert any("ghost-report.pdf" in u["ref"] for u in core["based_on_unresolved"])
    gw = next(r for r in imp.values() if r["imported_kb"]["rel_path"] == "systems/payments/gateway.md")
    assert gw["based_on"][0]["source_id"] == _raw_sid(kb, "limits.md")
    he = next(r for r in imp.values() if r["imported_kb"]["rel_path"] == "מערכות/מערכת-תשלומים.md")
    assert he["based_on"][0]["source_id"] == _raw_sid(kb, "דוח-מערכות.txt") and he["language"] == "he"
    # front matter removed from the snapshot text
    snap = kb.registry.snapshot(next(sid for sid, r in imp.items() if r is core))
    assert "aliases:" not in snap.text and "Core Banking is owned by Finance IT" in snap.text
    # search: own layer, unverified
    out = kb.searcher().search("Core Banking owned by Finance IT", 20, include_external=False)
    layers = {r["layer"] for r in out["results"]}
    assert "imported" in layers and "document" in layers
    hit = next(r for r in out["results"] if r["layer"] == "imported")
    assert hit["verification"].startswith("unverified") and hit["status"] == "unverified"
    assert hit["extra"]["imported_kb"] == LABEL
    only = kb.searcher().search("Payments Gateway", 10, layers=["imported"], include_external=False)
    assert only["results"] and all(r["layer"] == "imported" for r in only["results"])
    from intelkb.gaps import is_approved
    assert not any(is_approved(r) for r in only["results"])
    # citation details show it is an imported page and what it is based on
    from intelkb.sourceinfo import links
    lk = links(kb.registry, next(sid for sid, r in imp.items() if r is core))
    assert lk["imported_kb"] == LABEL and lk["based_on_sources"] == [_raw_sid(kb, "core-banking-review.md")]
    # a log line on main
    assert "import |" in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_imported_pages_never_corroborate(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch)
    importkb.run(kb, folder, LABEL, dry_run=True)
    _import_and_merge(tmp_path, kb, folder)
    raw = _raw_sid(kb, "core-banking-review.md")
    imp_sid = next(sid for sid, r in importkb.imported_sources(kb.registry).items()
                   if r["imported_kb"]["rel_path"] == "systems/core-banking.md")
    fact = {"id": "f-00000001", "evidence": [
        {"cite": f"{raw}@v1#sec1.s1", "quote": "Core Banking is owned by Finance IT."},
        {"cite": f"{imp_sid}@v1#sec1.s1", "quote": "Core Banking is owned by Finance IT."}]}
    c = tradecraft.corroborate(kb.repo_path, fact, s)
    assert c["independent"] == 1 and c["status"] == "single_source" and c["imported"] == [imp_sid]
    assert any("imported AI-written page" in x for x in c["circular"])
    # also with circular downgrading off, and with the corroboration rule off (two distinct sources rule)
    s2 = __import__("intelkb.config", fromlist=["load"]).load(overrides={"tradecraft": {"downgrade_on_circular": False}})
    assert tradecraft.corroborate(kb.repo_path, fact, s2)["independent"] == 1
    s3 = __import__("intelkb.config", fromlist=["load"]).load(overrides={"tradecraft": {"corroboration": False}})
    assert tradecraft.status_for(kb.repo_path, fact, s3) == "single_source"
    # two imported pages agreeing are still no corroboration of each other
    other = next(sid for sid, r in importkb.imported_sources(kb.registry).items()
                 if r["imported_kb"]["rel_path"] == "faq.md")
    f2 = {"id": "f-00000002", "evidence": [{"cite": f"{imp_sid}@v1#a", "quote": "x"}, {"cite": f"{other}@v1#a", "quote": "y"}]}
    assert tradecraft.corroborate(kb.repo_path, f2, s)["independent"] == 0
    from intelkb.synthesis import independent_sources
    assert independent_sources(kb.registry, [raw, imp_sid, other]) == 1


def test_facts_from_imported_pages_go_to_a_person(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch, 'extract_facts = true\n[review]\npreset = "balanced"\naudit_rate = 0.0\n'
                         'audit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n')
    importkb.run(kb, folder, LABEL, dry_run=True)
    res = _import_and_merge(tmp_path, kb, folder)
    assert res["report"]["import"].get("fact_candidates", 0) >= 1
    from intelkb import facts
    imp = set(importkb.imported_sources(kb.registry))
    cands = [c for c in facts.load_candidates(kb.repo_path) if c["cite"].split("@")[0] in imp]
    assert cands
    d = yaml.safe_load((kb.repo_path / "candidates" / f"{cands[0]['cite'].split('@')[0]}.yaml").read_text(encoding="utf-8"))
    assert d["imported_kb"] == LABEL and d["based_on"]
    from intelkb import review
    plans = review.decide(kb, cands, write_log=False)
    assert plans and all(p.route == "human" for p in plans)
    assert all("imported AI-built KB" in p.why for p in plans)


def test_reimport_idempotent_changed_and_deleted(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch)
    importkb.run(kb, folder, LABEL, dry_run=True)
    _import_and_merge(tmp_path, kb, folder)
    head = kb.git.rev("main")
    again = importkb.run(kb, folder, LABEL)
    assert again["branch"] is None and again["report"]["import"]["unchanged"] == 7
    assert kb.git.rev("main") == head
    # change one page, delete one
    p = folder / "systems" / "core-banking.md"
    p.write_text(p.read_text(encoding="utf-8") + "\nCore Banking is hosted in the north data centre.\n", encoding="utf-8")
    (folder / "data.json").unlink()
    res = importkb.run(kb, folder, LABEL)
    c = res["report"]["import"]
    assert c["changed"] == 1 and c["missing_files"] == ["data.json"] and c["unchanged"] == 5
    assert "data.json" in Path(res["report_md"]).read_text(encoding="utf-8")
    # an import still waiting for review blocks a second one of the same label
    wait = importkb.run(kb, folder, LABEL)
    assert wait.get("waiting") == res["branch"]
    human_merge(tmp_path, res["branch"])
    poll(kb)
    kb.reload()
    imp = importkb.imported_sources(kb.registry, LABEL)
    core = next(r for r in imp.values() if r["imported_kb"]["rel_path"] == "systems/core-banking.md")
    assert core["current_version"] == 2 and len(core["versions"]) == 2
    gone = next(r for r in imp.values() if r["imported_kb"]["rel_path"] == "data.json")
    assert gone["imported_kb"]["missing_since"]
    out = kb.searcher().search("System list", 20, layers=["imported"], include_external=False)
    assert not any(r["title"] == "System list" for r in out["results"])
    # the file comes back: listed again, back in search after the next import
    (folder / "data.json").write_text('{"title": "System list", "systems": ["Core Banking"]}', encoding="utf-8")
    res2 = importkb.run(kb, folder, LABEL)
    assert res2["report"]["import"]["missing_files"] == [] and res2["report"]["import"]["changed"] == 1


def test_caps_and_cli(tmp_path, monkeypatch):
    s, kb, folder = _env(tmp_path, monkeypatch, "max_files_per_run = 3\n")
    importkb.run(kb, folder, LABEL, dry_run=True)
    res = importkb.run(kb, folder, LABEL)
    assert res["report"]["import"]["new"] == 3 and len(res["report"]["import"]["deferred_files"]) == 4
    with pytest.raises(ValueError):
        importkb.run(kb, folder, "bad label!")
    from intelkb import cli
    rc = cli.main(["--settings", str(tmp_path / "settings.toml"), "import-kb", str(folder), "--name", "second",
                   "--dry-run", "--seeds", "aliases"])
    assert rc == 0
    assert (importkb.out_dir(kb, "second") / "seeds" / "aliases_candidates.csv").exists()
    assert not (importkb.out_dir(kb, "second") / "seeds" / "suggested_tree.yaml").exists()


def test_bench_adapter_imported_kb(tmp_path):
    root = Path(__file__).resolve().parents[1]
    if str(root) not in sys.path:
        sys.path.insert(0, str(root))
    from bench.corpus import Corpus, build
    from bench.report import score
    from bench.run import load_config, run
    data = tmp_path / "bench-data"
    shutil.copytree(DATA / "import_raw" / "raw", data)
    kbdir = tmp_path / "old-wiki"
    shutil.copytree(DATA / "import_kb" / LABEL, kbdir)
    work = tmp_path / "bench"
    work.mkdir()
    build(data, work / "corpus")
    (work / "questions.yaml").write_text(
        "- id: q01\n  type: lookup\n  question: Who owns Core Banking?\n  reference_answer: Finance IT owns Core Banking.\n"
        "  key_facts: [Core Banking is owned by Finance IT]\n  expected_sources: [core-banking-review.md]\n"
        "- id: q02\n  type: unanswerable\n  question: What is the cafeteria menu for Friday?\n", encoding="utf-8")
    (work / "bench.yaml").write_text(
        "corpus: corpus/corpus.json\nquestions: questions.yaml\nresults_dir: results\nseed: 7\nk: 5\n"
        "llm: {provider: fake}\njudge: {provider: heuristic}\nsystems: []\nfull_context_baseline: off\n", encoding="utf-8")
    cfg = load_config(work / "bench.yaml")
    card = {"name": "old-wiki", "adapter": "imported_kb", "options": {"folder": str(kbdir), "top_k": 4,
                                                                      "front_matter": {"sources": ["derived_from"]}}}
    out = run(cfg, [card], "imp", log=lambda *_: None)
    from bench import util
    got = {r["question_id"]: r for r in util.read_jsonl(out / "answers" / "old-wiki.jsonl")}
    assert not got["q01"].get("error"), got["q01"]
    assert "core-banking-review.md" in [r["file"] for r in got["q01"]["retrieved"]]
    assert "Core Banking" in got["q01"]["answer"] and got["q01"]["citations"]
    res = score(cfg, out, log=lambda *_: None)
    assert "old-wiki" in res["systems"]
    c = Corpus.load(cfg["corpus"])
    assert c.resolve("core-banking-review.md") == "core-banking-review.md"

"""Synthesis tests: concept/comparison pages, topic summaries and subtopics, findings, wikilinks.
No network: fake LLM, fake embeddings, local bare Git remote."""
from __future__ import annotations

import subprocess

import pytest

from intelkb import config, mdstore, synthesis, wiki
from intelkb.entities import Entity, EntityStore, fact_id
from intelkb.llm import FakeLLM
from intelkb.parsers import Parsed, Segment
from intelkb.sources import Registry


def _settings(**over):
    base = {"llm": {"provider": "fake"}, "embeddings": {"mode": "fake"}, "ocr": {"mode": "none"},
            "vision": {"mode": "off"}, "confluence": {"mode": "off"}, "search": {"sources": ["kb"], "multi_query": 0},
            # these tests check the strict per-sentence rule and inline ids; claim level / footnotes:
            # tests/test_schema_wiki.py
            "wiki": {"citation_level": "sentence", "render": "inline"}, "answers": {"citation_level": "sentence"}}
    for k, v in over.items():
        base.setdefault(k, {}).update(v)
    return config.load(overrides=base)


def _source(reg: Registry, key: str, text: str) -> str:
    snap, _ = reg.save({"key": key, "kind": "file"}, Parsed([Segment(text, {"section": "Main"})], "md"),
                       mdstore.sha(text), key)
    return f"{snap.source_id}@v{snap.version}#{snap.segments[0].anchor}"


def _fact(subject: Entity, prop: str, value: str, cite: str, quote: str, status: str = "verified") -> dict:
    return {"id": fact_id(subject.id, prop, value), "property": prop, "value": value, "status": status,
            "evidence": [{"cite": cite, "quote": quote}], "verified_by": "Nate"}


def _world(repo):
    """Core Banking: two systems depend on it, from two different documents (a real concept).
    Ledger Hub: two systems depend on it, but from one document and its exact copy (not a concept)."""
    reg, store = Registry(repo), EntityStore(repo)
    a = _source(reg, "file:a", "Payments Gateway depends on Core Banking.")
    b = _source(reg, "file:b", "Loans Engine depends on Core Banking.")
    c = _source(reg, "file:c", "Card Switch depends on Ledger Hub. Fraud Engine depends on Ledger Hub.")
    c2 = _source(reg, "file:c-copy", "Card Switch depends on Ledger Hub. Fraud Engine depends on Ledger Hub.")
    core, hub = Entity("sys/core-banking", "System", "Core Banking"), Entity("sys/ledger-hub", "System", "Ledger Hub")
    store.upsert(core); store.upsert(hub)
    for name, cite, target, q in (("Payments Gateway", a, core, "Payments Gateway depends on Core Banking."),
                                  ("Loans Engine", b, core, "Loans Engine depends on Core Banking."),
                                  ("Card Switch", c, hub, "Card Switch depends on Ledger Hub."),
                                  ("Fraud Engine", c2, hub, "Fraud Engine depends on Ledger Hub.")):
        e = Entity(f"sys/{mdstore.slug(name)}", "System", name)
        e.facts.append(_fact(e, "depends_on", target.id, cite, q))
        store.upsert(e)
    store.reload()
    return reg, store


def test_concept_needs_two_independent_sources(tmp_path):
    reg, store = _world(tmp_path)
    s = _settings()
    changed = synthesis.refresh_all(FakeLLM(), tmp_path, store, s, {})
    core_key = mdstore.slug("pv depends_on Core Banking", 70)
    hub_key = mdstore.slug("pv depends_on Ledger Hub", 70)
    assert f"concept:{core_key}" in changed
    assert f"concept:{hub_key}" not in changed          # one document plus its exact copy = one source
    meta, body = mdstore.read(tmp_path / "wiki" / "concepts" / f"{core_key}.md")
    assert meta["kind"] == "concept_page" and meta["sources_count"] == 2
    assert "unsupported generalisation" not in body and meta["dropped_unsourced_sentences"] >= 1
    for sec in ("## Definition", "## What the sources agree on"):
        part = body.split(sec, 1)[1].split("##", 1)[0]
        for line in [x for x in part.splitlines() if x.strip()]:
            assert line.rstrip().endswith("]") and "[f-" in line       # every sentence carries fact ids
    assert "[[entities/System/" in body                                # wikilinks for Obsidian
    # a second run with nothing changed does nothing
    again = synthesis.refresh_all(FakeLLM(), tmp_path, store, s, {})
    assert not [c for c in again if c.startswith("concept:")]
    # raise the bar to 3 sources: no concept qualifies
    assert synthesis.concept_candidates(tmp_path, store, _settings(synthesis={"concept_min_sources": 3})) == []


def test_unapproved_facts_are_not_used(tmp_path):
    reg, store = _world(tmp_path)
    for e in store.all():
        for f in e.facts:
            f["status"] = "candidate_like"
        store.upsert(e)
    store.reload()
    assert synthesis.concept_candidates(tmp_path, store, _settings()) == []


def test_comparison_table_cites_every_cell(tmp_path):
    reg, store = _world(tmp_path)
    changed = synthesis.refresh_all(FakeLLM(), tmp_path, store, _settings(synthesis={"concepts": False}), {})
    assert "comparison:system" in changed
    meta, body = mdstore.read(tmp_path / "wiki" / "comparisons" / "system.md")
    assert meta["kind"] == "comparison"
    rows = [l for l in body.splitlines() if l.startswith("| [")]
    assert len(rows) == 4 and all("[f-" in r for r in rows)


def test_topic_summary_subtopics_and_dropped_sentence(tmp_path):
    reg, store = _world(tmp_path)
    (tmp_path / "wiki").mkdir(exist_ok=True)
    (tmp_path / "wiki" / "_tree.yaml").write_text(
        "topics:\n  - id: core\n    title: Core systems\n    types: [System]\n"
        "    subtopics:\n      - id: core-banking\n        title: Core Banking\n        entities: [sys/payments-gateway]\n",
        encoding="utf-8")
    tree = wiki.load_tree(tmp_path)
    assert [t["parent"] for t in tree] == [None, "core"]
    changed = synthesis.refresh_all(FakeLLM(), tmp_path, store, _settings(synthesis={"concepts": False}), {})
    assert {"core", "core-banking"} <= set(changed)
    meta, body = mdstore.read(tmp_path / "wiki" / "core.md")
    assert meta["kind"] == "wiki_page"
    assert body.index("## Summary") < body.index("## Key facts")
    assert "Unsupported claim." not in body and meta["dropped_unsourced_sentences"] >= 1
    assert "[Core Banking](core-banking.md)" in body and "[[wiki/core-banking|Core Banking]]" in body
    _, sub = mdstore.read(tmp_path / "wiki" / "core-banking.md")
    assert "Part of [Core systems](core.md)" in sub
    # wikilinks can be switched off
    wiki.configure(_settings(synthesis={"wikilinks": False}))
    try:
        (tmp_path / "wiki" / "core.md").unlink()
        synthesis.refresh_all(FakeLLM(), tmp_path, store, _settings(synthesis={"concepts": False, "wikilinks": False}), {})
        assert "[[" not in mdstore.read(tmp_path / "wiki" / "core.md")[1]
    finally:
        wiki.configure(_settings())


@pytest.fixture()
def kb(tmp_path, monkeypatch):
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "remote.git")], check=True)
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
[wiki]
citation_level = "sentence"  # strict rule and inline ids here; claim level / footnotes: test_schema_wiki.py
render = "inline"
[answers]
citation_level = "sentence"
[review.kinds]
finding = "human"          # this fixture tests the person-merges path; AI/auto paths: test_findings_review_policy
''', encoding="utf-8")
    for k in ("AUTHOR", "COMMITTER"):
        monkeypatch.setenv(f"GIT_{k}_NAME", "intelkb-bot")
        monkeypatch.setenv(f"GIT_{k}_EMAIL", "bot@x")
    from intelkb.kb import KB, Shared
    k = KB("t", Shared(config.load(st))).ensure()
    _world(k.repo_path)
    k.git.commit_all("world")
    k.git.push(k.git.main)
    k.reload()
    return k


def test_findings_refused_accepted_and_stale(kb):
    fid = fact_id("sys/payments-gateway", "depends_on", "sys/core-banking")
    bad = synthesis.propose_finding(kb, "agent-1", "What depends on Core Banking",
                                    "Which systems depend on Core Banking?",
                                    f"Payments Gateway depends on Core Banking [{fid}]. It is also very fast.")
    assert not bad["ok"] and bad["uncited_sentences"] == ["It is also very fast."]
    good = synthesis.propose_finding(kb, "agent-1", "What depends on Core Banking",
                                     "Which systems depend on Core Banking?",
                                     f"Payments Gateway depends on Core Banking [{fid}].")
    assert good["ok"] and good["branch"].startswith("findings/")
    assert not (kb.repo_path / good["path"]).exists()                  # only on its branch until merged
    assert kb.index.sync(kb.repo_path, kb.store)["finding"] == 0
    # a person merges it
    import os
    subprocess.run(["git", "merge", "--no-ff", "-m", "approve finding", good["branch"]], cwd=kb.repo_path,
                   check=True, capture_output=True,
                   env={**os.environ, "GIT_AUTHOR_NAME": "Nate", "GIT_COMMITTER_NAME": "Nate"})
    kb.reload()
    assert synthesis.stamp_findings(kb) == [f"finding/{good['path'].split('/')[-1][:-3]}"]
    meta, body = mdstore.read(kb.repo_path / good["path"])
    assert meta["status"] == "accepted" and meta["accepted_by"] == "Nate" and meta["kind"] == "finding"
    assert "## Evidence" in body and "[[entities/System/payments-gateway|Payments Gateway]]" in body
    assert synthesis.list_findings(kb, stale_only=True) == []
    stats = kb.index.sync(kb.repo_path, kb.store)
    assert stats["finding"] == 1
    hits = kb.searcher().search("depend on Core Banking", 10, ["finding"], include_external=False)["results"]
    assert hits and hits[0]["layer"] == "finding" and hits[0]["status"] == "accepted"
    # the cited fact changes status -> the finding is stale
    e = kb.store.get("sys/payments-gateway")
    e.facts[0]["status"] = "retired"
    kb.store.upsert(e)
    kb.reload()
    stale = synthesis.list_findings(kb, stale_only=True)
    assert len(stale) == 1 and "retired" in stale[0]["why"][0]
    kb.index.sync(kb.repo_path, kb.store)
    hits = kb.searcher().search("depend on Core Banking", 10, ["finding"], include_external=False)["results"]
    assert hits and hits[0]["status"] == "stale"
    assert any("Stale findings" in l for l in synthesis.digest_lines(kb))



def test_findings_review_policy(kb):
    """finding kind 'ai': approve -> straight to main as accepted; low confidence -> merge request."""
    import json
    from intelkb.llm import FakeLLM
    from intelkb import review
    kb.s.data.setdefault("review", {}).setdefault("kinds", {})["finding"] = "ai"
    kb.s.data["review"]["audit_rate"] = 0
    fid = fact_id("sys/payments-gateway", "depends_on", "sys/core-banking")
    try:
        FakeLLM.review_reply = {"decision": "approve", "confidence": 0.95, "reasons": ["supported"]}
        ok = synthesis.propose_finding(kb, "agent-1", "Core Banking dependants", "What depends on it?",
                                       f"Payments Gateway depends on Core Banking [{fid}].")
        assert ok["ok"] and ok["status"] == "accepted" and ok["approved_by"].startswith("ai:")
        meta, _ = mdstore.read(kb.repo_path / ok["path"])
        assert meta["status"] == "accepted" and meta["review"]["decision"] == "approve"
        FakeLLM.review_reply = {"decision": "approve", "confidence": 0.3, "reasons": ["unsure"]}
        low = synthesis.propose_finding(kb, "agent-1", "Core Banking dependants again", "Again?",
                                        f"Payments Gateway depends on Core Banking [{fid}].")
        assert low["ok"] and low["branch"].startswith("findings/")
    finally:
        FakeLLM.review_reply = None
    rows = [json.loads(l) for l in review.decisions_path(kb.repo_path).read_text(encoding="utf-8").splitlines()]
    assert [r["decision"] for r in rows if r["kind"] == "finding"] == ["approve", "escalate"]
    kb.s.data["review"]["kinds"]["finding"] = "auto"
    auto = synthesis.propose_finding(kb, "agent-1", "Auto one", "Q?", f"Payments Gateway depends on Core Banking [{fid}].")
    assert auto["ok"] and auto["approved_by"] == "auto"


def test_wiki_route_by_kind(kb, monkeypatch):
    """Topic, concept and comparison pages are routed by their own review kind."""
    from intelkb import pipeline
    kb.s.data.setdefault("review", {})["kinds"] = {"wiki_page": "auto", "concept_page": "human", "comparison": "auto"}
    class WT:
        path = kb.repo_path
    for rel in ("wiki/t1.md", "wiki/concepts/c1.md", "wiki/comparisons/system.md"):
        (kb.repo_path / rel).parent.mkdir(parents=True, exist_ok=True)
        mdstore.write(kb.repo_path / rel, {"title": rel}, "# x\n")
    to_main, to_person = pipeline._wiki_route(kb, WT(), ["t1", "concept:c1", "comparison:system"])
    assert to_main == ["t1", "comparison:system"] and to_person == ["concept:c1"]

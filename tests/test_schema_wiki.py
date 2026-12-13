"""SCHEMA.md, the working wiki, citation levels and footnotes (fake LLM, no network)."""
from __future__ import annotations

import yaml

from intelkb import citations, config, mdstore, schema, synthesis, wiki, working
from intelkb.answers import verify_answer
from intelkb.entities import fact_id
from intelkb.llm import FakeLLM
from intelkb.pipeline import nightly
from test_review import _call, make_env
from test_synthesis import _settings, _world

DOCS = {
    "architecture.md": ("# Architecture\n\nPayments Gateway depends on Core Banking.\n\n"
                        "Core Banking is owned by Finance IT.\n", None),
    "payments.md": ("# Payments\n\nPayments Gateway depends on Core Banking.\n"
                    "Ledger Hub is owned by Treasury.\n", None),
}


# ------------------------------------------------------------------ schema
def test_schema_loaded_injected_and_trimmed(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS)
    text = kb.schema_text
    assert "Hard rules" in text and "## 8. Glossary" in text            # from kb-template/SCHEMA.md
    llm = FakeLLM()
    kb.activate_schema()
    llm.json("card", "SYSTEM", "TEXT: hello")
    llm.json("rewrite", "SYSTEM", "QUESTION: x")
    assert "KB SCHEMA" in llm.systems["card"] and "Never invent a quote" in llm.systems["card"]
    assert "KB SCHEMA" not in llm.systems["rewrite"]                    # not every job needs the rulebook
    # trimmed to the budget, the start (hard rules) is kept
    short = schema.trimmed(text, 700)
    assert len(short) < 900 and "Hard rules" in short and "schema shortened" in short
    # switched off
    schema.activate(config.load(overrides={"schema": {"enabled": False}}), kb.repo_path)
    llm.json("card", "SYSTEM", "TEXT: hello")
    assert "KB SCHEMA" not in llm.systems["card"]
    # the nightly run injects it into the fact-extraction prompt
    kb.shared._llm = llm
    nightly(kb, ignore_window=True)
    assert "KB SCHEMA" in llm.systems["facts"] and "KB SCHEMA" in llm.systems["working"]


def test_get_schema_tool_and_glossary_proposal(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS)
    from intelkb.server import build
    srv = build(s)
    res = _call(srv, "get_schema", {})
    assert res["found"] and "Hard rules" in res["schema"] and res["glossary"] == []
    # discovery proposes glossary entries that are not in SCHEMA.md yet
    from intelkb import discover
    report = discover.run(kb, 2)
    prop = (kb.repo_path / "discovery" / "proposed_glossary.md").read_text(encoding="utf-8")
    assert "**PayGW**: Payments Gateway (aliases: PG-2)" in prop and "Glossary" in report.read_text(encoding="utf-8")
    with_term = kb.schema_text + "\n- **PayGW**: Payments Gateway\n"
    assert schema.glossary_proposal(with_term, [{"term": "paygw", "meaning": "x"}]) == []


def test_schema_changes_go_to_a_person(tmp_path):
    from intelkb import review
    for preset in ("strict", "balanced", "ai_first"):
        assert review.mode(config.load(overrides={"review": {"preset": preset}}), "schema") == "human"


# ------------------------------------------------------------------ working wiki
def test_working_wiki_created_incremental_and_checked(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS)
    log = nightly(kb, ignore_window=True)
    wdir = kb.repo_path / "wiki" / "working"
    for name in ("overview.md", "synthesis.md", "index.md"):
        assert (wdir / name).exists(), name
    pages = working.pages(kb.repo_path)
    assert pages and log.working_pages
    meta, body = next(iter(pages.values()))
    assert meta["kind"] == "working_page" and meta["trust"] == "ai-written"
    assert meta["generated_by"]["prompt"] == working.PROMPT_VERSION   # X2 convention: job prompt version
    # the invented quote was removed, the real one kept and verified
    assert "appears in no document at all" not in body and meta["removed_quotes"] >= 1
    assert '"' in body and "[doc-" in body
    assert "AI-written working page" in body
    # index lists every page; sources_seen records the source versions reflected
    idx_meta, idx = mdstore.read(wdir / "index.md")
    for slug in pages:
        assert f"]({slug}.md)" in idx
    assert set(idx_meta["sources_seen"]) == set(kb.registry.all_ids())
    assert "working" in (kb.repo_path / "log.md").read_text(encoding="utf-8")
    # nothing new: nothing rewritten
    before = {p.name: p.read_text(encoding="utf-8") for p in wdir.glob("*.md")}
    kb.reload()
    assert working.refresh(kb)["changed"] == []
    # a new source touching the same theme updates the affected page (incrementally, not from scratch)
    d = tmp_path / "docs"
    (d / "architecture-2.md").write_text("# Architecture update\n\nCore Banking depends on Ledger Hub.\n",
                                         encoding="utf-8")
    nightly(kb, ignore_window=True)
    after = {p.name: p.read_text(encoding="utf-8") for p in wdir.glob("*.md")}
    assert after["overview.md"] != before["overview.md"]
    updated = [n for n in before if n not in ("overview.md", "synthesis.md", "index.md")
               and after.get(n) != before[n]]
    assert updated and "Update: new sources were added." in after[updated[0]]
    # search: layer 'working', labelled AI-written
    kb.reload()
    kb.index.sync(kb.repo_path, kb.store)
    hits = kb.searcher().search("describes", 10, ["working"], include_external=False)["results"]
    assert hits and all(h["layer"] == "working" for h in hits)
    assert "orientation only" in hits[0]["label"] and "verify" in hits[0]["verification"]
    # checks: an orphan page and a broken link are reported
    mdstore.write(wdir / "stray.md", {"kind": "working_page", "title": "Stray"}, "# Stray\n\nSee [x](missing.md).\n")
    issues = [i["check"] for i in working.check(kb)]
    assert "working_orphan" in issues and "working_broken_link" in issues


def test_working_pages_readable_through_get_topic(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS)
    nightly(kb, ignore_window=True)
    from intelkb.server import build
    res = _call(build(s), "get_topic", {"topic_id": "working/overview"})
    assert res["found"] and res["kind"] == "working_page" and "orientation only" in res["trust_note"]


def test_working_wiki_can_be_switched_off(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, "[working_wiki]\nenabled = false")
    nightly(kb, ignore_window=True)
    assert not (kb.repo_path / "wiki" / "working").exists()


# ------------------------------------------------------------------ citation levels
def test_claim_heuristic():
    names = ["Core Banking"]
    assert citations.is_claim("Payments Gateway depends on Core Banking.", names)
    assert citations.is_claim("The budget is 40000 per year.")
    assert citations.is_claim("the platform depends on core banking.", names)
    assert citations.is_claim("it is owned by the finance team.")                   # property phrase
    assert not citations.is_claim("This section gives an overview of the main systems.")
    assert not citations.is_claim("Taken together, these points show how the pieces fit.")


def test_claim_level_keeps_connective_sentences_and_drops_uncited_claims():
    sents = [{"text": "Payments Gateway depends on Core Banking.", "ids": ["f-1"]},
             {"text": "Taken together, these points show how the pieces fit.", "ids": []},
             {"text": "Ledger Hub is owned by Treasury.", "ids": []}]
    kept, dropped = citations.keep_sentences(sents, "claim", ["Ledger Hub"])
    assert [k["text"] for k in kept] == [sents[0]["text"], sents[1]["text"]] and dropped == 1
    kept, dropped = citations.keep_sentences(sents, "sentence")
    assert [k["text"] for k in kept] == [sents[0]["text"]] and dropped == 2        # old rule unchanged
    kept, dropped = citations.keep_sentences(sents, "paragraph")
    assert len(kept) == 3 and dropped == 0
    kept, dropped = citations.keep_sentences(sents[1:], "paragraph")
    assert kept == [] and dropped == 2
    # llm mode: the writer's own claim marks win
    marked = [{"text": "Overall this is stable.", "ids": [], "claim": True}]
    assert citations.keep_sentences(marked, "claim", detection="llm")[0] == []
    assert citations.keep_sentences(marked, "claim")[0] == marked


def test_wiki_page_claim_level_and_footnotes(tmp_path):
    reg, store = _world(tmp_path)
    (tmp_path / "wiki").mkdir(exist_ok=True)
    (tmp_path / "wiki" / "_tree.yaml").write_text("topics:\n  - id: core\n    title: Core systems\n    types: [System]\n",
                                                  encoding="utf-8")
    s = _settings(wiki={"citation_level": "claim", "render": "footnotes"}, synthesis={"concepts": False})
    synthesis.refresh_all(FakeLLM(), tmp_path, store, s, {})
    meta, body = mdstore.read(tmp_path / "wiki" / "core.md")
    assert meta["citation_level"] == "claim" and meta["render"] == "footnotes"
    assert "Unsupported claim." in body                    # no checkable claim: kept under claim level
    assert "[^1]" in body and "\n[^1]: " in body and "<!-- id:f-" in body   # notes carry the fact id (hidden) ...
    fmap = citations.footnote_map(body)
    assert fmap["1"] in meta["fact_ids"]
    first_fact = store.find_fact(fmap["1"])[1]
    assert first_fact["evidence"][0]["quote"] in body      # ... and the exact quote
    key_facts = body.split("## Key facts", 1)[1].split("##", 1)[0]
    assert "[f-" not in key_facts                          # readable: no inline ids in the text
    # machine-readable claims for agents
    cl = citations.claims(body)
    assert cl and all(c["fact_ids"] for c in cl) and set(c["fact_ids"][0] for c in cl) <= set(meta["fact_ids"])
    # inline rendering and the strict sentence level still work
    (tmp_path / "wiki" / "core.md").unlink()
    synthesis.refresh_all(FakeLLM(), tmp_path, store,
                          _settings(wiki={"citation_level": "sentence", "render": "inline"},
                                    synthesis={"concepts": False}), {})
    meta2, body2 = mdstore.read(tmp_path / "wiki" / "core.md")
    assert "Unsupported claim." not in body2 and "[^1]" not in body2 and "[f-" in body2
    wiki.configure(_settings())


def test_get_topic_returns_fact_ids_with_footnotes_and_index_maps_them(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    (kb.repo_path / "wiki").mkdir(exist_ok=True)
    (kb.repo_path / "wiki" / "_tree.yaml").write_text(
        "topics:\n  - id: systems\n    title: Systems\n    types: [System]\n", encoding="utf-8")
    kb.git.commit_all("tree")
    nightly(kb, ignore_window=True)
    kb.reload()
    from intelkb.server import build
    res = _call(build(s), "get_topic", {"topic_id": "systems"})
    assert res["found"] and "[^1]" in res["page"]
    assert res["claims"] and all(c["fact_ids"] for c in res["claims"])
    assert {i for c in res["claims"] for i in c["fact_ids"]} <= set(res["fact_ids"])
    kb.index.sync(kb.repo_path, kb.store)
    hits = kb.searcher().search("Payments Gateway depends", 10, ["wiki"], include_external=False)["results"]
    assert hits and any(h.get("extra", {}).get("fact_ids") for h in hits)        # footnotes mapped to ids


def test_verify_answer_citation_levels(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0")
    nightly(kb, ignore_window=True)
    kb.reload()
    f = next(f for e in kb.store.all() for f in e.facts if f["property"] == "depends_on")
    ans = (f"Payments Gateway depends on Core Banking [{f['id']}]. In short, the pieces fit together well. "
           f"Ledger Hub is owned by Treasury.")
    v = verify_answer(kb, ans)                                         # default: claim
    assert v["uncited_sentences"] == ["Ledger Hub is owned by Treasury."]
    kb.shared.settings.data.setdefault("answers", {})["citation_level"] = "sentence"
    v = verify_answer(kb, ans)
    assert len(v["uncited_sentences"]) == 2
    kb.shared.settings.data["answers"]["citation_level"] = "paragraph"
    assert verify_answer(kb, ans)["uncited_sentences"] == []           # the paragraph cites something
    two = f"Payments Gateway depends on Core Banking [{f['id']}].\n\nLedger Hub is owned by Treasury."
    assert verify_answer(kb, two)["uncited_sentences"] == ["Ledger Hub is owned by Treasury."]


def test_settings_example_has_the_new_options():
    s = config.load()
    assert s.get("wiki.citation_level") == "claim" and s.get("wiki.render") == "footnotes"
    assert s.get("answers.citation_level") == "claim" and s.get("schema.max_chars") > 0
    assert s.get("working_wiki.enabled") is True and "working" in s.get("eval.configs")
    assert fact_id  # imported for symmetry with other tests
    assert yaml



def test_reprocess_rewrites_working_pages(tmp_path, monkeypatch):
    """X2's `intelkb reprocess --job working` calls working.reprocess, which rewrites and commits."""
    s, kb = make_env(tmp_path, monkeypatch, DOCS)
    nightly(kb, ignore_window=True)
    assert working.page_file(kb.repo_path, "overview").exists()
    from intelkb import reprocess
    FakeLLM.working_reply = {"title": "Overview", "summary": "rewritten",
                             "body": "## Main\nRewritten overview of the material.", "entities": [], "keywords": [],
                             "related": []}
    try:
        out = reprocess.run(kb, "working", below=99)
    finally:
        FakeLLM.working_reply = None
    summary = next(o for o in out if o.get("job") == "working")
    assert summary.get("done"), summary
    meta, body = mdstore.read(working.page_file(kb.repo_path, "overview"))
    assert "Rewritten overview" in body and meta["generated_by"]["job"] == "working"

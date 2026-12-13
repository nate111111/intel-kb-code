"""Ontology method (research C1-C5) and extraction/cards (D4, D5).
Run: python -m pytest -q tests/test_ontology_method.py   (no network, fake LLM)."""
from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import pytest
import yaml
from rdflib import Graph

from intelkb import cards, facts, ontology, ontology_ops, questions
from intelkb.entities import Entity, EntityStore, fact_id
from intelkb.llm import FakeLLM
from tests.test_review import make_env

TEMPLATE = Path(__file__).resolve().parents[1] / "kb-template"


def _onto_dir(tmp_path, core_extra: str = "", core: str | None = None) -> Path:
    d = tmp_path / "ontology"
    shutil.copytree(TEMPLATE / "ontology", d)
    p = d / "core.ttl"
    p.write_text((core if core is not None else p.read_text(encoding="utf-8")) + core_extra, encoding="utf-8")
    return p


# ------------------------------------------------------------------ C2: vocabularies
def test_vocab_files_parse_and_cover_the_standards():
    vocab = ontology.load_vocab(TEMPLATE / "ontology" / "vocab")
    assert not [k for k, v in vocab.files.items() if v.get("error")]
    for stem in ("org", "prov", "skos", "skosxl", "people_places", "schema_more", "dcterms", "dcat", "time",
                 "geo", "vcard", "wikidata", "geonames", "iso3166", "iso639", "iso15924", "iso4217", "dcmitype",
                 "cameo", "local"):
        assert stem in vocab.files, stem
    for term in ("org:Organization", "prov:wasDerivedFrom", "skos:prefLabel", "foaf:Person", "schema:Place",
                 "dcterms:isReplacedBy", "time:Interval", "gn:P.PPLC", "dcmitype:Text"):
        assert vocab.has(term), term
    assert vocab.files["iso3166"]["terms"] > 240 and vocab.files["iso639"]["terms"] > 180
    g = Graph().parse(str(TEMPLATE / "ontology" / "vocab" / "iso3166.ttl"), format="turtle")
    labels = {str(o) for o in g.objects(predicate=None) if getattr(o, "language", None) == "he"}
    assert "ישראל" in labels
    assert (TEMPLATE / "ontology" / "vocab" / "local.ttl").exists()


def test_core_specialises_standard_terms_and_lints_clean():
    onto = ontology.load(TEMPLATE / "ontology" / "core.ttl")
    assert onto.version == "0.1.0" and onto.version_iri.endswith("0.1.0")
    assert onto.parents["Organization"] == ["org:Organization"]
    assert "org:memberOf" in onto.props["works_for"].parents
    assert "(a kind of org:Organization)" in onto.prompt_text()
    assert ontology.lint(onto) == []
    # every owl:imports names a vocabulary file in the folder
    g = Graph().parse(str(TEMPLATE / "ontology" / "core.ttl"), format="turtle")
    from rdflib import OWL
    imports = {str(o) for o in g.objects(None, OWL.imports)}
    have = {v["ontology"] for v in onto.vocab().files.values()}
    assert imports <= have, imports - have


def test_lint_finds_structural_problems(tmp_path):
    bad = """
:A a owl:Class ; rdfs:subClassOf :B ; rdfs:comment "a" .
:B a owl:Class ; rdfs:subClassOf :A ; rdfs:comment "b" .
:C a owl:Class ; rdfs:subClassOf nope:Thing .
:p a owl:ObjectProperty ; rdfs:domain :A, :B ; rdfs:range :A ; rdfs:comment "p" .
:q a owl:ObjectProperty ; rdfs:subPropertyOf org:noSuchTerm ; rdfs:comment "q" .
"""
    core = (TEMPLATE / "ontology" / "core.ttl").read_text(encoding="utf-8").replace(
        "owl:versionIRI <https://intel-kb.local/ontology/0.1.0>", "owl:versionIRI <https://intel-kb.local/ontology/0.0.9>")
    p = _onto_dir(tmp_path, "@prefix nope: <https://nope.example/#> .\n" + bad, core)
    issues = ontology.lint(ontology.load(p))
    text = " | ".join(f"{i['term']}: {i['issue']}" for i in issues)
    assert "subclass cycle" in text and "2 domains" in text and "without rdfs:comment" in text
    assert "nope:Thing" in text and "org:noSuchTerm" in text and "owl:versionIRI" in text


# ------------------------------------------------------------------ C3: relation names fixed
def test_canonical_property_and_deprecation(tmp_path):
    extra = """
:operated_by a owl:ObjectProperty ; rdfs:domain :System ; rdfs:range :Organization ;
    skos:altLabel "run by", "operator" ; rdfs:comment "The unit that runs it." .
:runs a owl:ObjectProperty ; owl:deprecated true ; dcterms:isReplacedBy :operated_by ; rdfs:comment "old" .
"""
    onto = ontology.load(_onto_dir(tmp_path, extra))
    assert onto.canonical_property("owned_by") == ("owned_by", "exact")
    assert onto.canonical_property("Owned By") == ("owned_by", "label")
    assert onto.canonical_property("run by") == ("operated_by", "label")
    assert onto.canonical_property("runs") == ("operated_by", "deprecated")
    assert onto.canonical_property("ownd_by")[1] == "similar"
    assert onto.canonical_property("located near") == (None, "none")
    assert "- runs:" not in onto.prompt_text() and "- operated_by:" in onto.prompt_text()


class _UnknownRelationLLM(FakeLLM):
    def _fake_json(self, task, system, user):
        if task == "facts":
            self.calls += 1
            return {"facts": [
                {"subject": "Core Banking", "subject_type": "System", "property": "Owned By", "object": "Finance IT",
                 "object_type": "Organization", "quote": "Core Banking is owned by Finance IT.", "anchor": None},
                {"subject": "Core Banking", "subject_type": "System", "property": "hosted_in", "object": "DC-2",
                 "object_type": "Location", "quote": "Core Banking is owned by Finance IT.", "anchor": None}],
                "unmapped": [{"statement": "Core Banking is audited yearly", "suggested_property": "audited_by"}]}
        return super()._fake_json(task, system, user)


def test_extract_maps_names_and_queues_unknown_relations(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# Core\n\nCore Banking is owned by Finance IT.\n", None)})
    from intelkb.pipeline import RunLog, ingest_file
    kb.shared._llm = _UnknownRelationLLM(s)
    ingest_file(kb, tmp_path / "docs" / "a.md", RunLog(kb.name))
    cands = facts.load_candidates(kb.repo_path)
    assert [c["property"] for c in cands] == ["owned_by"]
    assert cands[0]["property_mapped_from"] == "Owned By" and cands[0]["property_mapping"] == "label"
    assert cands[0]["ontology_version"] == "0.1.0"
    q = {r["name"]: r for r in ontology_ops.load_queue(kb.repo_path)}
    assert {"hosted_in", "audited_by"} <= set(q) and q["hosted_in"]["seen"] == 1
    # a second extraction of the same source does not count it twice
    sid = cands[0]["cite"].split("@")[0]
    ontology_ops.queue_relations(kb.repo_path, sid, [{"suggested_property": "hosted_in", "statement": "x"}])
    assert {r["name"]: r for r in ontology_ops.load_queue(kb.repo_path)}["hosted_in"]["seen"] == 1


# ------------------------------------------------------------------ C1: competency questions
def test_starter_questions_pass_and_detect_missing_terms(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# A\n\nCore Banking is owned by Finance IT.\n", None)})
    res = questions.ontology_test(kb)
    assert res["ok"], res["issues"]
    cq = res["competency_questions"]
    assert cq["questions"] == 5 and cq["pass"] == 5 and cq["approved"] == 0
    # a question that needs a term the ontology lacks fails; a data test fails without facts
    p = questions.path(kb.repo_path, s)
    qs = questions.load(kb.repo_path, s) + [
        {"id": "CQ9", "question": "Which unit operates a system?", "status": "approved",
         "needs": {"classes": ["System"], "properties": ["operated_by"]}},
        {"id": "CQ10", "question": "Who owns it?", "status": "approved",
         "needs": {"properties": ["owned_by"]}, "data": {"property": "owned_by", "min_facts": 1}},
        {"id": "CQ11", "question": "Old one", "status": "retired", "needs": {"properties": ["nope"]}}]
    p.write_text(questions.dump(qs), encoding="utf-8")
    kb.reload()
    res = questions.ontology_test(kb)
    rows = {r["id"]: r for r in res["competency_questions"]["rows"]}
    assert not res["ok"] and rows["CQ9"]["result"] == "fail" and "operated_by missing" in rows["CQ9"]["problems"][0]
    assert rows["CQ10"]["result"] == "fail" and "data:" in rows["CQ10"]["problems"][0]
    assert "CQ11" not in rows


def test_questions_draft_goes_to_a_branch_for_approval(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# A\n\nCore Banking is owned by Finance IT.\n", None)})
    res = questions.draft(kb, sample_size=5, seeds=["How many users does a given system have?"])
    texts = [q["question"] for q in res["questions"]]
    # the fake drafts two questions the starter set already has: only the new ones are added
    assert "Which team operates a given system?" in texts and "How many users does a given system have?" in texts
    assert not any(t.startswith("Which organisation owns") for t in texts)
    assert all(q["status"] == "approved" and q["approved_by"] == "pending-review" and q["drafted_by"] == "ai:fake"
               for q in res["questions"])
    assert res["branch"].startswith("ontology/questions-")
    # nothing on main until a person merges
    assert len(questions.load(kb.repo_path, s)) == 5
    shown = subprocess.run(["git", "show", f"{res['branch']}:ontology/competency_questions.yaml"], cwd=kb.repo_path,
                           capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert len(yaml.safe_load(shown)["questions"]) == 5 + len(res["questions"])


def test_discovery_models_one_question_at_a_time(tmp_path, monkeypatch):
    docs = {f"d{i}.md": (f"# Doc {i}\n\nCore Banking is owned by Finance IT.\n", None) for i in range(4)}
    s, kb = make_env(tmp_path, monkeypatch, docs)
    p = questions.path(kb.repo_path, s)
    qs = [{"id": "CQ1", "question": "Which team operates a system?", "status": "approved"},
          {"id": "CQ2", "question": "Which systems exist?", "status": "approved"}]
    p.write_text(questions.dump(qs), encoding="utf-8")
    kb.reload()
    calls = []
    orig = FakeLLM._fake_json

    def spy(self, task, system, user):
        calls.append(task)
        return orig(self, task, system, user)
    monkeypatch.setattr(FakeLLM, "_fake_json", spy)
    from intelkb import discover
    discover.run(kb, 4)
    assert calls.count("discover_cq") == 2
    ttl = (kb.repo_path / "discovery" / "proposed_core.ttl").read_text(encoding="utf-8")
    g = Graph().parse(data=ttl, format="turtle")
    assert len(g) > 5
    assert "FunctionalProperty" not in ttl.split("# and add owl:FunctionalProperty")[1]     # C4: never from the AI
    assert ':fromQuestion "CQ1"' in ttl and ':fromQuestion "CQ2"' in ttl
    assert "rdfs:subClassOf org:OrganizationalUnit" in ttl and ":Rare" not in ttl
    trace = (kb.repo_path / "discovery" / "ontology_trace.md").read_text(encoding="utf-8")
    assert "Rare: seen in 1 sample documents" in trace


def test_discovery_caps(tmp_path):
    class S(dict):
        def get(self, k, d=None):
            return {"ontology.max_classes": 2, "ontology.min_docs": 1}.get(k, d)
    from intelkb import discover
    model = {"mode": "t", "classes": {}, "properties": {}, "cut": []}
    for i, n in enumerate(["A", "B", "C"]):
        discover._merge(model, "classes", {"name": n, "evidence": ["S1"], "definition": n},
                        *(["CQ1"] if i < 2 else [None]))
    discover._merge(model, "properties", {"name": "rel", "domain": "A", "range": "C", "evidence": ["S1"]}, "CQ1")
    vocab = ontology.load_vocab(TEMPLATE / "ontology" / "vocab")
    out = discover.check_model(model, S(), vocab, 3)
    assert set(out["classes"]) == {"A", "B"} and out["properties"]["rel"]["range"] == []
    assert any("over the cap" in c["why"] for c in out["cut"])


# ------------------------------------------------------------------ C4: one-value rules from data
def test_cardinality_from_data(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# A\n\nx\n", None)},
                     "[ontology]\nfunctional_min_entities = 2")
    st = kb.store
    for i in range(3):
        e = Entity(f"sys/s{i}", "System", f"S{i}")
        e.facts = [{"id": f"f-own{i}", "property": "owned_by", "value": "org/a", "status": "verified"},
                   {"id": f"f-d{i}a", "property": "depends_on", "value": "sys/x", "status": "verified"},
                   {"id": f"f-d{i}b", "property": "depends_on", "value": "sys/y", "status": "verified"}]
        st.upsert(e)
    kb.reload()
    rows = {r["property"]: r for r in ontology_ops.cardinality(kb, include_candidates=False)["properties"]}
    assert rows["owned_by"]["data_says"] == "single" and rows["owned_by"]["suggested_change"] is None
    assert rows["depends_on"]["data_says"] == "multi" and rows["depends_on"]["with_several_values"] == 3
    assert rows["status"]["data_says"] == "not enough data"
    p = ontology_ops.cardinality_report(kb)
    assert "| depends_on | 3 | 3 | multi |" in p.read_text(encoding="utf-8")


# ------------------------------------------------------------------ C5: versioning and migration
def test_migration_remaps_deprecated_terms_on_a_branch(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# A\n\nx\n", None)})
    core = kb.repo_path / "ontology" / "core.ttl"
    core.write_text(core.read_text(encoding="utf-8").replace('owl:versionInfo "0.1.0"', 'owl:versionInfo "0.2.0"')
                    .replace("ontology/0.1.0>", "ontology/0.2.0>") + """
:operated_by a owl:ObjectProperty ; rdfs:comment "The unit that runs it." .
:runs a owl:ObjectProperty ; owl:deprecated true ; dcterms:isReplacedBy :operated_by ; rdfs:comment "old" .
""", encoding="utf-8")
    e = Entity("sys/a", "System", "A")
    e.facts = [{"id": "f-00000001", "property": "runs", "value": "org/b", "status": "verified",
                "evidence": [{"cite": "doc-1@v1#p1", "quote": "q"}]}]
    kb.store.upsert(e)
    kb.git.commit_all("setup")
    kb.reload()
    assert any("deprecated" in i["issue"] for i in __import__("intelkb.curator", fromlist=["x"]).check(kb))
    plan = ontology_ops.migrate(kb, dry_run=True)
    assert plan["properties"] == 1 and plan["branch"] is None
    res = ontology_ops.migrate(kb)
    assert res["branch"].startswith("ontology/migrate-0.2.0")
    kb.reload()
    assert kb.store.get("sys/a").facts[0]["property"] == "runs"            # main unchanged
    shown = subprocess.run(["git", "show", f"{res['branch']}:{kb.store.path_of('sys/a').relative_to(kb.repo_path).as_posix()}"],
                           cwd=kb.repo_path, capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert "property: operated_by" in shown and "property_before_migration: runs" in shown
    assert "id: f-00000001" in shown                                        # citations keep working


def test_new_facts_record_the_ontology_version(tmp_path):
    p = _onto_dir(tmp_path)
    onto = ontology.load(p)
    store = EntityStore(tmp_path)
    c = {"id": "c1", "subject": "Core Banking", "subject_type": "System", "property": "owned_by",
         "object": "Finance IT", "object_type": "Organization", "quote": "q" * 10, "cite": "doc-a@v1#p1.s1",
         "quote_sha": "x", "status": "candidate", "flags": []}
    facts.promote(store, onto, [c])
    f = store.get("sys/core-banking").facts[0]
    assert f["ontology_version"] == "0.1.0"


# ------------------------------------------------------------------ D4: fixed decision per new fact
def _store_with(tmp_path, prop="depends_on", value="sys/old"):
    onto = ontology.load(_onto_dir(tmp_path))
    store = EntityStore(tmp_path)
    store.upsert(Entity("sys/old", "System", "Old"))
    store.upsert(Entity("sys/new", "System", "New"))
    e = Entity("sys/core-banking", "System", "Core Banking")
    fid = fact_id(e.id, prop, value)
    e.facts = [{"id": fid, "property": prop, "value": value, "status": "verified", "verified_by": "Nate",
                "evidence": [{"cite": "doc-a@v1#p1", "quote": "Core Banking depends on Old.", "as_of": "2025-01-01",
                              "as_of_source": "document"}]}]
    store.upsert(e)
    return onto, store, fid


def _cand(obj="New"):
    return {"id": "c9", "subject": "Core Banking", "subject_type": "System", "property": "depends_on", "object": obj,
            "object_type": "System", "quote": "Core Banking now depends on New.", "cite": "doc-b@v1#p1",
            "quote_sha": "x", "status": "candidate", "flags": [], "as_of": "2026-01-01", "as_of_source": "document"}


class _Settings(dict):
    def get(self, k, d=None):
        return super().get(k, d)


@pytest.mark.parametrize("decision,kind", [("update", "supersede"), ("duplicate", "add_source"),
                                           ("conflict", "dispute"), ("add", "new_fact")])
def test_fact_decision_labels_and_applies(tmp_path, monkeypatch, decision, kind):
    onto, store, fid = _store_with(tmp_path)
    llm = FakeLLM(None)
    monkeypatch.setattr(FakeLLM, "decision_reply", {"decision": decision, "target": fid, "reason": "test"})
    c = _cand()
    d = facts.decide_fact(llm, store, onto, c, _Settings({"facts.decision": "llm"}))
    assert d["decision"] == decision and d["target"] == (fid if decision != "add" else None) or decision == "add"
    c["decision"] = d
    from intelkb import review
    plan = review.plan_candidate(store, onto, c, _Settings())
    assert plan.fact_kind == kind
    assert (plan.decision_why is not None) == (decision != "add")   # differs from the rules: a person
    props = facts.promote(store, onto, [c], settings=_Settings())
    assert props[-1].kind == kind
    e = store.get("sys/core-banking")
    old = e.fact(fid)
    if decision == "update":
        assert old["status"] == "superseded" and "[decision: update]" in props[-1].summary
    elif decision == "duplicate":
        assert len(old["evidence"]) == 2 and len(e.facts) == 1
    elif decision == "conflict":
        assert old["status"] == "disputed" and e.facts[-1]["status"] == "disputed"
    else:
        assert old["status"] == "verified" and len(e.facts) == 2


def test_fact_decision_not_called_without_comparable_facts(tmp_path, monkeypatch):
    onto, store, fid = _store_with(tmp_path)
    llm = FakeLLM(None)
    assert facts.decide_fact(llm, store, onto, _cand("Old"), _Settings()) is None          # same value: rules
    c = _cand(); c["property"] = "owned_by"; c["object_type"] = "Organization"
    assert facts.decide_fact(llm, store, onto, c, _Settings()) is None                     # no owned_by facts yet
    assert facts.decide_fact(llm, store, onto, _cand(), _Settings({"facts.decision": "rules"})) is None
    assert llm.calls == 0


# ------------------------------------------------------------------ D5: better cards
def test_cards_keep_only_verified_questions_with_sections(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n\n"
                                                      "## Links\n\nPayments Gateway depends on Core Banking.\n", None)})
    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)
    kb.reload()
    card_files = list((kb.repo_path / "cards").glob("*.md"))
    assert card_files
    from intelkb import mdstore
    meta = mdstore.read(card_files[0])[0]
    assert meta["questions_dropped"] == 1                       # the invented one
    assert len(meta["questions"]) == 1 and meta["questions"][0]["anchor"]
    assert meta["questions_answered"] == [meta["questions"][0]["question"]]
    assert meta["outline"] and meta["scope"] == "Fake scope."


def test_card_entities_link_to_kb_ids(tmp_path):
    store = EntityStore(tmp_path)
    store.upsert(Entity("sys/payments-gateway", "System", "Payments Gateway", ["PayGW"]))
    card = {"entities": [{"name": "PayGW", "type": "System"}, {"name": "Unknown Thing", "type": "System"}]}
    assert cards.link_entities(card, store) == 1
    assert card["entities"][0]["id"] == "sys/payments-gateway" and "id" not in card["entities"][1]


def test_card_question_modes():
    from intelkb.parsers import Parsed, Segment
    from intelkb.sources import Registry
    import tempfile
    with tempfile.TemporaryDirectory() as d:
        reg = Registry(Path(d))
        snap, _ = reg.save({"key": "file:x", "kind": "file"},
                           Parsed([Segment("The gateway is owned by Finance IT.", {"section": "Owners"})], "md"),
                           "sha", "T")
        base = {"questions": [{"question": "Who owns the gateway?", "anchor": "zzz", "quote": "owned by Finance IT"},
                              {"question": "Made up?", "quote": "not there at all"}]}
        c = dict(base); cards.verify_questions(c, snap, None, "quote")
        assert c["questions_answered"] == ["Who owns the gateway?"] and c["questions"][0]["anchor"] == snap.segments[0].anchor
        c = dict(base); cards.verify_questions(c, snap, None, "none")
        assert len(c["questions_answered"]) == 2 and c["questions_dropped"] == 0
        c = dict(base); cards.verify_questions(c, snap, FakeLLM(None), "llm")
        assert c["questions_answered"] == ["Who owns the gateway?"]


def test_cli_ontology_commands(tmp_path, monkeypatch, capsys):
    s, kb = make_env(tmp_path, monkeypatch, {"a.md": ("# A\n\nx\n", None)})
    from intelkb.cli import main
    st = str(tmp_path / "settings.toml")
    assert main(["--settings", st, "ontology-test"]) == 0
    assert '"ok": true' in capsys.readouterr().out
    assert main(["--settings", st, "ontology-stats"]) == 0
    assert (kb.repo_path / "discovery" / "cardinality.md").exists()
    assert main(["--settings", st, "ontology-migrate", "--dry-run"]) == 0

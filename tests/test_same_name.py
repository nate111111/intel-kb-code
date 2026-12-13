"""Same name, different people (docs/NAMES.md "Same name, different people"; B1-B3): two people who share
a name never become one entity on the name alone, also inside one document; ids stay stable on re-ingest;
lookups by a shared name list every match. Run: python -m pytest -q tests/test_same_name.py"""
from __future__ import annotations

from pathlib import Path

import pytest

from intelkb import facts, name_review, names, review, server
from intelkb.entities import Entity, EntityStore, fact_id
from intelkb.ontology import load as load_onto
from test_review import _call, decisions, make_env

TEMPLATE = Path(__file__).resolve().parents[1] / "kb-template"


@pytest.fixture(autouse=True)
def _defaults():
    names.configure(None)
    yield
    names.configure(None)


def _onto(tmp_path):
    (tmp_path / "ontology").mkdir(exist_ok=True)
    (tmp_path / "ontology" / "core.ttl").write_text((TEMPLATE / "ontology" / "core.ttl").read_text(encoding="utf-8"),
                                                   encoding="utf-8")
    return load_onto(tmp_path / "ontology" / "core.ttl")


def _c(i, subject, obj, src, prop="role", quote=None, otype=None):
    return {"id": f"c{i}", "subject": subject, "subject_type": "Person", "property": prop, "object": obj,
            "object_type": otype, "quote": quote or f"{subject} is {obj}.", "cite": f"{src}@v1#p1.s{i}",
            "quote_sha": "x", "status": "candidate", "flags": []}


CAIRO, TEHRAN = "a journalist based in Cairo", "an engineer working in Tehran"
SIGNALS, CLERK = "a signals officer", "a procurement clerk"


def _look_alike(src="doc-a", start=1):
    """The stress corpus's look-alike document: two Mohammed Ali and two Avi Cohen, described differently."""
    return [_c(start, "Mohammed Ali", CAIRO, src), _c(start + 1, "Mohammed Ali", TEHRAN, src),
            _c(start + 2, "Avi Cohen", SIGNALS, src), _c(start + 3, "Avi Cohen", CLERK, src)]


def _holder(store, value):
    """The entity that holds the role fact with this value."""
    hits = [e.id for e in store.all() for f in e.facts if f.get("value") == value]
    assert len(hits) == 1, hits
    return hits[0]


def _promote(store, onto, cands):
    return facts.promote(store, onto, [dict(c) for c in cands])


def test_same_name_people_in_one_document_stay_apart(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)
    props = _promote(st, onto, _look_alike())
    ids = {v: _holder(st, v) for v in (CAIRO, TEHRAN, SIGNALS, CLERK)}
    assert len(set(ids.values())) == 4                                   # four people, four entities
    assert ids[CAIRO] == "person/mohammed-ali" and ids[TEHRAN] == "person/mohammed-ali-engineer-tehran"
    assert ids[SIGNALS] == "person/avi-cohen" and ids[CLERK] == "person/avi-cohen-procurement-clerk"
    e = st.get(ids[TEHRAN])
    assert e.name == "Mohammed Ali" and e.meta["qualifier"] == TEHRAN    # same display name, with a qualifier
    # the pair goes to a person
    new = next(p for p in props if p.kind == "new_entity" and p.entity_id == ids[TEHRAN])
    assert any("descriptions differ" in f for f in new.flags)
    assert any("possible duplicate of person/mohammed-ali" in f for f in new.flags)
    # "Name — role" lines too (the stress corpus writes both forms)
    st2 = EntityStore(tmp_path / "b")
    _promote(st2, onto, [_c(1, "Mohammed Ali", CAIRO, "doc-x", quote=f"Mohammed Ali — {CAIRO}."),
                         _c(2, "Mohammed Ali", TEHRAN, "doc-x", quote=f"Mohammed Ali — {TEHRAN}.")])
    assert _holder(st2, CAIRO) != _holder(st2, TEHRAN)


def test_same_name_people_across_documents_stay_apart(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)
    _promote(st, onto, [_c(1, "Mohammed Ali", CAIRO, "doc-a"), _c(2, "Avi Cohen", SIGNALS, "doc-a")])
    _promote(st, onto, [_c(3, "Mohammed Ali", TEHRAN, "doc-b"), _c(4, "Avi Cohen", CLERK, "doc-b")])
    assert _holder(st, CAIRO) != _holder(st, TEHRAN)
    assert _holder(st, SIGNALS) != _holder(st, CLERK)
    # the same description in another document, common name, nothing else: still not merged, held for a person
    st.reload()
    r = st.resolve("Mohammed Ali", "Person", context=names.context_for(_c(5, "Mohammed Ali", CAIRO, "doc-c"), "subject", st))
    assert r["match"] is None and "person/mohammed-ali" in r["ambiguous"]
    assert r["new_id"] not in {e.id for e in st.all()}
    assert any("common name" in n for n in r["needs_person"])


def test_no_description_common_name_is_held_not_merged(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)
    _promote(st, onto, [_c(1, "Avi Cohen", "org/x", "doc-a", prop="works_for", quote="Avi Cohen works for X.",
                           otype="Organization")])
    st.reload()
    r = st.resolve("Avi Cohen", "Person", context={"source": "doc-b"})
    assert r["match"] is None and r["ambiguous"] == ["person/avi-cohen"]
    assert r["new_id"] == "person/avi-cohen-2"                   # never the existing entity's id
    # the old rule for one entity still holds (test_names): reads still find it
    assert st.find("Avi Cohen").id == "person/avi-cohen"


def test_reingest_gives_the_same_ids(tmp_path):
    onto = _onto(tmp_path)
    st = EntityStore(tmp_path / "one")
    batch = _look_alike()
    _promote(st, onto, batch)
    before = {v: _holder(st, v) for v in (CAIRO, TEHRAN, SIGNALS, CLERK)}
    st.reload()
    props = _promote(st, onto, batch)                              # the same document again
    assert not [p for p in props if p.kind in ("new_entity", "new_fact")]
    for c in batch:                                                # and each name resolves to its own person
        r = st.resolve(c["subject"], "Person", context=names.context_for(c, "subject", st))
        assert r["match"] == before[c["object"]]
    # a new version of the document (another cite version) still lands on the same people
    v2 = [dict(c, cite=c["cite"].replace("@v1", "@v2")) for c in batch]
    _promote(st, onto, v2)
    assert {v: _holder(st, v) for v in before} == before
    assert all(len(st.get(i).facts[0]["evidence"]) == 2 for i in before.values())
    # a fresh KB built from the same document gives the same ids
    st2 = EntityStore(tmp_path / "two")
    _promote(st2, onto, batch)
    assert {v: _holder(st2, v) for v in before} == before


def test_corroborated_same_person_still_merges(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)
    _promote(st, onto, [_c(1, "Mohammed Ali", CAIRO, "doc-a")])
    e = st.get("person/mohammed-ali")
    e.meta["identifiers"] = ["passport:123"]
    e.facts.append({"id": fact_id(e.id, "works_for", "org/ahram"), "property": "works_for", "value": "org/ahram",
                    "status": "verified", "evidence": [{"cite": "doc-a@v1#p2", "quote": "q"}]})
    st.upsert(e)
    st.upsert(Entity("org/ahram", "Organization", "Al-Ahram"))
    st.reload()
    # shared id: joins even with another description (people change jobs)
    ctx = names.context_for(_c(2, "Mohammed Ali", "an editor", "doc-b"), "subject", st)
    assert st.resolve("Mohammed Ali", "Person", context={**ctx, "ids": ["passport:123"]})["match"] == "person/mohammed-ali"
    # shared neighbour: the same relation to the same entity
    c = _c(3, "Mohammed Ali", "Al-Ahram", "doc-c", prop="works_for", quote="Mohammed Ali works for Al-Ahram.",
           otype="Organization")
    assert st.resolve("Mohammed Ali", "Person", context=names.context_for(c, "subject", st))["match"] == "person/mohammed-ali"
    # same document, same description: one person named twice
    c = _c(4, "Mohammed Ali", "org/ahram", "doc-a", prop="works_for",
           quote=f"Mohammed Ali, {CAIRO}, works for Al-Ahram.", otype="Organization")
    assert st.resolve("Mohammed Ali", "Person", context=names.context_for(c, "subject", st))["match"] == "person/mohammed-ali"
    # same document, other description: two people (a shared source does not override it)
    c = _c(5, "Mohammed Ali", TEHRAN, "doc-a")
    assert st.resolve("Mohammed Ali", "Person", context=names.context_for(c, "subject", st))["match"] is None


def test_descriptors():
    assert names.quote_descriptor(f"Mohammed Ali — {CAIRO}.", ["Mohammed Ali"]) == CAIRO
    assert names.quote_descriptor("Avi Cohen, head of procurement, said so.", ["Avi Cohen"]) == "head of procurement"
    assert names.quote_descriptor("Avi Cohen (signals) left.", ["Avi Cohen"]) == "signals"
    assert names.quote_descriptor("Avi Cohen works for X.", ["Avi Cohen"]) == ""
    rel = names.descriptor_relation
    assert rel([("role", CAIRO)], [("free", TEHRAN)]) == "conflict"
    assert rel([("role", SIGNALS)], [("role", CLERK)]) == "conflict"
    assert rel([("role", "journalist")], [("free", CAIRO)]) == "agree"
    assert rel([("org", "Al-Ahram")], [("role", "journalist")]) == "unknown"
    assert names.descriptor_slug(CAIRO) == "journalist-cairo"


def test_lookup_by_shared_name_lists_every_match(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {})
    onto = kb.ontology
    _promote(kb.store, onto, _look_alike())
    for e in kb.store.all():                      # approved facts, as after review
        for f in e.facts:
            f["status"], f["verified_by"] = "verified", "Nate"
        kb.store.upsert(e)
    kb.git.commit_all("people")
    assert {e.id for e in kb.store.find_all("Mohammed Ali")} == {"person/mohammed-ali",
                                                                  "person/mohammed-ali-engineer-tehran"}
    srv = server.build(s)
    res = _call(srv, "get_entity", {"entity_id_or_name": "Mohammed Ali"})
    assert res["found"] is False and res["ambiguous"]
    quals = {m["id"]: m["qualifier"] for m in res["matches"]}
    assert quals == {"person/mohammed-ali": CAIRO, "person/mohammed-ali-engineer-tehran": TEHRAN}
    assert "person/mohammed-ali-engineer-tehran" in res["hint"]
    one = _call(srv, "get_entity", {"entity_id_or_name": "person/mohammed-ali-engineer-tehran"})
    assert one["found"] and one["name"] == "Mohammed Ali"
    rows = _call(srv, "find_facts", {"entity": "Avi Cohen"})
    rows = rows if isinstance(rows, list) else [rows]
    assert {r["entity"]: r["entity_qualifier"] for r in rows} == {"person/avi-cohen": SIGNALS,
                                                                  "person/avi-cohen-procurement-clerk": CLERK}


def test_pair_goes_to_the_ai_in_shadow_and_merge_log_still_works(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, {})
    _promote(kb.store, kb.ontology, [_c(1, "Mohammed Ali", CAIRO, "doc-a")])
    kb.store.reload()
    plans = review.decide(kb, [_c(2, "Mohammed Ali", TEHRAN, "doc-b")])
    p = plans[0]
    assert "alias" in p.kinds and p.subject_id == "person/mohammed-ali-engineer-tehran"
    assert p.subject_ambiguous == ["person/mohammed-ali"]
    rows = [r for r in decisions(kb) if str(r["id"]).startswith("name:")]
    assert rows and rows[0]["kind"] == "alias" and rows[0]["shadow"]
    assert rows[0]["id"] == name_review.pair_id("person/mohammed-ali-engineer-tehran", "person/mohammed-ali")
    # a person merges the two anyway, then undoes it: merge log, redirect and unmerge work as built
    _promote(kb.store, kb.ontology, [_c(2, "Mohammed Ali", TEHRAN, "doc-b")])
    kb.store.reload()
    row = names.merge_entities(kb.store, "person/mohammed-ali", "person/mohammed-ali-engineer-tehran", "Nate", "same")
    assert [e.id for e in kb.store.find_all("Mohammed Ali")] == ["person/mohammed-ali"]
    assert kb.store.get("person/mohammed-ali-engineer-tehran").id == "person/mohammed-ali"
    names.unmerge(kb.store, row["id"], "Nate", "two people")
    assert len(kb.store.find_all("Mohammed Ali")) == 2
    # the undo put the pair on the never-merge list: no longer proposed as a duplicate
    kb.store.reload()
    pair = frozenset(("person/mohammed-ali", "person/mohammed-ali-engineer-tehran"))
    assert pair in names.load_never_merge(kb.repo_path)
    assert pair not in {frozenset((d["a"], d["b"])) for d in names.possible_duplicates(kb.store)}
    # and each person still gets their own facts by description
    assert kb.store.resolve("Mohammed Ali", "Person", context={"source": "doc-b", "descriptors": [("role", TEHRAN)]})["match"] \
        == "person/mohammed-ali-engineer-tehran"


# ---- one person, the same description in many documents and three scripts (stress: "Yael Levi")
YAEL = ("Yael Levi", "יעל לוי", "ياعيل ليفي")


def _yael_ids(store):
    return sorted(e.id for e in store.all() if e.type == "Person" and e.name in YAEL)


def _linked(store, ids):
    """True when every id is reached from the others through proposed duplicate pairs."""
    pairs = {frozenset((d["a"], d["b"])) for d in names.possible_duplicates(store, limit=100000)}
    start = ids[0]
    seen, todo = {start}, [start]
    while todo:
        x = todo.pop()
        for y in ids:
            if y not in seen and frozenset((x, y)) in pairs:
                seen.add(y); todo.append(y)
    return seen == set(ids)


def test_same_description_reuses_the_qualified_entity(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)
    i = 0
    for rnd in range(4):                                  # 4 rounds x 3 scripts = 12 documents
        for name in YAEL:
            i += 1
            _promote(st, onto, [_c(i, name, "an analyst", f"doc-{i}", quote=f"{name} — an analyst.")])
            st.reload()
    ids = _yael_ids(st)
    # no numbered copies for the same name and description: at most the first entity and one
    # qualified entity per spelling
    assert not [x for x in ids if x[-2:-1] == "-" and x[-1].isdigit()], ids
    for name in YAEL:
        assert len([x for x in ids if st.get(x).name == name]) <= 2, ids
    assert "person/yael-levi-analyst" in ids and st.get("person/yael-levi-analyst").meta["qualifier"] == "an analyst"
    assert len(st.get("person/yael-levi-analyst").facts[0]["evidence"]) >= 2      # later mentions land there
    # every split, also across scripts, is proposed to a person
    assert _linked(st, ids), ids
    # another description is still another person
    r = st.resolve("Yael Levi", "Person", context=names.context_for(
        _c(99, "Yael Levi", "a pilot", "doc-99", quote="Yael Levi — a pilot."), "subject", st))
    assert r["match"] is None and r["new_id"] not in ids


def test_unqualified_and_qualified_same_name_are_proposed_as_a_pair(tmp_path):
    onto, st = _onto(tmp_path), EntityStore(tmp_path)        # both name words common: never joins on the name

    def _ids(store):
        return sorted(e.id for e in store.all() if e.name == "Avi Levi")
    _promote(st, onto, [_c(1, "Avi Levi", "org/x", "doc-a", prop="works_for", quote="Avi Levi works for X.",
                           otype="Organization")])
    st.reload()
    _promote(st, onto, [_c(2, "Avi Levi", "an analyst", "doc-b", quote="Avi Levi — an analyst.")])
    st.reload()
    assert _ids(st) == ["person/avi-levi", "person/avi-levi-analyst"]
    assert _linked(st, _ids(st))
    # many same-name people (a very common name): the exact-name pair is still proposed
    for n in range(3, 40):
        st.upsert(Entity(f"person/avi-levi-x{n}", "Person", "Avi Levi"))
    st.reload()
    pairs = {frozenset((d["a"], d["b"])) for d in names.possible_duplicates(st, limit=100000)}
    assert frozenset(("person/avi-levi", "person/avi-levi-analyst")) in pairs
    # a mention without a description next to them: not merged, its split goes to a person
    r = st.resolve("Avi Levi", "Person", context={"source": "doc-c"})
    assert r["match"] is None and "person/avi-levi-analyst" in r["ambiguous"]

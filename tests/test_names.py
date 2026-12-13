"""Names across scripts (names.py, docs/NAMES.md): keys, matching rules, reversible merges."""
from __future__ import annotations

import json
import subprocess
from pathlib import Path

import pytest
import yaml

from intelkb import names
from intelkb.entities import Entity, EntityStore, fact_id


@pytest.fixture(autouse=True)
def _defaults():
    names.configure(None)
    yield
    names.configure(None)


def _store(tmp_path, ents):
    st = EntityStore(tmp_path)
    for e in ents:
        st.upsert(e)
    st.reload()
    return st


def _fact(eid, prop, value, cite="doc-a@v1#p1.s1"):
    return {"id": fact_id(eid, prop, value), "property": prop, "value": value, "status": "verified",
            "evidence": [{"cite": cite, "quote": "q"}]}


# ------------------------------------------------------------------ B1 keys
@pytest.mark.parametrize("name", ["חאמד", "حامد", "Hamed", "Hamid"])
def test_same_key_across_scripts(name):
    assert "HMD" in names.keys(name).skeletons


@pytest.mark.parametrize("a,b", [("Hassan Nasrallah", "חסן נסראללה"), ("Hassan Nasrallah", "حسن نصرالله"),
                                 ("Yitzhak Rabin", "יצחק רבין"), ("Abu Mazen", "אבו מאזן")])
def test_full_names_meet(a, b):
    assert names.skeleton_sim(names.keys(a), names.keys(b)) == 1.0


def test_particles_and_language_tags():
    k = names.keys("אבו מאזן")
    assert k.particles == ["abu"] and names.keys("Abu Mazen").particles == ["abu"]
    assert names.lang_tag("حسن") == "ar" and names.lang_tag("حسین") == "fa"
    assert names.lang_tag("חסן") == "he" and names.lang_tag("Hassan") == "en"


def test_hebrew_prefix_is_a_variant_not_a_cut():
    assert "HRSL" in names.keys("הרצל").skeletons          # Herzl keeps its first letter
    assert names.keys("והאחים").tokens[0][0] != ""


def test_designators_differ():
    assert names.keys("Mk 2 radar").designators == ("2",)
    assert names.keys("Mk 3 radar").designators == ("3",)


# ------------------------------------------------------------------ B2 matching
def test_cross_script_match_needs_corroboration(tmp_path):
    st = _store(tmp_path, [Entity("person/hassan-nasrallah", "Person", "Hassan Nasrallah",
                                  facts=[_fact("person/hassan-nasrallah", "member_of", "org/x", "doc-1@v1#p1")])])
    r = st.resolve("حسن نصرالله", "Person")
    assert r["match"] is None and r["ambiguous"] == ["person/hassan-nasrallah"]
    assert "person/hassan-nasrallah" in r["cross_script"]
    r = st.resolve("حسن نصرالله", "Person", context={"source": "doc-1"})
    assert r["match"] == "person/hassan-nasrallah"


def test_type_is_a_hard_wall(tmp_path):
    st = _store(tmp_path, [Entity("org/hamas", "Organization", "Hamas")])
    r = st.resolve("Hamas", "Person")
    assert r["match"] is None and r["needs_person"]


def test_designator_never_merges(tmp_path):
    st = _store(tmp_path, [Entity("sys/mk-2-radar", "System", "Mk 2 radar")])
    r = st.resolve("Mk 3 radar", "System", context={"source": "doc-1", "ids": ["x"]})
    assert r["match"] is None and r["ambiguous"] == []


def test_common_name_needs_person_even_when_spelled_the_same(tmp_path):
    st = _store(tmp_path, [Entity("person/mohammed-ali", "Person", "Mohammed Ali")])
    r = st.resolve("Mohammed Ali", "Person")
    assert r["match"] is None and r["ambiguous"] == ["person/mohammed-ali"]
    assert "common name" in r["needs_person"][0]
    assert st.find("Mohammed Ali").id == "person/mohammed-ali"       # reads still find it


def test_rare_exact_alias_still_matches(tmp_path):
    st = _store(tmp_path, [Entity("sys/payments-gateway", "System", "Payments Gateway", ["PayGW"])])
    assert st.resolve("paygw", "System")["match"] == "sys/payments-gateway"


def test_kb_frequency_makes_a_name_common(tmp_path):
    st = _store(tmp_path, [Entity("person/a", "Person", "Zorro Brenner"), Entity("person/b", "Person", "Zorro Klein")])
    m = st.matcher()
    assert m.is_common(names.keys("Zorro"), "Person")
    assert not m.is_common(names.keys("Brenner Zorro Q"), "Organization")


def test_never_merge_blocks(tmp_path):
    st = _store(tmp_path, [Entity("person/hamid-x", "Person", "Hamid Xerxes",
                                  facts=[_fact("person/hamid-x", "member_of", "org/x", "doc-1@v1#p1")])])
    assert st.resolve("Hamed Xerxes", "Person", context={"source": "doc-1"})["match"] == "person/hamid-x"
    names.add_never_merge(tmp_path, "Hamed Xerxes", "person/hamid-x", "nate", "two people")
    st.reload()
    assert st.resolve("Hamed Xerxes", "Person", context={"source": "doc-1"})["match"] is None


def test_alias_table_optional(tmp_path):
    (tmp_path / "aliases.tsv").write_text("group\tname\tlang\nQ1\tJerusalem\ten\nQ1\tAl-Quds\tar\n",
                                          encoding="utf-8")
    st = _store(tmp_path, [Entity("loc/jerusalem", "Location", "Jerusalem")])
    assert st.resolve("Al-Quds", "Location")["ambiguous"] == []          # off by default
    names.configure(_S({"names.alias_tables": ["aliases.tsv"]}), tmp_path)
    st.reload()
    r = st.resolve("Al-Quds", "Location")
    assert r["ambiguous"] == ["loc/jerusalem"]


class _S:
    def __init__(self, d):
        self.d = d

    def get(self, k, default=None):
        return self.d.get(k, default)


def test_fuzzy_engine_still_available(tmp_path):
    names.configure(_S({"names.engine": "fuzzy"}))
    st = _store(tmp_path, [Entity("sys/payments-gateway", "System", "Payments Gateway")])
    assert st.resolve("Payment Gateway", "System")["match"] == "sys/payments-gateway"


def test_eval_pairs():
    rows = [{"name_a": "Hamid Xerxes", "name_b": "חמיד קסרקסס", "type": "Person", "same": "1"},
            {"name_a": "Mk 2 radar", "name_b": "Mk 3 radar", "type": "System", "same": "0"},
            {"name_a": "Mohammed Ali", "name_b": "Mohammed Ali", "type": "Person", "same": "0"}]
    res = names.evaluate_pairs(rows, lambda a, b, t: names.pair_decision(a, b, t))
    assert res["fp"] == 0 and res["pairs"] == 3
    assert names.bcubed({"a": "1", "b": "1"}, {"a": "x", "b": "x"})["f1"] == 1.0


# ------------------------------------------------------------------ B3 reversible merges
def _pair(tmp_path):
    keep = Entity("person/hamid-xerxes", "Person", "Hamid Xerxes",
                  facts=[_fact("person/hamid-xerxes", "member_of", "org/x", "doc-1@v1#p1")])
    drop = Entity("person/hmyd-qsrqss", "Person", "חמיד קסרקסס",
                  facts=[_fact("person/hmyd-qsrqss", "member_of", "org/x", "doc-2@v1#p1"),
                         _fact("person/hmyd-qsrqss", "born_in", "loc/y", "doc-2@v1#p2")])
    other = Entity("org/z", "Organization", "Zeta", facts=[_fact("org/z", "led_by", "person/hmyd-qsrqss")])
    return _store(tmp_path, [keep, drop, other])


def test_merge_and_unmerge_round_trip(tmp_path):
    st = _pair(tmp_path)
    before = {e.id: json.dumps(e.to_meta(), sort_keys=True, default=str) for e in st.all()}
    row = names.merge_entities(st, "person/hamid-xerxes", "person/hmyd-qsrqss", "human:nate", "same man")
    keep = st.get("person/hamid-xerxes")
    assert st.get("person/hmyd-qsrqss").id == "person/hamid-xerxes"            # redirect
    assert "חמיד קסרקסס" in keep.aliases and keep.meta["alias_lang"]["חמיד קסרקסס"] == "he"
    assert len(keep.facts) == 2                                                  # member_of joined, born_in moved
    mf = keep.fact(fact_id("person/hamid-xerxes", "member_of", "org/x"))
    assert {ev["cite"] for ev in mf["evidence"]} == {"doc-1@v1#p1", "doc-2@v1#p1"}
    assert st.get("org/z").facts[0]["value"] == "person/hamid-xerxes"
    assert {e.id for e in st.all()} == {"person/hamid-xerxes", "org/z"}
    assert st.resolve("person/hmyd-qsrqss", None)["match"] == "person/hamid-xerxes"

    names.unmerge(st, row["id"], "human:nate", "two people after all")
    after = {e.id: e.to_meta() for e in st.all()}
    for eid in before:
        a, b = json.loads(before[eid]), dict(after[eid])
        for m in (a, b):
            m.pop("updated", None); m.pop("updated_by", None)
        assert a == json.loads(json.dumps(b, sort_keys=True, default=str)), eid
    assert frozenset(("person/hamid-xerxes", "person/hmyd-qsrqss")) in names.load_never_merge(tmp_path)
    with pytest.raises(ValueError):
        names.unmerge(st, row["id"], "human:nate")                               # only once
    with pytest.raises(ValueError):
        names.merge_entities(st, "person/hamid-xerxes", "person/hmyd-qsrqss", "human:nate")   # never-merge now
    kinds = [r["kind"] for r in names.read_merges(tmp_path)]
    assert kinds == ["merge", "undo"]


def test_merge_refuses_different_types(tmp_path):
    st = _store(tmp_path, [Entity("org/a", "Organization", "A"), Entity("person/a", "Person", "A")])
    with pytest.raises(ValueError):
        names.merge_entities(st, "org/a", "person/a", "nate")


def test_split_and_join_back(tmp_path):
    e = Entity("person/avi-cohen", "Person", "Avi Cohen", ["אבי כהן", "Avraham Cohen"],
               facts=[_fact("person/avi-cohen", "member_of", "org/a"), _fact("person/avi-cohen", "member_of", "org/b")])
    st = _store(tmp_path, [e])
    fb = fact_id("person/avi-cohen", "member_of", "org/b")
    row = names.split_entity(st, "person/avi-cohen", [fb], "Avraham Cohen", "human:nate", "two men",
                             aliases=["Avraham Cohen"])
    new = st.get(row["drop"])
    assert len(new.facts) == 1 and new.facts[0]["former_ids"] == [fb]
    assert "Avraham Cohen" not in st.get("person/avi-cohen").aliases
    names.unmerge(st, row["id"], "human:nate")
    back = st.get("person/avi-cohen")
    assert back.fact(fb) is not None and "Avraham Cohen" in back.aliases
    assert st.get(row["drop"]).id == "person/avi-cohen"


def test_possible_duplicates_cross_script(tmp_path):
    st = _store(tmp_path, [Entity("person/hamid-xerxes", "Person", "Hamid Xerxes"),
                           Entity("person/hmyd", "Person", "חמיד קסרקסס"),
                           Entity("sys/mk-2", "System", "Mk 2 radar"), Entity("sys/mk-3", "System", "Mk 3 radar")])
    d = names.possible_duplicates(st)
    pairs = {frozenset((r["a"], r["b"])) for r in d}
    assert frozenset(("person/hamid-xerxes", "person/hmyd")) in pairs
    assert frozenset(("sys/mk-2", "sys/mk-3")) not in pairs
    assert any(r["cross_script"] for r in d)


# ------------------------------------------------------------------ model may suggest, never decide (B3)
class _LLM:
    model = "fake"

    def __init__(self, same):
        self.same, self.calls = same, 0

    def json(self, job, system, user):
        self.calls += 1
        return {"same": self.same, "reason": "looks alike"}


def test_model_suggests_only(tmp_path):
    from intelkb import facts
    st = _store(tmp_path, [Entity("person/hamid-xerxes", "Person", "Hamid Xerxes")])
    res = st.resolve("חמיד קסרקסס", "Person")
    llm = _LLM(True)
    eid, flags = facts._pick(st, res, "חמיד קסרקסס", llm)
    assert eid == res["new_id"] and llm.calls == 1
    assert any("model suggests" in f for f in flags) and any("possible duplicate" in f for f in flags)
    assert "חמיד קסרקסס" not in st.get("person/hamid-xerxes").aliases
    eid, flags = facts._pick(st, res, "חמיד קסרקסס", _LLM(False))          # a "no" rules nothing out
    assert any("possible duplicate" in f for f in flags)
    names.configure(_S({"names.llm_check": "merge"}))
    eid, flags = facts._pick(st, res, "חמיד קסרקסס", _LLM(True))
    assert eid == "person/hamid-xerxes"
    names.configure(_S({"names.llm_check": "off"}))
    llm = _LLM(True)
    facts._pick(st, res, "חמיד קסרקסס", llm)
    assert llm.calls == 0


# ------------------------------------------------------------------ CLI: merge as a branch, --direct
def test_cli_names(tmp_path, capsys):
    from intelkb.cli import main
    subprocess.run(["git", "init", "-q", "--bare", str(tmp_path / "remote.git")], check=True)
    st = tmp_path / "settings.toml"
    st.write_text(f'''[workspace]
root = "{(tmp_path / 'data').as_posix()}"
inbox = "{(tmp_path / 'inbox').as_posix()}"
[[kb]]
name = "t"
git_remote = "{(tmp_path / 'remote.git').as_posix()}"
[git]
provider = "none"
author_name = "intelkb-bot"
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
''', encoding="utf-8")
    assert main(["--settings", str(st), "init"]) == 0
    capsys.readouterr()
    assert main(["--settings", str(st), "names", "key", "حامد"]) == 0
    assert "HMD" in json.loads(capsys.readouterr().out)["skeletons"]
    assert main(["--settings", str(st), "names", "match", "Mk 2 radar", "Mk 3 radar", "--type", "System"]) == 0
    assert json.loads(capsys.readouterr().out)["decision"] == "different"
    pairs = tmp_path / "pairs.csv"
    pairs.write_text("name_a,name_b,type,same\nXerxes,קסרקסס,Person,1\n", encoding="utf-8")
    assert main(["--settings", str(st), "names", "eval", str(pairs), "--corroborated"]) == 0
    assert json.loads(capsys.readouterr().out)["tp"] == 1

    from intelkb.config import load
    from intelkb.kb import KB, Shared
    s = load(st)
    kb = KB("t", Shared(s)).ensure()
    kb.store.upsert(Entity("person/hamid-xerxes", "Person", "Hamid Xerxes"))
    kb.store.upsert(Entity("person/hmyd", "Person", "חמיד קסרקסס"))
    kb.git.commit_all("two people")
    kb.git.push_main()
    assert main(["--settings", str(st), "names", "merge", "person/hamid-xerxes", "person/hmyd", "--why", "same"]) == 0
    out = json.loads(capsys.readouterr().out)
    assert out["branch"].startswith("names/") and out["merge"].startswith("m-")
    repo = kb.repo_path
    assert not (repo / "entities" / "_merges.jsonl").exists()                  # main untouched
    log = subprocess.run(["git", "-C", str(repo), "show", f"{out['branch']}:entities/_merges.jsonl"],
                         capture_output=True, text=True, encoding="utf-8", check=True).stdout
    assert json.loads(log.splitlines()[0])["drop"] == "person/hmyd"
    assert main(["--settings", str(st), "names", "never-merge", "person/hamid-xerxes", "person/hmyd",
                 "--direct", "--why", "two people"]) == 0
    capsys.readouterr()
    data = yaml.safe_load((repo / "entities" / "_never_merge.yaml").read_text(encoding="utf-8"))
    assert data["pairs"] == [["person/hamid-xerxes", "person/hmyd"]]
    assert main(["--settings", str(st), "names", "merge", "person/hamid-xerxes", "person/hmyd", "--direct"]) == 2


# ------------------------------------------------------------------ stress findings (Dec 2026)
@pytest.mark.parametrize("latin", ["Ramon", "Rimon", "Kinneret", "Cohen", "Hassan", "Yusuf", "mohammed", "sasha"])
def test_shape_keeps_the_skeleton(latin):
    assert names.shape(latin)[0] == names.skeleton(latin)


@pytest.mark.parametrize("a,b", [("سامانه رامون", "سامانه ریمون"), ("מערכת רמון", "מערכת רימון"),
                                 ("Ramon", "Rimon"), ("Ramon Scheduler", "מערכת רימון"),
                                 ("نظام رامون", "سامانه ریمون")])
def test_same_key_different_written_vowels_differ(a, b):
    ka, kb_ = names.keys(a), names.keys(b)
    assert names.skeleton_sim(ka, kb_, True) == 1.0          # RMN = RMN: the key alone cannot tell
    assert names.vowel_conflict(ka, kb_, True)


@pytest.mark.parametrize("a,b", [("Hamid", "حامد"), ("Hamed", "Hamid"), ("Mohammed", "Muhammad"), ("David", "דוד"),
                                 ("Hossein Rezaei", "Hussein Rezai"), ("حسين رضائي", "حسین رضایی"),
                                 ("Ramon Scheduler", "מערכת רמון"), ("سامانه نشر", "نظام نيشر"),
                                 ("Arava Ledger", "نظام عرابا"), ("Kinneret Store", "سامانه کینرت")])
def test_real_spelling_variants_do_not_conflict(a, b):
    assert not names.vowel_conflict(names.keys(a), names.keys(b), True)


def test_ramon_never_lands_on_rimon(tmp_path):
    """Stress finding: 'سامانه رامون' (Ramon) was merged into 'سامانه ریمون' (Rimon): same key RMN, and
    'Eilat depends on Rimon' + 'Ramon depends on Eilat' counted as a shared neighbour."""
    rimon, eilat = "sys/سامانه-ریمون", "sys/سامانه-ایلات"
    st = _store(tmp_path, [
        Entity(rimon, "System", "سامانه ریمون", facts=[_fact(rimon, "depends_on", "sys/سامانه-تابور", "doc-r@v1#p1")]),
        Entity(eilat, "System", "سامانه ایلات", facts=[_fact(eilat, "depends_on", rimon, "doc-e@v1#p1")])])
    c = {"subject": "سامانه رامون", "subject_type": "System", "property": "depends_on", "object": "سامانه ایلات",
         "cite": "doc-r@v1#p2"}                                  # even from a document Rimon is cited from
    r = st.resolve(c["subject"], "System", context=names.context_for(c, "subject", st))
    assert r["match"] is None
    assert any("written vowels" in n for n in r["needs_person"])  # a person sees the pair
    for other in ("מערכת רמון", "Ramon"):                       # the same in Hebrew and Latin letters
        st2 = _store(tmp_path / other, [Entity("sys/x", "System", other.replace("רמון", "רימון").replace("Ramon", "Rimon"),
                                               facts=[_fact("sys/x", "depends_on", "sys/y", "doc-1@v1#p1")])])
        assert st2.resolve(other, "System", context={"source": "doc-1", "neighbour_ids": ["sys/y"],
                                                     "neighbour_dir": "out",
                                                     "neighbour_property": "depends_on"})["match"] is None


def test_shared_neighbour_means_the_same_relation(tmp_path):
    a, x = "sys/alpha-one", "sys/x"
    st = _store(tmp_path, [Entity(a, "System", "Alpha One", facts=[_fact(a, "depends_on", x)]),
                           Entity(x, "System", "X Grid", facts=[])])
    same = {"neighbour_ids": [x], "neighbour_dir": "out", "neighbour_property": "depends_on"}
    chain = {"neighbour_ids": [x], "neighbour_dir": "in", "neighbour_property": "depends_on"}   # x depends on it
    m = st.matcher()
    assert m.score("אלפא וואן", a, "System", same).corroborated
    assert not m.score("אלפא וואן", a, "System", chain).corroborated


@pytest.mark.parametrize("other", ["מערכת אורן", "سامانه اورن", "نظام أورين"])
def test_type_words_and_word_order(tmp_path, other):
    """'Oren System' = 'מערכת אורן' = 'سامانه اورن' = 'نظام اورين': type word left out, order ignored.
    Name evidence alone sends the pair to a person; a second signal merges it."""
    eid = "sys/oren-system"
    st = _store(tmp_path, [Entity(eid, "System", "Oren System", facts=[_fact(eid, "depends_on", "sys/t", "doc-1@v1#p1")])])
    r = st.resolve(other, "System")
    assert r["match"] is None and r["ambiguous"] == [eid] and eid in r["cross_script"]
    assert st.resolve(other, "System", context={"source": "doc-1"})["match"] == eid
    dup = names.possible_duplicates(_store(tmp_path / "d", [Entity(eid, "System", "Oren System"),
                                                            Entity("sys/o2", "System", other)]))
    assert [{d["a"], d["b"]} for d in dup] == [{eid, "sys/o2"}]


def test_different_specific_type_words_count_against(tmp_path):
    st = _store(tmp_path, [Entity("sys/rimon-gateway", "System", "Rimon Gateway")])
    sc = st.matcher().score("Rimon Radar", "sys/rimon-gateway", "System")
    assert sc.features.get("type_word") == -4.0
    assert "type_word" not in st.matcher().score("מערכת רימון", "sys/rimon-gateway", "System").features

"""Imported alias lists (scripts/fetch_alias_lists.py) and how [names] alias_tables uses them.
The real download needs the internet: here the converters run on small hand-made samples in
tests/data/alias_lists/ (Wikidata SPARQL JSON, GeoNames tables). Run: python -m pytest -q tests/test_alias_lists.py"""
from __future__ import annotations

import io
import json
import sys
import zipfile
from pathlib import Path

import pytest

from intelkb import names
from intelkb.entities import Entity, EntityStore

ROOT = Path(__file__).resolve().parent.parent
DATA = Path(__file__).resolve().parent / "data" / "alias_lists"
sys.path.insert(0, str(ROOT / "scripts"))
import fetch_alias_lists as fal  # noqa: E402


@pytest.fixture(autouse=True)
def _defaults():
    names.configure(None)
    yield
    names.configure(None)


class _S:
    def __init__(self, d, base=None):
        self.d, self.base_dir = d, base

    def get(self, k, default=None):
        return self.d.get(k, default)


def test_sparql_json_converter():
    rows = fal.convert_sparql_json(json.loads((DATA / "wikidata_sample.json").read_text(encoding="utf-8")))
    q = [r for r in rows if r[0] == "Q1218"]
    assert ("Q1218", "ירושלים", "he") in q and ("Q1218", "القدس", "ar") in q and ("Q1218", "اورشلیم", "fa") in q
    assert ("Q1218", "Al-Quds", "en") in q
    assert len([r for r in q if r[1] == "Jerusalem"]) == 1           # duplicates dropped
    assert not any(r[2] == "de" for r in rows)                        # only he/ar/fa/en
    assert not any(r[1] in ("not an item", "7") for r in rows)        # blank nodes, junk names


def test_geonames_converter_region_and_capitals():
    geo = (DATA / "IL.txt").read_text(encoding="utf-8").splitlines()
    alt = (DATA / "IL_alternatenames.txt").read_text(encoding="utf-8").splitlines()
    rows = fal.convert_geonames(geo, alt, min_population=50000)
    groups = {r[0] for r in rows}
    assert groups == {"gn:281184", "gn:293397", "gn:294801"}          # small village and mountain left out
    assert ("gn:293397", "תל אביב-יפו", "he") in rows                 # legacy "iw" tag -> he
    assert ("gn:281184", "اورشلیم", "fa") in rows and ("gn:294801", "מחוז חיפה", "he") in rows
    assert not any("wikipedia" in r[1] or r[1] == "J-town" for r in rows)   # links and colloquial names out
    assert not any(r[1] == "Tel Aviv-Jaffa" for r in rows)            # German
    caps = fal.convert_geonames_capitals((DATA / "cities15000.txt").read_text(encoding="utf-8").splitlines())
    assert {r[0] for r in caps} == {"gn:281184", "gn:112931"}         # PPLC only
    # no language tags here: Arabic-script names without Persian letters are tagged ar
    assert ("gn:112931", "تهران", "ar") in caps and ("gn:112931", "طهران", "ar") in caps
    assert ("gn:281184", "اورشلیم", "fa") in caps                     # Persian ی
    assert ("gn:112931", "טהרן", "he") in caps and ("gn:281184", "Al-Quds", "en") in caps
    assert not any(r[1] in ("Ιερουσαλήμ", "Tehrān") for r in caps)    # Greek, non-ASCII Latin left out


def test_iso_lists_from_repo_vocab():
    rows = fal.convert_ttl_labels((fal.VOCAB / "iso3166.ttl").read_text(encoding="utf-8"), "iso3166")
    il = {r for r in rows if r[0] == "iso3166:IL"}
    assert ("iso3166:IL", "ישראל", "he") in il and ("iso3166:IL", "Israel", "en") in il
    assert len({r[0] for r in rows}) > 200


def _zip(member: str, path: Path) -> bytes:
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr(member, path.read_text(encoding="utf-8"))
        z.writestr("readme.txt", "x")
    return buf.getvalue()


def test_build_writes_lists_and_manifest(tmp_path):
    sample = json.loads((DATA / "wikidata_sample.json").read_text(encoding="utf-8"))
    seen_queries = []

    def sparql(q):
        seen_queries.append(q)
        return sample

    def get(url):
        if url.endswith("alternatenames/IL.zip"):
            return _zip("IL.txt", DATA / "IL_alternatenames.txt")
        if url.endswith("/IL.zip"):
            return _zip("IL.txt", DATA / "IL.txt")
        if url.endswith("cities15000.zip"):
            return _zip("cities15000.txt", DATA / "cities15000.txt")
        raise AssertionError(url)
    out = tmp_path / "alias_lists"
    man = fal.build(out, list(fal.LISTS), 50000, ["IL", "LB"], ["IL"], fetch={"get": get, "sparql": sparql})
    for name in fal.LISTS:
        m = man["lists"][name]
        assert m["rows"] > 0 and (out / m["file"]).exists() and m["date"] and m["licence"] and m["sha256"]
    assert man["lists"]["wikidata_countries"]["licence"].startswith("CC0")
    assert man["lists"]["geonames_region"]["licence"] == "CC BY 4.0"
    assert "Unicode" in man["lists"]["iso_countries"]["licence"]
    assert any("wd:Q801 wd:Q822" in q and "50000" in q for q in seen_queries)    # region and population filled in
    assert not any("{{" in q for q in seen_queries)
    text = (out / "wikidata_countries.tsv").read_text(encoding="utf-8")
    assert text.startswith("group\tname\tlang\n") and "\r" not in text
    assert "GeoNames" in (out / "README.txt").read_text(encoding="utf-8")
    # a failing list is recorded and the others still written
    man2 = fal.build(out, ["wikidata_cities"], 50000, ["IL"], ["IL"],
                     fetch={"get": get, "sparql": lambda q: (_ for _ in ()).throw(RuntimeError("offline"))})
    assert "offline" in man2["lists"]["wikidata_cities"]["last_error"]
    assert man2["lists"]["wikidata_countries"]["rows"] > 0


def _store(tmp_path, ents):
    st = EntityStore(tmp_path)
    for e in ents:
        st.upsert(e)
    st.reload()
    return st


def test_imported_list_suggests_unless_trusted_and_internal_wins(tmp_path):
    lists = tmp_path / "offline" / "alias_lists"
    fal.build(lists, ["wikidata_countries"], 50000, ["IL"], ["IL"],
              fetch={"sparql": lambda q: json.loads((DATA / "wikidata_sample.json").read_text(encoding="utf-8"))})
    cfg = tmp_path / "config"
    cfg.mkdir()
    repo = tmp_path / "repo"
    repo.mkdir()
    st = _store(repo, [Entity("loc/jerusalem", "Location", "Jerusalem", facts=[
        {"id": "f-1", "property": "x", "value": "", "evidence": [{"cite": "doc-1@v1"}]}])])
    ctx = {"source": "doc-1"}                                     # a second signal is present
    # off by default: no table, no link
    assert st.resolve("Al-Quds", "Location", context=ctx)["ambiguous"] == []
    # imported list, not trusted (default): only a suggestion, even with a second signal
    entry = {"path": "../offline/alias_lists/wikidata_countries.tsv"}       # relative to config\
    names.configure(_S({"names.alias_tables": [entry]}, cfg), repo)
    st.reload()
    r = st.resolve("Al-Quds", "Location", context=ctx)
    assert r["match"] is None and r["ambiguous"] == ["loc/jerusalem"]
    assert "not trusted" in r["needs_person"][0]
    # trusted: counts as a known spelling (merged, no second signal needed)
    names.configure(_S({"names.alias_tables": [{**entry, "trusted": True}]}, cfg), repo)
    st.reload()
    assert st.resolve("Al-Quds", "Location")["match"] == "loc/jerusalem"
    # your own table keeps them apart: internal wins over the imported list
    (repo / "aliases").mkdir()
    (repo / "aliases" / "internal.tsv").write_text(
        "group,name,lang\nJ1,Jerusalem,en\nQ2,Al-Quds,en\nQ2,Al Quds Brigades,en\n", encoding="utf-8")
    names.configure(_S({"names.alias_tables": ["aliases/internal.tsv", {**entry, "trusted": True}]}, cfg), repo)
    st.reload()
    r = st.resolve("Al-Quds", "Location", context=ctx)
    assert r["match"] is None
    sc = names.Matcher(st.all(), repo).score("Al-Quds", "loc/jerusalem", "Location")
    assert "alias_table" not in sc.features and "alias_table_trusted" not in sc.features
    # hard blocks still win over a trusted table: never-merge list
    names.configure(_S({"names.alias_tables": [{**entry, "trusted": True}]}, cfg), repo)
    names.add_never_merge(repo, "Al-Quds", "loc/jerusalem", "human:test", "different places in our material")
    st.reload()
    assert st.resolve("Al-Quds", "Location")["match"] is None


def test_internal_table_joins_translated_org_names_of_the_stress_corpus(tmp_path):
    """Stress corpus organisations have names that are translations (Finance Directorate / אגף הכספים /
    إدارة المالية / اداره مالی): no transliteration key joins them, so the stress invariant reports them
    as INFO "needs an alias table". With an internal alias table listing the translations they are
    proposed to a person (internal table, not trusted) or merged (trusted), as the table says."""
    sys.path.insert(0, str(ROOT))
    from stress.corpus_gen import ORGS
    repo = tmp_path / "repo"
    (repo / "aliases").mkdir(parents=True)
    rows = ["group,name,lang"] + [f"{r[0]},{n},{lang}" for r in ORGS
                                  for n, lang in zip(r[1:], ("he", "ar", "fa", "en"))]
    (repo / "aliases" / "orgs.csv").write_text("\n".join(rows) + "\n", encoding="utf-8")
    org = ORGS[0]                                                 # finance
    # without a table: two translations are two entities and nobody is asked
    st = _store(repo, [Entity("org/finance", "Organization", org[4]), Entity("org/finance-he", "Organization", org[1])])
    assert not any({d["a"], d["b"]} == {"org/finance", "org/finance-he"} for d in names.possible_duplicates(st))
    assert st.resolve(org[2], "Organization")["match"] is None
    # internal table (not trusted): every translation is proposed to a person
    names.configure(_S({"names.alias_tables": ["aliases/orgs.csv"]}), repo)
    st.reload()
    assert any({d["a"], d["b"]} == {"org/finance", "org/finance-he"} for d in names.possible_duplicates(st))
    for n in org[2:4]:
        r = st.resolve(n, "Organization")
        assert r["match"] is None and "org/finance" in r["ambiguous"], (n, r)
    # trusted internal table: a listed translation is a known name of the entity
    st1 = _store(tmp_path / "one", [Entity("org/finance", "Organization", org[4])])
    st1.repo = st.repo
    names.configure(_S({"names.alias_tables": [{"path": "aliases/orgs.csv", "trusted": True, "internal": True}]}), repo)
    st1.reload()
    assert all(st1.resolve(n, "Organization")["match"] == "org/finance" for n in org[1:4])
    assert st1.resolve(ORGS[1][1], "Organization")["match"] is None    # another organisation: no link

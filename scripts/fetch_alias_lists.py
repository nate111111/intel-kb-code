"""Download standard multilingual name lists and convert them to alias tables (docs/NAMES.md section 5).

Run on the internet-connected build PC (build_offline.ps1 step 7b, skip with -SkipAliasLists):

    python scripts/fetch_alias_lists.py offline/alias_lists [--lists all] [--min-population 50000]

Writes one TSV per list into the output folder, columns `group<TAB>name<TAB>lang` (lang: he, ar, fa,
en), and manifest.json (source, licence, date, rows, SHA-256 per list) plus README.txt with the
attribution GeoNames asks for. Nothing here runs inside the network, and every list is OFF until
you name it in [names] alias_tables.

Lists:
  iso_countries               ISO 3166-1 country names, from kb-template/ontology/vocab/iso3166.ttl
  iso_languages               ISO 639 language names, from kb-template/ontology/vocab/iso639.ttl
                              (both: Unicode CLDR names, already in the repo; no download)
  wikidata_countries          Wikidata SPARQL, scripts/alias_queries/countries.rq          (CC0)
  wikidata_cities             ... cities.rq: Middle East cities >= --min-population, world capitals
  wikidata_international_orgs ... international_orgs.rq
  wikidata_militaries         ... militaries.rq (armed forces, branches; where Wikidata has them)
  wikidata_ministries         ... ministries.rq
  geonames_region             GeoNames per-country dumps for --geonames-countries: cities >=
                              --min-population and admin regions (ADM1, ADM2), alternate names
                              in he/ar/fa/en                                                (CC BY 4.0)
  geonames_capitals           GeoNames cities15000: every national capital (PPLC) with its other
                              names; the language is told by the script (Hebrew, Arabic/Persian, Latin)

Only the Python standard library is used. HTTP goes through the system proxy settings
(HTTPS_PROXY). Offline tests: tests/test_alias_lists.py (sample files in tests/data/alias_lists/).
"""
from __future__ import annotations

import argparse
import csv
import datetime as dt
import hashlib
import io
import json
import re
import sys
import time
import unicodedata
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
QUERIES = Path(__file__).resolve().parent / "alias_queries"
VOCAB = ROOT / "kb-template" / "ontology" / "vocab"
LANGS = ("he", "ar", "fa", "en")
SPARQL_URL = "https://query.wikidata.org/sparql"
GEONAMES_DUMP = "https://download.geonames.org/export/dump/"
USER_AGENT = "intel-kb-alias-lists/1.0 (offline knowledge base build; python urllib)"

# Israel and the Middle East (Wikidata ids and ISO codes; edit with --region / --geonames-countries)
REGION_QIDS = {"IL": "Q801", "PS": "Q219060", "LB": "Q822", "SY": "Q858", "JO": "Q810", "EG": "Q79",
               "IQ": "Q796", "IR": "Q794", "SA": "Q851", "YE": "Q805", "AE": "Q878", "QA": "Q846",
               "BH": "Q398", "KW": "Q817", "OM": "Q842", "TR": "Q43", "CY": "Q229"}

LICENCES = {
    "wikidata": {"licence": "CC0 1.0 (public domain dedication)", "url": "https://www.wikidata.org/wiki/Wikidata:Licensing",
                 "attribution": "Data from Wikidata (wikidata.org), CC0."},
    "geonames": {"licence": "CC BY 4.0", "url": "https://creativecommons.org/licenses/by/4.0/",
                 "attribution": "Contains data from GeoNames (geonames.org), licensed under CC BY 4.0. "
                                "Converted to alias tables (selected rows and columns)."},
    "cldr": {"licence": "Unicode License v3 (CLDR names, via kb-template/ontology/vocab)",
             "url": "https://www.unicode.org/license.txt",
             "attribution": "Names from the Unicode CLDR, Unicode License v3."},
}

LISTS = {
    "iso_countries": {"source": "cldr", "kind": "ttl", "file": "iso3166.ttl", "prefix": "iso3166"},
    "iso_languages": {"source": "cldr", "kind": "ttl", "file": "iso639.ttl", "prefix": "iso639"},
    "wikidata_countries": {"source": "wikidata", "kind": "sparql", "query": "countries.rq"},
    "wikidata_cities": {"source": "wikidata", "kind": "sparql", "query": "cities.rq"},
    "wikidata_international_orgs": {"source": "wikidata", "kind": "sparql", "query": "international_orgs.rq"},
    "wikidata_militaries": {"source": "wikidata", "kind": "sparql", "query": "militaries.rq"},
    "wikidata_ministries": {"source": "wikidata", "kind": "sparql", "query": "ministries.rq"},
    "geonames_region": {"source": "geonames", "kind": "geonames_region"},
    "geonames_capitals": {"source": "geonames", "kind": "geonames_capitals"},
}


# ---------------------------------------------------------------------------- helpers
def clean(name: str) -> str:
    """One line, no tabs, normalised (NFC), trimmed; '' for junk (too short, only digits/punctuation)."""
    s = unicodedata.normalize("NFC", str(name or ""))
    s = re.sub(r"[\t\r\n]+", " ", s).strip().strip('"').strip()
    s = re.sub(r"\s{2,}", " ", s)
    if len(s) < 2 or not any(ch.isalpha() for ch in s):
        return ""
    return s


def script_lang(name: str) -> str:
    """he / ar / fa / en from the letters (for lists without language tags); '' when unclear."""
    he = sum(1 for ch in name if "֐" <= ch <= "׿")
    ar = sum(1 for ch in name if "؀" <= ch <= "ۿ")
    la = sum(1 for ch in name if ch.isascii() and ch.isalpha())
    other = sum(1 for ch in name if ch.isalpha() and not ch.isascii() and not ("֐" <= ch <= "ۿ"))
    if he and he >= max(ar, la):
        return "he"
    if ar and ar >= la:
        return "fa" if any(ch in name for ch in "پچژگکی") else "ar"
    if la and not other:
        return "en"                       # plain Latin letters: kept as a Latin spelling
    return ""


def norm_lang(tag: str) -> str:
    t = (tag or "").lower().split("-")[0]
    return {"iw": "he", "pes": "fa", "per": "fa", "ara": "ar", "heb": "he", "eng": "en"}.get(t, t)


def dedupe(rows) -> list[tuple[str, str, str]]:
    seen, out = set(), []
    for g, n, l in rows:
        n = clean(n)
        if not g or not n or l not in LANGS:
            continue
        key = (g, n.casefold(), l)
        if key in seen:
            continue
        seen.add(key)
        out.append((g, n, l))
    out.sort(key=lambda r: (r[0], LANGS.index(r[2]), r[1]))
    return out


def write_list(out_dir: Path, name: str, rows: list[tuple[str, str, str]]) -> dict:
    """Write <name>.tsv (UTF-8, LF). Returns {file, rows, groups, sha256}."""
    out_dir.mkdir(parents=True, exist_ok=True)
    buf = io.StringIO()
    w = csv.writer(buf, delimiter="\t", lineterminator="\n", quoting=csv.QUOTE_MINIMAL)
    w.writerow(["group", "name", "lang"])
    for r in rows:
        w.writerow(r)
    data = buf.getvalue().encode("utf-8")
    p = out_dir / f"{name}.tsv"
    p.write_bytes(data)
    return {"file": p.name, "rows": len(rows), "groups": len({r[0] for r in rows}),
            "sha256": hashlib.sha256(data).hexdigest()}


# ---------------------------------------------------------------------------- converters (tested offline)
def convert_sparql_json(data: dict) -> list[tuple[str, str, str]]:
    """Wikidata SPARQL JSON results (application/sparql-results+json) with variables ?item and
    ?label -> rows (Q-id, name, lang)."""
    rows = []
    for b in (data.get("results") or {}).get("bindings") or []:
        item = (b.get("item") or {}).get("value", "")
        lab = b.get("label") or {}
        qid = item.rsplit("/", 1)[-1] if item else ""
        if not re.fullmatch(r"Q\d+", qid or ""):
            continue
        rows.append((qid, lab.get("value", ""), norm_lang(lab.get("xml:lang", ""))))
    return dedupe(rows)


_TTL_SUBJ = re.compile(r"^(\w+):([\w\-]+) a skos:Concept\b")
_TTL_LABEL = re.compile(r'"((?:[^"\\]|\\.)*)"@([A-Za-z\-]+)')


def convert_ttl_labels(text: str, prefix: str) -> list[tuple[str, str, str]]:
    """The repo's SKOS vocabularies (gen_vocab_iso.py output): every concept's prefLabel and altLabel
    in he/ar/fa/en -> rows ("<prefix>:<code>", name, lang). Notations (codes) are left out."""
    rows, cur = [], None
    for line in text.splitlines():
        if line and not line[0].isspace():         # a new statement starts at column 0
            m = _TTL_SUBJ.match(line)
            cur = f"{prefix}:{m.group(2)}" if m and m.group(1) == prefix else None
        if cur is None or ("prefLabel" not in line and "altLabel" not in line):
            continue
        part = line.split("prefLabel", 1)[-1] if "prefLabel" in line else line.split("altLabel", 1)[-1]
        for val, lang in _TTL_LABEL.findall(part):
            rows.append((cur, val.replace('\\"', '"').replace("\\\\", "\\"), norm_lang(lang)))
    return dedupe(rows)


GEONAME_COLS = 19          # geonameid name asciiname alternatenames lat lon fclass fcode cc cc2 adm1-4 pop ...
SKIP_ALT_LANGS = {"post", "link", "iata", "icao", "faac", "abbr", "wkdt", "unlc", "tcid", "fr_1793"}


def geonames_rows(lines, min_population: int = 50000, admin_codes=("ADM1", "ADM2"),
                  feature_codes: set[str] | None = None) -> dict[str, dict]:
    """Rows of a GeoNames geoname table (XX.txt, cities15000.txt) -> {geonameid: {name, ascii, alt,
    fcode, pop}} for populated places (class P) with population >= min_population and the admin
    regions in admin_codes; feature_codes: only these codes (e.g. {"PPLC"})."""
    out = {}
    for line in lines:
        if not line or line.startswith("#"):
            continue
        c = line.rstrip("\n").split("\t")
        if len(c) < 15:
            continue
        gid, name, ascii_, alt, fclass, fcode = c[0], c[1], c[2], c[3], c[6], c[7]
        try:
            pop = int(c[14] or 0)
        except ValueError:
            pop = 0
        if feature_codes is not None:
            keep = fcode in feature_codes
        else:
            keep = (fclass == "P" and pop >= min_population) or (fclass == "A" and fcode in admin_codes)
        if keep:
            out[gid] = {"name": name, "ascii": ascii_, "alt": alt, "fcode": fcode, "pop": pop}
    return out


def convert_geonames(geo_lines, alt_lines, min_population: int = 50000,
                     admin_codes=("ADM1", "ADM2")) -> list[tuple[str, str, str]]:
    """A country's geoname table plus its alternate-names table (alternateNamesV2 format:
    id, geonameid, isolanguage, name, isPreferred, isShort, isColloquial, isHistoric, from, to)
    -> rows ("gn:<geonameid>", name, lang) for he/ar/fa/en names. The main name counts as English
    when it is in Latin letters."""
    places = geonames_rows(geo_lines, min_population, admin_codes)
    rows = []
    for gid, p in places.items():
        for n in (p["name"], p["ascii"]):
            if script_lang(n) == "en":
                rows.append((f"gn:{gid}", n, "en"))
    for line in alt_lines:
        c = line.rstrip("\n").split("\t")
        if len(c) < 4 or c[1] not in places:
            continue
        lang = norm_lang(c[2])
        if lang in SKIP_ALT_LANGS or lang not in LANGS:
            continue
        if len(c) > 6 and c[6] == "1":            # colloquial / slang: left out
            continue
        rows.append((f"gn:{c[1]}", c[3], lang))
    return dedupe(rows)


def convert_geonames_capitals(lines) -> list[tuple[str, str, str]]:
    """cities15000.txt -> national capitals (PPLC) with their names. The alternatenames column has no
    language tags: Hebrew and Arabic-script names are tagged by their letters; Latin names are kept
    only in plain ASCII (transliterations such as Al-Quds), tagged en."""
    rows = []
    for gid, p in geonames_rows(lines, feature_codes={"PPLC"}).items():
        for n in [p["name"], p["ascii"]] + [x for x in p["alt"].split(",") if x]:
            lang = script_lang(n)
            if lang == "en" and not re.fullmatch(r"[A-Za-z][A-Za-z '\-.]*", n.strip()):
                continue
            if lang:
                rows.append((f"gn:{gid}", n, lang))
    return dedupe(rows)


def fill_query(text: str, region_qids: list[str], min_population: int) -> str:
    return (text.replace("{{REGION}}", " ".join(f"wd:{q}" for q in region_qids))
            .replace("{{MIN_POP}}", str(int(min_population))))


# ---------------------------------------------------------------------------- network (build PC only)
def http_get(url: str, accept: str = "*/*", timeout: int = 120, tries: int = 3, data: bytes | None = None,
             content_type: str | None = None) -> bytes:
    last = None
    for i in range(tries):
        try:
            req = urllib.request.Request(url, data=data, headers={"User-Agent": USER_AGENT, "Accept": accept})
            if content_type:
                req.add_header("Content-Type", content_type)
            with urllib.request.urlopen(req, timeout=timeout) as r:
                return r.read()
        except Exception as e:                       # noqa: BLE001
            last = e
            code = getattr(e, "code", None)
            wait = 5 * (i + 1)
            if code == 429:                          # Wikidata asks callers to slow down
                try:
                    wait = int(e.headers.get("Retry-After", wait))
                except Exception:                    # noqa: BLE001
                    pass
            print(f"  attempt {i + 1} failed for {url[:80]}: {e}; waiting {wait} s", file=sys.stderr)
            time.sleep(wait)
    raise RuntimeError(f"download failed: {url[:120]}: {last}")


def run_sparql(query: str) -> dict:
    body = urllib.parse.urlencode({"query": query, "format": "json"}).encode("utf-8")
    raw = http_get(SPARQL_URL, accept="application/sparql-results+json", timeout=300, data=body,
                   content_type="application/x-www-form-urlencoded")
    return json.loads(raw.decode("utf-8"))


def zip_member_lines(raw: bytes, want: str) -> list[str]:
    """Lines of the member `want` (e.g. IL.txt) of a GeoNames zip; else the largest .txt member that is
    not a readme or the language code list."""
    z = zipfile.ZipFile(io.BytesIO(raw))
    names = z.namelist()
    pick = want if want in names else max(
        (n for n in names if n.endswith(".txt") and "readme" not in n.lower() and "iso-language" not in n.lower()),
        key=lambda n: z.getinfo(n).file_size)
    return z.read(pick).decode("utf-8").splitlines()


# ---------------------------------------------------------------------------- main
def build(out_dir: Path, lists: list[str], min_population: int, region: list[str], gn_countries: list[str],
          vocab: Path = VOCAB, fetch=None) -> dict:
    """Make the lists; fetch(url) -> bytes and sparql(query) -> dict can be replaced in tests."""
    fetch = fetch or {}
    get = fetch.get("get", lambda url: http_get(url))
    sparql = fetch.get("sparql", run_sparql)
    region_qids = [REGION_QIDS.get(c.upper(), c) for c in region]
    man_path = out_dir / "manifest.json"
    try:
        manifest = json.loads(man_path.read_text(encoding="utf-8"))
    except (FileNotFoundError, ValueError):
        manifest = {"lists": {}}
    today = dt.date.today().isoformat()
    for name in lists:
        spec = LISTS[name]
        src = spec["source"]
        print(f"- {name} ({src})")
        meta: dict = {"source": src, **LICENCES[src], "date": today}
        try:
            if spec["kind"] == "ttl":
                rows = convert_ttl_labels((vocab / spec["file"]).read_text(encoding="utf-8"), spec["prefix"])
                meta["from"] = f"kb-template/ontology/vocab/{spec['file']}"
            elif spec["kind"] == "sparql":
                q = fill_query((QUERIES / spec["query"]).read_text(encoding="utf-8"), region_qids, min_population)
                rows = convert_sparql_json(sparql(q))
                meta.update({"from": SPARQL_URL, "query": f"scripts/alias_queries/{spec['query']}",
                             "query_sha256": hashlib.sha256(q.encode("utf-8")).hexdigest()})
            elif spec["kind"] == "geonames_region":
                rows = []
                for cc in gn_countries:
                    cc = cc.upper()
                    geo = zip_member_lines(get(f"{GEONAMES_DUMP}{cc}.zip"), f"{cc}.txt")
                    alt = zip_member_lines(get(f"{GEONAMES_DUMP}alternatenames/{cc}.zip"), f"{cc}.txt")
                    rows += convert_geonames(geo, alt, min_population)
                rows = dedupe(rows)
                meta.update({"from": GEONAMES_DUMP + "{CC}.zip + alternatenames/{CC}.zip",
                             "countries": [c.upper() for c in gn_countries], "min_population": min_population,
                             "features": "populated places >= min_population, ADM1, ADM2"})
            elif spec["kind"] == "geonames_capitals":
                rows = convert_geonames_capitals(zip_member_lines(get(f"{GEONAMES_DUMP}cities15000.zip"),
                                                                  "cities15000.txt"))
                meta.update({"from": GEONAMES_DUMP + "cities15000.zip", "features": "PPLC (national capitals)"})
            else:
                continue
        except Exception as e:                       # noqa: BLE001 - one failed list does not stop the others
            print(f"  FAILED: {e}", file=sys.stderr)
            manifest["lists"].setdefault(name, {})["last_error"] = f"{today}: {e}"[:300]
            continue
        meta.update(write_list(out_dir, name, rows))
        manifest["lists"][name] = meta
        print(f"  {meta['rows']} names in {meta['groups']} groups -> {meta['file']}")
    manifest["updated"] = today
    manifest["format"] = "TSV, columns group, name, lang (he, ar, fa, en); UTF-8, LF"
    manifest["note"] = ("Every list is OFF until named in [names] alias_tables. Imported lists only suggest "
                        "a match unless marked trusted = true. See docs/NAMES.md section 5.")
    out_dir.mkdir(parents=True, exist_ok=True)
    man_path.write_text(json.dumps(manifest, ensure_ascii=False, indent=1) + "\n", encoding="utf-8", newline="\n")
    (out_dir / "README.txt").write_text(
        "Alias lists for intel-kb ([names] alias_tables, docs/NAMES.md section 5). OFF until you name one.\n"
        "Made by scripts/fetch_alias_lists.py; sources, licences, dates and row counts in manifest.json.\n\n"
        + "\n".join(f"- {v['attribution']} {v['url']}" for v in LICENCES.values()) + "\n",
        encoding="utf-8", newline="\n")
    return manifest


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.split("\n", 1)[0])
    ap.add_argument("out", help="output folder, e.g. offline/alias_lists")
    ap.add_argument("--lists", default="all", help="comma-separated list names, or all (" + ", ".join(LISTS) + ")")
    ap.add_argument("--min-population", type=int, default=50000, help="cities: at least this many people")
    ap.add_argument("--region", default=",".join(REGION_QIDS),
                    help="countries for Wikidata cities, militaries, ministries: ISO codes or Q-ids")
    ap.add_argument("--geonames-countries", default=",".join(REGION_QIDS),
                    help="ISO codes of the GeoNames per-country dumps")
    a = ap.parse_args(argv)
    lists = list(LISTS) if a.lists == "all" else [x.strip() for x in a.lists.split(",") if x.strip()]
    bad = [x for x in lists if x not in LISTS]
    if bad:
        print(f"unknown list(s): {', '.join(bad)}", file=sys.stderr)
        return 2
    man = build(Path(a.out), lists, a.min_population, [x for x in a.region.split(",") if x],
                [x for x in a.geonames_countries.split(",") if x])
    failed = [n for n in lists if man["lists"].get(n, {}).get("last_error", "").startswith(dt.date.today().isoformat())
              and "rows" not in man["lists"].get(n, {})]
    print(f"done: {len(lists) - len(failed)} lists written, {len(failed)} failed")
    return 1 if failed and len(failed) == len(lists) else 0


if __name__ == "__main__":
    sys.exit(main())

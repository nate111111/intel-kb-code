# Names across scripts

One person, unit or system is written in Hebrew, Arabic, Persian and Latin letters. The KB must
join those spellings, and must not join two people who share a common name. Code: `intelkb/names.py`.
Settings: `[names]` in `config/settings.example.toml`, explained in [OPTIONS.md](OPTIONS.md).
Research: [research/DECISIONS_PENDING.md](research/DECISIONS_PENDING.md) group B,
[research/06-ontology-er.md](research/06-ontology-er.md), [research/05-multilingual.md](research/05-multilingual.md).

## 1. Matching key (B1)

Every name gets a key:

1. Transliterate Hebrew, Arabic and Persian letters to Latin. Unclear letters give several spellings
   (ח = h or kh, ב = b or v, ف = f or v as in ليفي Levi, ו/י in the middle = vowel or consonant).
2. Drop vowels, alef, ayin and hamza; merge similar sounds: k/q/c/kh/ch, v/w/b, f/p, s/z/ts/sh,
   t/th, g/j, d/dh.
3. Particles (al-, abu, bin, ben, ibn, bint, bat, ה/ו prefixes) are kept apart, not compared.
4. Numbers, roman numerals and model codes (Mk 2, v3, Block II) are "designators": they must match.

So "חאמד", "حامد", "Hamed" and "Hamid" all get `HMD`. Keys go into a 3-gram index to find candidates fast.

5. Type words are left out of the key for things that are not people: "Oren System" = "מערכת אורן" =
   "سامانه اورن" = "نظام اورين" all key to `RN`; word order does not matter. Generic words (system,
   מערכת, نظام, سامانه) fit any type; two different specific ones (gateway vs radar) count -4.
6. Written vowels are kept next to the key. Same key but different written vowels is not a name match:
   "سامانه رامون" (Ramon) vs "سامانه ریمون" (Rimon), "מערכת רמון" vs "מערכת רימון", "Ramon" vs "Rimon"
   (all `RMN`). Within Hebrew or Latin letters a vowel letter on one side only also counts (Cohen vs
   Cohn); across scripts, and between Arabic and Persian, only two different written vowels do. Such a
   pair is never merged automatically, whatever the other evidence; it goes to a person.
The key also serves as the phonetic code (no separate Beider-Morse or Double Metaphone package).

KB-specific letter rules: `entities/_translit.yaml` in the KB repo, e.g. `ج: [j, g]`.

Aliases keep a language tag (`alias_lang` in the entity file: he, ar, fa, en, or a tag you give).

Try it: `intelkb names key "حسن نصرالله"`.

## 2. Weighing the evidence (B2)

A name is compared only with entities of the **same type** (a hard wall). Evidence adds or subtracts
weight (log2 units, Fellegi-Sunter style):

| Evidence | Weight |
| --- | --- |
| exact known spelling | +10 |
| same key / near key | +8 / +5 / +2; clearly different -6 |
| same key, different written vowels | +2, never an automatic merge |
| different specific type words (gateway vs radar) | -4 |
| listed together in an alias table (optional) | +8 |
| person: surname agrees / differs | +2 / -3 |
| person: given name agrees / initial / differs | +1 / +0.5 / -5 |
| person: "Abu X" or "bin X" on one side only (a relative, not X) | -4 |
| organisation: same words without generic ones (ministry, unit, ltd) | +3 |
| organisation: acronym matches | +4 |
| same source document | +3 (second signal) |
| shared neighbour: the same relation to the same entity (both depend on X) | +4 (second signal) |
| shared id | +8 (second signal) |
| birth year agrees / differs | +2 / -6 |

**Common names count less.** A name is common when every word is on the built-in list (Mohammed, Ali,
Cohen, Levi, ...), in `[names] common_names`, or used by `common_min_entities` entities of that type
in the KB. Then the name weight drops by 4 + log2(how many entities use it).

Different designators (Mk 2 vs Mk 3) and pairs on the never-merge list are never joined.

## 3. When names are joined (B3)

| Result | When |
| --- | --- |
| same entity | the exact known spelling, and not a common person name without a second signal; or weight >= `match_bits` **and** a second signal (shared source, neighbour or id) **and** the name is not common |
| a person decides | weight >= `review_bits`: the pair goes into the merge request (kind `alias`) |
| new entity | otherwise |

The AI also decides every pair that goes to a person (merge / keep apart / unsure), in shadow by
default: it changes nothing, and its call is logged next to the person's (section 7). Its "no" never
rules a pair out: unsure pairs stay flagged for the person either way.

Reading is not affected: `get_entity` and `find_facts` still find an entity by any exact spelling.

### Same name, different people

Two people can share a name, also in one document ("Mohammed Ali, a journalist based in Cairo" and
"Mohammed Ali, an engineer working in Tehran"). A person's **description** is what the evidence says
about them: a role, place or organisation fact (`role`, `located_in`, `works_for`, ...) and the words
next to the name in the quote ("Name — role", "Name (role)", "Name, role,", "Name is a role").

When a person's name is spelled exactly like an existing entity:

| Evidence | Result |
| --- | --- |
| shared id or shared neighbour | same entity (even if the descriptions differ: people change jobs) |
| descriptions differ | **a new entity**, kept apart; the pair goes to a person. A shared source does not join them |
| same source, descriptions agree or unknown | same entity |
| rare name, nothing against it | same entity (known spelling) |
| common name, nothing else | a new entity; the pair goes to a person (B3) |
| common name, same description as an entity already split off under it (its `qualifier`) | that entity |

Several entities with the name: the one that already has this fact from this source wins (a re-ingest),
then a shared id or neighbour, then the same description, then the same source; still several: a person.

**The same description again.** Once a person was split off under a description (`person/yael-levi-analyst`,
qualifier "an analyst"), a later mention with the exact same name (same script) and an agreeing
description joins that entity: the description is the second signal, and the pair with the first entity is
already with a person. Without this rule every mention minted another copy (`-analyst-2`, `-analyst-3`, ...).
Only an entity that carries the description as its qualifier counts; the first entity of a name (no
qualifier) still needs a second signal, so a common name never joins it on name and description alone. A
description that differs still keeps people apart (the two Mohammed Alis, the two Avi Cohens). Several
qualified entities with the same description (made before this rule): the oldest id, and the merge request
names the others. A mention with no description still follows B3 (a new entity, the pair to a person).

**Every split is proposed.** `names duplicates` (and `intelkb check`) always lists two entities with exactly
the same name, however common the name (the down-weighting of common names does not hide them).

A name that does not join never lands on the existing entity's id. The new entity gets its own id: the
name's id plus a short slug of its description (`person/mohammed-ali-engineer-tehran`), else a number
(`person/avi-cohen-2`). Its display name stays the same; the description is kept as `qualifier` in the
entity file. Ids are stable: the same document ingested again finds the same people (same source and
same description, or the fact already there). The pair is a normal name pair (kind `alias` when the
new name is planned, `name_merge` in the nightly `names duplicates`), so the AI decides it in shadow and
the audit counts it. `names merge`, `unmerge`, `split` and the never-merge list work as before; a pair
on the never-merge list is no longer proposed as a duplicate.

**Lookups never pick one silently.** `get_entity("Mohammed Ali")` with two such people returns
`found: false`, `ambiguous: true` and `matches` (id, qualifier, aliases, number of facts); call it again
with an id. `find_facts(entity="Mohammed Ali")` lists the facts of both, each with `entity_qualifier`.

## 4. Merge, undo, split, never-merge

All changes go to a new branch `names/...` with a merge request; a person merges it. `--direct`
applies on main at once (for KBs without merge requests).

```
intelkb names duplicates                                  # pairs that may be one entity (any script)
intelkb names merge person/hamid-x person/hmyd --why "same man, same unit"
intelkb names merges                                      # the merge log
intelkb names unmerge m-1a2b3c4d5e --why "two people"     # undo; the pair goes on the never-merge list
intelkb names split person/avi-cohen "Avraham Cohen" f-1234abcd --alias "Avraham Cohen"
intelkb names never-merge person/a person/b --why "father and son"
```

What a merge does: facts move to the kept entity (same fact: the extra sources are added), the other
names become aliases, links from other entities point to the kept one, and the merged entity becomes
a redirect (its id still works). Moved facts keep their old id in `former_ids`, so pages that cite it
still check. Everything is written to `entities/_merges.jsonl` with a copy of the merged entity, so
`unmerge` puts back exactly what the merge changed. Later changes to other facts stay.

Files in the KB repo: `entities/_merges.jsonl` (merge log), `entities/_never_merge.yaml` (pairs, with
who and why), `entities/_translit.yaml` (optional letter rules).

`intelkb check` reports possible duplicates across scripts (`near_duplicate`).

## 5. Alias tables (optional, off)

An alias table is a CSV or TSV file with columns `group, name, lang`. Names in one group are known
spellings of one thing (Jerusalem / Al-Quds / ירושלים / القدس). A table is never a second signal.

**Two kinds of table:**

- **Your own (internal) table**, e.g. `aliases/internal.tsv` in the KB repo, made by people inside.
- **Imported standard lists**, made on the internet PC during the bundle build by
  `scripts/fetch_alias_lists.py` (build_offline.ps1 step 7b; skip with `-SkipAliasLists`). They are
  in `offline\alias_lists\`, one file per list, with `manifest.json` (source, licence, date, row
  count, SHA-256) and `README.txt` (attributions):

| List | Source | Licence |
| --- | --- | --- |
| `iso_countries`, `iso_languages` | ISO 3166 / 639 names from Unicode CLDR (already in `kb-template/ontology/vocab`) | Unicode License v3 |
| `wikidata_countries`, `wikidata_cities`, `wikidata_international_orgs`, `wikidata_militaries`, `wikidata_ministries` | Wikidata SPARQL; one query file each in `scripts/alias_queries/` | CC0 |
| `geonames_region` | GeoNames per-country dumps: cities over 50,000 people and admin regions, Israel and the Middle East | CC BY 4.0 |
| `geonames_capitals` | GeoNames `cities15000`: every national capital | CC BY 4.0 |

Labels are he, ar, fa and en. Options: `--min-population`, `--region`, `--geonames-countries`,
`--lists`. A list that fails to download keeps its last copy; the manifest records the error.

**Turning a list on** (all are off; `alias_tables = []`):

```toml
[names]
alias_tables = [
  "aliases/internal.tsv",                                                  # your own table
  { path = "../offline/alias_lists/wikidata_countries.tsv" },              # imported: suggests only
  { path = "../offline/alias_lists/geonames_region.tsv", trusted = true }, # imported, trusted
]
```

Paths: absolute, relative to the KB repo, or relative to `config\` (so `../offline/...` finds the bundle).

**What a table hit does:**

- Imported list, `trusted = false` (default): the hit only **suggests** a match. The pair goes to a
  person (weight +8), never an automatic merge, even with a second signal.
- `trusted = true`: the hit counts like a known spelling (+10): merged without a second signal,
  except common person names.
- **Internal wins:** when both names are in your internal tables but in no shared internal group, an
  imported list's link between them is ignored.
- Hard blocks always win: different numbers/designators, the never-merge list, different types.

## 6. Measuring and tuning

Write 200-400 name pairs from your material, reviewed by a person, as CSV:

```
name_a,name_b,type,same
Hamid Xerxes,חמיד קסרקסס,Person,1
Mk 2 radar,Mk 3 radar,System,0
```

`intelkb names eval pairs.csv` reports automatic-merge precision and recall, pairs sent to a person,
and examples of wrong merges. `--corroborated` scores as if a second signal were present (how the
name evidence alone would do in real use). Raise `match_bits` if there are wrong merges; lower
`review_bits` if real pairs are missed. `names.bcubed()` scores whole clusters.

Not built: the Splink package (MIT). The same method (weighted evidence with common names down-weighted)
is built in, with no extra package; Splink can be added later if the reviewed pairs show it is needed.

## 7. The AI decides name pairs too (shadow, then earned)

Every name pair that goes to a person also gets an AI decision: **merge**, **keep apart** or
**unsure**, with a reason and the evidence it used (code: `intelkb/name_review.py`). It uses the
review framework ([AI_REVIEW.md](AI_REVIEW.md)): 3 samples (E2), a per-kind score threshold, and
`review/decisions.jsonl`. Kinds:

| Kind | Pair |
| --- | --- |
| `alias` | a new name from a document may be an existing entity (same script) |
| `name_cross_script` | the same across scripts, or two entities in different scripts |
| `name_merge` | two existing entities may be one (`names duplicates`; up to `ai_duplicates_per_night` per night) |
| `name_split` | a person splits an entity: would the AI have kept it together? |

**Your call is logged next to the AI's** (same id per pair) when you run `names merge` (merge),
`names never-merge` or `names unmerge` (apart), `names split` (apart), or record it directly:

```
intelkb names pending                         # pairs the AI decided that wait for you (AI's call hidden)
intelkb names decide name:1a2b3c4d5e6f apart --why "father and son"
intelkb names eval                            # agreement per kind; wrong merges weighted
intelkb names eval pairs.csv --ai             # the AI on your labelled pairs
intelkb review-audit --md                     # the same numbers, in the "Name pairs" table
```

The report shows **wrong merges** (the AI would have merged a pair you kept apart) and a weighted
error where one wrong merge counts as `wrong_merge_weight` (5) missed merges.

**`[names] ai_merge`** (one value, or per kind: `{ default = "shadow", alias = "earned" }`):

| Value | What happens |
| --- | --- |
| `shadow` (default) | the AI decides, nothing changes |
| `earned` | the AI may merge pairs of a kind that passed its audit; the others stay in shadow |
| `never` | no AI decision on name pairs (and no `llm_check` call) |

A kind **earns** trust by the same rule as other kinds leaving shadow (E3: agreement in each of 2
periods of 14 days, enough decisions, at most 2 % wrong merges at 95 % confidence among 300+ pairs
people kept apart) and a weighted error at most `earn_max_weighted_error`. The nightly run checks this
(`data\<kb>\names_earned.json`). Under `earned`, an AI merge also needs a score above the kind's
threshold, exactly one matching entity, no hard block (numbers/designators, different written vowels,
never-merge list, or a common person name without a second signal), and the pair not in the audit sample (`[review] audit_rate`, 10 %; those go to a person). Every AI merge
is a normal merge in `entities/_merges.jsonl` (`names unmerge <id>` puts back the name and the facts
that came with it) and is listed in the morning digest. When recent audits fail (undone AI merges
count as wrong), the kind goes back to shadow by itself.

`[review] ai_scope = "additive"` still keeps supersessions, disputes and retirements with a person;
name merges follow `ai_merge`, capped by the review policy of the `alias` kind:

| `alias` review mode | `ai_merge = "shadow"` | `ai_merge = "earned"` |
| --- | --- | --- |
| `human` (strict preset, or `[review.kinds] alias = "human"`) | no AI on name pairs | no AI on name pairs |
| `shadow` (shadow preset, the default; or the audit's fallback) | AI decides, nothing changes | still shadow: AI decides, never merges |
| `ai` (balanced / ai_first preset, or `[review.kinds] alias = "ai"`) | AI decides, nothing changes | earned kinds may merge |

So earned merges need an explicit opt-in on both sides: `[review.kinds] alias = "ai"` and
`ai_merge = "earned"`.

Second signal (B3) for earned merges: an AI merge is held to the hard blocks, and for a common
person name (bundled list, `common_names`, or `common_min_entities`) also to B3's second signal
(shared source, shared neighbour or shared id), as for an automatic merge. Without it the pair goes
to a person. Other names (systems, organisations, rare person names) need only the hard blocks
plus the audit-earned score threshold (decision N1).

**`llm_check`** is the older one-call check. It now runs only for pairs the AI did not already
decide; `ai_merge = "never"` switches it off too. `llm_check = "merge"` is the old rule
(the model merges alone, no audit); use `ai_merge = "earned"` instead.


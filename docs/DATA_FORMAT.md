# Data format

Every knowledge base keeps its data in two places. Both carry a format number, so that a new
bundle never misreads old data and an old bundle never damages new data.

| Where | What | Format stamp |
| --- | --- | --- |
| KB repo (`data\<kb>\repo`, a clone of the Git server repo) | everything people review: sources, cards, facts, pages, logs | `format.yaml` at the repo root |
| Local data (`data\<kb>\`) | working files of this PC: usage counts, gaps, queues, originals | `data\<kb>\format.json` |
| Search index (`data\<kb>\index`) | rebuildable from the repo | none: rebuilds itself when it does not match |

The code knows one format, `CURRENT_FORMAT` in `intelkb/migrations/`. Format **1** is the
baseline described below.

## Rules

| KB data vs code | Writes (nightly, ingest, proposals, wiki, revert, reprocess) | Reads (search, MCP tools) |
| --- | --- | --- |
| same | allowed | allowed |
| older (needs migrating) | refused: "run `intelkb migrate`" | allowed while `[format] allow_read_older = true` (default) |
| newer (bundle older than the data) | refused | refused: "the installed bundle is older than the data" |

`intelkb doctor` shows the format of each KB. `intelkb poll` always pulls, so a merged migration
arrives, but writes nothing else until the format matches.

A repo created before format versioning has no `format.yaml`: it counts as format 0, and
`intelkb migrate` stamps it (step `m0001_baseline`, no other changes).

## Migrating

```
intelkb migrate --kb main --dry-run     # the steps and how many files each would change
intelkb migrate --all                   # branch migrate/<from>-<to>-<date> + merge request per KB
```

- The steps run on a new branch, never on `main`. A merge request opens on the Git server; a person
  reviews the changed files and merges. Until then the KB stays read-only.
- Local data is migrated at the same time on this PC.
- A KB with no Git remote: `intelkb migrate --kb X --merge-local` also fast-forwards local `main`.
- Every run writes a `migrate` line to `log.md`.

Updating a bundle inside: copy the new bundle, run `install.ps1`, run `intelkb migrate --all`,
review and merge the merge requests, then `intelkb poll --all` (or wait 5 minutes).

## Adding a migration (for whoever changes the format)

Change the format only when existing files would be read wrongly by the new code: a field
renamed, moved, or given a new meaning. Adding an optional field that defaults sensibly when
missing needs no migration.

1. Add `intelkb/migrations/mNNNN_<what>.py` with `TO = N`, `SUMMARY`, `apply(kb, dry_run)` and, if
   local files change, `apply_local(kb, dry_run)`. `kb.repo_path` is the migration branch's
   worktree. Return `{"changed": [paths], "notes": [...]}`. Running it twice must change nothing the
   second time.
2. `CURRENT_FORMAT` follows the highest `TO` automatically.
3. Dual read for one release: the code that reads the changed field also accepts the old shape, so
   a KB whose migration is not merged yet can still be searched.
4. Update this document: the field tables below and a line under "History".
5. Test on a copy: a test in `tests/test_migrations.py`, and `intelkb migrate --dry-run` on a copy
   of a real KB before shipping the bundle.

## Format 1, file by file

All repo text files are UTF-8 with LF line endings (`.gitattributes`: `* -text`). Markdown files
carry YAML front matter between `---` lines; the body below is generated text for people.

### Repo root

| File | Contents |
| --- | --- |
| `format.yaml` | `format`, `created_by`, `history` (from, to, at, by, steps) |
| `sources.yaml` | watchlist: `folders` (path, include, exclude, recursive), Confluence `spaces` |
| `SCHEMA.md` | the maintainer AI's rulebook: page types, conventions, workflows, glossary |
| `log.md` | append-only, one line per event: `## [YYYY-MM-DD HH:MM] <kind> \| <text>` (kinds: ingest, review, merge, supersede, wiki, finding, gap, check, safety, revert, reprocess, migrate, ...) |
| `README.md`, `.gitattributes`, `.gitignore` | from `kb-template` |
| `tradecraft/*.yaml` | optional: grading, corroboration, time, probability, review (owners), fields, ach rules; missing files use `kb-template/tradecraft/` (docs/TRADECRAFT.md) |

### `sources/<source_id>/`

`source_id` = `doc-` + 10 hex characters of the origin key.

`source.yaml`:

| Field | Meaning |
| --- | --- |
| `source_id`, `title`, `current_version` | identity and latest version |
| `origin` | `kind` (file, confluence), `key`, `path` or page id, `url`, Confluence `space`, `page_updated` |
| `versions[]` | per version: `version`, `content_sha`, `ingested_at`, `parser`, `ocr_pages`, `images`, `warnings`, `pipeline_version`, and when the original is kept `original_sha256`, `original_size`, `original_store` (local, git_lfs, both), `original_file` |
| `language`, `owner`, `space`, `url` | optional, from the source |
| `classification`, `compartments`, `owner` | optional permission labels (access.py, docs/GOVERNANCE.md) |
| `status`, `retracted_at`, `retracted_by`, `retracted_reason` | `status: retracted` after a merged `intelkb retract` (out of search) |
| `retention_class` | optional retention class (lifecycle.py) |
| `imported_kb`, `based_on`, `based_on_unresolved` | a page imported from an AI-built KB (`intelkb import-kb`, docs/IMPORT_KB.md): `imported_kb` = label, rel_path, layer, originator, trust, imported_at, front_matter (title, date, tags, aliases, id), `missing_since` (file gone: out of search); `based_on` = raw sources it references (source_id, ref, style, method); origin `kind: imported-kb`, key `imported-kb:<label>:<path>`; `source_class: synthesis`, `source_info_manual: true` |
| `grading` | source grades and fields (tradecraft F1): e.g. `reliability`, `rationale`, `originator`, `access`, `source_class`, `motivation`, `handling`, `status` (proposed, confirmed), `proposed_by`, `confirmed_by` |

`v<N>.md`: the immutable snapshot of version N. Front matter: `source_id`, `version`, `title`,
`origin`, `content_sha`, `ingested_at`, `parser`, `ocr_pages`, `images`, `pipeline_version`,
`segment_kinds` (anchor → ocr or vision), `suspicious` (anchor → rule names, safety.py). Body: one
segment after another, each `<a id="ANCHOR"></a>` + `**[ANCHOR] label**` + text. Citation key:
`doc-…@vN#ANCHOR`.

### `cards/<source_id>.md`

Front matter: `source_id`, `version`, `card_status` (draft, flagged, sample_review, approved),
`flags`, `generated_by` (model, prompt_version, at, job, prompt), and the card fields `title`,
`doc_type`, `summary`, `key_points`, `keywords`, `entities` (with `id` when it names a KB entity),
`questions_answered`, `date`, `language`, `aliases`, `ontology_suggestions`; since card-3 also `scope`,
`not_covered`, `owner`, `doc_version`, `outline` (section headings), `questions` (verified questions with
`anchor` and `section`) and `questions_dropped`. All optional: older cards stay valid.

### `candidates/<source_id>.yaml`

`source_id`, `version`, `extracted_by` (as above), `ontology_version`, `candidates[]` (subject, subject_type,
property, object, object_type, quote, cite, confidence, as_of, as_of_source, meaning_score, verify verdict,
`property_mapped_from` + `property_mapping` when the relation name was mapped, `decision` once the fact
decision ran), `rejected[]` (quote not found and why), `unmapped[]` (relations that fit no approved
property; also queued in `ontology/candidate_properties.yaml`).

### `entities/<Type>/<slug>.md`

Front matter: `id` (`<type prefix>/<slug>`), `type` (ontology class), `name`, `aliases`, `facts[]`,
`updated`, `updated_by`. Optional (docs/NAMES.md): `alias_lang` (alias -> language tag), `merged_into` and
`merged_by` (a redirect stub left by a merge: no facts), `split_from`, `qualifier` (what tells a person
apart from others with the same name, e.g. "an engineer working in Tehran"). Body: generated summary
(current facts, disputed, history, links).

The slug is the name's slug. When that id is taken by an entity the name did not join (two people who
share a name, docs/NAMES.md "Same name, different people"), the id gets a suffix: a slug of the
description (`person/mohammed-ali-engineer-tehran`), else a number (`person/avi-cohen-2`).

Next to the entity folders (docs/NAMES.md): `entities/_merges.jsonl` (merge log: kind merge, split, undo or
alias; id, at, by, why, what moved, a copy of the merged entity), `entities/_never_merge.yaml` (`pairs`, `notes`
with who and why), `entities/_translit.yaml` (optional letter rules).

A fact (`id` = `f-` + 8 hex of entity + property + folded value):

| Field | Meaning |
| --- | --- |
| `property`, `value` | ontology property; value is an entity id or a literal |
| `status` | verified, single_source, ai_verified, disputed, needs_recheck, superseded, retired |
| `evidence[]` | `cite`, `quote`, `quote_sha`, `source_title`, `as_of`, `as_of_source` (card_date, page_updated, file_mtime, ingested) |
| `extracted_by` | model, prompt_version, at, job, prompt |
| `verified_by`, `verified_at` | a person's name, `ai:<model>` or `auto` |
| `review` | by, decision, confidence, reasons, prompt_version, at |
| `disputes`, `disputed_by` | ids of conflicting facts |
| `valid_from`, `valid_until`, `superseded_by`, `status_before_supersede` | supersession by date |
| `retired_at`, `retired_reason`, `retired_by` | retired, never deleted |
| `meaning_score`, `meaning_flag`, `quality_flags` | claim checker and verify pass |
| `rereview`, `previous` | AI re-review after `reprocess` |
| `merged_from`, `split_from`, `former_ids` | moved by a merge or split; `former_ids` keeps the old fact ids citable |
| `ontology_version` | ontology version the fact was extracted under (optional; facts made before it have none) |
| `decision` | fixed fact decision: decision (add, update, duplicate, conflict), target, reason, by |
| `property_mapped_from` | the relation name the model used, when it was mapped to this property |
| `property_before_migration`, `migrated_to_ontology` | set by `intelkb ontology-migrate` (the fact id stays the same) |
| `classification`, `compartments`, `owner` | optional own labels; the effective label is the strictest of these and the evidence sources' |
| `status_before_report` | status before a wrong-fact report set `needs_recheck` (`[reports] mark_needs_recheck`) |
| `recorded_at`, `superseded_at` | KB time: when the KB started / stopped holding the fact as current (tradecraft F3) |
| `evidence[].reported_at`, `evidence[].extracted_at`, `evidence[].time_qualifiers`, `date_precision`, `time_effect` | date the source reported it, date we extracted it, time words in the quote |
| `rank` | preferred, normal (default), deprecated |
| `credibility`, `info_type`, `deception_risk` | information credibility (scheme in `tradecraft/grading.yaml`), information or assumption, a note |
| `status_reason`, `status_manual` | why the nightly independent-originator count changed the status; `true` = leave the status alone |
| `review_by`, `recheck_reason`, `reconfirmed_by`, `reconfirmed_at` | review-by date; `review_by` when it lapsed; who re-confirmed it by merging |

### `wiki/`

| Path | `kind` | Front matter |
| --- | --- | --- |
| `_tree.yaml` | | topics: id, title, entities, types, keywords, subtopics |
| `index.md` | map | title |
| `<topic>.md` | wiki_page | topic, title, parent, facts_hash, fact_ids, generated_by, page_status (draft, current, stale), dropped_unsourced_sentences, citation_level, render |
| `concepts/<key>.md` | concept_page | id, title, cluster_key, theme, member_facts, fact_ids, source_ids, sources_count, facts_hash, page_status, generated_by, dropped_unsourced_sentences, citation_level, render |
| `comparisons/<key>.md` | comparison | id, title, entity_type, entities, properties, fact_ids, facts_hash, page_status |
| `working/<slug>.md`, `overview.md`, `synthesis.md` | working_page | id, trust (ai-written), title, summary, sources, entities, keywords, related, updated, generated_by, removed_quotes |
| `working/index.md` | working_index | title, pages, sources_seen |

### `findings/<date>-<slug>.md`

`kind: finding`, `id`, `title`, `question`, `agent`, `fact_ids`, `citation_keys`, `fact_status`,
`created`, `status` (proposed, accepted, stale, retired), `accepted_by`, `accepted_at`. Tradecraft adds
`source_summary`, `language_check` and `changes` (at, by, what).

### `review/decisions.jsonl`

One JSON object per line: `id`, `kind`, `item`, `decision` (approve, reject, escalate), `by`
(`ai:<model>`, `human:<name>`, `auto`, `nli:<model>`), `confidence`, `reasons`, `at`, `audit`,
`shadow`.

### Other repo folders

`digests/<date>.md` (morning digest, generated text), `ontology/core.ttl`, `ontology/shapes.ttl`,
`ontology/CHANGELOG.md` (OWL/Turtle and SHACL), `ontology/vocab/*.ttl` (standard and local vocabularies),
`ontology/competency_questions.yaml`, `ontology/candidate_properties.yaml` (docs/ONTOLOGY_GUIDE.md), `originals/<sha256>.<ext>` (Git LFS copy, when
`keep_originals` is git_lfs or both), `discovery/` (proposals from `intelkb discover`),
`governance/holds.yaml` (legal holds), `governance/erasures.jsonl` (erasure register: date, source,
content hashes, reason, by; no content), `governance/audit-anchors.jsonl` (audit chain hashes),
`governance/incidents/` (incident notes).

### Local data, `data\<kb>\`

| File | Contents |
| --- | --- |
| `format.json` | format, at, by |
| `usage.json` | fact id → times agents used it |
| `gaps.jsonl` | searches without an approved answer: at, query, agent, top_layers, document_hits |
| `review_pending.json` | items waiting for a person, by branch |
| `quarantine.json` | files whose parsing failed or timed out, with attempts |
| `lfs_state.json` | whether the Git server accepts LFS: ok, checked_at, detail |
| `originals/` | local copies of original files, named by SHA-256 |
| `index/` | search index (LanceDB tables, `state.json`, run records, pending MR bodies) |
| `.write.lock`, `.write.info` | the KB write lock |
| `reports.jsonl` | wrong-fact reports: id, at, by, fact_id, problem, status, closing note |
| `last_success.json` | last good nightly, poll and backup run (watchdog) |
| `purge-<source_id>.txt` | the history-rewrite steps printed by `intelkb purge --execute` |
| `import_kb/<label>/` | `intelkb import-kb`: `report.md`, `report.json`, `state.json`, `seeds/` (docs/IMPORT_KB.md) |

## History

| Format | Date | Change |
| --- | --- | --- |
| 1 | 2026-12-05 | baseline (this document) |
| 1 | 2026-12 | tradecraft fields added (all optional, no migration needed) |
| 1 | 2026-12 | imported AI-built KB pages: `imported_kb`, `based_on` in source.yaml; `imported_kb`, `based_on` in candidates files (optional, no migration needed) |

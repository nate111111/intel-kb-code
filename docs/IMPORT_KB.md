# Importing knowledge bases you built earlier

You decided (Dec 2026): the KB is **rebuilt from your raw data**, which stays the master copy. The
knowledge bases you already built inside (folders of AI-written files) come in as **extra, unverified
material** and as **seeds** you can use later. They never become approved facts.

What it does, in short:

- Every file becomes a source of class *synthesis* in its own search layer, `imported`, labelled
  **unverified**. Agents can find it and use it to find the raw documents.
- It never counts toward "verified" or the 2-independent-originators rule. The AI that wrote it is its
  originator, and it must never corroborate the raw item it was written from.
- Where a page links to a raw file that is already in the KB, the link is kept (`based_on`).
- Nothing happens unless you run it. Every import is a merge request; merging is your approval.

## 1. Rebuild from raw first

Ingest the raw data the old KB was built from (watchlist in `sources.yaml`, nightly run). The import
matches the old pages' references against sources already in the KB: by original path, file name,
title or SHA-256 of the original file. The more raw data is in, the more references resolve.

## 2. Dry run: read the report

```powershell
.\.venv\Scripts\intelkb.exe import-kb "D:\kb\old-wiki" --name old-wiki --kb main --seeds all
```

`--name` is a short label (letters, digits, `-`, `_`); it becomes part of every source key, so keep it
the same for every later run of that folder. The **first run of a label is always a dry run**: it
writes a report and changes nothing in the KB. `--dry-run` forces a dry run at any time.

The report is in `data\<kb>\import_kb\<label>\report.md` (and `report.json`). It shows:

| Section | What to look for |
| --- | --- |
| Files | types, counts, sizes, folder depth; skipped files and why |
| Front matter | the keys your pages use, and which ones were mapped to title, date, sources, aliases, tags |
| Links | markdown links, `[[wiki]]` links, URLs, file paths, front-matter sources; links between pages of the old KB |
| References to raw files | how many resolved, and how (path, sha256, name, title, url, item id) |
| Unresolved references | each one with the page and why: not ingested, ambiguous, URL not in the KB |
| Q&A | questions found (FAQ sections, question headings, `Q:`/`A:` or `ש:`/`ת:` lines) |

The report stays on the KB PC. It holds file names and references, so do not send it outside.

## 3. Map your front-matter keys

If the report shows keys the built-in names miss (for example raw-file paths under `derived_from`), add
them in `config\settings.toml`:

```toml
[import_kb]
front_matter = { title = ["Title"], date = ["updated_on"], sources = ["derived_from", "raw_docs"] }
link_patterns = ['Source:\s*(?P<target>\S+)']     # only if pages name raw files in their own way
exclude = ["drafts/*", "*.bak"]
```

Fields: `title`, `date`, `sources` (paths, file names, URLs, SHA-256, or `{path, sha256, title}`),
`aliases`, `entities` (names, or `{name, aliases}`), `tags`, `id`. Your keys are tried first, then the
built-in names (`title`, `sources`, `based_on`, `aliases`, `tags`, ... and their Hebrew forms). Run the dry
run again until most references resolve. Every option: [OPTIONS.md](OPTIONS.md#importing-ai-built-kbs-import_kb-see-import_kbmd).

A folder you import often can get a name, so the path is not needed each time:

```toml
[[import_kb.folders]]
name = "old-wiki"
path = "D:\\kb\\old-wiki"
```

Then: `intelkb import-kb --name old-wiki`.

## 4. Import

Run the same command again (without `--dry-run`). It holds the KB write lock, makes a branch
`import-kb/<label>-<date>` with one source per file, and opens a merge request. Merge it; after the next
poll (or `intelkb poll`) the pages are in search:

```powershell
.\.venv\Scripts\intelkb.exe search "Core Banking owner"
```

Hits from the old KB show `layer: imported` and `verification: unverified ...`. `search` with
`layers=["imported"]` (MCP) shows only them. Long pages are split like other long documents.

Limits: at most `[import_kb] max_files_per_run` new or changed files per run (default 2000); the rest come
with the next run. Files over `max_file_mb` are skipped and listed. While one import of a label waits for
review, the next run of that label only reports and says so.

**Running it again** is safe: unchanged files change nothing (no merge request at all), changed files get a
new version, files gone from the folder are listed in the report and leave search (history is kept). A file
that comes back returns to search.

Optional, off: `[import_kb] extract_facts = true` also extracts candidate facts from the imported pages
(within the nightly LLM budget, `--budget` for one run). Those candidates cite the imported page and list its
`based_on` raw sources; they **always go to a person**, and an imported page never makes a fact verified.
Better: let facts come from the raw documents.

## 5. Use the seeds

With `--seeds all` (or `[import_kb] seeds = ["all"]`), each run writes files to
`data\<kb>\import_kb\<label>\seeds\`. Nothing is applied; you pick what to use.

| File | What | How to use it |
| --- | --- | --- |
| `aliases_candidates.csv` | names and spellings from titles, headings, `aliases` and `entities` front matter, in the alias-table format (`group,name,lang`) | review every row; then copy it into the KB repo (e.g. `aliases/old-wiki.csv`) and add `{ path = "aliases/old-wiki.csv", trusted = false, internal = true }` to `[names] alias_tables` (docs/NAMES.md section 5). `trusted = false`: a hit only suggests a match |
| `suggested_tree.yaml` | a topic tree from the folder structure and headings (flat folders: from tags), in `wiki/_tree.yaml` format | copy what fits into `wiki/_tree.yaml` by merge request, adding `types` or `entities` |
| `questions_hints.md` | folder tree, page titles, headings and questions in the pages | `intelkb questions-draft --hints <file>`: the AI uses it as hints when drafting competency questions (still a merge request) |
| `eval_candidates.yaml` | Q&A-shaped content as candidate questions in `eval/questions.yaml` format, with the page's answer and its raw sources in `expect_any` | **not frozen and not for the held-out set**: check each answer against the raw documents, fix it, then copy the good ones into `eval/questions.yaml` |

## 6. Compare in the benchmark

An old KB folder can be one of the compared systems: in a system card use `adapter: imported_kb` with
`options: {folder: "D:\kb\old-wiki"}` (see `bench/README.md`). It is a simple retrieval baseline over the
folder; answers an agent wrote by reading it can be handed in as `answers.jsonl`. `intelkb eval --configs
imported,fused` compares the imported layer with the default search on your own questions.

## Where things are

| What | Where |
| --- | --- |
| Imported sources | `sources/<id>/source.yaml`: `imported_kb` (label, path in the folder, layer, `missing_since`), `based_on`, `based_on_unresolved` |
| Reports, state, seeds | `data\<kb>\import_kb\<label>\` |
| Log | `import` lines in `log.md` |
| Code | `intelkb/importkb.py`; tests `tests/test_import_kb.py` with a sample old KB in `tests/data/import_kb/` |

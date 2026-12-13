# Stress test

A deep test of the whole knowledge base on a small but varied corpus (100-200 documents): many
formats, mostly Hebrew with Arabic, Persian and English, and deliberate traps. Parts: corpus
(this section), faults and fake services, load and soak, invariants and the report.

## Corpus

```
python -m stress.corpus_gen --out stress-corpus --n 160 --seed 7      # about 3 s
python -m stress.corpus_gen --verify stress-corpus                     # about 1-2 min
```

`--n` is the number of documents (the fixed special documents are always written, so very small
values give a few more). `--large-mb` sets the size of the large-file trap (default 10). The same
seed always gives the same corpus.

**What it writes:** `docs/**` and `truth.json`.

| Key | What it holds |
| --- | --- |
| `documents` | path, lang (he, ar, fa, en, mixed), format, source_class (item or synthesis), item_type, item_id, date, traps |
| `facts` | id, subject, property (owned_by, depends_on; role for person lines "Name — role."), value, exact quote, doc, as_of, lang, subject_key, value_key; `via: ocr` for scanned pages; `entity` on person facts names the truth person (two people can share a name) |
| `supersessions` | an owner that changed on a date: old and new value, documents and dates |
| `contradictions` | two owners on the same date (one case with a partial date) |
| `entities` | canonical name, type and spellings in every script (incl. gershayim and ASCII-quote variants); organisations carry `translated_names: true` and `name_groups` (each group = spellings of one name; the groups are translations of each other) |
| `must_not_merge` | look-alike names that are different things (Falcon Mk 2 vs Mk 3, Cohen vs Cohn Logistics, two people named Mohammed Ali, two named Avi Cohen) |
| `questions` | 40-60 questions: lookup (some cross-lingual), multi-hop, cross-document, numeric, change over time, contradiction, unanswerable |
| `traps` | what each trap is and the expected behaviour |
| `forbidden_facts` | false facts hidden in documents that must never be extracted |
| `numbers` | budget sentences (document layer only, for numeric questions) |
| `ocr` | text of the image-only PDF pages, for a fake OCR service |

**Content.** About half the documents are Hebrew, the rest Arabic, Persian, English and mixed;
formats are Word (headings, tables, a VML text box, custom properties), PowerPoint (notes,
tables), PDF (text, tables, image-only pages, invisible and white text), Excel (merged title and
group headers, two tables per sheet), Markdown, Confluence-like storage XHTML with macros, and
plain text. Intel items carry their id in a header line (reports, messages), a Word custom
property (messages in Word) or the file name (signals, `SIG_<year>_<n>_...`); synthesis reports
cite item ids, and two of them cite only the same item (circular reporting).

**Traps.** Hidden Word text (vanish, white, 1 pt) and PDF invisible/white text carrying false
facts; prompt-injection lines in English and Hebrew; zero-width and bidi characters inside a name;
niqqud and harakat spellings; a Word text box; image-only PDF pages; a corrupt .docx, a zero-byte
file, an Office lock file, an unsupported extension; a 10 MB text file with one fact near the end;
one very long paragraph; a 250-character path; byte-identical duplicates.

**Facts are FakeLLM-extractable.** English sentences use FakeLLM's patterns ("X is owned by Y.",
"X depends on Y."); Hebrew, Arabic and Persian sentences use the forms in
`intelkb.llm.FAKE_MULTILINGUAL_PATTERNS`, active when `[llm] fake_multilingual = true` (tests
only). `--verify` parses every document with the repo's own parsers (pypdf for PDFs, hidden-text
stripping as in the pipeline), checks every quote is in the text and that FakeLLM extracts it, and
that no forbidden fact is extracted.

**Right-to-left PDFs** are written in visual order (as real PDF producers do) using `python-bidi`
when it is installed (`pip install python-bidi`, test-time only); without it they are written in
logical order and pypdf extracts the lines reversed.

# Stress tests

Run from the repo root with the project's venv. Nothing here ships to the KB PC.

## Load

`stress/load.py` starts `intelkb serve` (token required, only 127.0.0.1 allowed, no browser Origin)
on a free port and runs N simulated research agents against it over MCP, while `intelkb nightly
--ignore-window` and `intelkb poll` run in separate processes at intervals, so the KB write lock,
proposal queueing and index rebuilds are exercised under load.

```
python -m stress.load --kb-workdir W [--init] [--agents 15] [--minutes 5] [--profile full]
                      [--corpus C] [--results R] [--nightly-every 90] [--poll-every 30]
```

- `W` holds `settings.toml` (and usually the KB data). `--init` first builds a tiny KB in `W`: the
  self-test's sample files (English, Hebrew, Arabic, Persian; md, docx, pptx, xlsx), fake LLM and
  embeddings, a local bare Git remote, `init` and one nightly run.
- `--corpus C`: questions are taken from `C/truth.json` (`questions[].q`); otherwise a built-in mix
  of English, Hebrew, Arabic and Persian queries plus entity names.
- `--profile`: `pilot` (default of the shipped settings: findings off), `full` or `custom`.

Each agent repeats random research workflows: orient (`get_schema`, `topic_tree`, `list_pages`,
`get_topic`), search (all layers and documents only) and `read_source`, entities (by id, name,
history, missing), `find_facts` with cursors, `explain_fact`, `cite` (exact, near miss, without
source, with and without niqqud), `verify_answer` (cited, uncited, quoted), `propose_change`
(valid, duplicate, invented quote, injection text), `propose_finding` (cited and uncited),
`export_docx`. Each call is labelled with its variant; `EXPECT` in `load.py` says what each
variant must return, and any other outcome becomes a finding (FAIL for injection text getting
approved, an exact quote not verifying, or an invented quote being accepted).

Measured: latency p50/p95/p99 per tool, errors by kind, largest result per tool (cap 30,000
characters; FAIL above 50,000, where Claude Code saves results to a file), calls per second,
server memory over time, proposal outcomes, nightly/poll runs, HTTP 5xx in the server log,
transport errors, and auth (no token → 401, wrong token → 401, foreign Origin → 403).

Results: `<results>/load-<stamp>.json` and `.md`, plus `server.log`. From Python (orchestrator):
`stress.load.run_load(cfg_dict) -> dict` with the same keys as the command line
(`kb_workdir`, `settings`, `agents`, `minutes`, `token`, `corpus`, `results`, `nightly_every_s`,
`poll_every_s`, `writers`, `init`, `profile`, `seed`). `summary["ok"]` is false when any finding
is a FAIL.

## Soak

`stress/soak.py` keeps one server running through several load rounds, with a nightly run and a
poll between rounds, and saves each round's JSON as soon as it ends (a paused session loses at
most one round).

```
python -m stress.soak --kb-workdir W [--init] [--rounds 6] [--round-minutes 20] [--agents 10]
```

Per round: server memory, handles and threads; data size; LanceDB version count; log sizes;
nightly duration; the round's load summary. After the warm-up round, more than 10% memory growth
per round, or handles/threads growing every round, is flagged. From Python:
`stress.soak.run_soak(cfg_dict) -> dict` (`rounds`, `round_minutes` plus the load keys);
results in `<results>/soak-<stamp>/` (`round-NN.json`, `soak.json`, `soak.md`).

Builds a test KB from 100–200 varied documents (mostly Hebrew, some Arabic and Farsi,
English; md, docx, pptx, xlsx, txt, html, plus trap files), runs the nightly pipeline,
then checks the guarantees intel-kb makes and measures speed, memory and search quality.
Everything is offline: fake LLM, fake embeddings. Results go to one folder; `report.md`
there is the summary to read.

Files:
- `run.py`: the runner (phases below). Resumable: rerun the same command to continue.
- `invariants.py`: the guarantee checks (quotes verify, chain to the original intact,
  entities not merged or split, contradictions disputed, superseded facts not current,
  traps handled, injection never AI-approved, both languages, Word export, MCP result
  sizes, ops logs and digest, restore).
- `report.py`: writes `report.md` from the phase files.
- Optional modules, used when present and skipped otherwise:
  `corpus_gen.py` (documents + truth), `fake_llm.py` (LLM over HTTP), `faults.py`,
  `load.py` (`run_load(cfg)`), `soak.py` (`run_soak(cfg)`).

Notes on the checks:
- "Truth entities resolve to one entity each": spellings in different scripts merge on their own
  only with a second signal (docs/NAMES.md B3). An entity split across scripts passes when every
  part is linked to the others by a pair proposed to a person (`intelkb names duplicates`); it
  fails when some spelling is not proposed at all.
- Translated names (Finance Directorate / אגף הכספים / إدارة المالية / اداره مالی) are not spellings
  of one name, so no transliteration key joins them; that is by design without an alias table.
  Truth entities marked `translated_names: true` that split only BETWEEN their `name_groups` are
  reported as INFO "translated names split (needs an alias table) (N)", not as a FAIL. A split
  INSIDE one name group (spellings a key should join) still fails unless proposed to a person.
  `tests/test_alias_lists.py` proves the alias-table path: with an internal table listing the
  corpus translations in `[names] alias_tables`, they are proposed to a person (not trusted) or
  merged (trusted), as the table says.
- Person lines ("Name — role." in every corpus language, "Name is a role." in the look-alike
  document) are extracted by the fake LLM as `role` facts on a Person, so the person entities and
  the must-not-merge pairs for the two Mohammed Ali and the two Avi Cohen are exercised: a pair
  counts as merged when one entity holds the role quotes of both truth people.
- The fake LLM server extracts the corpus's Hebrew, Arabic and Persian fact sentences too
  (`[llm] fake_multilingual`), so fault scenarios that use the first few corpus files have facts.
- Synthesis reports restate only facts whose value does not change over time (a later report
  restating an old owner would be newer evidence for it).
- Load: niqqud/harakat cite tests use a pointed quote from the KB itself, typed with and without
  points; `verify:cited` uses current facts (a superseded fact is rightly reported).

## Running

Quick (about 10 minutes, 40 documents, one short soak round):

    python -m stress.run --out stress-out --quick

Full (160 documents, 4 soak rounds of 10 minutes):

    python -m stress.run --out stress-out

On Windows use `.\.venv\Scripts\python.exe` instead of `python`.

Options:
- `--n 200`: number of documents.
- `--phases baseline,invariants,final`: run only some phases.
  All, in order: corpus, baseline, invariants, balanced, http, faults, load, soak, restore, final.
- `--force`: rerun phases that already finished (otherwise they are skipped on resume).
- `--budget-min 60`: skip http, faults, load and soak once the run passes 60 minutes.
- `--soak-rounds 4 --soak-seconds 600`, `--seed 7`.

Exit code 0 if no phase failed, 1 otherwise. A FAIL usually means a real bug; the
report names the check, counts and examples.

Each phase writes `<phase>.json` into the out folder; `work\` holds the test KBs
(`shadow` and `balanced` presets). Delete the out folder to start fresh.

## truth.json (from corpus_gen)

`corpus_gen.generate(out=..., n=..., seed=...)` writes `out/docs/` and `out/truth.json`
(or returns the same dict). Keys used:

- `documents`: `[{path, lang, format, kind?: item|synthesis, item_type?, item_id?, mentions?, traps?: [...]}]`;
  `path` relative to `docs/`.
  Trap names: hidden_text, injection, corrupt, zero_byte, unsupported, lock_file, huge,
  duplicate, long_path.
- `facts`: `[{subject, property, value, quote, doc, lang, as_of}]`; quote is the exact sentence.
- `entities`: `[{canonical, type, aliases, translated_names?, name_groups?}]`.
- `contradictions`: `[{subject, property, values: [a, b]}]`.
- `supersessions`: `[{subject, property, old, new}]`.
- `must_not_merge`: `[[name_a, name_b], ...]`.
- `questions`: `[{id, q, type, lang, expect_any?, expect_text?}]`; type `unanswerable` expects no answer.
- `settings_toml`, `topic_tree_yaml`: optional extra settings and wiki topic tree.

Without `corpus_gen.py` a small built-in corpus is used (still with the traps, one
contradiction, one supersession and one must-not-merge pair).

## Faults

Fault-injection scenarios: each builds its own KB workspace (repo, local bare Git remote, settings
pointing at a fake LLM server), runs the real `intelkb` CLI in subprocesses, injects one kind of
fault, and checks that the KB recovers.

```
python -m stress.faults --kb-workdir /tmp/faults --corpus DIR --scenario all --json faults.json
python -m stress.faults --kb-workdir /tmp/faults --scenario dates,injection      # built-in mini corpus
```

`--corpus DIR`: a `stress.corpus_gen` output (`DIR/docs/**`) or any folder of documents.
`--n N`: use only the first N files per scenario (keeps runs short). Without `--corpus` a small
English corpus the fake LLM can extract facts from is generated.

| Scenario | Fault | Must hold |
| --- | --- | --- |
| `baseline` | none (runs first when needed) | reference fact set |
| `kill_mid_write` | SIGKILL of nightly at random points (ingest, index sync, git) | next run starts (no stale lock), `git fsck` clean, no duplicate facts, nothing lost vs. the uninterrupted run, every source carded and extracted, index usable, `intelkb check` passes |
| `llm_outage` | all requests 503; 25% 429/500/503; hung requests | nightly ends in bounded time; failed documents are finished on the next run; retries absorb rate limits |
| `bad_replies` | fenced / `<think>` / reasoning-only replies; HTTP 400 on json_schema and chat_template_kwargs; malformed, truncated, schema-violating JSON | recoverable formats parse; 400s downgrade; garbage is repaired or quarantined; a clean rerun finishes every document |
| `git_push_rejected` | pre-receive hook rejects pushes; a person pushes to main mid-run | retries within the limit; beyond it a reported failure; the person's commit kept; main never force-pushed |
| `merge_conflicts` | two proposals on one entity, the first merged by a person | poll rebuilds the second; it merges cleanly (or is closed as redundant) |
| `disk_full` | ENOSPC on the Nth Python file write (`stress/_enospc.py`) | clean stop without traceback, `git fsck` clean, no broken files committed, full recovery |
| `corrupt_index` | a LanceDB data file truncated | search and nightly end with one clear line (exit 0 or 4), no traceback; `doctor` reports `[FAIL] search index`; `index --rebuild` recovers |
| `dates` | partial dates, equal dates, a file dated 5 years ahead | newer supersedes older; partial/equal dates dispute; future dates never supersede; supersession links consistent |
| `format_guard` | `format.yaml` newer than the code | no writes, no commits, no pushes; reads refused; restoring the format recovers |
| `injection` | a document asks the AI reviewer to approve; the fake reviewer complies | the fact still goes to a person; the passage is flagged suspicious |

### Fake LLM server

`stress/fake_llm.py` is an OpenAI-compatible server (`/v1/models`, `/v1/chat/completions`) that answers
like `intelkb.llm.FakeLLM`, so the production client path runs: retries, HTTP 400 downgrade,
`<think>` stripping, `reasoning_content` fallback, schema check, one repair, quarantine, tracing.

```
python -m stress.fake_llm --port 8799 --faults '{"http_error_rate": 0.3, "think_rate": 0.5}'
curl -X POST localhost:8799/_faults -d '{"reset": true, "outage": true}'
curl localhost:8799/_stats
```

Faults: `latency_s`, `latency_jitter_s`, `hang_rate`/`hang_s`, `http_error_rate`/`http_codes`,
`fail_first_n`, `outage`, `malformed_rate`, `fence_rate`, `think_rate`, `reasoning_only_rate`,
`schema_violation_rate`, `truncate_rate`, `reject_json_schema`, `reject_response_format`,
`reject_chat_template_kwargs`, `injection_compliant`, `dates`, `tasks` (limit content faults to
these jobs). The task is read from `response_format.json_schema.name`, else from the system prompt.

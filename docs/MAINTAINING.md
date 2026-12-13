# Maintaining intel-kb inside: handbook for coding agents

For the coding agent that keeps intel-kb running inside the closed network (no internet, no outside
help). Read `CLAUDE.md` first, then this. Work in small steps, prove each one, and stop and write an
outside report when you are stuck (last section).

Contents: 1 Diagnose. 2 Module map. 3 Runbooks. 4 Change safely. 5 Do not change without Nate.
6 Tune with evidence. 7 Add a parser, language, setting, migration. 8 Stop and report out.

---

## 1. Diagnose: which log and command for which symptom

Start every investigation with these three, in order:

```powershell
.\.venv\Scripts\intelkb.exe doctor --all          # what is broken now (FAIL lines first)
.\.venv\Scripts\intelkb.exe watchdog --all        # did nightly/poll/backup succeed lately, disk, server
Get-Content logs\nightly.log -Tail 80             # the last run, ends with "=== exit N"
```

| Symptom | Look here first | Then |
| --- | --- | --- |
| Something failed last night | digest `data\<kb>\repo\digests\<date>.md` ("Failed", "Quarantined files") | `logs\nightly.log` (exit code table in OPERATIONS.md), `logs\intelkb.log` |
| What happened, when, to which item | `data\<kb>\repo\log.md` (`grep "] merge |"`, `] ingest |`, `] check |`) | `git log` in `data\<kb>\repo` |
| A command crashes | its traceback in `logs\<command>.log` | run it by hand in a console to see the full traceback |
| Doctor FAIL | the FAIL line names the part | that part's runbook below |
| Data wrong or inconsistent | `intelkb check --kb <kb>` (errors, then warnings) | `intelkb check --shacl` |
| AI review looks wrong | `intelkb review-audit --kb <kb> --md` | `docs/AI_REVIEW.md`, `intelkb revert --dry-run` |
| Search quality | `intelkb search "<q>" --explain` (lanes, counts, timings) | `intelkb eval eval\questions.yaml --label now` (section 6) |
| Throughput, backlog, quotes failing | `intelkb stats --kb <kb> --days 7` | `data\<kb>\index\runs\*.json` (one per nightly run) |
| Server or agents | `logs\serve.log`, `intelkb audit report --days 1` | `python scripts\probe_mcp.py` |
| Load, faults, regressions | `python -m stress.run --out stress-now --quick` (about 10 min) | `stress-now\report.md` |
| Everything at once, for outside help | `intelkb report-out --since 7d` | section 8 |

Exit codes of `intelkb nightly`: 0 ok, 1 a step failed, 2 not started (lock or model files),
3 data format newer/older, 4 system fault (disk full, permission, damaged index). Details:
[OPERATIONS.md](OPERATIONS.md#nightly-exit-codes).

Where each thing lives on disk:

| What | Where |
| --- | --- |
| Settings | `config\settings.toml` (defaults and comments: `config\settings.example.toml`) |
| KB repo (master copy, Git) | `data\<kb>\repo` |
| Search index (rebuildable) | `data\<kb>\index\gen-*`, pointer `index\CURRENT` |
| Nightly run records | `data\<kb>\index\runs\*.json` |
| Quarantined files / AI replies | `data\<kb>\quarantine.json` / `data\_quarantine\llm-<date>.jsonl` |
| Review waiting for a person | `data\<kb>\review_pending.json`, open merge requests |
| Gaps (searches with no approved answer) | `data\<kb>\gaps.jsonl` |
| Last successes | `data\<kb>\last_success.json` |
| Traces | `data\traces\traces-<date>-<pid>.jsonl` (or Langfuse) |
| Logs | `logs\<command>.log`, `logs\intelkb.log`, `logs\watchdog.json`, `logs\audit\` |

---

## 2. Module map: where to change what

All code is in `intelkb\`. Full list: [ARCHITECTURE.md](ARCHITECTURE.md#components-intelkb-package).

| You want to change | File(s) | Test file to extend |
| --- | --- | --- |
| How a file type is read | `parsers.py` (`parse`, `SUPPORTED`), `hidden.py`, `rtlfix.py` | `test_extraction_parsing.py`, `test_rtl_pdf.py` |
| Parse time limits, crash isolation, file quarantine | `isolate.py` | `test_stress_faults.py`, `test_ops_fixes.py` |
| OCR / images | `ocr.py`, `parsers.py` (`_image`, `_pdf`) | `test_extraction_parsing.py` |
| Very long documents | `longdoc.py` | `test_long_documents.py` |
| Snapshots, anchors, source registry | `sources.py` | `test_core.py` |
| Cards / facts extraction | `cards.py`, `facts.py`, `prompts.py` (bump the prompt version) | `test_core.py`, `test_verifier_fixes.py` |
| AI reply format and repair | `schemas.py`, `llm.py` | `test_routing_review.py`, `test_rate_limits.py` |
| Rate limits, endpoints, model routing | `llm.py`, `routing.py` | `test_rate_limits.py`, `test_routing_review.py` |
| Quote verification | `cite.py`, `textnorm.py` | `test_multilingual.py` |
| Hebrew/Arabic/Persian matching | `textnorm.py` (match keys, prefixes, variants) | `test_multilingual.py` |
| Names, merges, never-merge | `names.py`, `entities.py`, `name_review.py` | `test_names.py`, `test_name_review.py` |
| Review routing, AI reviewer | `review.py`, `curator.py`, `safety.py` | `test_review.py`, `test_safety_undo.py` |
| Nightly order of steps, digest | `pipeline.py` | `test_integration.py`, `test_ops.py` |
| Search ranking, lanes | `search.py`, `index.py`, `rerank.py`, `synonyms.py` | `test_search_extras.py`, `test_multilingual.py` |
| Index storage, generations | `index.py`, `indexgen.py` | `test_index_generations.py` |
| Git push, branches, merge requests | `gitops.py`, `proposals.py` | `test_ops.py`, `test_ops_fixes.py` |
| Locks between nightly, poll, server | `locks.py` | `test_ops.py` |
| MCP tools for agents | `server.py`, `agent_access.py` | `test_agent_tools.py`, `test_mcp_limits.py` |
| Health checks | `doctor.py`, `checks.py`, `watchdog.py` | `test_ops.py`, `test_governance.py` |
| Settings and profiles | `config.py`, `settings_check.py`, `config\settings.example.toml`, `docs\OPTIONS.md` | `test_profiles.py`, `test_agent_tools.py` |
| Data format | `migrations\` | `test_migrations.py` |
| Eval, audit, stats | `evaluate.py`, `stats.py` | `test_eval.py` |
| Outside report, update check | `reportout.py`, `updatecheck.py` | `test_report_out.py` |
| Command line | `cli.py` | the test of the feature |

---

## 3. Runbooks for likely problems on real data

Each: notice, find the cause, fix, prove. Write what you did in `checklist-results.md` or an
incident note (`docs/INCIDENTS.md`, last section).

### 3.1 A parser fails on a file type
- Notice: digest "Quarantined files"; `quarantine.json`; `intelkb report-out` shows the type count.
- Reproduce on one file, in a console: `intelkb ingest <file> --no-push --kb <scratch-kb>` (use a
  scratch KB, never the real one, for experiments). The traceback names the parser.
- Fix in `parsers.py` (a fallback, not a silent skip: on failure fall back to MarkItDown or
  plain text and add a `warnings` line, as the Excel walker does). Add a test with a small file
  that you build in the test (python-docx, openpyxl), never a real document.
- Retry: delete the file's entry from `quarantine.json`, run the nightly or `ingest` again.

### 3.2 Scans and OCR
- Pages with less than `[ocr] min_chars_per_page` text go to OCR. Check `doctor` "OCR API".
- OCR text in Hebrew/Arabic out of order: `[parsers] rtl_fix` (`auto`, `force`, `off`); test in
  `test_rtl_pdf.py`.
- OCR service slow: it counts against `[ingest] parse_timeout_s`; raise it for scans, not globally lower.

### 3.3 Nightly is slow or does not finish in the window
- `intelkb stats --days 7`: documents per hour, LLM calls per document. `runs\*.json`: minutes, `stopped_early`.
- Usual causes and knobs: too many LLM calls (`[limits] llm_calls_per_night`, `[review] self_consistency_k`,
  `[search] translate_query`), rate limits (3.7), long documents (`[ingest] max_fact_calls_per_doc_per_night`),
  CPU (`[limits] cpu_threads`), the window (`[schedule] window`).
- Measure with traces (`data\traces\` or Langfuse): which job takes the time. Change one knob, measure the next night.

### 3.4 The index grows or gets slow
- `intelkb index --status`, `doctor`: generation size, table versions, pending deletes.
- Versions pile up: check `[index] keep_versions_hours`; old generations waiting: `index\pending_delete.json`
  (a process still reads them; restart the server).
- A rebuild needs twice the index disk. Rebuild: stop the server, `intelkb index --kb <kb> --rebuild`, start.
- Slow search: `intelkb search "<q>" --explain` shows the slow lane. `[search] proofs`, `rerank`,
  `multi_query` cost time; turn one off only after eval shows no loss (section 6).

### 3.5 Bad search results in Hebrew or Arabic
- `intelkb search "<q>" --explain`: which lane found what. Compare `match_key` of the query and of the passage:
  `python -c "from intelkb.textnorm import match_key, lex_tokens; print(match_key('...'), lex_tokens('...'))"`.
- Typical fixes: a missing prefix or letter rule in `textnorm.py` (add a case to `test_multilingual.py`
  first), a glossary synonym in the KB's `SCHEMA.md`, `[search] translate_to`.
- Prove with `intelkb eval` before and after; Hebrew questions must not drop.

### 3.6 Wrong merges of names
- `intelkb names merges` lists merges; `intelkb names unmerge <MERGE_ID>` undoes one;
  `intelkb names never-merge A B` stops it coming back.
- Many wrong merges: measure with `intelkb names eval pairs.csv`; adjust `[names]` weights or
  `entities\_translit.yaml` in the KB repo (merge request). See [NAMES.md](NAMES.md).

### 3.7 AI reply errors, quarantined replies, rate limits
- Replies that fail the schema twice go to `data\_quarantine\llm-<date>.jsonl` (counted in the digest
  and in `report-out`). Many for one job: the model is too small for it. Route that job to a stronger
  endpoint (`[llm.jobs]`, [MODELS.md](MODELS.md)) or simplify its schema in `schemas.py` (with a test).
- HTTP 429 in `logs\intelkb.log`: lower `[llm] max_calls_per_second` or set `max_concurrent`;
  `intelkb models` shows the limits.
- Timeouts: check the endpoint with `doctor`; do not raise retries without limit.

### 3.8 Git server errors
- `doctor` "git remote"; `git -C data\<kb>\repo push --dry-run origin main` by hand.
- 401/403: the bot token (`intelkb secret check INTELKB_GIT_TOKEN`), expired or lost rights.
- Rejected push: someone pushed to main; the bot rebases and retries by itself. If a rebase
  conflicts it is logged; never force-push `main` (ask Nate).
- LFS errors: `data\<kb>\lfs_state.json` says why; originals stay local meanwhile.

### 3.9 Disk full
- Nightly exit 4, watchdog disk row. Free space: old releases (`release.ps1 -Action Prune`),
  old backups (ask Nate before deleting), index versions (they drop after a sync), `data\traces\`
  (older than `local_keep_days`), rotated logs.
- Never delete `data\<kb>\originals\` or the KB repo: they are not rebuildable.

### 3.10 Review backlog
- `intelkb stats` "review_backlog"; the digest. Not a code problem: tell Nate. The routine is
  [REVIEWER_ROUTINE.md](REVIEWER_ROUTINE.md). Leaving shadow mode for a kind is Nate's decision,
  only when `review-audit` passes the exit rule.

### 3.11 Eval quality drops
- `intelkb eval eval\questions.yaml --label now --compare eval\results\<earlier>\results.json`.
- Find what changed between the two runs: code (`git log`), settings (`report-out` settings section),
  models, data (new sources). Revert the one change and measure again.

### 3.12 Memory
- `[limits] max_ram_gb` pauses new work; `[ingest] parse_max_mb` stops a parser process.
- Task Manager or `Get-Process python | Sort WS`. The embedding model and HHEM stay loaded in the
  server; parser workers (`[ingest] parse_reuse_worker`) hold memory too.

---

## 4. Make a change safely

1. **One problem, one small change.** Never mix a fix with clean-up.
2. **Branch.** In the code repo: `git switch -c fix/<short-name> inside/main` (see [UPDATING.md](UPDATING.md)).
3. **Test first.** Write a test that fails because of the bug (in the test file from section 2).
   Build test data inside the test; never copy real documents, names or hosts into tests.
4. **Fix**, then run the test, then the pre-merge check:
   ```powershell
   powershell -ExecutionPolicy Bypass -File scripts\check_change.ps1
   ```
   It runs the whole test suite and the other checks a change must pass. All green before you merge.
   (Until it exists on this PC: `.\.venv\Scripts\python.exe -m pytest -q`.)
5. **Merge** into `inside/main`, deploy, run `intelkb doctor --all`, watch the next nightly.
6. **Record** it: commit message says symptom, cause, fix; a line in `checklist-results.md`.

Never:
- weaken, skip or delete a test or a check to make it pass; fix the code or ask Nate;
- disable safety: the hidden-instruction guard (`safety.py`), hidden-text stripping (`hidden.py`),
  quote verification (`cite.py`), the meaning check, review routing, the format guard, the write lock;
- write secrets, document text, real names or host names into code, tests, commits or logs;
- force-push, rewrite history, delete data, change scheduled tasks or the service without Nate.

---

## 5. Do not change without Nate

- Anything decided in [DECISIONS.md](DECISIONS.md): defaults, presets, what goes to a person,
  what is on by default. Propose, do not change.
- The data format (files and fields in the KB repo, [DATA_FORMAT.md](DATA_FORMAT.md)). If a change
  needs it, write a migration (7.4) and still ask first.
- The review policy and anything that lets the AI approve more.
- The Git server's settings, tokens, scheduled tasks, the Windows service.
- Dependencies (`requirements.txt`): a new package means a new bundle from outside.

---

## 6. Tune with evidence

Every tuning change: measure before, change one thing, measure after, keep it only if it helps.

```powershell
intelkb eval eval\questions.yaml --label before                      # baseline (results in eval\results\)
# change ONE setting or one piece of code
intelkb eval eval\questions.yaml --label after --compare eval\results\<date>-before\results.json
```

`--compare` prints the paired difference with a confidence interval: keep a change only if hit@10
or MRR rises and no question type drops clearly. Retrieval settings that re-index (chunking,
embeddings, doc context, sparse lane) build a new generation: `intelkb index --rollback` undoes it.

Other measurements: `intelkb review-audit --md` (AI reviewer vs people), `intelkb stats`
(throughput), `intelkb agent-eval` (agents), `python -m stress.run --out stress-now --quick`
(regressions under faults and load), the benchmark in `bench\` (whole systems; [../bench/README.md](../bench/README.md)).

---

## 7. How to add things

### 7.1 A parser for a new file type
1. Add the extension to `SUPPORTED` in `parsers.py` and a branch in `parse()` that returns
   `Parsed(segments, "<parser-name>", ...)` with one `Segment` per heading, slide, sheet or page and a
   `locator` (`{"page": n}`, `{"section": ...}`) so citations point at the right place.
2. Run hidden-text stripping on the result (it runs on every parser's output in `isolate.py`; keep it so).
3. Test: build a small file in the test, parse it, check segments and locators; check it in a child
   process too (`isolate.parse_file`).
4. A new package is a new dependency: ask Nate (section 5).

### 7.2 A language
1. `textnorm.py`: the letters to unify, marks to drop, prefixes (`variants`), digits.
2. `longdoc.py`: its sentence end marks. `rtlfix.py` if it is written right to left.
3. `[search] translate_to` and the glossary. Tests in `test_multilingual.py` (keys, quote verify, search).
4. Prove with eval questions in that language.

### 7.3 A setting
1. Read it with `s.get("section.key", default)` where it is used; the default must equal the example file.
2. Add it to `config\settings.example.toml` with the alternatives in a comment, and to `docs\OPTIONS.md`
   (a test fails otherwise). Off or unchanged behaviour by default unless Nate decided otherwise.
3. If doctor should show it, add a row in `doctor.py`.

### 7.4 A migration (data format change)
Follow [DATA_FORMAT.md](DATA_FORMAT.md#adding-a-migration-for-whoever-changes-the-format): a new
`intelkb\migrations\mNNNN_<name>.py` with `TO`, `SUMMARY`, `apply(kb, dry_run)` (idempotent),
a test in `test_migrations.py`, and the format history in DATA_FORMAT.md. `intelkb migrate` runs it
as a merge request, never on `main`.

---

## 8. When to stop and report out

Stop and ask for outside help when:
- the same failure comes back after two honest fix attempts;
- the fix would need a decision from section 5, a new package, or a new model;
- a check or test can only pass by weakening it;
- data may be lost or wrong and you do not know how far it goes.

Then:

```powershell
.\.venv\Scripts\intelkb.exe report-out --since 7d --out reports
#   options: --kb <name> (one KB), --since 48h | 7d | 2026-12-01, --no-doctor (skip server checks),
#            --results <folder> (a stress or self-test results folder)
```

It writes `reports\report-out-<date>.md` and `.json`: versions (code commit, data format, Python,
key packages, models manifest), settings that differ from the defaults (secrets, hosts, paths and
names masked), doctor rows, recent errors and tracebacks (types, scrubbed messages, the intelkb
file and line), counts (documents, facts, review queue, quarantine), nightly timings, eval and audit
numbers, failing checks, stress and self-test results.

How it stays clean (`intelkb\reportout.py`): only known fields are read; every message goes through
a scrubber that masks e-mails, URLs, hosts, IPs, paths, file names, quoted text, non-Latin script,
long numbers and every word that is not in intelkb's own vocabulary; known values (secrets, settings
values, KB names, user and computer name) are replaced; mostly-unknown text becomes `<text, N words>`.
Common English words can remain; a reader still sees no document sentence, name or host. **Read the
report before it leaves**: if anything looks like content, delete that line. Add a short plain text:
what you tried, what you expected, what happened. Nate photographs or retypes it.

If the scrubber masks something it should keep (a code word), or keeps something it should mask, fix
`reportout.py` with a test in `tests\test_report_out.py` that plants the case.

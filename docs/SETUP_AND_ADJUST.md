# Setup and adjust

For Nate. What to do once after install, what you can change later, what is on that you should
confirm, and what only the Windows PC inside can prove. Every group A3-J is decided and built
(log: [DECISIONS.md](DECISIONS.md)). Settings: `config\settings.toml`; every key in
[OPTIONS.md](OPTIONS.md). "Step" = a step in [INSIDE_CHECKLIST.md](INSIDE_CHECKLIST.md).

---

## Part 1: Set up once inside

Do these in order. Most are a file or a setting; nothing here needs code.

| # | Do | How | Step |
| --- | --- | --- | --- |
| 0 | Get it in | Two ways, both through Git ([INSTALL.md](../INSTALL.md) 1b). **A, bundle repo:** outside `scripts\bundle_to_git.ps1` after a build with `RESULT: PASS`; inside clone the bundle repo, then `bundle_from_git.ps1 -Target C:\intel-kb-offline` (checks every SHA-256, unpacks code and `offline\`). **B, inside mirrors:** outside commit `bundle-pins\` with the code; inside clone the code and give `install.ps1` the mirrors: `-PipIndexUrl`, `-HfEndpoint` or `-ModelMirror`, `-ToolsMirror`. Whatever B cannot fetch is listed with what to bring (from A) | A4d-A5, B1-B1b |
| 1 | Install and self-test | `install.ps1 -CheckOnly`, then `install.ps1` (way B: with the mirror options); pytest; `doctor`; `windows_selftest.py` | B1-B6 |
| 2 | Models: endpoints | `[llm] base_url`, `model`; more models as `[[llm.endpoints]]` (name, URL, model, key variable, context size) | C, D1-D2 |
| 2b | Models: rate limits and the second key | `[llm] max_calls_per_second = 15` (GLM; confirm the real limit). Your second key for smaller models: uncomment the `small` block under `[llm]` in the example (its own `api_key_env = "INTELKB_SMALL_KEY"` and its higher `max_calls_per_second`), `setx INTELKB_SMALL_KEY "..."` (or `intelkb secret set INTELKB_SMALL_KEY`), then the `[llm.jobs]` lines that send cheap jobs to `api:small`. Check: `intelkb models` shows both limits; `doctor` | C, D1 |
| 3 | Models: tier | run the extraction test on the models inside, then set `[llm] tier` (likely `medium`: one tier below GLM 5.3 Flash). Optional: `[llm.jobs]` per job; `[agent_jobs] enabled = true` if GLM is for agents only. Check: `intelkb models`, `doctor`. See [MODELS.md](MODELS.md) | H3 |
| 4 | Secrets | env vars (`setx NAME "value"`) or Windows Credential Manager: `[secrets] store = "keyring_then_env"`, then `intelkb secret set INTELKB_LLM_KEY` (also `INTELKB_GIT_TOKEN`, `INTELKB_MCP_TOKEN`, `INTELKB_CONFLUENCE_TOKEN`, `INTELKB_RAG_TOKEN`, Langfuse keys). Never in files | C, G8 |
| 5 | Git server | one empty repo per KB; `[[kb]] git_remote`, `web_file_url`; `[git] provider`, `api_url`, `project`; bot token; bot may push to `main`, people may not; test LFS | C, D8-D11 |
| 6 | Other services | OCR, vision, Confluence REST, Confluence RAG, Langfuse (each optional) | C, D4-D7, D10 |
| 7 | Citation format and language | item types and note templates from your citation skill (`[citations]`); keep `both` languages for a few weeks, then choose | D2.1-D2.4 |
| 8 | First small run | 3-5 documents, merge the first merge request | E1-E2, F1-F9 |
| 9 | Competency questions | `intelkb questions-draft --kb <name>`: the AI drafts, a merge request arrives; edit or delete, then **merge = approve** (`--seed "..."` adds your own) | H, `DISCOVERY_TASK.md` |
| 10 | Ontology | `intelkb discover --kb <name>` (one approved question at a time), review, merge; `intelkb ontology-test` | H, [ONTOLOGY_GUIDE.md](ONTOLOGY_GUIDE.md) |
| 11 | Local vocabulary | `ontology/vocab/local.ttl` in the KB repo: your item types, unit kinds, codes, each under a standard parent. The AI proposes during discovery; you approve by merge | H |
| 12 | Glossary | `SCHEMA.md` glossary (`- **TERM**: meaning (aliases: a, b)`) feeds search synonyms; optional `[search] synonyms_file` | H2.10 |
| 13 | Tradecraft files | copy from `kb-template/tradecraft/` into the KB repo's `tradecraft/` only the files you change, via merge request: `grading.yaml` (your grading criteria, scheme), `time.yaml` (time words; `review_after_days`, 0 = nothing expires), `review.yaml` (owners), `probability.yaml` (PHIA, ICD 203 or yours), `corroboration.yaml`. Check: `intelkb check`, `doctor`. See [TRADECRAFT.md](TRADECRAFT.md) | (new) |
| 14 | Names | optional alias tables (`[names] alias_tables`, CSV/TSV `group,name,lang`): your own table, and any imported list from `offline\alias_lists\` you want (see `manifest.json`; imported lists only suggest unless `trusted = true`). Letter rules `entities/_translit.yaml`, common names `[names] common_names`; tune with 200-400 reviewed pairs: `intelkb names eval pairs.csv` (and `--ai` to see how the AI does). Name pairs: the AI decides in shadow; record your calls (`intelkb names pending`, `names decide`). See [NAMES.md](NAMES.md) | (new) |
| 15 | Claim checker | label 300-500 pairs, `intelkb calibrate-meaning pairs.csv`, set `[meaning] threshold` | H3.5 |
| 16 | Search choices | embedding model, re-ranker, sparse lane, translation: measure, keep what helps | H2 |
| 17 | Eval question plan | about 60 questions in `eval/questions.yaml` by type (`[eval] plan`); `intelkb eval`. For the friend comparison: `bench.yaml` `plan: comparison` (150-250), `bench check`, then **`bench freeze`** (30% held out; run `--set heldout` once at the end). See `bench/README.md` | H |
| 18 | Review routine | give reviewers [REVIEWER_ROUTINE.md](REVIEWER_ROUTINE.md); they use `intelkb review-session --reviewer <name>`; stay in shadow 2-3 weeks, then `intelkb review-audit --md` | F6b, I8 |
| 19 | Server and tokens | server token (G0), firewall, probe; per-agent tokens optional (open until you issue one) | G0-G7 |
| 20 | Scheduling and backups | `register_tasks.ps1`; backup; monthly restore drill | I1-I8 |
| 21 | Service and watchdog | optional, ask first: `service.ps1 -Action Install` (admin), then `[service] mode = "winsw"` and `register_tasks.ps1 -NoServerTask`; secrets then via Credential Manager **as the service account**. Watchdog: add `[[watchdog.canary]]` questions, `register_tasks.ps1 -Watchdog` | I9-I10 |
| 22 | Signing key | outside: `build_offline.ps1 -MinisignKey <secret key>`; inside: put the public key in `config\bundle-signing.pub` (from a trusted place, never from the bundle). From then on unsigned bundles are refused. Optional side-by-side releases: `release.ps1 -Action Init` | A4c, B4 |
| 23 | Labels, retention | optional: `[[access.label_rules]]` by folder; filtering stays off (`access.enforce = false`); retention off | (new) |
| 25 | Existing AI-built KBs | optional: for each KB folder you built earlier, `intelkb import-kb "<folder>" --name <label>` (first run = report only), read `data\<kb>\import_kb\<label>\report.md`, map front-matter keys (`[import_kb] front_matter`), run again = merge request; merge = searchable as **unverified**. Seeds with `--seeds all`. Rebuild from raw first, so references resolve. See [IMPORT_KB.md](IMPORT_KB.md) | H4 |
| 23b | Updates and inside fixes | one-time: branches `outside/main` and `inside/main` in the code repo; before each update `intelkb version --check-update <new code>`; procedure in [UPDATING.md](UPDATING.md). The coding agent inside follows [MAINTAINING.md](MAINTAINING.md) and sends `intelkb report-out` when stuck | (new) |
| 26 | Change gate and CI | coding agents run `scripts\check_change.ps1` before every merge (never merge on FAIL). Optional: a runner on the KB PC and the pipeline file from `ci\` for your Git server, so every merge request and every night is checked automatically. After the pilot: `check_change.ps1 -SaveBaseline -Reason "..."` turns on the eval gate. See [CI_INSIDE.md](CI_INSIDE.md) | B7, H4 |

---

## Part 2: What you can adjust later

Default first, then alternatives. More keys: [OPTIONS.md](OPTIONS.md).

### Core (first session)

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[kb_profile] name` | `pilot` | `full`, `custom` | after the first weeks: concepts, comparisons, findings, working wiki |
| `[review] preset` | `shadow` | `balanced`, `strict`, `ai_first`; per kind in `[review.kinds]` | a kind passes the shadow-exit rule (E3) |
| `[language] output` | `he` (`both` in pilot) | `en`, `mixed`, `both` | after comparing cards and pages |
| `[citations] style` | `footnote` | `endnote` | your citation skill says so |
| `[sources] keep_originals` | `both` | `local`, `git_lfs`, `none` | no LFS, or originals must not leave the PC |
| `[facts] change_handling` | `supersede_if_newer` | `dispute` | every changed value should go to a person |
| `[embeddings] local_model` | `bge-m3` | Qwen3-Embedding, MiniLM | H2 shows another wins |
| `[search] multi_query` | 3 (1 in pilot) | 0-5 | 0 saves calls per search |
| `[limits]` | 2 threads, 3 GB, 2,000 calls/night | any | the PC is busier or quieter |
| `[schedule] window` | `01:00-06:00` | any | other quiet hours |

### Models (M1-M3)

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[llm] tier` | `""` (off) | `tiny`, `small`, `medium`, `glm-flash` | after the extraction test (H3) |
| `[[llm.endpoints]]` | none | more endpoints | small and big models side by side |
| `[llm.jobs]` | every job on `api:main` | chains of `api:<name>`, `agents`, `off` | cheap jobs (query_translate, card_question_check, grade_source, fact_decision, review_sample, name_decision) to the small key, a job off |
| `[llm] max_calls_per_second` | 15 (GLM) | 0 = no limit; per `[[llm.endpoints]]` block too | the API owner gives another limit; HTTP 429 replies in the log |
| `[llm] max_concurrent` | 0 (no limit) | 4-16; per block too | the API also limits requests in flight |
| `[llm] rate_limit_retries` / `max_retry_after_s` | 5 / 60 | any | the API asks for longer waits |
| `[agent_jobs] enabled` | `false` | `true` | GLM 5.3 Flash only reachable by agents |

### A. Search in Hebrew first (and J1, J4, J6)

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[search] rerank` | `off` | `deep`, `always` | eval `fused+rerank` wins and search stays under ~5 s |
| `[search] rerank_min_score` | 0.2 | 0-1 | set from labelled questions |
| `[search] doc_context` | `card` | `off` | (re-indexes) only to compare |
| `[search] translate_query` | `true` | `false` | eval `fused-no-translate` shows no gain; saves one call per search |
| `[search] translate_to` | he, ar, fa, en | any subset | your documents' languages |
| `[search] sparse_lane` (J1) | `false` | `true` | `doctor` says "sparse head loaded" and eval shows a gain (rebuilds index) |
| `[ingest] chunk_split` (J4) | `sentence` | `chars` | only to compare (re-indexes) |
| `[search] synonyms` (J6) | `true` | `false`; `synonyms_file` | glossary expansion is noise |

### B. Names across scripts

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[names] engine` | `probabilistic` | `fuzzy` | Latin-only KB |
| `[names] match_bits` / `review_bits` | 10 / 3 | 8-16 / 0-6 | `names eval` shows wrong merges (raise) or missed pairs (lower review_bits) |
| `[names] llm_check` | `suggest` | `off`, `merge` | `off` saves calls; `merge` not recommended (use `ai_merge = "earned"`) |
| `[names] ai_merge` | `shadow` | `earned`, `never`; per kind | `earned`: `names eval` / `review-audit` show the AI's name calls pass (the AI merges only kinds that passed, undoable) |
| `[names] wrong_merge_weight` / `earn_max_weighted_error` | 5 / 0.05 | any | wrong merges should count more or less |
| `[names] ai_duplicates_per_night` | 20 | 0-200 | 0 saves calls |
| `[names] alias_tables` | `[]` (off) | your tables; imported lists `{ path = "../offline/alias_lists/<list>.tsv", trusted = false }` | you want the standard lists (Wikidata, GeoNames, ISO); `trusted = true` only for lists you checked |
| `[names] common_names` | `[]` | name words | local common names the built-in list misses |

### C. Ontology method

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[ontology] discovery` | `questions` | `whole` | you want the old one-shot proposal |
| `[ontology] max_questions` | 40 | 15-60 | narrow or wide KB |
| `[ontology] max_classes` / `max_properties` | 25 / 40 | any | bigger model copes with more |
| `[ontology] min_docs` | 3 | 1-5 | small sample (lower) |
| `[ontology] unknown_relations` | `queue` | `flag` | keep unknown relations as flagged candidates |
| `[ontology] canonicalize_llm` | `false` | `true` | many relations queued that an approved property covers |
| Files | `competency_questions.yaml`, `vocab/local.ttl`, `core.ttl` | edit by merge request | new questions or terms |

### D. Fact decision and cards

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[facts] decision` (D4) | `llm` | `rules` | LLM budget tight |
| `[cards] verify_questions` (D5) | `quote` | `llm`, `none` | `llm`: strictest; `none`: old behaviour |
| `[cards] link_entities` | `true` | `false` | very large KB, slow |

### E. Review trust

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[review] self_consistency_k` (E2) | 3 | 1-5 | budget tight (1); `glm-flash` tier sets 1 |
| `[review] min_score` | `auto` | a number | you want one fixed threshold |
| `[eval] leave_shadow_*` (E3) | AC1 0.8, 2 periods of 14 days, 300 rejected | any | stricter or looser exit rule |
| `[review] audit_new_sources`, `audit_min_per_week`, `audit_borderline_margin`, `auto_fallback` | on, 10, 0.1, on | off / 0 | fewer audits once trust is proven |
| `[review] show_ai_verdict` (E5) | `after_first_call` | `always` | (more automation bias) |
| `[review_screen] batch_size` / `minutes` | 12 / 15 | any | longer sessions |
| `[review] ai_scope` (E6) | `additive` | `any` | long safe record |
| `[review] second_reviewer` (E7) | `false` | `true` | a model of another family exists |
| E4 planted errors | none in your batches | (stress tests plant their own) | |

### F. Tradecraft

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[tradecraft] enabled` | `true` | `false` | none of it wanted |
| `grading`, `ai_grading` | `true`, `true` | `false` | grade by hand only |
| `corroboration`, `downgrade_on_circular` | `true`, `true` | `false` | old "any two sources" rule, or flag only |
| `time_qualifiers` | `true` | `false` | time words should not hold back supersession |
| `prompt_rules`, `lint_findings` | `true`, `true` | `false` | prompts too long for a small model; warnings are noise |
| `vocabulary` | `""` (PHIA) | `icd203`, own | your organisation's scale |
| `lapse_review_by` | `true` (inert until `review_after_days` set) | `false` | list only |
| `ach_ai`, `ach_mcp_tool` | `false` | `true` | AI drafts ACH cells; agents build ACH tables |
| Files `tradecraft/*.yaml` | standard | edit by merge request | your criteria, time words, owners, periods |

### G. Agent tools (and J3, J5, J7)

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[server] response_format` | `detailed` | `concise` | agents waste context |
| `[server] tool_names` | `classic` | `new`, `both` | `agent-eval` shows new names work as well |
| `[search] proofs` (J3) | `true` | `false` | very large KB, slow search |
| `[server] pointer_tokens_env` / `default_scope` (J5) | off / `full` | env var name / `pointers` | some callers should see no text |
| `[agent_eval] judge` | `none` | `llm`, `external` | you want correctness graded |

### H. Measurement

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| `[eval] plan` | ~60 by type | any counts | a smaller first set |
| `bench.yaml plan` | `comparison` (150-250) | `pilot`, table, `none` | quick first round |
| `bench.yaml heldout_share` | 0.3 | 0-0.5 | |
| `bench.yaml repeats` | 1 | 3-5 | measure run-to-run variation |
| `bench.yaml full_context_baseline` (H4) | `auto` | `on`, `off` | save time |
| `bench.yaml judge` | `rules` | `llm:<endpoint>`, `agent` (Claude-led with GLM 5.3 Flash) | real comparison; check against people first |

### I. Governance (open by default)

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| Agent tokens | none (open) | `intelkb agent-token add` | you want to know who did what |
| `[agents] anonymous_scopes` | read, propose | `["read"]`, `[]` | callers without a token should only read |
| `[audit] enabled` / `include_args` | on / `false` | | query text needed in the audit |
| `[access] enforce` | `false` | `true` | content must be filtered by clearance |
| `[retention] enabled` | `false` | `true` | sources should expire |
| `[reports] mark_needs_recheck` | `false` | `true` | a report should flag the fact at once |
| `[secrets] store` | `env` | `keyring`, `keyring_then_env` | service account, or no env vars |
| `[service] mode` | `task` | `winsw` | server as a Windows service |
| `config\bundle-signing.pub` | absent (not enforced) | present | enforce signed bundles |

### J. CorpusService lessons

| Knob | Default | Alternatives | Change when |
| --- | --- | --- | --- |
| J2 index generations | always on, no switch | `intelkb index --rollback` | a new index is worse |
| `[index] keep_versions_hours` | 24 | 0 = keep all | disk |
| J7 `search --explain`, unknown-key warnings | always | | |

---

## Part 3: On by default, confirmed by Nate (Dec 6, 2026)

You said optional = off. These are on because they are core; you confirmed all of them on Dec 6, 2026. They stay on; each row still shows the line that turns it off.

| Item | Cost or effect | Turn off |
| --- | --- | --- |
| D4 fact decision | one short model call per new fact that meets an existing fact with the same property; labels the merge request | `[facts] decision = "rules"` |
| C/D5 card question check | no extra call; drops card questions whose answering words are not in the document | `[cards] verify_questions = "none"` |
| H4 long-context baseline | the comparison also runs "whole data in the prompt" when it fits: big prompts, longer runs | `bench.yaml`: `full_context_baseline: off` |
| Parser worker pool | keeps a few parser processes alive (pool = `cpu_threads`); about 0.7 s faster per file, more memory held | `[ingest] parse_reuse_worker = false` |
| A5 query translation | one short model call per new search (cached) | `[search] translate_query = false` |
| F1 AI grading | up to 20 model calls a night; one grading merge request to check | `[tradecraft] ai_grading = false` |
| F tradecraft | "verified" needs 2 independent originators (some facts drop to `single_source`); soft dates never supersede; longer prompts; wording warnings | `[tradecraft] enabled = false` (or each switch) |
| E2 review samples | 3 AI review calls per item, also in shadow | `[review] self_consistency_k = 1` |
| AI name decisions (shadow) | 3 model calls per new name pair that goes to a person, and up to 20 possible duplicates a night; nothing changes | `[names] ai_merge = "never"` (or `ai_duplicates_per_night = 0`) |
| LLM rate limit 15/s | the main endpoint never sends more than 15 calls a second (all workers together); 429 replies wait and retry | `[llm] max_calls_per_second = 0` |
| E3/E5/E6 review defaults | extra audits (new sources, borderline, 10 a week), auto fallback to shadow, AI verdict hidden in merge requests, AI approves only additive facts. No cost in shadow | `[review] audit_new_sources = false`, `audit_min_per_week = 0`, `audit_borderline_margin = 0`, `auto_fallback = false`, `show_ai_verdict = "always"`, `ai_scope = "any"` |
| J3 proofs | hashes on every hit; slower search on a very large KB | `[search] proofs = false` |
| Confluence retries | up to 4 retries, waits up to 60 s each; slower failure on a dead server | `[confluence] retries = 0` |
| J2 index generations | twice the index disk during a rebuild | no switch (rollback: `intelkb index --rollback`) |
| Name check advice (`llm_check`) | one short "same entity?" model call per name pair the AI did not already decide; advice shown to the person, never merges | `[names] llm_check = "off"` |
| Card entity links | no model call; card entities get the id of the KB entity they name (exact or near-exact match), so a wrong near match can link | `[cards] link_entities = false` |
| A4 document context | no model call; the card's first sentences and main names go before every passage for embedding and keyword search (shown text unchanged); bigger index, a change re-indexes | `[search] doc_context = "off"` |
| Synonyms | glossary synonyms and acronym expansions add up to 4 keyword queries per search; slightly slower search | `[search] synonyms = false` |
| J4 sentence chunking | passages end at paragraph or sentence boundaries, never across a page; changing it re-indexes | `[ingest] chunk_split = "chars"` |
| Question-led ontology discovery | `intelkb discover` models one approved question at a time (whole-sample proposal while none is approved) | `[ontology] discovery = "whole"` |
| Unknown relations queued | a relation that fits no approved property is not kept as a fact; it waits in `ontology/candidate_properties.yaml` for a person | `[ontology] unknown_relations = "flag"` |
| Audit log | one hash-chained line per MCP tool call and auth failure in `logs\audit` (hashes, no argument text); small disk use | `[audit] enabled = false` |
| Wrong-fact reports | agents can call `report_wrong_fact`; reports wait for a person (`intelkb reports`), nothing changes on its own | `[reports] enabled = false` |

---

## Part 4: Must be tested on the Windows PC inside

The Linux tests use fakes for these. Record results in `checklist-results.md`.

| What | Why only inside | How | Step |
| --- | --- | --- | --- |
| Re-ranker ONNX | model not run in the cloud | `doctor` re-ranker line; eval `fused,fused+rerank`; time `search --deep` | H2.6-H2.7 |
| Sparse head file | the BGE-M3 export could not be checked in the build cloud | `[search] sparse_lane = true`, `doctor` must say "sparse head loaded" | H2.8 |
| PowerShell scripts: `release.ps1`, `service.ps1`, signed install | need Windows, admin, minisign, WinSW | signed bundle + `install.ps1 -RequireSignature`; `release.ps1 Init/Install/Rollback`; `service.ps1 Install/Status` (ask first) | A4c, B4, I10 |
| Credential Manager under the service account | per Windows account | `intelkb secret check` as the service account (`runas`) | G8 |
| Index generations and file locks | Windows keeps files open | `intelkb index --rebuild` while `intelkb serve` runs; search keeps working; old generation listed in `pending_delete.json`, deleted later | (new; see Known gaps) |
| Rate limits and the second key | real 15/s limit and 429 replies need the real API | run a nightly with several workers; the log shows no failed calls with HTTP 429; `intelkb models` lists both endpoints with their limits | C, D1 |
| Alias lists download | the build cloud had no internet: the real Wikidata and GeoNames download has not run | `build_offline.ps1` step 7b; check `offline\alias_lists\manifest.json` row counts and spot-check a few names | A |
| Word files have no page numbers | `.docx` has no fixed pages | Word passages cite the section, not a page; check notes in `export-docx` look right | D2.3 |

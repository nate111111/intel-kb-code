# Session handover: intel-kb-offline

*Updated 2026-12-06. Read this first if you are an assistant continuing this work in a new session. It replaces the chat history.*

## 1. What this is

A knowledge base that T3's research agents search, cite and extend, running entirely inside Nate's closed network on one Windows PC. AI builds and maintains it; people decide what counts as true, helped by an AI reviewer that starts in shadow mode. Part of the "Nate ai / intel" project (agent-led intelligence research on internal material).

- The design in one read: `docs/BRIEF.md` (also `BRIEF.html`, `BRIEF.pdf`). All docs: `docs/README.md`.
- Repo: `github.com/nate111111/intel-kb-offline` (private). Work since the first commit is on branch `windows-and-review`.
- Claude.ai project "Nate ai / intel": `claude/intel-kb-session-handover.md`, `claude/inside-checklist.md`, `claude/research-findings.md`, `claude/karpathy-llm-wiki-comparison.md`.
- **Decision log (all decisions so far, why, status): `docs/DECISIONS.md`.**
- **Setup and adjust guide for Nate: `docs/SETUP_AND_ADJUST.md`** (set up once inside, what can be changed, on-by-default items (confirmed by Nate Dec 6), what must be tested on Windows).
- Proposals A3-J, explained, all decided and built: `docs/research/DECISIONS_PENDING.md` (offline copy of the decisions doc https://claude.ai/artifact/M5EGxgwqKSQh5LuRDk1hpK).
- Research: `docs/research/` (10 reports, `RESEARCH.md` summary, Karpathy comparison, CorpusService review).
- GitHub: draft pull request #1 from `windows-and-review` (not merged to `main`).

## 2. Decisions and why

Key decisions below; the full log with alternatives and status is `docs/DECISIONS.md`.

| Decision | Why |
| --- | --- |
| Plain-file KB in Git (markdown + YAML) as master copy; index rebuildable | review via merge requests, history, rollback, no lock-in |
| Layers: sources (+ originals) and cards → candidates → approved facts (one file per entity) → approved wiki from approved facts only; optional AI-owned working wiki | Nate wanted a verified, deduplicated layer and a sourced wiki; the working wiki adds Karpathy-style coverage without weakening trust |
| `SCHEMA.md` per KB, read by every AI job, changed only by people | Karpathy's "schema" layer; Nate approved |
| Traceability answer → fact → quote → passage → source → original file; `cite`, `verify_answer` | agents must quote correctly; humans must verify easily |
| Claim-level citations (not every sentence), shown as footnotes | Nate found "every sentence cited" too strict |
| Review policy with presets; **shadow is the default** (AI advises, people decide), kinds switched to AI one by one when `review-audit` shows agreement | Nate wants less review time but proof before trusting the AI |
| The bot pushes approved changes straight to `main`; people merge merge requests | Nate: "whatever is simpler" |
| Supersession by document date instead of dispute when a value changes over time | most "conflicts" are updates |
| Originals kept both locally and in Git LFS (`keep_originals = "both"`) | Nate chose both; snapshots alone lose the file |
| Hebrew-first search: BGE-M3, Hebrew/Arabic/Persian normalisation, prefix column | most documents are Hebrew; some Arabic, Persian, English |
| Docling for PDFs, Excel walker, claim checker (HHEM), all bundled (~2.5 GB) | research showed weak PDF parsing and missing meaning checks; Nate approved the bundle size |
| Writing language: `he`, `en`, `mixed`, `both` as options (pilot compares) | Nate will decide inside after comparing |
| Citation format: footnotes/endnotes like Word (Ctrl+Alt+F / Ctrl+Alt+D) with quote, link, intel item id or full source details; format set from Nate's internal skill | Nate's request; intel items carry their own ids by type, synthesis documents get full details |
| `pilot` profile by default (core only); `full` turns on concepts, comparisons, findings, working wiki | fewer moving parts while learning |
| Installer checks the PC first and installs only what is missing (Python 3.12, MinGit, VC++) | Nate: don't change things unnecessarily |
| MCP server token + IP allowlist; Langfuse auto-on when configured, else local trace files | security; Langfuse needs a server |
| Embeddings and other models local on CPU; LLM via internal API | PC has no GPU |
| Several KBs in one service; nightly per KB in a window; morning digest | Nate runs other apps on the PC |
| Research before more design: 10 reports; Nate decided all groups A3-J (Dec 2026) | Nate asked for research before deciding |
| Optional parts off by default; several model tiers; AI-drafted competency questions; standard vocabularies plus `vocab/local.ttl`; no planted errors in Nate's batches; tradecraft on and adjustable; governance open by default; judge may be a Claude-led agent with GLM 5.3 Flash | Nate's adjustments to groups A3-J |

## 3. What is built

- `intelkb/` Python package (module map in `docs/ARCHITECTURE.md`): parsing (isolated, hidden text), sources and originals, cards, facts (small-model recipe, verify pass, supersession), claim checker, review policy (shadow, audits, meaning check, safety, revert), proposals that never clash (lock, rebuilt branches), approved wiki, synthesis (concepts, comparisons, findings), working wiki, `SCHEMA.md`, Hebrew-first index and search, gap log, checks, `log.md`, usage-sorted review queue, reprocess, Langfuse/local traces, backups and restore drill, profiles, MCP server with 16 tools and token auth, doctor, eval, review-audit, stats.
- `bench/`: system-agnostic benchmark to compare the KB with friends' systems on the same documents.
- `scripts/`: Windows build (offline bundle with models, lock file, SBOM, optional signing), install (check first), self-test, task registration, backup, restore test, MCP probe.
- Groups A3-J (Dec 2026): re-ranker, document context, query translation, sparse lane, page-safe passages, synonyms (A, J1, J4, J6); names across scripts (B); competency questions, standard vocabularies, fixed relations, ontology versions, fact decision, better cards (C, D4, D5); model tiers, routing, agent work queue, calibrated review, shadow exit, review screen (M1-M3, E2-E7); tradecraft (F); agent tools, proofs, pointer access, `--explain` (G, J3, J5, J7); question plans, statistics, metrics, long-context baseline (H); tokens, audit, signing, releases, retract/purge, labels, service, watchdog, runbook, Credential Manager (I); index generations (J2).
- Names and models (N1-N3, 6 Dec 2026): the AI decides every name pair that goes to a person in shadow (kinds alias, name_cross_script, name_merge, name_split; `[names] ai_merge`, earned per kind by the E3 rules); `scripts/fetch_alias_lists.py` makes standard name lists (Wikidata, GeoNames, ISO/CLDR) at bundle build, all off, imported lists suggest only unless trusted; per-endpoint LLM rate limits (15/s on main) with a shared token bucket, 429 handling, and a commented second endpoint for the smaller-model key.
- Existing KBs (K1, Dec 2026): the KB is rebuilt from raw data; `intelkb import-kb <folder> --name <label>` imports KBs Nate built earlier as unverified synthesis sources (layer `imported`, never corroboration, `based_on` raw sources), report first, merge request, idempotent; optional seeds (alias table, topic tree, question hints, eval questions) and bench adapter `imported_kb`. docs/IMPORT_KB.md.
- Change gate and CI (Nate, Dec 2026): `scripts/check_change.ps1` / `.py` runs pytest, PowerShell lint, settings/docs audit, quick stress and (after the pilot) an eval regression against a frozen baseline; every code change must pass it before merge. Pipeline templates for GitLab, Gitea/Forgejo, Azure DevOps, Jenkins and Bamboo in `ci/`; see `docs/CI_INSIDE.md`.
- `docs/`: brief, this handover, setup and adjust guide, install checklist for inside, guides, research reports (`docs/research/`).

## 4. What is tested and what is not

- **Tested (Linux, cloud):** with all groups A3-J, the stress fixes and N1-N3, `pytest -q`: **499 passed, 2 skipped** (498 in the suite plus `test_stress_run` run on its own; same-name people fix, Dec 6) (fake LLM and fake embeddings). End-to-end self-test (`tests/windows_selftest.py`, fake phase) with Word, PowerPoint, Excel and markdown in Hebrew, Arabic, Persian and English, a human merge and the restore drill.
- **Windows:** the self-test runs on GitHub's Windows runners after each merge (`[win-test]` commits on `windows-and-review`). On the Windows PC the bundle build passed earlier (448 s, 2,580 MB); the install fix (scans never stop it) still needs a re-run there.
- **Bundle (Dec 6):** built on GitHub's Windows runner by `.github/workflows/bundle.yml` ("Bundle only", `[bundle-only]` commits): it builds, rehearses split, push and rejoin on a local repo (`bundle_from_git -VerifyOnly`), then pushes to `intel-kb-bundle` (branch `main`, about 3.6 GB in 90 MB parts; first push Dec 6, run 47665888849). The rehearsal caught three bugs before anything was pushed: Hugging Face `.cache` folders (now left out), a clone of the wrong branch (clone with `-b main`), and symbolic links in the Hugging Face cache read as 0 bytes (sizes now read by opening the file). `bundle-pins/` for the mirror route (way B) from that run are committed in the code repo.
- **Must be tested on the Windows PC inside** (`docs/SETUP_AND_ADJUST.md` Part 4): the re-ranker ONNX model, the BGE-M3 sparse head file, the PowerShell release / service / signed-install scripts, Credential Manager under the service account, index-generation file locks on Windows, and Word files (no page numbers: passages cite the section).
- **Not run yet:** the real alias-list download (Wikidata SPARQL, GeoNames dumps): the build cloud has no internet; the converters are tested on hand-made samples only.
- **Not tested yet:** Task Scheduler, HHEM and Docling on Windows, a real LLM, OCR, vision, Confluence REST and RAG, a real Git server API and Git LFS.
- **Security audit:** `transformers` upgraded to 5.24.1 (Nate, Dec 2026); its 4.x advisories no longer apply and the exceptions were removed from `config/security_exceptions.toml`.

## 5. Next steps

1. Full stress run (160 documents, Dec 6) findings fixed (commit 2875446): wrong cross-script merge (Ramon/Rimon), cross-script names now proposed to a person, MCP results under the size cap, AI-step failures no longer stop the nightly. Windows self-test on GitHub passed with all groups merged (commit 717a06c). 7 translated organisation names (e.g. Finance Directorate / אגף הכספים) stay separate until an alias table (`[names] alias_tables`) lists them: the stress check now reports them as INFO "needs an alias table", and `tests/test_alias_lists.py` shows a table joins them. The 6 missing truth entities were the persons: the stress fake LLM did not extract "Name — role." lines; it does now. That exposed a real must-not-merge FAIL (two different people with the same name, two Mohammed Ali and two Avi Cohen, became one entity); fixed Dec 6: a person name spelled like an existing entity joins it only with a shared id or neighbour, or with the same source and no differing description; otherwise it gets its own id (`person/mohammed-ali-engineer-tehran`, else `-2`), keeps its display name with a `qualifier`, and the pair goes to a person (kind alias / name_merge). `get_entity` on a shared name lists every match; `find_facts` adds `entity_qualifier` (docs/NAMES.md "Same name, different people"). Stress run (60 documents, baseline and balanced): "must-not-merge pairs stay separate" PASS; huge text file with no blank lines: Nate decided to split it and process a capped amount per night, nothing skipped; built (`intelkb/longdoc.py`, docs/OPERATIONS.md "Long documents").
2. Done: Nate confirmed all on-by-default items on Dec 6, 2026 (`docs/SETUP_AND_ADJUST.md` Part 3).
3. Nate re-runs `scripts\windows_selftest.ps1 -SkipModels` on the Windows PC; fix what fails.
4. Inside: `git clone -b main -c core.autocrlf=false -c core.longpaths=true <inside bundle repo> C:\kb-bundle`, `C:\kb-bundle\bundle_from_git.ps1 -Target C:\intel-kb-offline`, `scripts\install.ps1`; then follow `docs/SETUP_AND_ADJUST.md` Part 1 and `docs/INSIDE_CHECKLIST.md`, run the Part 4 tests, pilot.

## 6. Decisions on groups A3-J: all built

Nate decided every group (Dec 2026); all are built. Log: `docs/DECISIONS.md`; explanations: `docs/research/DECISIONS_PENDING.md`; knobs and defaults: `docs/SETUP_AND_ADJUST.md` Part 2.

Confirmed by Nate on Dec 6, 2026: on by default although optional (each one line to turn off, Part 3):
D4 fact decision by the model, card question quote check, H4 long-context baseline, parser worker pool,
A5 query translation, F1 AI grading, tradecraft on, E2 three review samples and the E3/E5/E6 review
defaults, J3 proofs, Confluence retries, J2 index generations (no switch); added Dec 6 (were on but
not listed): `llm_check = "suggest"`, card entity links, A4 document context, synonyms, J4 sentence
chunking, question-led discovery, unknown relations queued, audit log, wrong-fact reports.

## 7. Open questions

- Which LLMs exist inside: as an API (names, URLs, context size) or only for T3 / Claude Code agents. GLM may be agent-only; the API may offer smaller models (e.g. Qwen3-8B).
- Git server type and bot token; whether Git LFS is enabled.
- OCR API request/response shape; vision endpoint.
- Confluence RAG MCP tool name, argument and result field names.
- Intel item types, where each carries its id, and the citation format from Nate's internal skill.
- Python version on the inside PC (the bundle installs 3.12 next to it if needed); number of concurrent T3 agents.

## 8. Ground rules from Nate

- Ask before anything that cannot be undone (deleting data, force-pushing, pushing to GitHub, changing the Git server).
- **Never use a linked computer without first telling Nate its name and system and getting his OK.** The Windows PC (Windows x64) is named in Nate's own notes; folder `C:\Users\<user>\dev\intelkb`; the repo there is `intel-kb-offline`. Nate's Mac still has `intel-kb-offline.tar.gz` and `intel-kb-offline/` from an earlier mistake for Nate to delete.
- On the Windows PC, terminals are click-only for computer use: Nate runs PowerShell commands himself; results are read from log files in the folder.
- Write plainly and briefly; Nate often reads on a phone.
- Use subagents for parallel work when Nate asks.
- Do not build proposals Nate has not decided on.

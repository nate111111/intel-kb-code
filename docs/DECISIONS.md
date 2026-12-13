# Decision log

Every decision made for intel-kb so far, why it was made, and where it lives. Oldest first. Dates are 2026-12-05 unless noted. All research proposals (groups A3-J) were decided by Nate in Dec 2026 and are built; they are explained in [research/DECISIONS_PENDING.md](research/DECISIONS_PENDING.md), the research is in [research/](research/RESEARCH.md). What to set up and what you can change: [SETUP_AND_ADJUST.md](SETUP_AND_ADJUST.md).

Status: **built** (in code and tested), **decided** (agreed, nothing to build or built later), **pending** (waiting for Nate), **superseded** (replaced by a later decision).

## Original design (first session)

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| 1 | Own build ("intel-kb-offline") as the knowledge layer | Must run offline on one Windows PC, with human review and exact quotes; no product did all three | Onyx (kept optional for connectors), Cognee, GraphRAG, LightRAG (research 01 later confirmed: heavy servers, no verification, or big models) | built | whole repo |
| 2 | Plain files (markdown + YAML) in Git are the master copy; the search index can always be rebuilt | Human review through merge requests, history, rollback, no lock-in | a database as master | built | `docs/ARCHITECTURE.md` |
| 3 | Layers: source snapshots + cards → candidate facts → verified facts (one file per entity) → topic wiki written only from verified facts | Nate wanted a verified, deduplicated knowledge layer and a sourced wiki, not only a document index | documents-only RAG | built (extended by 25–27) | `docs/BRIEF.md` |
| 4 | Strong traceability: answer → fact → verbatim quote → snapshot passage → original source; `cite` and `verify_answer` tools | Agents must quote correctly; people must check answers easily | citations by prompt only | built | `docs/TRACEABILITY.md` |
| 5 | Search: keyword (BM25) + names + vectors + Confluence RAG, fused with RRF, then graph expansion | Nate asked for BM25, BGE-M3-style lexical+semantic, RRF | vectors only | built (extended by 33) | `intelkb/search.py` |
| 6 | A per-document card (summary, keywords, entities, questions) | Nate's retrieval requirement | none | built | `intelkb/cards.py` |
| 7 | Ontology drafted by AI on real data inside, approved by a person; OWL/Turtle + SHACL | Nate: AI creates, people supervise | hand-written ontology | built | `DISCOVERY_TASK.md` |
| 8 | No permission filtering (`access.enforce = false`) | Everyone with KB access may see everything | per-user filtering | decided | settings |
| 9 | KB repos live on the existing Git server inside; merge requests for review | Nate's setup | local-only Git | built | `intelkb/gitops.py` |
| 10 | One service hosts several KBs; nightly ingestion per KB in a time window; morning digest | Nate runs other apps on the PC | always-on ingestion | built | `intelkb/pipeline.py` |
| 11 | Windows PC (no GPU, no Docker), plain Python + Task Scheduler | Nate's hardware | Docker, Linux VM | built | `scripts/` |
| 12 | LLM work through an internal OpenAI-compatible API; models that run locally (embeddings, claim checker, PDF parser) on CPU | PC has no GPU | local LLM | built | `intelkb/llm.py` |

## This session (2026-12-05)

### Working rules

| # | Decision | Why | Status | Where |
| --- | --- | --- | --- | --- |
| 13 | Never use a linked computer without first telling Nate its name and system and getting his OK | A Mac was used by mistake in the first session (the separate "never use the Mac" rule was removed by Nate on Dec 13, 2026) | decided | `docs/SESSION_HANDOVER.md`, `CLAUDE.md` |
| 14 | The Windows PC (Windows 11 x64; name in Nate's own notes), folder `C:\Users\<user>\dev\intelkb`; Nate confirmed it | Verified before any work | decided | handover |
| 15 | Clone the private repo in the cloud and copy files to the PC; Nate runs PowerShell himself, results are read from log files | The PC had no GitHub login; computer use can only click in terminals | decided | handover |
| 16 | Use several parallel agents for building and research when Nate asks; never build undecided proposals | Speed; Nate decides design | decided | `CLAUDE.md` |
| 17 | Push to GitHub as a branch (`windows-and-review`) with a draft pull request, not to `main` | `main` stays the approved version until Nate has looked; a broken Windows run cannot break `main` | built (PR #1) | GitHub |

### Install and offline bundle

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| 18 | The bundle carries everything: Python 3.12 installer, MinGit, VC++ runtime, all wheels (hash-locked), models | The closed network has no internet | assume the PC has them | built | `scripts/build_offline.ps1` |
| 19 | The installer checks the PC first and installs only what is missing; Python 3.12 goes next to existing Pythons, PATH and file associations unchanged; `-CheckOnly` reports without changing anything | Nate: "check what is on the PC before changing unnecessarily" | always install | built | `scripts/install.ps1` |
| 20 | Wheels are built for Python 3.12 only; 3.12.x of any patch works | Compiled packages are version-specific | several Python versions | built | `INSTALL.md` |
| 21 | A Git server exists inside, but the PC still needs a Git client; use the PC's Git, else the bundled MinGit (no PATH change) | The KB clones, commits and pushes | — | built | `intelkb/config.py` |
| 22 | No `setx` of environment variables by the installer; `HF_HUB_OFFLINE` and `PYTHONUTF8` are set inside the process | Would change other tools on the PC | user env vars | built | `intelkb/config.py` |
| 23 | Trust the Windows certificate store (truststore; Git schannel) | Internal HTTPS servers use a company CA | certifi only | built | `intelkb/config.py`, `intelkb/gitops.py` |
| 24 | An inside checklist with commands and pass criteria for Nate and the AI inside | The inside AI needs a self-contained plan | — | built | `docs/INSIDE_CHECKLIST.md` |

### Review and trust

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| 25 | AI review with presets; **shadow mode is the default**: the AI reviews everything, a person decides, agreement is measured; switch per kind to AI once `review-audit` shows it is safe | Nate wanted less review time; shadow first proves the AI before trusting it | strict, balanced, ai_first (all available as settings) | built | `docs/AI_REVIEW.md` |
| 26 | New status `ai_verified` (approved by the AI, labelled "AI-checked"), separate from `verified` (person) | Agents and readers must always know who approved a fact | — | built | `docs/CONVENTIONS.md` |
| 27 | Changes over time: a newer dated value supersedes the old one (history kept); same or unknown dates stay a dispute | Most "conflicts" are updates | dispute everything | built | `intelkb/facts.py` |
| 28 | The bot account pushes AI-approved changes straight to `main` | Simplest (Nate chose "whatever is simpler") | bot opens and merges its own MR | built | `INSTALL.md` |
| 29 | Protection against instructions hidden in documents: text wrapped as data in every prompt, instruction-like text flagged, flagged items always go to a person | An AI reviewer can be tricked; light, no extra model calls | none | built | `intelkb/safety.py` |
| 30 | One-command undo: `intelkb revert` through a branch and merge request, never on `main` | Safety net if an audit finds a bad run | manual | built | `intelkb/revert.py` |
| 31 | Meaning check of cited sentences; later a CPU claim checker (HHEM) on every fact | Quote checks prove where text came from, not that a sentence says what its fact says | LLM-only check | built | `intelkb/nli.py`, `intelkb/review.py` |
| 32 | Review queue sorted by how often agents use each fact; backlog in the digest | Reviewers spend time where agents rely on facts | first in, first out | built | `intelkb/usage.py` |

### Knowledge and writing

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| 33 | Hebrew-first search: BGE-M3 embeddings (ONNX int8), Hebrew/Arabic/Persian normalisation, a keyword column that ignores Hebrew prefixes | Most documents are Hebrew, some Arabic/Persian/other Middle Eastern, some English; the old embedding model read only 128 tokens and was weak on Hebrew | MiniLM, multilingual-e5 | built | `intelkb/textnorm.py`, `intelkb/embed.py` |
| 34 | Richer synthesis: topic summaries, subtopic, concept (≥ 2 independent sources) and comparison pages | Nate wanted summaries and shared ideas across sources | facts-only wiki | built | `docs/SYNTHESIS.md` |
| 35 | Findings: good, fully cited agent answers are saved as reviewed pages, flagged when a cited fact changes | Answers should not vanish into chat (from Karpathy's LLM wiki) | — | built | `docs/SYNTHESIS.md` |
| 36 | `SCHEMA.md` per KB (the AI's rulebook) and a two-layer wiki: the approved wiki plus an AI-owned "working wiki" (overview, synthesis, narrative pages) labelled AI-written | Karpathy's wiki + schema pattern, while keeping approved facts separate | AI-owned wiki only | built | `docs/ARCHITECTURE.md` |
| 37 | Claim-level citations (not every sentence), shown as footnotes; meaning check on a sample | Nate found "every sentence cited" too far | sentence-level (still a setting) | built | `intelkb/citations.py` |
| 38 | Obsidian supported as a reader (`[[wikilinks]]` in generated pages) | Nate already has Obsidian inside | Git web UI only | built | `docs/OBSIDIAN.md` |
| 39 | Writing language as a setting: `he`, `en`, `mixed`, `both`; the pilot profile writes both to compare | Nate will decide inside after comparing; quotes stay in their original language | one fixed language | built | `intelkb/language.py`, `docs/CITATIONS.md` |
| 40 | Word-style citations (Ctrl+Alt+F / Ctrl+Alt+D): numbered footnotes or endnotes with the exact quote, a link, and the **intel item id read from the item itself** for raw items, or **full details** for synthesis documents (title, originator, date, version, plus "based on items"); templates set from Nate's internal skill; `export-docx` writes real Word notes, Hebrew right-to-left | Nate's citation practice | inline ids | built | `intelkb/notes.py`, `intelkb/sourceinfo.py`, `intelkb/docx_export.py` |
| 41 | Keep original files: on the KB PC and also in Git LFS ("both") | Originals can be deleted or moved on the share | text snapshot only | built | `intelkb/originals.py` |

### Operations

| # | Decision | Why | Status | Where |
| --- | --- | --- | --- | --- |
| 42 | `pilot` profile by default (core only); `full` turns everything on | Fewer moving parts while learning on real data | built | `docs/PROFILES.md` |
| 43 | MCP server: token (when set), client IP allowlist, Origin/Host check, result size caps, clear errors | Anyone on the network could reach port 8765; Claude Code saves results over 50,000 characters to a file | built | `intelkb/auth.py`, `intelkb/server.py` |
| 44 | Langfuse tracing turns on by itself when its address and keys are set; otherwise local trace files | Must work before Langfuse exists; self-hosting needs Docker | built | `intelkb/tracing.py` |
| 45 | RAG service login token setting | The Confluence RAG service needs a token | built | `intelkb/rag_client.py` |
| 46 | `intelkb reprocess` re-runs jobs made with an older prompt version or model | Improve extraction later without redoing everything | built | `intelkb/reprocess.py` |
| 47 | `CLAUDE.md` at the repo root for the AI working inside | It starts with the rules and pointers | built | `CLAUDE.md` |
| 48 | 15-minute reviewer routine | Shadow mode means people review everything for weeks | built | `docs/REVIEWER_ROUTINE.md` |
| 49 | Nightly run every N days (`register_tasks.ps1 -NightlyEveryDays`) | Little new material arrives each night | built | `scripts/register_tasks.ps1` |
| 50 | Data format versioning and `intelkb migrate` (as a merge request, never on `main`) | Updates inside must upgrade old data safely | built | `docs/DATA_FORMAT.md` |
| 51 | Backup, restore and a monthly restore drill | A backup nobody restored is not proven | built | `intelkb/backup.py`, `scripts/restore_test.ps1` |
| 52 | Benchmark to compare the KB with friends' systems on the same data, run on Nate's own PC one system at a time | Nate's friends built their own systems | built | `bench/README.md` |
| 53 | Per-job LLM routing (API model vs T3 agents): built, off by default; pick the tier inside | GLM may be available only to the agents; the API may be smaller models | built (Dec 2026) | `docs/MODELS.md` |
| 54 | Kimi handover is not relevant; the project doc for Kimi is left alone | Nate's instruction | decided | — |

### Research and what came from it

| # | Decision | Why | Status | Where |
| --- | --- | --- | --- | --- |
| 55 | Research before more design: 10 web research reports | Nate asked for similar implementations, ideas and problems first | built | `docs/research/` |
| 56 | All 11 research fixes approved (pins and hash-locked bundle with SBOM and audits, embedding windows, text normalisation, LLM output hardening, isolated parsing, single index writer, model hash checks, hidden-text stripping, local traces, multi-process logging, MCP limits) | Bugs and security, no design choice | built | `docs/research/RESEARCH.md` §2 |
| 57 | Bundle three offline models (BGE-M3, Docling for PDFs, HHEM claim checker); the bundle grows to about 2.6 GB | Hebrew search, proper PDF parsing, automatic meaning checks | built | `docs/OPERATIONS.md` |
| 58 | Stress test with 100–200 varied documents (types, languages, formats, traps); build it now, rerun after the design decisions | Find core bugs early, reuse as regression | in progress | `stress/` |
| 59 | Independent verification of the whole branch by a fresh agent | No work grades itself | in progress | — |
| 60 | Design groups A3–J (search extras, names across scripts, ontology method, extraction and cards, review measurements, intelligence tradecraft, agent tools, measurement, governance, lessons from CorpusService) | Proposed from the research; explained one by one | decided by Nate (Dec 2026), all built; see the next section | [research/DECISIONS_PENDING.md](research/DECISIONS_PENDING.md) |

### Nate's decision on groups A3-J (Dec 2026)

Nate accepted every recommendation of groups A3-J. His adjustments:

- Anything optional is **off by default**, but built, documented and switchable. Some items are on by default although optional; they are listed for his confirmation in [SETUP_AND_ADJUST.md](SETUP_AND_ADJUST.md) Part 3.
- **Several model tiers and types** (M1-M3); do not assume the biggest model.
- **Competency questions drafted by the AI**; Nate only approves (C1).
- **As many formal (standard) vocabularies as possible, plus a local vocabulary** `vocab/local.ttl` (C2).
- **No planted errors in Nate's own review or grading batches** (E4, E5, H6); stress tests may plant them.
- **Tradecraft standard practice on by default**, every rule adjustable in `tradecraft/*.yaml` (F1-F6).
- **Governance open by default**: permissions exist, nothing closed until switched on (I1-I7).
- **The judge can be a Claude-led agent with GLM 5.3 Flash** (G5, H5, M3).

Where each item is recorded: A3-A5, J1, J4, J6 and part of J7 under "search in Hebrew first"; B1-B3 in row 65; C1-C5, D4, D5 under "ontology method"; E2-E7 under "model tiers and review trust" (E4 below); F1-F6 under "tradecraft"; G1-G5, J3, J5, J7 under "agent tools"; H1-H6 under "measurement"; I1-I7 under "governance"; J2 and J8 below.

| # | Decision | Why | Default | Status | Where |
| --- | --- | --- | --- | --- | --- |
| E4 | Planted errors to test reviewers and the AI: not in Nate's own review batches or grading sheets; only the stress test plants known errors | Nate's adjustment | none in review batches | decided; followed (`review-session` and bench plant nothing) | `intelkb/review_screen.py`, `stress/` |
| J2 | Index generations: built beside the one in use, switched in one atomic step, resumed after a crash, one-step rollback; old generations deleted when no process reads them | Nightly run and server must not fight over open files on Windows | always on (no switch); costs double index disk during a rebuild | built | `intelkb/indexgen.py`, `docs/OPERATIONS.md#index-generations` |
| J8 | The re-ranker reads the whole passage in windows and keeps the best window | CorpusService's re-ranker read only the first 1,024 characters | with A3 (`rerank_max_tokens = 512`) | built | `intelkb/rerank.py` |

### Windows first run (the Windows PC)

| # | Decision or finding | Why | Status | Where |
| --- | --- | --- | --- | --- |
| 61 | Build passed: 448 s, 2,580 MB bundle, 151 hash-locked wheels, all models downloaded, BGE-M3 loads offline | First real Windows run | done | `selftest-logs/` on the PC |
| 62 | Install stopped after the offline vulnerability scan with no summary; fixed: scans never stop the install (time limit, no input), the self-test writes `summary.md` after every step, the scanner's offline database is bundled, scans run without re-resolving pins | Real failure | built, re-run pending | `scripts/security_scan.py`, `scripts/windows_selftest.ps1` |
| 63 | `transformers` 4.57.6 has 9 advisories, fixed only in 5.x; all need attacker-controlled models or configs; accepted with a review date of 2027-03-01, upgrade path documented | HHEM needs transformers below 5; nothing tested on 5.x | **pending Nate's confirmation** | `config/security_exceptions.toml`, `docs/OPERATIONS.md` |
| 64 | The manifest records `git describe --dirty` and a hash of the code | The PC copy is updated by file copy, so its Git commit was wrong | built | `scripts/build_offline.ps1` |
| 65 | Names across scripts (B1-B3): one key per name across Hebrew/Arabic/Persian/Latin, weighted evidence per entity type with common names down-weighted, merges need a second signal, merges recorded and reversible, never-merge list; the model only suggests. Optional alias tables off; old fuzzy rule kept as `[names] engine = "fuzzy"` | Nate accepted group B (Dec 2026) | Splink package (same method built in, no extra package) | built | `intelkb/names.py`, `docs/NAMES.md` |

### Agent tools (research groups G and J3, J5, J7; Nate, Dec 2026: accept, optional parts off by default)

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| G1 | `response_format` concise / detailed on search, get_entity, find_facts, get_topic, verify_answer; paging on search too | Shorter results work better for agents | one size | built; default `detailed` (`[server] response_format`) | `intelkb/agent_access.py` |
| G2 | Less overlap: property filter on get_entity; one `browse` tool and the names `read_page`, `read_passage`, `cite_quote` | Overlap confuses agents more than tool count | keep names | built; off (`[server] tool_names = "classic"`) until agent-eval shows the new names help | `intelkb/server.py` |
| G3 | Fixed value lists in tool schemas, the KB named in every result, did-you-mean errors | Fewer wrong calls | — | built | `intelkb/server.py` |
| G4 | Research rules for agents (scale effort, broad then narrow, "no fact" is not "not true", trust order, short researcher reports, writer + verifier loop) | Anthropic's research-agent findings | — | built | `docs/AGENTS.md`, server instructions |
| G5 | `intelkb agent-eval`: answers and runs graded by code, pass@k and pass^k, by model tier; optional judge (LLM or an outside agent) | Agent runs vary; measure before switching tool names | — | built; judge off | `intelkb/agent_eval.py`, `docs/AGENT_EVAL.md` |
| J3 | `proof` on every search hit and passage: hashes, snapshot, original file, provenance; text re-read | Audit any answer later | — | built, on (`[search] proofs`) | `intelkb/proofs.py` |
| J5 | Pointer-only access level (ids, locations, hashes; no text, no writes) | Pattern for permissions later | — | built, off (`[server] pointer_tokens_env`, `default_scope`) | `intelkb/auth.py`, `intelkb/agent_access.py` |
| J7 | `search --explain`, doctor warns about unknown settings keys, OPTIONS.md-vs-settings test | Settings must not silently do nothing | — | built | `intelkb/settings_check.py`, `tests/test_agent_tools.py` |

### Design groups decided (Dec 2026): ontology method (C1–C5), fact decision (D4), cards (D5)

Nate accepted the recommendations, with: optional parts off by default but built and switchable; the AI
drafts the competency questions and Nate only approves; as many standard vocabularies as possible plus a
local vocabulary file.

| # | Decision | Why | Status | Where |
| --- | --- | --- | --- | --- |
| C1 | Competency questions first: AI drafts (`intelkb questions-draft`, a merge request; merging approves), discovery models one approved question at a time; each term serves a question and appears in ≥ 3 sample documents; caps 25 classes, 40 properties, depth 3, 7 sub-topics; questions become yes/no tests (`intelkb ontology-test`) | AI drafts are bloated; small models need small type sets; one question at a time works better | built | `intelkb/questions.py`, `intelkb/discover.py` |
| C2 | Standard vocabularies as a fixed upper layer the AI may only specialise: W3C ORG, PROV-O, SKOS, SKOS-XL, FOAF, schema.org, Dublin Core + DCMI types, DCAT, OWL-Time, WGS84, vCard, GeoNames codes, ISO 3166/639/15924/4217 (names in he/ar/fa/en), CAMEO, Wikidata ids (mappings only); organisation terms in `vocab/local.ttl` | Reuse what is standard; portable; multilingual labels | built | `kb-template/ontology/vocab/` |
| C3 | Relation names fixed after approval: names, labels, deprecated names and close names map to approved properties (close ones checked by a person); the rest go to `ontology/candidate_properties.yaml`. LLM confirmation optional, off | Relation names sprawl otherwise | built | `intelkb/ontology_ops.py`, `[ontology] unknown_relations`, `canonicalize_llm` |
| C4 | "Only one value" decided from extracted data (`intelkb ontology-stats`), never by the AI | AI is weakest at this; statistics beat it | built | `intelkb/ontology_ops.py` |
| C5 | Semantic versions, version stamp on every new fact, deprecate-not-delete with `dcterms:isReplacedBy`, `intelkb ontology-migrate` as a merge request (fact ids unchanged), questions as regression tests | Ontology changes must not break facts or citations | built | `intelkb/ontology.py`, `intelkb/ontology_ops.py` |
| D4 | Fixed decision per new fact (add, update, duplicate, conflict) when the entity already has facts with the property; labels the merge request; a decision that differs from the date rules goes to a person | Duplicates and updates are easiest as a fixed choice | built (`[facts] decision = "llm"`; `rules` = off) | `intelkb/facts.py`, `intelkb/review.py` |
| D5 | Better cards: 5–10 questions kept only when the answering words are in the document (tied to their section; optional extra LLM check, off), scope / not covered line, owner, document version, outline, entities linked to KB ids | Wrong generated questions hurt search | built | `intelkb/cards.py`, `[cards]` |

### Measurement and comparison (research group H, decided Dec 2026)

| # | Decision or finding | Why | Status | Where |
| --- | --- | --- | --- | --- |
| H1 | Question counts: pilot about 60 (lookup 10, multi-hop 10, synthesis 8, numeric 8, change 8, contradiction 6, unanswerable 10); friend comparison 150-250, at least 25 per type; questions from raw documents; frozen set with a held-out part | Fewer questions only show very large gaps | built | `[eval] plan`, `bench check`, `bench freeze`, `bench run --set` |
| H2 | Paired statistics (bootstrap, sign-flip, McNemar), resampling by document, Holm correction, rank ranges; judge order-swap check; two people's agreement before trusting a judge; judge scores corrected with people's grades | A gap must be more than chance; judges have position bias | built | `intelkb/stats.py`, `bench/compare.py`, `bench judge-check`, `bench import-grades --grader` |
| H3 | New metrics: refusals on answerable questions (also Hebrew), outdated value as current, both sides of a contradiction, all-evidence recall, key facts in retrieved facts, tokens and time per question, stated-confidence calibration, run-to-run variation | Failure modes the old metrics missed | built | `bench/scoring.py`, `bench run --repeat`, `bench variation` |
| H4 | Long-context baseline (whole data in the prompt) runs automatically when the data fits | Shows whether retrieval beats "just paste it" | built (`full_context_baseline: auto`, `on`, `off`) | `bench/run.py` |
| H5 | Judge can be rules, any model tier (`llm:<endpoint>`) or an agent grading job files (Claude-led with GLM 5.3 Flash); answers are blinded (names and citation styles hidden) | Nate: several model tiers; agent judge allowed | built | `bench/llm.py`, `bench/AGENT_JUDGE.md` |
| H6 | No planted errors in Nate's own grading sheets (stress tests may plant them) | Nate | followed: bench plants nothing | `bench/grading.py` |

### Design groups decided (Dec 2026): search in Hebrew first (A3-A5) and CorpusService lessons J1, J4, J6

Nate accepted the recommendations; anything optional is off by default but built, documented and switchable (`docs/OPTIONS.md#search-extras`).

| # | Decision | Why | Default | Status | Where |
| --- | --- | --- | --- | --- | --- |
| A3 | Re-ranker (bge-reranker-v2-m3 int8 ONNX, bundled): `off`, `deep` (agents pass `deep=true`) or `always`; reads the whole passage in windows (J8); raw 0-1 scores, `low_relevance` below a threshold | Biggest single step in the Hebrew challenge; 2-5 s per search on CPU | `off`; measure with eval `fused+rerank` first | built | `intelkb/rerank.py`, `intelkb/search.py` |
| A4 | Document context before each passage: the card's first sentences and main names, for embeddings and keyword search; shown text unchanged | Contextual retrieval (-35% to -49% failures) with no extra model call: the card exists | on (`card`) | built | `intelkb/index.py` |
| A5 | Query translation into `translate_to` languages for keyword and name search only; cached | Finds Arabic/Persian/English documents with the exact name | on (recommendation); `false` saves one LLM call per search | built | `intelkb/search.py`, `prompts.TRANSLATE_SYSTEM` |
| J1 | BGE-M3 learned-sparse lane: BAAI's `sparse_linear.pt` applied to the ONNX model's hidden states in the same pass; scored with an inverted index (numpy) | Word forms without rules | off until `intelkb doctor` shows the head loads inside (the export could not be checked from the build cloud) | built | `intelkb/embed.py`, `intelkb/index.py` |
| J4 | Passages cut at paragraph/sentence boundaries inside one segment, so never across a page; short tails merged; table header repeated; hits carry `page` | Exact page numbers for Word-style notes | on (`sentence`; `chars` = old cut) | built | `intelkb/index.py` |
| J6 | Synonyms from the SCHEMA.md glossary (+ optional `synonyms_file`) expand keyword search; group count at server start, in doctor and `--explain`; a missing file is an error | CorpusService's synonyms silently did nothing | on | built | `intelkb/synonyms.py` |
| J7 (part) | Start-up and doctor report per search lane; `search --explain` / `explain=true` | No silent no-ops | on | built | `search.lane_report` |

### Model tiers and review trust (Nate's decisions, Dec 2026)

Nate accepted the recommendations of groups A3-J with adjustments: anything optional is off by default but built, documented and switchable; several model tiers and types; the judge can be a Claude-led agent with GLM 5.3 Flash; no planted errors in Nate's own review batches.

| # | Decision | Why | Default | Where |
| --- | --- | --- | --- | --- |
| M1 | Model tiers (`tiny`, `small`, `medium`, `glm-flash`) as one switch for sizes, samples and which jobs leave the model | The API model is probably one tier below GLM 5.3 Flash; do not assume the biggest | off (`tier = ""`) | `docs/MODELS.md`, `intelkb/routing.py` |
| M2 | Several endpoints with capabilities; per-job chains `api:<name>` / `agents` / `off`, tried in order; prompts that do not fit skip an endpoint | Small and big models side by side; cheap jobs on small models | off (one endpoint) | `docs/MODELS.md` |
| M3 | Agent work queue: jobs written to `data\<kb>\jobs`, done by T3 agents over MCP (`next_job`, `submit_job`), checked like API replies; the pipeline never waits | GLM may be available only to agents; the judge can be a Claude-led agent with GLM 5.3 Flash | off | `docs/AGENT_JOBS.md`, `intelkb/agentjobs.py` |
| E2 | Route on a calibrated score: 3 review samples, score = weakest of agreement, confidence, claim checker; threshold per kind from shadow data | Stated confidence is unreliable; sample agreement predicts correctness | on (k = 3, `min_score = "auto"`) | `docs/AI_REVIEW.md` |
| E3 | Leave shadow only with AC1 >= 0.8 in two periods and a 95% false-approval bound <= 2% over >= 300 rejected items; extra audits (borderline, new source, weekly minimum); automatic fallback to shadow | A 10% audit proves little for small kinds; kappa misleads | on | `intelkb/evaluate.py` |
| E5 | Review screen `intelkb review-session`: evidence first, AI verdict after the first call (also hidden in merge requests), 12 items / 15 minutes, ~70% risky + random audit, counter-evidence on a sample, reason codes, 5% double review; no planted items | People drift toward the AI's answer | on (command; verdict hidden) | `intelkb/review_screen.py` |
| E6 | Under `ai` the AI approves only additive, cited facts; aliases, supersessions, disputes, retirements and merges stay with people | Limits the damage of a wrong AI approval | on (`ai_scope = "additive"`) | `intelkb/review.py` |
| E7 | Optional second reviewer from another model family; approve only when both agree | Different families make different mistakes | off | `intelkb/review.py` |

### Governance, security and operations (research group I, decided Dec 2026)

Nate: accept all recommendations; anything optional off by default but built, documented and switchable;
governance built but nothing closed to agents or people by default (permissions exist, open by default).

| # | Decision | Why | Status | Where |
| --- | --- | --- | --- | --- |
| I1 | Per-agent tokens (scopes read/propose, expiry 90 days, rate limit, stored hashed); audit log of every tool call and failed login, hash-chained, with returned fact ids; no tokens issued = open | Who did what; scoped credentials (MCP/OWASP) | built | `intelkb/agents.py`, `intelkb/audit.py`, `intelkb/guard.py`, `docs/GOVERNANCE.md` |
| I2 | Signed bundles enforced once `config\bundle-signing.pub` exists (or `-RequireSignature`); side-by-side releases with a data snapshot and one-step rollback (`release.ps1`, optional) | Safe updates and a way back | built | `scripts/install.ps1`, `scripts/release.ps1` |
| I3 | Retract (Tier A, merge request, history kept) and purge (Tier B: local deletion + content-free erasure register; history rewrite as printed steps for Nate); legal holds; retention classes (off) | Deleting from Git is two jobs | built | `intelkb/lifecycle.py` |
| I4 | Permission labels (classification, compartments, owner) on sources and facts, facts inherit the strictest; filtering exists, off (`access.enforce = false`, decision 8 unchanged) | Filtering later without re-ingesting | built | `intelkb/access.py` |
| I5 | Windows service via WinSW (bundled, pinned) as an option; watchdog (last success, disk, /health, test questions, failed logins, reports) | Restarts and early warning without a monitoring stack | built (service off: `[service] mode = "task"`) | `intelkb/watchdog.py`, `scripts/service.ps1` |
| I6 | Incident runbook; `report_wrong_fact` MCP tool (16 classic tools; +3 job tools only with `[agent_jobs] enabled`); reports never change facts by themselves (`mark_needs_recheck` off) | Agents notice errors first | built | `docs/INCIDENTS.md`, `intelkb/reports.py` |
| I7 | Secrets from Windows Credential Manager (`[secrets] store`, default `env`) | Env vars are readable by every process of the user; services need their own store | built (off); `keyring` under the service account still to test inside | `intelkb/secrets.py` |

### Intelligence tradecraft (group F, decided Dec 2026)

Nate accepted F1-F6 as recommended: standard practice on by default, every rule adjustable and
extendable in the KB repo's `tradecraft/*.yaml`; optional extras off. Details: `docs/TRADECRAFT.md`;
research: `docs/research/11-tradecraft.md`.

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| F1 | Source grading: reliability A-F per source (with rationale, originator, access, source class, motivation, handling), credibility 1-6 per fact (given, else suggested by rules), information vs assumption, deception-risk note; the AI proposes grades nightly in a merge request, a person confirms by merging | ICD 203 / Admiralty; optional fields go unused unless proposed or derived | grades by hand only (`ai_grading = false`); own scheme in `grading.yaml` | built | `intelkb/tradecraft.py`, `kb-template/tradecraft/grading.yaml`, `fields.yaml` |
| F2 | "Verified" needs 2 independent originators; circular reporting found by shared upstream item, near-identical wording, our own output fed back, a claim first seen after our own finding; statuses recomputed nightly | Counting documents is not corroboration | flag only (`downgrade_on_circular = false`); old rule (`corroboration = false`) | built | `tradecraft.corroborate`, `corroboration.yaml` |
| F3 | Two clocks: world time (valid_from/until, as_of, reported_at) and KB time (recorded_at, superseded_at, extracted_at); `as_of` / `known_at` on get_entity and find_facts; Wikidata ranks; time words (since, until, planned, about, reportedly; extendable) recorded per fact, soft dates never supersede automatically | Stale or misread dates were the main risk in "verified" content | `time_qualifiers = false` | built | `tradecraft.py`, `time.yaml` |
| F4 | One likelihood scale (PHIA default, ICD 203 or own), confidence separate with a reason; checker on findings and pages; writing prompts carry the rules; findings get a source summary and a change log (`revises`) | Vague words are read inconsistently | `vocabulary = "icd203"`; `lint_findings = false` | built | `tradecraft.lint`, `probability.yaml` |
| F5 | ACH table from KB facts (`intelkb ach`): ranked by weighted inconsistency, diagnosticity, weak-evidence flags, probabilities must add to 100%; labelled an aid, not an accuracy promise | Mixed evidence: helps see which evidence matters | AI drafting (`ach_ai`) and an MCP tool (`ach_mcp_tool`), both off | built | `intelkb/ach.py`, `ach.yaml` |
| F6 | Owners and review-by dates; past review-by a fact lapses to needs_recheck and a re-check merge request restores it when the owner merges | Verified content goes stale without expiry | list only (`lapse_review_by = false`); nothing lapses until `review_after_days` is set | built | `tradecraft.lapse`, `review.yaml` |

## Long documents (Dec 2026)

| Id | Decision | Why | Status | Where |
|---|---|---|---|---|
| L1 | A text with no paragraph breaks is split at sentence ends (he/ar/fa/en; windows with overlap otherwise) into parts of at most `[ingest] max_segment_chars` with their own anchors; the card of a huge document comes from a bounded sample plus outline; facts are extracted part by part, at most `max_fact_calls_per_doc_per_night` parts per document per night, resuming the next night; nothing is skipped. Word files with ordinary paragraphs are unchanged | A 10 MB dump was one giant prompt that a real API rejects every night | built | `intelkb/longdoc.py`, docs/OPERATIONS.md |

### Names: AI in shadow, imported name lists, rate limits (decided 6 Dec 2026)

Nate: "we would want AI to try and do what the human is doing here, perhaps in the shadow, and then we
can evaluate how good it was and then perhaps be more lenient with it"; "if it's like standard naming
of stuff, we can import lists from outside ... so I can decide later"; "Our glm api is 15 calls per
second ... for smaller models I have another key with more."

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| N1 | The AI also decides every name pair that goes to a person (merge / keep apart / unsure, reason, evidence), logged next to the person's call; per-kind agreement with wrong merges weighted; a kind may earn AI merges by the E3 rules, hard blocks still win, merges undoable and in the digest | Measure before trusting; wrong merges are the costly error | `ai_merge = "earned"` (per kind) or `"never"` | built, shadow by default | `intelkb/name_review.py`, `docs/NAMES.md` section 7 |
| N2 | Standard name lists (Wikidata CC0, GeoNames CC BY 4.0, ISO/CLDR) fetched at bundle build into `offline\alias_lists\` with a manifest; imported lists only suggest unless `trusted = true`; internal tables win | Standard names should not cost review time, but Nate decides later | turn a list on in `[names] alias_tables` | built, all off; real download not yet run | `scripts/fetch_alias_lists.py`, `docs/NAMES.md` section 5 |
| N3 | Per-endpoint rate limit (token bucket shared by all workers) and concurrency limit; 429 waits with Retry-After; a second endpoint for the smaller-model key takes the cheap jobs | GLM allows 15 calls/s; the second key allows more | `max_calls_per_second = 0` (no limit) | built (15/s on main in the example; second endpoint commented) | `intelkb/llm.py`, `docs/MODELS.md` |
| N4 | Every on-by-default item in SETUP_AND_ADJUST Part 3 stays on (A5, D4, D5 checks, E2, E3/E5/E6, F1, F tradecraft, H4, parser pool, J2, J3, Confluence retries, rate limit, AI name decisions in shadow, llm_check, link_entities, doc_context, synonyms, chunk_split, discovery by questions, unknown relations queued, audit, wrong-fact reports) | Nate confirmed all of them in chat on Dec 6, 2026; each keeps its one-line off switch | turn any off with its line in Part 3 | decided (stays on) | `docs/SETUP_AND_ADJUST.md` Part 3 |

### Getting the bundle in (decided 6 Dec 2026)

Nate: only Git crosses into the network; GitHub refuses files over 100 MB and pushes over 2 GB;
"two routes" and "everything in the bundle".

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| T1 | Bundle into the network through Git: split bundle repo, or install from inside mirrors (Nate, Dec 2026). A: `bundle_to_git.ps1` puts code.zip and all of `offline\` into the plain Git repo intel-kb-bundle, files over 90 MB in parts, a manifest with every SHA-256, pushes of at most 1.5 GB, re-runs add only changes and never rewrite history; inside `bundle_from_git.ps1` (built-in Windows tools only) checks, rejoins and unpacks. B: only the code crosses, with `bundle-pins\` (hash lock, model and tools manifests, wheels not on PyPI); `install.ps1 -PipIndexUrl -HfEndpoint/-ModelMirror -ToolsMirror` fetches and checks every file and lists what to bring instead | The 3 GB bundle cannot go through GitHub as it is; the transfer's size limits are unknown, so both ways are ready | Git LFS (not used: the inside server's LFS is unknown and not needed); a removable medium | built; not yet run on GitHub or inside | `scripts/bundle_to_git.ps1`, `scripts/bundle_from_git.ps1`, `scripts/bundle_pins.py`, `scripts/fetch_models.py`, `scripts/install.ps1`, INSTALL.md 1b |
| T2 | Everything in the bundle by default (re-ranker, sparse head, alias lists, osv database; docs, tests and test data in the code); the build ends with a completeness check that lists every item with its size and fails when a required one is missing. MinGit only warns | One trip in should be enough | `-SkipReranker`, `-SkipAliasLists`, `-SkipSecurity` | built | `scripts/bundle_check.py`, `scripts/build_offline.ps1` step 10 |

### Existing knowledge bases (decided Dec 2026)

Nate: rebuild the KB from his raw data (the master copy), and import the knowledge bases he already built
inside ("just file systems AI has built from all my raw data") as extra material.

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| K1 | Rebuild from raw + import existing KBs as unverified material and seeds (Nate, Dec 2026). `intelkb import-kb <folder> --name <label>`: report first (dry run on a label's first run), then each file becomes a synthesis source (origin `imported-kb:<label>`) in its own search layer `imported`, labelled unverified; it never counts toward verification or the 2-independent-originators rule; `based_on` links to the raw sources it references; runs as a merge request under the write lock; re-import idempotent. Seeds (alias table, topic tree, question hints, eval questions) are files, never applied; fact extraction from imported pages off | The raw data is the master; old AI-written pages help agents find things and give seeds, but must not become "approved" or corroborate the items they were written from | trust the old KBs; ignore them | built | `intelkb/importkb.py`, [IMPORT_KB.md](IMPORT_KB.md), `bench` adapter `imported_kb` |
### Maintaining inside (decided 6 Dec 2026)

A less capable coding agent (GLM 5.3 Flash via Claude Code, no internet) maintains the KB inside on real data.

| # | Decision | Why | Alternatives | Status | Where |
| --- | --- | --- | --- | --- | --- |
| M1 | A maintainer's handbook for the coding agent inside: diagnosis per symptom, module map, runbooks, safe-change rules (branch, test first, pre-merge check `scripts\check_change.ps1`, never weaken checks or safety), tuning with eval before and after, how to add a parser, language, setting, migration, when to stop | The agent inside has no outside help | none | built | `docs/MAINTAINING.md`, `CLAUDE.md` |
| M2 | `intelkb report-out`: a status report Nate can photograph or retype, allow-list design (known fields only, scrubbed messages, known values replaced, ASCII), tests plant data to prove nothing leaks | Getting help from outside must never carry document text, names, hosts or people's data | hand-copied logs | built | `intelkb/reportout.py`, `tests/test_report_out.py`, `docs/OPERATIONS.md` |
| M3 | Update procedure: `outside/main` (as imported) and `inside/main` (what runs, with inside fixes); merge step by step, pre-merge check, migrate, index generations, rollback by tag; fixes go out as short notes, the diff only if it holds no data. `intelkb version --check-update <new code>` lists what changes first | New versions must not erase inside fixes | copy over the install | built | `docs/UPDATING.md`, `intelkb/updatecheck.py` |

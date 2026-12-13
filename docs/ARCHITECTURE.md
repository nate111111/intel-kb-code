# Architecture

```
 Sources (Word, PowerPoint, Confluence, PDF, Excel)        OCR / vision APIs (scanned pages, images)
                 \                                          /
                  v                                        v
   Ingestion (one process per file, time and memory caps; hidden text stripped and flagged):
   parse (markitdown / Docling / Excel walker) -> snapshot with anchors + original file kept
     -> card (LLM) -> candidate facts (LLM, quotes verified in code, claim checker score)
                  |                        ^ ontology + SCHEMA.md guide every AI job
                  v                        |
   KB repo in Git (master copy, one per KB, on your Git server)
     sources/ cards/ candidates/ entities/ wiki/ (topics, concepts, comparisons, working/)
     findings/ ontology/ review/decisions.jsonl digests/ log.md SCHEMA.md
                  |                                    ^
                  v                                    | review policy: shadow (default) |
   Index (LanceDB: two BM25 columns, n-gram names,     | ai | human, per kind of change;
          vectors per window, BGE-M3)                  | merge requests on the Git server
                  |                                    |
                  v                                    | propose_change / propose_finding
   MCP server (one endpoint, all KBs, token)  <---  Confluence RAG (federated, unverified)
                  |
                  v
          T3 research agents
```

## Schema and the two wikis

Each KB repo has a `SCHEMA.md` (from `kb-template/`): the rulebook for every AI that works on the KB,
following Karpathy's "schema" layer. It defines the layout, page types and templates, naming and
linking, citation and writing conventions, the workflows (ingest, answer, maintain, review, propose a
finding) and a domain glossary. The pipeline injects it, trimmed to `[schema] max_chars` with the hard
rules first, into the prompts of cards, fact extraction, wiki, concept and working pages, review and
evaluation answers; agents read it with `get_schema`. People and the AI improve it together: changes
go through a merge request a person approves (review kind `schema`); discovery proposes glossary
entries in `discovery/proposed_glossary.md`.

There are two wikis:

| | Approved wiki (`wiki/`, `wiki/concepts/`, `wiki/comparisons/`, `findings/`) | Working wiki (`wiki/working/`) |
| --- | --- | --- |
| Written from | approved facts only | cards, source passages, candidate and approved facts |
| Citations | every claim cites fact ids (`[wiki] citation_level`), shown as footnotes | where it relies on a passage; quotes verified, others removed |
| Review | review policy (`[review]`) | none: committed to main, logged in `log.md`, checked by `intelkb check` |
| Agents may state it | yes, through the cited facts | no: orientation only (search layer `working`) |
| Pages | topics with summaries, concepts, comparisons, findings | overview, synthesis, narrative pages, `index.md` |

The working wiki is updated incrementally: `index.md` records which source versions the pages
reflect (`sources_seen`); new or changed sources update only the pages that share their entities or
keywords, the AI may start a few new pages per run (`[working_wiki]`), and the overview and synthesis
are refreshed whenever anything changed.

## Components (intelkb package)

| Module | Role |
| --- | --- |
| `parsers` | File type routing; heading/slide/sheet/page segments; Docling for PDFs (headings, tables), Excel table walker; images to OCR/vision |
| `isolate` | Parses each file in its own process with a time limit and memory cap; repeated failures are quarantined |
| `hidden` | Strips hidden or white text from Word and PDF before the AI reads it, and flags it |
| `rtlfix` | Puts Hebrew/Arabic/Persian lines from PDFs and OCR back in reading order (PDFs store them in logical or visual order; decided per line) |
| `ocr` | Configurable OCR and vision adapters (OpenAI-compatible vision chat) |
| `confluence` | Bulk REST ingestion of spaces, changed pages only, attachments |
| `sources` | Source registry and immutable anchored snapshots (`sources/<id>/v<N>.md`) |
| `originals` | Keeps the original bytes of every source version, named by SHA-256 (local and/or Git LFS) |
| `cite` | Citation keys, verbatim quote verification, links, near-miss suggestions |
| `cards` | LLM retrieval cards with checks (ontology types, keyword grounding) |
| `facts` | Candidate extraction (small-model recipe: definitions, example, evidence-first JSON, quote snapping, verify pass) with verified quotes; promotion, dedupe, disputes, supersession by date, rechecks |
| `nli` | Claim checker (HHEM-2.1-Open on CPU): scores every fact and cited sentence; threshold calibration |
| `schemas` | JSON schemas of the LLM jobs and the reply validator (repair once, then quarantine) |
| `llm`, `prompts` | OpenAI-compatible LLM client (thinking off, structured output, fake LLM for tests); every prompt with a version |
| `entities` | Verified layer: entity files, aliases, resolution, graph neighbours, history |
| `ontology` | Reads the OWL/Turtle ontology and the standard vocabularies (`ontology/vocab`); relation-name mapping; lint (structure, versions, sizes) |
| `questions` | Competency questions: AI draft as a merge request, yes/no tests (`intelkb ontology-test`) |
| `ontology_ops` | Candidate-property queue, one-value rules from data (`ontology-stats`), migration of deprecated terms (`ontology-migrate`) |
| `schema` | `SCHEMA.md` per KB: the rulebook injected into every AI job; `get_schema` |
| `wiki` | Topic pages generated only from approved facts; claim-level fact ids, footnotes |
| `synthesis` | Concept pages, comparison pages and findings |
| `working` | Working wiki (`wiki/working/`): AI-owned overview, synthesis and narrative pages, not reviewed |
| `tradecraft` | Source grading, independent originators and circular reporting, time clocks and qualifiers, likelihood checker, owners and review-by (`docs/TRADECRAFT.md`) |
| `ach` | Analysis of Competing Hypotheses table from KB facts (`intelkb ach`) |
| `citations` | Citation levels (claim, sentence, paragraph), claim detection, footnotes, `claims` for agents |
| `textnorm` | Match keys for Hebrew, Arabic, Persian and English; prefix variants. Stored text is never changed |
| `embed`, `models` | Embedders (BGE-M3 ONNX by default, fastembed, API, fake); bundled model folders and their hash check |
| `index` | LanceDB: passages with two BM25 columns (`text_norm`, `text_lex`), n-gram names, and a `vectors` table with one embedding per window; one writer under the KB lock, compaction and clean-up |
| `search` | Multi-query rewriting, query translation and glossary synonyms (keyword lanes), optional learned-sparse lane, RRF fusion, federated RAG, de-duplication, optional re-ranker (`deep`), graph expansion; logs gaps; `explain` per lane |
| `rag_client` | Client for the Confluence RAG service over MCP, with login token |
| `answers` | `verify_answer` and the evidence table |
| `review` | Review policy: presets (shadow, balanced, strict, ai_first), per-kind modes, AI reviewer, audits, meaning check, decision log |
| `safety` | Detects instruction-like text aimed at AIs in documents; flagged items always go to a person |
| `revert` | Undoes what one reviewer approved in a period, as a merge request |
| `curator` | Validation, routing, agent proposals, approval stamping |
| `proposals` | Proposal branches that never clash: records their base, rebuilds them on a new main |
| `locks` | Per-KB write lock shared by threads and processes (nightly, poll, server) |
| `gitops` | Working clones, worktrees, push with retry, merge requests on 5 Git providers |
| `pipeline` | Ingest, nightly cycle, poll, digest |
| `reprocess` | Re-runs jobs for items made by an older prompt version or another model |
| `kblog`, `gaps`, `checks`, `usage` | `log.md` history; searches that found nothing approved; wider health checks; how often agents use each fact |
| `discover` | Profiling and AI proposals for ontology (one competency question at a time, standard terms, size caps), topics, settings, glossary |
| `evaluate` | Per-layer retrieval eval, answer grading, review-audit, stats |
| `export` | Verified layer as RDF (Turtle) with provenance; SHACL validation |
| `tracing`, `logsetup` | Langfuse tracing (or local trace files) without the SDK; log files shared by several processes |
| `auth` | MCP endpoint token and client IP allowlist |
| `backup` | Backup, restore and restore drill of each KB's local state |
| `doctor` | Checks settings, repos, endpoints, models, profile |
| `server` | MCP tools: 16 classic names, 14 new names (`[server] tool_names`), +1 `ach` (`[tradecraft] ach_mcp_tool`), +3 job tools (`next_job`, `submit_job`, `job_status`; `[agent_jobs] enabled`) |
| `language` | Writing language (he, en, mixed, both): prompts, companion `.en.md` pages, script detection |
| `notes`, `docx_export` | Citation notes from templates (footnotes or endnotes); Word export with real footnotes/endnotes and right-to-left paragraphs |
| `sourceinfo` | Intel item vs synthesis sources: item types, item ids taken from the item itself, item mentions in synthesis documents |
| `migrations` | Numbered data-format upgrade steps for `intelkb migrate` |
| `reportout` | `intelkb report-out`: status report safe to take outside (allow-listed fields, scrubbed messages) |
| `updatecheck` | `intelkb version --check-update`: what a new version changes, before updating |
| `cli` | The `intelkb` command line |
| `config`, `kb`, `mdstore` | Settings with profiles; one KB's repo, registry, entities, index; markdown + YAML files |

The benchmark for comparing knowledge systems is separate, in `bench/` (see `bench/README.md`).

## Search in several languages

Most material is Hebrew, some Arabic, Persian and English. Search never changes the stored
text; it compares *match keys* (`textnorm.py`):

- Hebrew: niqqud and cantillation ignored, final letters = regular letters, `צה"ל` = `צה״ל` = `צהל`.
- Arabic: diacritics and tatweel ignored, alef forms, yeh/alef maqsura, waw/yeh with hamza and
  teh marbuta unified. Persian: Arabic yeh and kaf = Persian yeh and kaf, half-space words
  indexed joined and split. Arabic-Indic and Persian digits = ASCII digits.
- A second keyword column holds light variants: Hebrew words without prefixes (ו ה ב ל מ ש כ),
  Arabic words without the article and conjunctions, Persian plurals without ها. A query for
  ירושלים finds בירושלים.
- Vectors: BGE-M3 by default (multilingual, cross-lingual: a Hebrew question finds English or
  Arabic passages). Long passages are embedded in windows with the title and section in front.
- Fusion: reciprocal rank fusion of exact words, variants, names and vectors; the user's own
  query counts double against LLM rewrites.
- Quotes are matched on the same keys (a quote typed without niqqud or with Persian letters
  still verifies) and the original passage text is stored as the quote.

## Processes on the KB PC

| Process | When | Writes |
| --- | --- | --- |
| `intelkb serve` | always (Task Scheduler) | proposal and finding branches (via worktrees), approved items under the policy |
| `intelkb nightly --all` | nightly window, below-normal priority | raw layers and approved items on main, proposal and wiki branches, index |
| `intelkb poll --all` | every 5 minutes | approval stamps on main, rebuilt proposal branches, index |

All three take the per-KB write lock before writing (`locks`); poll skips a busy KB, and an agent's
proposal waits up to 20 seconds, then is queued until the run ends. The server never switches the
main checkout; branches are built in `data/<kb>/worktrees/`. Only the lock holder writes to the
search index; readers keep searching. One process hosts all KBs and one embedding model.

## Data flow of one document

1. File detected (new hash) or Confluence page with a new version; original bytes kept.
2. Parsed in its own process; hidden text stripped and flagged; images to OCR/vision; snapshot
   `v<N>.md` saved with anchors; instruction-like text flagged.
3. Card generated and checked; flagged or sampled cards marked for review.
4. Facts extracted; each quote verified against the snapshot (failures discarded), checked by a
   second model call and scored by the claim checker; each gets an "as of" date.
5. Each candidate is routed by kind through the review policy: an extra source, a new fact, a
   supersession (newer value) or a dispute. Under `shadow` (default) everything goes to a merge
   request with the AI's verdict; kinds switched to `ai` are approved on main as `ai_verified`.
6. Reviewer merges → `poll` stamps `verified_by` with the merger, logs the decision, re-indexes →
   pages that depend on changed facts are regenerated next night.
7. If the source changes later: dependent facts become `needs_recheck`; quotes still present
   move to the new version automatically; vanished evidence is marked stale; findings that cite
   changed facts are flagged stale.

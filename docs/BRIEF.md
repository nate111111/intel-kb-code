# Intel KB: Brief

*Updated 2026-12-05. First approved 2026-12-05; this version reflects what is built in the repo now. Proposals still waiting for a decision are listed at the end and are not built. A designed, offline-readable copy is in `docs/BRIEF.html`.*

## TL;DR

- **What:** a closed-network knowledge base that T3's research agents search, cite and extend. AI builds it; people decide what counts as true, helped by an AI reviewer that starts in shadow mode.
- **Where:** one Windows PC (no GPU, no Docker), plain Python from an offline bundle (~2.5 GB with models). LLM, OCR and vision behind internal APIs; KB repos on the existing Git server.
- **Layers:** source snapshots (+ the original files) with cards → candidate facts → approved facts (one file per entity, no duplicates, history kept) → an approved wiki written only from approved facts. An optional AI-owned working wiki for orientation.
- **Traceable:** answer → fact → verbatim quote → snapshot passage → source → original file. Agents quote only through `cite`; answers cite claims as footnotes and end with an evidence table.
- **Hebrew first:** BGE-M3 vectors, Hebrew/Arabic/Persian normalisation, a prefix-aware keyword column, name n-grams and Confluence RAG, fused with RRF; card context before each passage, query translation and glossary synonyms for keyword search; an optional re-ranker and learned-sparse lane (off by default).
- **Governed:** a review policy decides who approves each kind of change. It starts in **shadow** (AI advises, people decide); kinds move to AI approval only when audits show it agrees with people. Every decision is logged and can be undone.
- **Runs itself:** nightly ingestion, rechecks of changed sources, a morning digest.
- **Next:** test on the Windows PC, then install inside, discovery on real data, a pilot of 50-100 documents.

## Goal and scope

Build a knowledge base that T3's research agents can search, cite and extend, running entirely inside the closed network. AI builds and maintains it; people decide what counts as true.

- **Users:** T3 research agents (lead, researchers, verifier, writer) and the people who review their work.
- **Sources:** mostly Hebrew; some Arabic, Persian and other Middle Eastern languages; some English. Word, PowerPoint, Confluence pages, PDFs (some scanned), spreadsheets.
- **Main product:** a deduplicated layer of approved facts with full traceability, not only a document index.
- **Non-goals for the pilot:** permission sync, voice input, a local LLM.

## Environment and services

| Component | Where it runs | Role |
| --- | --- | --- |
| KB host PC | i5, 16 GB RAM, no GPU, Windows, no Docker | Pipeline, index, MCP server, models on CPU |
| LLM (OpenAI-compatible API) | Inside the network | Cards, fact extraction, AI review, wiki pages, query rewriting |
| OCR API | GPU server, inside the network | Scanned pages and images only |
| Vision model API | Inside the network | Diagrams and images inside Word, PowerPoint and PDF |
| Embeddings | Bundled BGE-M3 on CPU (or an API) | Multilingual search |
| Claim checker | Bundled HHEM-2.1-Open on CPU | Checks that a quote supports its fact |
| Confluence REST API and RAG service (MCP) | Inside the network | Bulk ingestion; federated search |
| Existing Git server | Inside the network | KB repos, merge requests, original files via Git LFS |
| Langfuse | Inside the network, if it exists | Tracing; otherwise trace files on disk |

Which models the internal API offers is still open; the extraction and review models are picked inside with a test set.

Permissions: everyone with KB access may see everything (`access.enforce = false`); permission labels are stored on sources and facts so filtering can be switched on later. The MCP server requires a token when one is set (shared or per agent, with scopes and an audit log), and can limit clients by IP. See docs/GOVERNANCE.md.

## Architecture

<!-- DIAGRAM:architecture -->

Files in Git are the master copy; the index can always be rebuilt from them. Agents change the KB only through proposals that the review policy routes.

## Ingestion

Each file type has its own parser. Every file is parsed in its own process with a time and memory limit; repeated failures are quarantined.

| Source | Parser | Citation locator |
| --- | --- | --- |
| Word (.docx) | MarkItDown, split by headings | Heading path |
| PowerPoint (.pptx) | MarkItDown, split by slide | Slide number |
| Confluence page | REST API, storage format to markdown | Page ID + section + page version |
| PDF with text | Docling (headings, tables), pypdf fallback | Page + section |
| Scanned PDF page or image | OCR API | Page |
| Excel | Table walker (merged cells, several tables per sheet) | Sheet + table + rows |
| Markdown or text | As is, split by headings | Heading path |

The steps for every source:

1. Keep the original file (named by its SHA-256, locally and in Git LFS when the server allows), strip and flag hidden text, save an immutable anchored text snapshot.
2. The LLM writes a **document card**.
3. The LLM extracts **candidate facts** against the ontology, quote first, as checked JSON. Each quote is verified word for word in code; a second call checks each fact against its quote; the claim checker scores it.
4. Instruction-like text aimed at AIs is flagged; flagged items always go to a person.
5. Candidates are routed by the review policy; the index is updated.

**Images:** OCR text is quotable and labelled; a vision model's description is searchable but never quotable.

## Knowledge layers

1. **Sources:** originals, snapshots and cards. Never edited, only cited.
2. **Candidate facts:** atomic claims extracted by the LLM, each with a verified quote. Unreviewed.
3. **Approved facts:** one file per entity, with history. Statuses: `verified` (a person, two or more sources), `single_source` (a person, one source), `ai_verified` (the AI reviewer; agents say "AI-checked"), `disputed`, `superseded`, `needs_recheck`, `retired`.
4. **Approved wiki:** topic pages with summaries, concept pages (ideas found in two or more independent sources), comparison pages and findings (agents' answers that passed `verify_answer` and were approved). Written only from approved facts; every claim cites fact ids, shown as footnotes.
5. **Working wiki (optional):** overview, synthesis and narrative pages the AI writes and maintains itself, Karpathy-style. Not reviewed; agents use it only for orientation.

Each KB repo has a **`SCHEMA.md`**: the rulebook every AI job reads (page types, naming, citation and writing rules, workflows, glossary). It changes only through a merge request a person approves.

Rules that prevent duplicates and silent errors:

- **One ID per entity;** aliases hold every spelling, matched across scripts on normalised keys.
- **A fact's identity is entity + property + value;** the same fact from a new source adds evidence, never a second fact.
- **Change over time:** a newer value for a single-valued property **supersedes** the old one (dates come from the documents); the same or unknown dates make a **dispute** for a person.
- **Retired and superseded, never deleted.**

## Traceability

| Link | Where it lives | What guarantees it |
| --- | --- | --- |
| Answer → fact / passage | `[f-…]` and `[doc-…@vN#anchor]` markers | `verify_answer` resolves every marker and flags uncited claims |
| Fact → quote | `evidence` in the entity file | quotes checked at extraction, proposal and `intelkb check` |
| Quote → passage | citation key `doc-…@v3#p12.s4` | anchor exists in the immutable snapshot |
| Passage → source and original | `source.yaml`, kept original file | content hashes, version history |
| Who approved | `verified_by`, `review/decisions.jsonl` | stamped from the merge commit or the AI reviewer |
| How it was produced | `extracted_by` | model, prompt version, date |

## Search

One `search` tool fuses everything with reciprocal rank fusion; the user's own query counts double.

1. **Query rewriting** by the LLM (1 variant in the pilot profile, 3 in full).
2. **Keywords:** two BM25 columns: exact forms, and light variants (Hebrew prefixes, Arabic article, Persian plurals). Hebrew niqqud, final letters, Arabic and Persian letter variants are normalised.
3. **Names:** an n-gram index on names and aliases.
4. **Meaning:** BGE-M3 vectors, one per window of each passage, title and section in front. A Hebrew question finds English or Arabic passages.
5. **Confluence RAG** via MCP, labelled unverified.
6. **Graph expansion:** top entities add their approved neighbours.

Searches that find nothing approved go to a gap log, which the digest groups into "facts missing" and "not covered".

## Review and trust

| Preset | What happens |
| --- | --- |
| `shadow` (default) | The AI reviewer gives a verdict on every change; a person decides everything through merge requests |
| `balanced` | The AI approves routine kinds; disputes, retirements and ontology go to a person; 10% audit |
| `strict` | A person approves everything, no AI advice |
| `ai_first` | The AI handles every kind except ontology |

- **Switch kind by kind:** `intelkb review-audit` measures agreement with people per kind of change and says when a kind can move from shadow to AI.
- **Meaning check:** the claim checker (and a sampled LLM check) catches sentences that overstate their facts.
- **Hidden instructions:** document text is always passed to the AI as data; flagged text forces a person.
- **Undo:** `intelkb revert --by ai --since <date>` undoes a period of approvals through a merge request.
- **Merges in Git:** the bot pushes approved changes to `main`; people merge merge requests; proposal branches are rebuilt instead of clashing.
- **Daily routine:** 15 minutes each morning ([REVIEWER_ROUTINE.md](REVIEWER_ROUTINE.md)).

<!-- DIAGRAM:review -->

## Agents and MCP tools

All T3 agents connect to one MCP endpoint, `http://<kb-pc>:8765/mcp`, with a token. 16 tools:

| Tool | What it does |
| --- | --- |
| `get_schema`, `topic_tree`, `get_topic`, `list_pages` | Rulebook, map of the knowledge, sourced pages |
| `search` | Fused search across layers and Confluence RAG |
| `get_entity`, `find_facts` | Approved facts, aliases, neighbours, history on request |
| `explain_fact` | Quotes, sources, original file and approver behind a fact |
| `read_source` | A passage by citation key, with context |
| `cite` | Verify a quote, get its key and link |
| `verify_answer` | Check a draft answer, build the evidence table |
| `propose_change` | Propose a fact; routed by the review policy |
| `propose_finding` | Save a verified answer as a finding |
| `report_wrong_fact` | Report a fact as wrong; a person checks it (docs/INCIDENTS.md) |
| `export_docx` | Write a page, finding or answer as a Word file with real footnotes or endnotes |
| `list_kbs` | Knowledge bases on this server |

Search, entity, fact, page and answer-check tools take `response_format` (`concise` or `detailed`);
lists page with `cursor`; every result names its KB; hits and passages carry a `proof` (hashes and
provenance). `[server] tool_names = "new"` swaps the three list tools for one `browse` and renames
`get_topic`, `read_source`, `cite` to `read_page`, `read_passage`, `cite_quote` (14 tools); switch
only after `intelkb agent-eval` shows it helps. A pointer-only access level (ids and locations, no
text) is built and off by default. With `[agent_jobs] enabled = true` three more tools appear for
KB worker agents: `next_job`, `submit_job`, `job_status` (docs/AGENT_JOBS.md).

## Profiles and options

`[kb_profile] name = "pilot"` (default) turns on the core only: facts, shadow review, topic wiki, gap log, checks, eval. `full` adds concept and comparison pages, findings and the working wiki. Any setting in `config/settings.toml` wins (all options: `docs/OPTIONS.md`).

| Setting | Default | Alternatives |
| --- | --- | --- |
| `review.preset` | `shadow` | `balanced`, `strict`, `ai_first`; per kind in `[review.kinds]` |
| `facts.change_handling` | `supersede_if_newer` | `dispute` |
| `embeddings.local_model` | `bge-m3` | fastembed models (e.g. Qwen3-Embedding-0.6B), `api`, `none` |
| `parsers.pdf` | `docling` | `pypdf` |
| `meaning.engine` | `hhem` | `llm`, `off` |
| `sources.keep_originals` | `both` (local + Git LFS) | `local`, `git_lfs`, `none` |
| `wiki.citation_level` | `claim` | `sentence`, `paragraph` |
| `git.provider` | `gitlab` | `gitea`, `github`, `bitbucket_server`, `azure_devops`, `none` |
| `server.require_token` | `auto` (when set or tokens issued) | `true`, `off` |

## Operations

- **Scheduling:** Task Scheduler: server at logon, nightly (every N days), poll every 5 minutes.
- **Tracing:** Langfuse when configured, otherwise trace files on disk.
- **Reprocess:** `intelkb reprocess` re-runs only items made by an older prompt or model.
- **Backups:** `intelkb backup`, a monthly restore drill (`scripts\restore_test.ps1`).
- **Logs and history:** `log.md` per KB, review decision log, morning digest.

## Measurement

- **Pilot:** `intelkb eval` scores each layer separately (approved facts, wiki, passages, cards, combined) so the pilot shows what each layer adds. `docs/PILOT_MEASUREMENT.md` has the method.
- **Comparison with other systems:** `bench/` runs friends' systems and baselines on the same documents and questions, blind-judged, with quotes checked against the raw files.

## Delivery and install

1. On an internet-connected Windows PC: `scripts\build_offline.ps1` (wheels, BGE-M3, Docling and HHEM models, Python 3.12, MinGit, VC++ runtime, checksums, hash-locked requirements, SBOM), then `scripts\windows_selftest.ps1`.
2. Copy the folder in; `scripts\install.ps1 -CheckOnly` shows what is on the PC; `scripts\install.ps1` installs only what is missing.
3. Follow `docs/INSIDE_CHECKLIST.md`: settings, service tests, `doctor`, a first small run, server and agents, discovery, pilot, scheduling.

All dependencies are open source (MIT, Apache 2.0, BSD and similar); see `docs/LICENSES.md`.

## Status and open items

- [x] Built: package, Windows scripts, offline bundle, review policy, synthesis, working wiki, Hebrew-first search, Docling, claim checker, safety, backups, benchmark. Tests pass on Linux.
- [x] Built: writing-language setting (Hebrew, English, mixed, both; the pilot writes both) and Word-style citations with intel item ids (footnotes or endnotes, `export-docx`).
- [x] Data format versioning and `intelkb migrate`.
- [ ] Windows PC: the bundle build passed on the Windows PC (448 s, 2,580 MB); the install stopped at the vulnerability scan, fixed; re-run pending.
- [ ] Inside: which models exist, Git server type and token, OCR and vision shapes, Confluence RAG fields, intel item types and ID formats, the citation format from the internal skill.
- [ ] **Pending decisions** (proposed, not built): research groups A3-J (search extras, names across scripts, ontology method, review measurements, intelligence tradecraft, agent tools, measurement, governance, lessons from a friend's system). See `docs/research/DECISIONS_PENDING.md`; decisions already made are in `docs/DECISIONS.md`.

Move to a VM when more agents run at once than the PC keeps up with, or when sources outgrow the pilot. A local LLM would need a GPU.

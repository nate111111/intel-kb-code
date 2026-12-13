# Research findings and proposed changes (2026-12-05)

Ten web research reports checked the design. Full reports with sources: `docs/research/01–10`. Figures are as reported by the sources; preprints and vendor claims are marked in the reports.

Files in this folder:

| File | What it is |
| --- | --- |
| `RESEARCH.md` | This summary: what the research confirms, fixes, proposals |
| `DECISIONS_PENDING.md` | The proposals A3–J explained one by one, with a decision table to fill |
| `01`–`10` | The ten research reports (table below) |
| `KARPATHY_LLM_WIKI_COMPARISON.md` | Our KB vs Karpathy's LLM wiki, and what we took from it |
| `CORPUSSERVICE_REVIEW.md` | Review of a friend's retrieval system (CorpusService) and what we take from it (group J) |

Decisions already made, and why: `../DECISIONS.md`.

| # | Report |
| --- | --- |
| 01 | Similar systems (Karpathy wiki, GraphRAG, LightRAG, Graphiti/Zep, Cognee, Mem0, Letta, LlamaIndex, Wikidata…) |
| 02 | Checking claims, trusting an AI reviewer, prompt injection |
| 03 | Measuring and comparing KB systems |
| 04 | Risks on Windows and in operations |
| 05 | Hebrew-first multilingual search offline (Hebrew, Arabic, Persian, English) |
| 06 | Ontology drafting and entity resolution |
| 07 | Tool design for research agents |
| 08 | Document parsing and extraction with small models |
| 09 | Reviewer workflow and intelligence tradecraft |
| 10 | Governance, security, data lifecycle, long-term operations |
| 11 | Tradecraft for the KB: standards, evidence, pitfalls (background for docs/TRADECRAFT.md, group F built) |

## 1. What the research confirms

- **Keep raw passages next to facts and wiki.** Extracted facts replacing text lost 16–22 points; both together ≈ text alone. A wiki alone scored 0.64 vs 0.89 for routed retrieval. Facts alone (KG triples) 0.39 vs 0.89. Our fused search is right; measure per layer.
- **Hybrid search + re-ranking is the proven pattern for Hebrew** (national Hebrew retrieval challenge winner).
- **Human + AI review beats AI alone**, but humans drift toward the AI's suggestion. Shadow mode first is right; the review screen must counter automation bias.
- **Small models are lenient reviewers and weak at names across scripts**; self-reported confidence is unreliable. Model size matters: 12–27B models extract far better than 8B.
- **Quote checks prove provenance, not truth or meaning.** Poisoned documents pass them.
- **Our own build fits one Windows PC better than heavy frameworks** (GraphRAG in maintenance mode, LightRAG needs ~30B models, Graphiti/Neo4j/TrustGraph need servers, Cognee's production store is paid).
- **Langfuse self-hosting needs Docker** — only if a server already exists inside.

## 2. Fixes (bugs, security; no design decision needed)

| # | Fix | Report |
| --- | --- | --- |
| F1 | Pin `mcp>=2.2,<3`, `pypdf>=6.21.2`, exact tested `lancedb`; hash-locked requirements; SBOM; `pip-audit` + offline `osv-scanner` in the bundle | 04, 10 |
| F2 | Embedding windows that fit the model (today half of each chunk is never embedded) | 04, 05 |
| F3 | Text normalisation for Hebrew, Arabic, Persian (niqqud, harakat, final letters, alef/yeh/kaf variants, ZWNJ, bidi and zero-width characters, digits) for indexing, quote checks and names | 04, 05 |
| F4 | LLM calls: thinking off for structured jobs; JSON-schema output when supported; evidence-first field order; validate → one repair retry → quarantine | 04, 08 |
| F5 | Parse each file in a subprocess with timeout and memory cap | 04 |
| F6 | LanceDB: single writer under the KB lock, `optimize()` after writes, old-version clean-up | 04, 10 |
| F7 | Embedding model hash check at start; cache only in the bundle | 04 |
| F8 | MCP: allowed Host/Origin list; read-only annotations; actionable error texts; every result well under 50,000 characters (Claude Code saves larger results to a file) | 04, 07 |
| F9 | Strip and flag hidden text in Word/PDF | 04 |
| F10 | Langfuse: local JSONL traces when no server exists | 04 |
| F11 | Log rotation that works with several processes on Windows | 10 |

## 3. Proposals (design changes — need approval)

### A. Search (Hebrew first)
- **A1 Replace the embedding model with BGE-M3** (int8 ONNX, MIT, 8k tokens): best Hebrew evidence (MKQA Hebrew Recall@20 63.4 vs 37.4 for multilingual-e5-base), strong Arabic/Persian, cross-lingual. Bundle +~0.6 GB. Test Qwen3-Embedding-0.6B and Dicta's Hebrew model against it inside.
- **A2 Hebrew-aware keyword search:** second index column with Hebrew prefix variants (ו ה ב ל מ ש כ), later Dicta's lemmatiser; Arabic light stemming; Persian normaliser; ICU tokenizer.
- **A3 Optional re-ranker** (bge-reranker-v2-m3 int8, Apache-2.0) on the top 20–30 as "deep search" (~2–5 s on CPU).
- **A4 Chunks of ~350–450 tokens with the document/section path in front; one LLM summary per document prefixed to its chunks** (cheap version of contextual retrieval).
- **A5 Query translation** (small LLM) only for keyword and name lookups in other languages.
- **A6 RRF tweak:** original query weighted double.

### B. Names and entities
- **B1 Cross-script name matching:** transliteration → consonant skeleton → n-gram index; Beider-Morse/Double Metaphone; aliases in every script with language tags.
- **B2 Probabilistic matching with common-name down-weighting** (Splink, MIT) instead of fixed fuzzy thresholds; entity type as a hard block; system designators must match.
- **B3 Merges never automatic on name evidence alone; reversible merges; never-merge list; split support.**

### C. Ontology
- **C1 Discovery starts from 15–40 competency questions; one question at a time; size caps (~25 classes, ~40 properties).**
- **C2 Reuse standard vocabularies:** W3C ORG (organisations, units, posts, memberships), PROV-O, SKOS, schema.org; Wikidata ids as mappings.
- **C3 Relation names fixed after approval** (EDC method); unknown relations go to a candidate queue, not silently added.
- **C4 One-value-only rules decided from extracted data, not the AI.**
- **C5 Ontology versioning** (version stamp on facts, deprecate-not-delete, replaced-by links).

### D. Parsing and extraction
- **D1 Docling for PDFs** (MIT; markitdown recovers no PDF headings and few tables). Bundle +~1 GB (PyTorch CPU). Keep markitdown for Word/PowerPoint/Confluence.
- **D2 New Excel reader** (merged cells, several tables, row text).
- **D3 Extraction recipe for small models:** ontology with definitions, 1–2k-token chunks, quote first, constrained JSON, second verify call per fact.
- **D4 Fixed decision per new fact:** add / update / duplicate / conflict, compared only with facts on the same entity and property.
- **D5 Better cards:** verified generated questions, scope line, entity ids.

### E. Review and trust
- **E1 Automatic meaning check on every fact** with a small CPU model (HHEM-2.1-Open, Apache-2.0, ~0.1B; or MiniCheck, MIT), threshold set on 300–500 labelled pairs. Bundle +~0.3–0.7 GB.
- **E2 Route on a calibrated score** (meaning-check score + agreement across 3 samples + rules), not the AI's stated confidence.
- **E3 Stricter switch rule from shadow to AI:** Scott's pi / AC1 ≥ 0.8, false-approval upper bound below a set limit on ≥ 300 human-rejected items per kind, stable two periods; audit = max(10 %, minimum per kind); automatic fallback to shadow.
- **E4 Canary and planted errors** in review batches; reviewer catch rate tracked.
- **E5 Review screen against automation bias:** evidence first, AI verdict hidden until the reviewer's provisional call; batches ~70 % risky, ~20 % random audit, ~10 % planted; 10–15 items per session with a hard stop; counter-evidence on a sample; reject with reason code; 5–10 % double review.
- **E6 Safer defaults when switching to AI:** AI may approve only additive, cited facts; merges, aliases and supersessions stay with people.
- **E7 Optional second reviewer model from another family.**

### F. Intelligence tradecraft
- **F-1 Source grading:** reliability A–F and information credibility 1–6, graded separately; originator, access, motivation note.
- **F-2 Real corroboration:** "verified" needs ≥ 2 independent originators, not 2 documents; circular-reporting detection (shared upstream source, near-duplicate wording, KB citing itself).
- **F-3 Time:** as_of / reported_at / extracted_at, valid_until or review_by; two time dimensions (true in the world vs known to the KB); Wikidata-style ranks (preferred / normal / deprecated).
- **F-4 Findings language:** fixed probability terms (UK PHIA yardstick) with ranges, confidence H/M/L with rationale, linter for vague hedges and mixed confidence/likelihood, source summary statement, change log.
- **F-5 ACH support:** hypotheses × evidence table from KB facts with diagnosticity; coherent probabilities.
- **F-6 Owners and re-check dates;** verification expires.

### G. Agent tools
- **G1 `response_format` concise/detailed, pagination, smaller defaults** (find_facts 20), size caps with narrowing hints.
- **G2 Less overlap:** get_entity with a property filter; clearer boundaries for list_pages/topic_tree/list_kbs.
- **G3 Enums for layers/status/kind; kb echoed in results; did-you-mean errors.**
- **G4 Agent workflow rules in AGENTS.md:** effort by difficulty, broad → narrow, trust order, quote from read_passage only, researchers return ≤ 2k-token summaries, writer + verifier loop.
- **G5 Agent eval:** pass^k over repeated runs, trajectory metrics from traces.

### H. Measurement
- **H1 Pilot ~60 questions; friend comparison 150–250** (≥ 25 per type), frozen held-out set written from raw documents.
- **H2 Paired statistics** (bootstrap / McNemar), clustering by source document, Holm correction; judge position-swap check; two people's agreement measured first.
- **H3 New metrics:** refusals on answerable questions, outdated answers, all-evidence recall, run-to-run variance, tokens per question, fact-layer coverage.
- **H4 Long-context baseline** (whole chunk in context) in the friend comparison.

### I. Governance and operations
- **I1 One token per agent** with read / propose scopes, stored hashed, rotated; audit log of every tool call with returned fact ids.
- **I2 Signed bundles** (minisign) and side-by-side install with one-step rollback.
- **I3 Two-tier deletion:** retract (history kept) vs legal purge (history rewrite + server clean-up); legal-hold list; retention classes.
- **I4 Labels now for future permissions:** classification, need-to-know tags, owner on sources and facts.
- **I5 MCP server as a Windows service (WinSW, MIT);** watchdog, nightly canary question, `last_success` per job.
- **I6 Incident runbook** (bad fact, leaked token, corrupt index, bad bundle); "report wrong fact" tool.
- **I7 Secrets in Windows Credential Manager / DPAPI** instead of environment variables.

## 4. Tests to run on the Windows PC (added to the checklist)

Clean offline install with no network; missing VC++; Storage Sense then model load; nightly and poll together, killing the indexer mid-write then `index --rebuild`; MCP soak (5–10 agents, 8 h) and auth rejections; Hebrew/Arabic/Persian/mixed queries; a 200-page PDF and a 100-slide deck; Task Scheduler logged off, after reboot, after a missed run; a path over 260 characters; Git timing with/without Defender exclusion; Obsidian with a large Hebrew vault.

## 5. Tests to run inside on real data

Embedding models (BGE-M3 vs Qwen3-0.6B vs Dicta vs MiniLM) on 50–100 Hebrew queries plus Arabic/Persian/English; keyword variants; re-ranker on/off; extraction models (Qwen3-8B/14B, Gemma-3-12B/27B, Mistral-Small) on a gold set of ~300 facts including Hebrew; name matching on labelled pairs; AI reviewer in shadow mode.

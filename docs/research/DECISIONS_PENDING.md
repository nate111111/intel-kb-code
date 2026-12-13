# Intel KB: research synthesis and design decisions (all decided and built)

2026-12-05 · offline copy of the decisions doc

**Status (Dec 2026): all groups A3-J are decided by Nate and built.** Optional parts are off by default; items that are on although optional were confirmed by Nate on Dec 6, 2026 (listed for confirmation in [../SETUP_AND_ADJUST.md](../SETUP_AND_ADJUST.md) Part 3. Decisions and adjustments: [../DECISIONS.md](../DECISIONS.md). The text below is kept as the explanation of each proposal.

Ten web research reports confirm the KB's core design and point to 48 design changes in ten areas (A–J). This doc explains each area and the decision per proposal. Full reports: `01`–`10` in this folder; summary in [RESEARCH.md](RESEARCH.md). Decided and built work is logged in [../DECISIONS.md](../DECISIONS.md).

## How to read this

Each section has three parts: what the research found, the proposals that follow from it, and a recommendation with the trade-off.

Already decided or built (not in this doc): the 11 security and bug fixes, BGE-M3 embeddings for Hebrew search, Docling for PDFs, the claim-checking model (HHEM), Hebrew/Arabic/Persian normalisation and prefix handling, the Excel reader, the small-model extraction recipe, the writing-language setting (Hebrew, English, mixed, both) and Word-style citations with intel item ids.

What the research confirms about the current design:

- Keep raw passages next to facts and wiki. Facts replacing text lost 16–22 points in one study; both together matched text alone.
- Hybrid search plus re-ranking is the proven pattern for Hebrew.
- Humans plus an AI reviewer beat the AI alone, but humans drift toward the AI's suggestion. Shadow mode first is right.
- Small models are lenient reviewers and weak at names across scripts. Models of 12–27B extract far better than 8B.
- Our own build fits one Windows PC better than GraphRAG, LightRAG, Graphiti, Neo4j or Cognee.

## Decisions at a glance

| # | Proposal | Recommendation | Decision |
| --- | --- | --- | --- |
| A3 | Optional re-ranker ("deep search") | Build, off by default | Decided Dec 2026: built; off by default (`[search] rerank = "off"`) |
| A4 | Document summary in front of each chunk | Build | Decided Dec 2026: built |
| A5 | Query translation for keyword and name search | Build | Decided Dec 2026: built; on by default; confirmed Dec 6 |
| B1 | Cross-script name matching | Build | Decided Dec 2026: built |
| B2 | Probabilistic matching, common names down-weighted | Build | Decided Dec 2026: built |
| B3 | No merges on name alone; reversible merges | Build | Decided Dec 2026: built; alias tables optional, off |
| C1 | Ontology from analysts' questions, size caps | Build | Decided Dec 2026: built |
| C2 | Reuse standard vocabularies (W3C ORG, PROV-O, SKOS) | Build | Decided Dec 2026: built |
| C3 | Fixed relation names after approval | Build | Decided Dec 2026: built; LLM confirmation optional, off |
| C4 | One-value rules from data, not the AI | Build | Decided Dec 2026: built |
| C5 | Ontology versioning | Build | Decided Dec 2026: built |
| D4 | Fixed decision per new fact (add, update, duplicate, conflict) | Build | Decided Dec 2026: built; on by default (`decision = "llm"`); confirmed Dec 6 |
| D5 | Better document cards | Build | Decided Dec 2026: built; question quote check on; confirmed Dec 6 |
| E2 | Route on a calibrated score | Build | Decided Dec 2026: built; on (3 samples); confirmed Dec 6 |
| E3 | Stricter rule to leave shadow mode | Build | Decided Dec 2026: built; on; confirmed Dec 6 |
| E4 | Planted errors to test reviewers and the AI | Build | Decided Dec 2026: built; no planted errors in Nate's batches; stress tests only |
| E5 | Review screen against automation bias | Build | Decided Dec 2026: built; on; confirmed Dec 6 |
| E6 | AI may approve only additive, cited facts | Build | Decided Dec 2026: built; on (`ai_scope = "additive"`); confirmed Dec 6 |
| E7 | Second reviewer model from another family | Optional, off | Decided Dec 2026: built; off by default |
| F1 | Source grading (reliability A–F, credibility 1–6) | Build | Decided Dec 2026: built; AI grading on; confirmed Dec 6 |
| F2 | Verified needs 2 independent originators | Build | Decided Dec 2026: built |
| F3 | Time fields, two time dimensions, ranks | Build | Decided Dec 2026: built |
| F4 | Fixed probability language in findings | Build | Decided Dec 2026: built |
| F5 | ACH table from KB facts | Build | Decided Dec 2026: built; AI drafting and MCP tool off by default |
| F6 | Owners and re-check dates | Build | Decided Dec 2026: built |
| G1 | Short/detailed answers, paging, smaller defaults | Build | Decided Dec 2026: built |
| G2 | Less overlap between tools | Build | Decided Dec 2026: built; new tool names off by default |
| G3 | Fixed value lists, did-you-mean errors | Build | Decided Dec 2026: built |
| G4 | Research workflow rules for agents | Build | Decided Dec 2026: built |
| G5 | Evaluating how agents use the KB | Build | Decided Dec 2026: built; judge off by default |
| H1 | Question counts: pilot 60, comparison 150–250 | Build | Decided Dec 2026: built |
| H2 | Paired statistics, judge checks | Build | Decided Dec 2026: built |
| H3 | New metrics (refusals, outdated answers, coverage) | Build | Decided Dec 2026: built |
| H4 | Long-context baseline in the comparison | Build | Decided Dec 2026: built; `auto`; confirmed Dec 6 |
| I1 | One token per agent, audit log | Build | Decided Dec 2026: built; open by default (no tokens until issued); audit on |
| I2 | Signed bundles, rollback | Build | Decided Dec 2026: built; signature enforced only once a public key is placed; releases optional |
| I3 | Two-tier deletion, legal hold | Build | Decided Dec 2026: built; retention off by default |
| I4 | Permission labels now | Build | Decided Dec 2026: built; filtering off by default |
| I5 | Server as a Windows service, watchdog | Build | Decided Dec 2026: built; service off by default (`mode = "task"`); watchdog task on request |
| I6 | Incident runbook, report-wrong-fact tool | Build | Decided Dec 2026: built; reports never change facts by themselves |
| I7 | Secrets in Windows Credential Manager | Optional | Decided Dec 2026: built; off by default (`store = "env"`) |
| J1 | BGE-M3 learned-sparse lane | Build after checking the export | Decided Dec 2026: built; off until checked inside |
| J2 | Index generations with an atomic swap | Build | Decided Dec 2026: built; always on, no switch |
| J3 | Proof attached to every search hit | Build | Decided Dec 2026: built; on; confirmed Dec 6 |
| J4 | Chunks never cross a page | Build | Decided Dec 2026: built |
| J5 | Pointer-only access level | Build, off by default | Decided Dec 2026: built; off by default |
| J6 | Curated synonym and alias expansion | Build | Decided Dec 2026: built |
| J7 | Settings that cannot silently do nothing | Build | Decided Dec 2026: built |
| J8 | Re-ranker reads the whole chunk | Build with A3 | Decided Dec 2026: built |

Note: some of G1/G3 (size caps with paging, did-you-mean errors) and J7 (a settings audit test, a doctor warning for unbuilt options) were already built as bug fixes; the proposals cover the rest.

## A. Search in Hebrew first

The search core is decided (BGE-M3, Hebrew prefixes, normalisation); three extras remain, and all three are recommended.

### What the research found

- **The previous embedding model was not built for search.** It is a paraphrase model that reads only 128 tokens, so about half of each passage was never searched by meaning. BGE-M3 scored 63 vs 37 for the next common option on a Hebrew retrieval test, and works across Hebrew, Arabic, Persian and English.
- **The winner of the national Hebrew retrieval challenge** combined several embedding models, keyword search (15% weight) and a re-ranker on the top 250 results. Hybrid search plus re-ranking is the proven pattern for Hebrew.
- **Hebrew attaches prefixes** (ו ה ב ל מ ש כ): "בירושלים" does not match "ירושלים" in plain keyword search. Prefix variants fix most of this; Dicta's Hebrew lemmatiser fixes more and runs offline.
- **Context in front of each chunk helps a lot.** Anthropic's tests: adding 50–100 tokens of document context to each chunk cut retrieval failures by 35%, and by 49% with keyword search. A re-ranker on top took it to 67%.
- **Translating documents does not help** meaning-based search across languages. Translating the *query* helps keyword and name search in the other language.

### Proposals

**A3. Optional re-ranker ("deep search").** A second model (bge-reranker-v2-m3, Apache-2.0, ~0.6 GB) re-orders the top 20–30 results by reading each against the question.
- Gain: the biggest single quality step in the Hebrew challenge and in Anthropic's tests.
- Cost: about 2–5 seconds per search on the KB PC's CPU, and +0.6 GB in the bundle.
- Recommendation: build it, off by default; agents turn it on per search for hard questions (`deep=true`). Measure the gain in the pilot before making it default.

**A4. Document summary in front of each chunk.** One model call per document writes a 2–3 sentence summary plus its main names; that text is put in front of every chunk before indexing. The section path is already added for free.
- Gain: a cheap version of contextual retrieval; helps chunks that make no sense alone.
- Cost: one model call per document, once at ingest. Recommendation: build.

**A5. Query translation for keyword and name search.** When an agent searches in Hebrew, a small model also translates the query into Arabic, Persian and English, used only for keyword and name search.
- Gain: finds Arabic or Persian documents that mention an exact name or term.
- Cost: one short model call per search; can be turned off. Recommendation: build, on by default.

## B. Names and entities across scripts

Matching the same person, unit or system across Hebrew, Arabic, Persian and Latin spellings is where small models fail most; all three proposals are recommended.

### What the research found

- **The KB merges entities by string similarity** (92% merge, 80% review). That fails both ways: different scripts never match, and common names (Cohen, Mohammed, Levi) over-merge different people.
- **Small models collapse on non-Latin names.** In a 2026 study a 7B model's accuracy at "same person?" fell from 35% to 8.5% in a non-Latin script. Romanising alone did not fix it. Hebrew and Arabic were not tested, so this is likely but unproven for us.
- **Transliteration first, then phonetics works.** Phonetic methods became competitive only after converting to Latin letters; for Hebrew, transliteration-based methods did best.
- **Common names need lower weight.** Splink (MIT, offline) weights a match on a rare name more than on a common one.
- **Cleaning a graph afterwards takes weeks.** One team mapped 360 relation labels down to 80; entity resolution mattered more than any other step in another study.

### Proposals

**B1. Cross-script name matching.** Each name gets a comparison key: transliterate to Latin, drop vowels and letters like alef and ayin, merge similar sounds (k/q/kh, v/w/b, s/z/ts, t/th). Keys go in an n-gram index; phonetic codes (Beider-Morse, Double Metaphone) are a second key. Aliases are stored in every script with a language tag (he, ar, fa, en, he-Latn). Gain: "חאמד", "حامد", "Hamed" and "Hamid" land on the same key. Cost: small.

**B2. Probabilistic matching with common names down-weighted.** Weighted evidence per entity type: people (name key, surname, initials, aliases, birth year, shared organisations, same source); organisations (name without generic words, acronym, parent, site); systems (model and version must match; "Mk 2" vs "Mk 3" never merge). Entity type is a hard wall. Cost: 200–400 reviewed name pairs inside to tune; Splink adds one package.

**B3. No merges on name evidence alone; merges reversible.** An automatic merge needs a strong name match **and** a second signal (shared ID, alias or neighbour) **and** a name that is not common. Everything else goes to a person. Merges are recorded and can be undone; facts can be split back; a "never merge" list stops repeats. The model may suggest a match but never reject one across scripts on its own. Recommendation for B1–B3: build all three.

## C. Ontology

AI-drafted ontologies need firm structure and limits; all five proposals are recommended.

### What the research found

- **AI drafts are bloated and error-prone.** About 40% of what a large model proposed was unnecessary; common errors were several domains or ranges per property, wrong inverses, loops.
- **Small models cope only with small type sets**; relation discovery was the hardest task (best score 0.08 in a 2024 challenge).
- **"Only one value" rules are the weakest part**: best exact score about 0.32; simple statistics beat the AI.
- **Modelling one question at a time works better**: about 60% smaller prompts and better results.
- **Relation names sprawl unless fixed.** The EDC method shrank 529 relations to 200 with almost no loss in precision.
- **Standard vocabularies already cover organisations**: W3C ORG, PROV-O.

### Proposals

**C1. Discovery starts from analysts' questions, with size caps.** You and analysts write 15–40 questions the KB must answer; the AI models one at a time; every element traces to a question and appears in ≥ 3 sample documents. Caps: ~25 classes, ~40 properties, depth 3, ≤ 7 sub-topics per topic. The questions become yes/no tests.

**C2. Reuse standard vocabularies** as a fixed upper layer the AI may only extend: W3C ORG (organisation, unit, post, membership with dates, role, site, rename or merger events), PROV-O (provenance), SKOS (labels in every script; topic tree), schema.org/FOAF (person, place, event, dates, system); Wikidata ids only as optional mappings.

**C3. Relation names fixed after approval**; anything new goes to a "candidate property" queue for the next ontology version.

**C4. One-value rules decided from data**: a pilot extraction counts how often each property has several values; a person confirms.

**C5. Ontology versioning**: facts record the ontology version; changed meanings get new names; old terms deprecated with "replaced by"; migration re-maps facts; analyst questions as regression tests.

## D. Parsing and extraction

The core is decided (Docling, Excel reader, small-model recipe); two proposals remain, both recommended.

### What the research found

- **PDF parsing was the weakest step**: the old parser scored 0.59 on a 200-PDF benchmark (no headings, few tables); Docling 0.88 at 1–3 s per page on CPU.
- **Model size matters more than prompt tricks**: 8B Llama 0.04, Gemma 12B 0.53, Gemma 27B 0.57 on ontology extraction; Gemma 27B 0.88 on a 2026 Hebrew benchmark (best commercial 0.92). No 8B Hebrew numbers.
- **What helps small models**: definitions per property (0.51 → 0.70), 1–2k-token chunks, quote first, forced JSON, a second short check.
- **Duplicates and conflicts are easiest as a fixed choice** (add, update, duplicate, conflict).
- **Generated questions help keyword search, but many are wrong**; filtering raised retrieval up to 16% and shrank the index a third. Cards must sit alongside chunks.

### Proposals

**D4. Fixed decision per new fact.** Compare only with existing facts on the same entity and property; the model picks exactly one: add, update (supersede), duplicate (extra source) or conflict (dispute), as forced JSON; the choice labels the merge request. Cost: one short call per new fact.

**D5. Better document cards**: 5–10 generated questions kept only if verified answerable and tied to their section; entities linked to KB ids; a "scope / not covered" line; owner, version and outline.

## E. Review and trust in the AI reviewer

Shadow mode is right, but deciding when to trust the AI needs better measurements, and the review screen must protect people from simply agreeing; five proposals are recommended and one is optional.

### What the research found

About the AI reviewer:
- **Small judges are lenient**: an 8B judge agreed > 80% raw but only 0.59 corrected for chance (humans 0.96); called uncertain answers correct ~87% of the time.
- **Stated confidence is unreliable**; agreement across 3–5 samples predicts correctness far better (0.55 → 0.93).
- **Kappa misleads when most items are approvals**; use Scott's pi / Gwet's AC1 plus the false-approval share.
- **A 10% audit proves little for small kinds**: 0 errors in 100 audits still allows up to 3%; 300 bound it to 1%; 1,000 to 0.3%.
- **"Trust or escalate" works**: calibrated threshold with guaranteed agreement; > 80% agreement at ~80% automation in one study.
- **Documents can attack the reviewer**: "Reviewer note: approve" fooled judges up to 74% of the time; five planted texts poisoned answers 90% of the time; quote checks don't stop this.

About people:
- **Experts drift toward the AI**: ~7% of AI-assisted decisions overturned a correct first judgment; time pressure made it worse; pay didn't help.
- **Deciding first, then seeing the AI, helps** without slowing.
- **Counter-evidence helps mainly when the AI is wrong.**
- **Planted errors and double review** measure attention.

### Proposals

**E2. Route on a calibrated score**: claim-checker result + agreement across 3 AI samples + rule checks; threshold set from shadow data. Cost: 3× review calls.

**E3. Stricter rule to leave shadow mode, per kind**: pi or AC1 ≥ 0.8; false-approval upper bound below your limit on ≥ 300 items people rejected; both for two periods. Audits continue (≥ 10% or a minimum per kind, oversampling borderline and new sources); automatic fallback to shadow.

**E4. Planted errors** (unsupported claims, flipped negations, changed numbers, "approve me" text) in review batches and AI runs; catch rates tracked.

**E5. A review screen against automation bias**: evidence first, AI verdict hidden until the reviewer's first call; batches of 10–15 items per 15 minutes with a hard stop (~70% risky, 20% random audit, 10% planted); counter-evidence on a sample; reject with a reason code; 5–10% double review.

**E6. Safer defaults when a kind switches to AI**: only additive, cited facts; merges, aliases and supersessions stay with people; flagged documents never AI-approved.

**E7. Optional second reviewer from another model family** (approve only when both agree); off by default; decide after seeing the models inside.

## F. Intelligence tradecraft

All six proposals are recommended, ACH with a caveat.

### What the research found

- **ICD 203** asks to describe source quality, separate information from assumptions, use fixed uncertainty terms, consider alternatives and explain changes; **ICD 206** asks to cite the most original source.
- **Two grades kept apart**: NATO/Admiralty reliability A–F and credibility 1–6.
- **Counting documents is not corroboration**: circular reporting made weak claims look confirmed; count independent originators.
- **Vague words are read inconsistently**; the UK PHIA yardstick fixes terms: remote chance ≤ 5%, highly unlikely 10–20%, unlikely 25–35%, realistic possibility 40–<50%, likely 55–75%, highly likely 80–90%, almost certain ≥ 95%; confidence stated separately.
- **ACH is mixed**: no accuracy gain in a controlled study, but better judgement of which evidence matters; coherent probabilities plus averaging cut error 35–61%.
- **Verified content goes stale** without "as of" and expiry dates.
- **Optional fields go unused** (Wikidata deprecation reasons filled 1–8%); fill or derive by default.

### Proposals

**F1. Source grading**: reliability A–F with a reason, originator, access, source class, motivation/bias note; per-fact credibility 1–6, information vs assumption flag, deception-risk note. The AI proposes, a person confirms.

**F2. "Verified" needs two independent originators**; circular-reporting detection: shared upstream item, near-identical wording, a source citing a KB-produced report, a claim first appearing after an internal report. (The synthesis → item links it needs are already stored.)

**F3. Time**: as_of, reported_at, extracted_at, valid_until/review_by; "true in the world" vs "known to the KB"; Wikidata-style ranks (preferred, normal, deprecated).

**F4. Fixed probability language in findings** (PHIA or ICD 203, your choice) with ranges and confidence plus reason; a checker for vague hedges and mixed confidence/likelihood; source summary line and change log.

**F5. ACH table from KB facts**: hypotheses × evidence with weights; most diagnostic evidence shown; single-source and stale evidence flagged; probabilities add to 100%. An analyst aid, not an accuracy promise.

**F6. Owners and re-check dates**; verification lapses until re-confirmed.

## G. Tools for research agents

Five proposals, all recommended; tool renames only after testing.

### What the research found

- **Claude Code limits**: a warning above ~10,000 tokens; results over 50,000 characters are saved to a file and the agent sees only a path. (Caps and paging were built as a fix.)
- **Overlap confuses agents more than tool count.**
- **Shorter answers work better** (72 vs 206 tokens in Anthropic's example); performance drops with input length.
- **Examples in descriptions help** (72% → 90% on complex parameters).
- **Good research agents scale effort**: 3–10 calls for simple facts, parallel sub-agents returning 1–2k-token summaries for hard questions.
- **Post-hoc citation works better** (75% vs 37% of claims); our `cite` and `verify_answer` follow it.
- **Agent runs vary**: 61% success on one try, under 25% eight times in a row.

### Proposals

**G1.** `response_format = concise | detailed` on search, get_entity, find_facts, get_topic, verify_answer; paging everywhere; smaller defaults.
**G2.** Less overlap: property filter on get_entity; one `browse` tool or clear boundaries for list_pages/topic_tree/list_kbs; tested renames (`cite_quote`, `read_passage`, `read_page`).
**G3.** Fixed value lists for layers, statuses and kinds; the KB named in every result; did-you-mean errors (partly built).
**G4.** Workflow rules in AGENTS.md: scale effort; broad then narrow; "no fact" ≠ "not true"; trust order; quote only from read passages; ≤ 2k-token researcher summaries; writer + verifier loop; disputes both sides; never outdated values as current.
**G5.** Agent evaluation: 20–50 real questions, repeated runs, graded on citations, required facts, "not in KB" answers, outdated values, calls, tokens, time, wrong-tool rate.

## H. Measurement and comparison with friends' systems

Four proposals, all recommended.

### What the research found

| Real gap between systems | Questions needed |
| --- | --- |
| 30 points | about 32 |
| 20 points | about 56 |
| 15 points | about 85 |
| 10 points | about 155–235 |
| 5 points | about 470 |

- ~8 questions per type gives anecdotes; small tests overstate effects.
- Grading each key fact (0–2) and repeating runs 3–5 times gets more from the same questions.
- Questions written from the KB favour the KB; write from raw documents, freeze a held-out set.
- LLM judges flip when answers swap places, and are lenient; measure two people's agreement first.
- Questions from the same document are not independent (can understate error more than threefold).
- Graphs win multi-hop and time questions; plain text wins single details and unanswerable ones; token cost varied ~400-fold.
- One outdated passage hurt more than six irrelevant ones; systems often refuse answerable questions (24–40%).

### Proposals

**H1.** Pilot ~60 questions (10 lookup, 10 multi-hop, 8 synthesis, 8 numeric, 8 change-over-time, 6 contradiction, 10 unanswerable); friend comparison 150–250, ≥ 25 per type, frozen held-out set.
**H2.** Paired statistics (bootstrap, McNemar), grouping by document, correction for several systems; judge order-swap check; two people's agreement first.
**H3.** New metrics: refusals on answerable questions, outdated answers, both sides on contradictions, all-evidence recall, run-to-run variation, tokens and time, key-fact coverage of the facts layer.
**H4.** Long-context baseline ("whole chunk in the prompt") if the data fits.

## I. Governance, security and operations

Six proposals recommended, one optional.

### What the research found

- One shared token hides who did what; MCP and OWASP guidance ask for scoped credentials and an audit trail.
- Agents should only propose, never merge or delete; checks enforced outside the model.
- Offline bundles need hash locks, an SBOM, an offline vulnerability database and a signature (minisign works offline). (Hash locks, SBOM and scans were built as fixes.)
- Deleting from Git is two jobs: retract (history kept) vs legal erasure (history rewrite + server, LFS, index, backups, erasure register).
- Permission labels stored now allow filtering later without re-ingesting.
- WinSW (MIT) runs a Python service with restart; NSSM is unmaintained; a nightly test question and "last success" files replace a monitoring stack.
- Environment variables are readable by any process of the same user.

### Proposals

**I1.** One token per agent (scopes read/propose, expiry, rate limit, stored hashed) plus an audit log of every tool call with returned fact ids.
**I2.** Signed bundles enforced, side-by-side install folders, one-step rollback with a data snapshot. (Optional minisign verification exists.)
**I3.** Two-tier deletion and legal hold; retention classes.
**I4.** Permission labels now (classification, need-to-know tags, owner; facts inherit the strictest).
**I5.** Server as a Windows service (WinSW) with a watchdog (last success, disk, nightly test question).
**I6.** Incident runbook and a `report_wrong_fact` tool.
**I7.** Secrets in Windows Credential Manager (optional; `keyring` needs testing under the service account).

## J. Lessons from CorpusService (a friend's retrieval system)

CorpusService searches 2,360 OCR'd documents (406,197 chunks, 7.3 GiB of index) with BGE-M3, rank fusion, a re-ranker and quote checks against the source. Full review: [CORPUSSERVICE_REVIEW.md](CORPUSSERVICE_REVIEW.md).

### How it works, in short

- Files registered by SHA-256, OCR'd, validated, indexed in one pass per book.
- BGE-M3 returns a meaning vector and learned word-piece weights ("learned sparse") in one pass; the index is published as a hash-labelled "generation" with an atomic swap.
- Search: dense and sparse lists (30 each), RRF to 20, text re-read and hash-checked, re-ranked to 10; every quote must be an exact substring of the registered OCR file.
- Two clients: one returns quotes with page numbers, the other only pointers.

### What their own code review found

Lane weights in config read by no code; a 0.71 GiB BM25 index built but never queried; synonym expansion silently doing nothing (wrong path); a "cards" lane in diagrams but off in code; the re-ranker reading only the first 1,024 of up to 2,000 characters; sparse scoring as a Python loop; ColBERT vectors dropped (31.6 GB for ~4%).

### Proposals

**J1. BGE-M3 learned-sparse lane** as a third ranking; handles Hebrew word forms without rules. Check first that a BGE-M3 export with the sparse output is available (the bundled ONNX int8 export probably gives only dense vectors); score with an index, not a loop.
**J2. Index generations with an atomic swap**: build in staging, label with hashes, swap when complete; shared lock for searches; resume after a crash. Fixes the Windows risk of the nightly run and the server fighting over open files. Cost: double disk during rebuilds.
**J3. Proof attached to every search hit**: hashes of passage, snapshot, original file and provenance; text re-read before returning.
**J4. Chunks never cross a page**: exact page numbers for the Word-style notes.
**J5. Pointer-only access level** (no text), off by default; pattern for permissions later.
**J6. Curated synonym and alias expansion** from `SCHEMA.md`'s glossary, with the entry count reported at start-up.
**J7. Settings that cannot silently do nothing**: `search --explain`, doctor warnings for unread or misspelled keys, a docs-vs-code test. (A settings audit test and a doctor check for unbuilt options already exist.)
**J8. The re-ranker reads the whole chunk** (with A3).

### Confirmations

Exact vector scan is fine at this scale; no ColBERT; watch vector storage since we keep up to 8 windows per passage; record build time and hardware per system in the comparison.

## Sources

The ten reports in this folder list every source. Key references:

- Karpathy, LLM wiki: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f
- BGE-M3 paper: https://arxiv.org/abs/2402.03216 ; Hebrew retrieval challenge 1st place: https://huggingface.co/HebArabNlpProject/Semantic-Retrieval-1st-place
- Anthropic, Contextual Retrieval: https://www.anthropic.com/news/contextual-retrieval ; Writing effective tools for agents: https://www.anthropic.com/engineering/writing-tools-for-agents
- Claude Code MCP output limits: https://code.claude.com/docs/en/mcp
- RAG vs GraphRAG: https://arxiv.org/abs/2502.11371 ; Fidelity Before Structure: https://arxiv.org/abs/2601.00821
- Judging the Judges: https://arxiv.org/abs/2406.12624 ; Trust or Escalate: https://arxiv.org/abs/2407.18370
- HHEM-2.1-Open: https://huggingface.co/vectara/hallucination_evaluation_model ; MiniCheck: https://arxiv.org/abs/2404.10774
- PoisonedRAG: https://arxiv.org/abs/2402.07867 ; Spotlighting: https://arxiv.org/abs/2403.14720
- EDC: https://arxiv.org/abs/2404.03868 ; W3C ORG: https://www.w3.org/TR/vocab-org/
- Splink TF adjustment: https://moj-analytical-services.github.io/splink/topic_guides/comparisons/term-frequency.html ; cross-script name failures: https://arxiv.org/abs/2610.31407
- Docling: https://arxiv.org/abs/2501.17887 ; HeRE Hebrew relation extraction: https://arxiv.org/abs/2610.22542
- ICD 203: https://archive.dni.gov/files/documents/ICD/ICD-203.pdf ; UK PHIA yardstick: https://www.gov.uk/government/publications/explaining-uncertainty-in-uk-intelligence-assessment/explaining-uncertainty-in-uk-intelligence-assessment
- Automation bias in experts: https://arxiv.org/abs/2411.00998 ; Who Goes First?: https://arxiv.org/abs/2205.09696
- ACH effectiveness (Mandel et al.): https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F
- NIST AI 600-1: https://nvlpubs.nist.gov/nistpubs/ai/NIST.AI.600-1.pdf ; OWASP MCP Top 10: https://owasp.org/www-project-mcp-top-10/
- Error bars for evals: https://arxiv.org/abs/2411.00640 ; Statistical power in NLP: https://arxiv.org/abs/2010.06595

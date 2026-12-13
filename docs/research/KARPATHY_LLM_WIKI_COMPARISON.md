# Our KB vs Karpathy's LLM Wiki

2026-12-05. Source: https://gist.github.com/karpathy/442a6bf555914893e9891c11519de94f (the gist and its comment thread). Numbers from comments are self-reported.

## Bottom line

Same core idea, different job. His is a light, personal notebook the AI writes freely. Ours is the governed, team version: the AI proposes, people (or a measured AI reviewer) approve, every claim traces to an exact quote, offline, many agents. The best evidence in his thread supports our layered design. Our real risks are reviewer time and keeping up with change, not accuracy.

## 1. The same pattern

An LLM builds and maintains persistent markdown between people and raw sources, so knowledge builds up instead of being searched from scratch on every question.

| His layer | Ours |
| --- | --- |
| Raw sources (immutable) | Source snapshots (immutable, versioned, anchored) + kept original files |
| Wiki (LLM-written summaries, entity and concept pages) | Cards, verified entity files, approved wiki (topics, concepts, comparisons, findings) and an AI-owned working wiki |
| Schema (CLAUDE.md / AGENTS.md) | `SCHEMA.md` per KB, ontology (OWL/SHACL), settings, AGENTS.md |
| Search: index.md; qmd (BM25 + vectors + LLM re-rank, CLI/MCP) at scale | Keyword + names + vectors + Confluence RAG, fused (RRF), graph expansion, MCP |

## 2. Where ours goes further

- Approved truth: his wiki is written by the AI; ours approved facts are approved by a person or a measured AI reviewer, and approved pages cite those facts.
- Checked quotes: the gist has no systematic check of claims against sources; ours checks quotes word for word and keeps answer → fact → quote → passage → original file.
- No duplicates by design: one ID per entity, content-derived fact IDs, the ontology turns conflicts into disputes or supersessions.
- Changes always caught: snapshot versions, quote hashes, recheck, pages store a hash of their facts.
- Scale: his index works at ~100 sources; ours runs several KBs, many agents, nightly runs, Confluence, OCR, offline.

## 3. Where his is better (and what we took)

- Much lighter: no pipeline or review. (Ours has a `pilot` profile to keep moving parts down.)
- Richer synthesis: we added topic summaries, concept and comparison pages, and the working wiki.
- Answers feed back in: we added findings (cited answers saved as reviewed pages).
- Gap-finding: we added a gap log of searches that found nothing approved.
- Index and log: we added `log.md` per KB and the topic tree/overview.

## 4. What the evidence says

Only detailed test in the thread (77 questions, 1,914 pages): whole-document 0.88, best routed 0.89, chunk RAG 0.72, wiki only 0.64, wiki + cited source pages 0.79; 25 of 30 wiki-only failures were "not in the wiki". A wiki alone loses on coverage; our search also returns candidates, cards and raw passages, which puts us in the "wiki + sources" class. Measure per layer in the pilot (`intelkb eval` does this).

## 5. Risks it exposed, and what we did

| Risk | What we did |
| --- | --- |
| Review becomes the bottleneck | Shadow mode, then AI approval per kind with audits; queue sorted by usage; backlog in the digest |
| Change treated as conflict | Supersession by date (`as_of`, `superseded_by`, `valid_from/until`); same dates stay disputes |
| Parallel edits clash in Git | Proposals record their base; open branches are rebuilt by re-applying operations; write lock; push retries |
| Ingest cost | Internal LLM; nightly budget and window; cost is reviewer time, tracked |
| Silent staleness | Rechecks on source change; stale findings and pages flagged |

## 6. Wiki and schema (follow-up discussion)

Karpathy's "schema" (one rulebook the AI follows) became `SCHEMA.md` per KB: page types and templates, naming, linking, citation and writing rules, workflows, glossary; every AI job reads it; agents get it with `get_schema`; changes go through review.

His "LLM owns the wiki" became a second layer: the working wiki (overview, synthesis, narrative pages), AI-owned and labelled "AI-written: orientation only", next to the approved wiki built from approved facts.

## 7. "Every sentence cited" — too far

How it worked: the AI got approved facts with IDs and had to end every sentence with one; code deleted sentences without an ID. Problems: pages read badly, linking sentences were deleted, synthesis was limited, and an ID proves a fact is referenced, not that the sentence says what the fact says.

What we changed:
- Citation level: `claim` (default; only sentences that state a fact need a citation), `sentence`, or `paragraph`.
- Readable pages: footnote numbers instead of inline IDs; agents still get the IDs.
- Meaning check: a sample (and, with the HHEM model, every cited sentence) is checked against its facts.
- The working wiki holds prose that does not fit the facts.

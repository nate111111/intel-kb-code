# CorpusService: review and recommendations

2026-12-05. A review of a friend's retrieval system, written to be shared with its authors. Based on the document "How CorpusService finds a passage" (code read 5 December 2026) and on the ten research reports in this folder.

CorpusService is a well-built, auditable search engine whose quote proof is ahead of most RAG systems; its main gaps are settings and lanes that silently do nothing, a re-ranker that reads only half of each chunk, and no measured evidence for its search choices.

## Summary: top five recommendations

1. **Make the re-ranker read the whole chunk.** It reads the first 1,024 of up to 2,000 characters today; pass the full chunk or the best window of it.
2. **Fix or remove what does nothing.** Wire `dense_weight` / `sparse_weight` into fusion or delete them; fix the synonym file path; stop building and loading BM25 when it is never queried; update the diagrams that still show four lanes and an approximate search.
3. **Add a guard against silent no-ops.** A start-up report of what each lane loaded, a `--explain` mode per query, and a test that every config key is read somewhere.
4. **Measure before tuning.** A frozen set of 150–250 questions written from the raw books, scored per stage (dense only, sparse only, fused, fused + rerank) with paired statistics.
5. **Speed up sparse scoring.** Replace the Python loop over 406,197 dictionaries with an inverted index or a sparse matrix product.

## What CorpusService does well

- **Quotes are proven, not trusted.** Every returned quote is re-read from the registered OCR file and must match exactly; chunk text is hash-checked against the published generation.
- **Reproducible index generations.** The generation id is a hash of config, corpus, manifest and provenance; staging and atomic swap; searches take a shared lock and refuse a changed index.
- **Hash-addressed sources** with provenance validated before embedding.
- **One model pass, two signals** (BGE-M3 dense + learned sparse).
- **Page-safe chunking**: exact page numbers in citations.
- **Memory-aware build**: sparse vectors streamed to disk; embedder freed before consolidation.
- **Evidence-based pruning**: ColBERT dropped after measuring 31.6 GB for ~4%.
- **Honest self-documentation**: its own "code vs docs" section.

## Issues found, ranked by impact

Items 1–4 of their own "code vs docs" list are included; the rest come from reading the design.

| # | Issue | Impact | Fix |
| --- | --- | --- | --- |
| 1 | Re-ranker reads only the first 1,024 of up to 2,000 characters | High: matches in the second half rank lower; the median chunk is 1,659 characters | Pass the whole chunk, or score the best of two windows |
| 2 | Small candidate pool: 30 per list, 20 fused, re-ranker sees 20 | High: the Hebrew challenge winner re-ranked the top 250 | Lists of 100, re-rank pool 50–100; measure recall at each stage |
| 3 | Re-ranker scores min-max rescaled per query; the top hit is always 1.0 | High for abstention: cannot say "nothing relevant found" | Keep the raw sigmoid score; set an evidence threshold from labelled data |
| 4 | Synonym expansion silently does nothing (file path) | Medium | Path from config, fail loudly, log the entry count |
| 5 | Equal-weight RRF with 30-deep lists: any chunk found by both lanes outranks any found by one | Medium: a rank-1 dense hit missed by sparse ranks below a rank-30-in-both chunk | Configured weights, deeper lists, test RRF k per question type |
| 6 | `dense_weight` / `sparse_weight` read by no code | Medium | Wire in or delete; test that every key is read |
| 7 | Sparse scoring as a Python loop over 406,197 dictionaries | Medium: latency grows with the corpus | Inverted index or SciPy CSR product |
| 8 | BM25 (0.71 GiB) built and loaded at every start, never queried | Medium | Build only without a sparse index; lazy-load |
| 9 | 406,197 tiny files in `chunks/` (2.70 GiB on disk) | Medium: slow copies, backups, scans; fragile on Windows | One indexed file (SQLite or offset blob) with per-chunk SHA-256 |
| 10 | Pickle files for BM25 and sparse indexes | Low–medium: version fragility, code-execution risk | NumPy, SciPy or safetensors formats |
| 11 | Diagrams describe four lanes and approximate search; code runs two lanes and an exact scan | Low for users, high for maintainers | Generate docs from live config or test docs vs code |
| 12 | Card lane switched off at load but drawn in the docs | Low | Remove from diagrams or bring cards into the generation |
| 13 | 10% of chunks under 433 characters (page tails) | Low | Merge short tails into the previous chunk on the same page |
| 14 | No retrieval measurements apart from ColBERT's 4% | High for decisions | See recommendations below |

## Recommendations from our research

1. **Measure each stage**: 150–250 frozen questions from the raw books (lookups, multi-hop, numbers, change over time, contradictions, unanswerable); recall@20 before re-ranking and hit@1/5/10 after; paired statistics grouped by book; refusals on answerable questions and all-evidence recall.
2. **Hebrew and other morphologically rich languages** (if present): hybrid + re-ranker is the proven pattern; keep learned sparse as the lexical lane; normalise niqqud, diacritics, final letters, alef/yeh variants and direction marks on both sides of quote checks while returning the original span; Dicta's lemmatiser if BM25 is revived.
3. **Context in front of each chunk**: "Title > Chapter > Section (page N)" plus a two-sentence book summary (Anthropic: −35% to −67% retrieval failures).
4. **Trust and proof**: return the evidence proof to every client that asks; a CPU claim checker (HHEM-2.1-Open) if answers are generated; wrap retrieved text as data in prompts and flag instruction-like passages.
5. **Operations**: exact dependency versions and an offline vulnerability scan (the MCP Python SDK had 2026 advisories); a start-up report per lane; keep the previous generation for rollback.
6. **Agents as clients**: keep `kb_search` responses well under 50,000 characters (Claude Code saves larger ones to a file); concise and detailed modes; errors that say what to do next.

## Suggested order of work

**Quick fixes (days):** whole-chunk re-ranking; synonym path; fusion weights + config test; lazy BM25; raw re-ranker score; diagrams.

**Next (weeks):** question set and per-stage scoring; then deeper lists, bigger re-rank pool, weighted RRF; sparse product; chunk context prefix; proof to every client.

**Larger (when needed):** pack `chunks/`, replace pickles; merge short tails; language normalisation; claim checks and injection guards.

## What we take from it

Eight proposals for our own KB are in group J of [DECISIONS_PENDING.md](DECISIONS_PENDING.md): learned-sparse lane, index generations with atomic swap, proof per hit, page-safe chunks, pointer-only access, synonym expansion, no silent settings, whole-chunk re-ranking.

## Sources

BGE-M3 https://arxiv.org/abs/2402.03216 · Hebrew retrieval challenge https://huggingface.co/HebArabNlpProject/Semantic-Retrieval-1st-place · Contextual Retrieval https://www.anthropic.com/news/contextual-retrieval · bge-reranker-v2-m3 CPU ONNX https://huggingface.co/EmbeddedLLM/bge-reranker-v2-m3-onnx-o3-cpu · Elastic Hebrew lemmatisation https://www.elastic.co/search-labs/blog/elasticsearch-lemmatization-hebrew-analyzer · Statistical power https://arxiv.org/abs/2010.06595 · Error bars https://arxiv.org/abs/2411.00640 · Bottleneck Is Retrieval https://arxiv.org/abs/2610.26951 · HHEM https://huggingface.co/vectara/hallucination_evaluation_model · Spotlighting https://arxiv.org/abs/2403.14720 · MCP advisories https://advisories.gitlab.com/pkg/pypi/mcp/ · Claude Code MCP limits https://code.claude.com/docs/en/mcp · Writing tools for agents https://www.anthropic.com/engineering/writing-tools-for-agents

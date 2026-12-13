# Research: evaluating RAG and knowledge systems (agent report, 2026-12-05)

Key findings (full report in conversation; sources listed below).

- RAGChecker (Apache-2.0) claim-level metrics correlate best with humans (0.62 vs RAGAS 0.48, TruLens 0.35, ARES 0.18); human-human ~0.64.
- RAG vs GraphRAG (arXiv 2502.11371): plain RAG wins single-hop (NQ F1 64.8 vs 63.0) and unanswerable (96.0 vs 80.1); GraphRAG wins multi-hop narrowly and temporal clearly (50.6 vs 30.7); triplet KGs keep only ~66% of answer entities; fusing helps (+6.4).
- GraphRAG-Bench: graphs help complex reasoning/summarisation; tokens/query vanilla RAG ~880 vs LightRAG ~100k, MS-GraphRAG global ~331k.
- Fidelity Before Structure (2601.00821, preprint): verbatim chunks beat extracted artifacts by 15.9 (LoCoMo) and 22.0 (LongMemEval-S) points; both together ≈ chunks. Structure should augment, not replace.
- Bottleneck Is Retrieval (2610.26951, preprint): ≥1 gold fact found 82%, all gold 19%; RAG refused 24-40% of answerable QASPER; chunk metadata raised all-gold recall 43.5→61%.
- HoH (2503.04800): one outdated passage hurts more than six distractors; ≥20% drops.
- AbstentionBench: reasoning tuning worsens abstention ~24%.
- Power (McNemar, α .05, power .8): 20-point gap needs ~56 questions; 10-point ~155-235; per-type with ~8 questions = anecdote.
- Recommendations: pilot ~60 questions (10 lookup, 10 multi-hop, 8 synthesis, 8 numeric, 8 change, 6 contradiction, 10 unanswerable); friend comparison 150-250 (≥25-30 per type); graded per-key-fact scores; 3-5 repeated runs; paired bootstrap / permutation; McNemar exact for binary; cluster by source document; Holm-Bonferroni across systems; optional prediction-powered inference; position-swap if pairwise; judge from different model family; kappa not % agreement; measure human-human agreement first (2 people, 50-100 items); held-out test split frozen before tuning, written from raw documents; fix answer model/token budget/k or report cost-normalised; whole-chunk long-context baseline.
- Missing metrics: answerable-refusal rate, stale-answer rate, both-sides coverage, all-gold recall@k, noise sensitivity/context use, run-to-run variance, tokens/query + amortised build cost, calibration, fact-layer coverage of gold key facts, judge position-swap consistency.

Sources: arXiv 2408.08067, 2311.09476, 2406.04744, 2409.12941, 2401.15391, 2410.10813, 2402.17753, 2502.11371, 2506.05690, 2601.00821, 2501.01880, 2610.26951, 2510.23730, 2503.04800, 2506.09038, 2406.07791, 2406.12624, 2411.00640, 2010.06595; PMLR v267 li25dv; github ragas, trulens, deepeval, RAGChecker; anthropic.com/engineering/statistical-approach-to-model-evals.

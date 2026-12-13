# Pilot measurement

Goal: settle with numbers, on your own material, three questions instead of assuming the answers:

1. **Do the approved layers help?** Does searching verified facts and wiki pages find answers as
   well as plain passages, and does the combined search beat both?
2. **Can the AI reviewer be trusted?** For each kind of change, how often does it agree with a person?
3. **Where are the gaps, and is the pipeline keeping up?**

Three commands do the measuring:

| Command | Answers | Output |
| --- | --- | --- |
| `intelkb eval eval/questions.yaml --label baseline` | 1 | `eval/results/<date>-baseline/report.md` and `results.json` |
| `intelkb review-audit --md` | 2 | a table per kind of change, with a recommendation |
| `intelkb stats --days 30` | 3 | throughput, quote failures, review backlog, usage, gaps |

## 1. Write the questions (once, 1-2 hours)

Copy `eval/questions.example.yaml` to `eval/questions.yaml` (not committed: it holds real
questions). Write **about 60 real questions** your analysts would ask, from the raw documents
(fewer than about 8 per type gives anecdotes, not results; `[eval] plan` sets the counts and the report
shows have vs planned). Mix the types:

| Type | Example | Why it matters |
| --- | --- | --- |
| `single_fact` (10) | Who owns system X? | the verified layer's home ground |
| `multi_hop` (10) | Which team owns what X depends on? | needs graph expansion |
| `synthesis` (8) | What do the reviews say about risk Y? | needs several documents: wiki and concept pages |
| `numbers` (8) | What is X's yearly limit? | numbers often get lost in summaries |
| `change` (8) | Who owned X before 2026, who now? | tests supersession and dates |
| `contradiction` (6) | Do the sources agree on X's limit? | both sides must be found |
| `unanswerable` (10) | something the material does not cover | agents must say "not found", not guess |

For each question give what a correct result must contain:
- `expect_text`: an exact phrase from the source document. The easiest place to start.
- `expect_any`: ids once you know them (entity `sys/...`, fact `f-...`, source `doc-...` or a citation key).
- `reference_answer`: one or two sentences, if you will run `--answers`.
- `answerable: false` for the unanswerable ones.

Write the questions **before** looking at search results, so the test is fair.

## 2. Run the baseline

```powershell
.\.venv\Scripts\intelkb eval eval\questions.yaml --label baseline
.\.venv\Scripts\intelkb eval eval\questions.yaml --label baseline-answers --answers   # optional, uses GLM
```

Each question runs through nine configurations:

| Config | What it searches |
| --- | --- |
| `verified` | approved facts and entities only |
| `wiki` | topic wiki, concept and finding pages only |
| `wiki+facts` | both of the above |
| `document` | raw passages only: classic chunk retrieval, the comparison point |
| `cards` | AI document cards only |
| `fused` | the default search agents use |
| `fused-no-rewrite` | default without LLM query rewrites |
| `fused-no-vectors` | default without the embedding model |
| `fused+rag` | default plus Confluence RAG (only if RAG is on) |

The report gives hit@1, hit@5, hit@10, MRR (1 = always first, 0.5 = usually second), recall of
expected items and speed per configuration, a table per question, and a short "What this means"
section written from the numbers, for example: *"wiki misses 4/9 questions that raw passages
answer: a coverage gap"*. With `--answers` it also grades answers per configuration: correctness
(LLM judge against your reference), whether `verify_answer` passes, and how many citations resolve.
This is the same comparison as the public "wiki only vs chunks vs wiki + sources" benchmark, on
your own data.

## 3. Change one thing at a time, then compare

```powershell
.\.venv\Scripts\intelkb eval eval\questions.yaml --label strict-review --compare eval\results\2026-12-10-baseline
```

The report adds a "Compared with" table: hit@10 and MRR before and after, and which questions
were newly found or lost. Under it, a paired test says whether the change is more than chance (McNemar on
hit@10, bootstrap range on MRR): with 60 questions only large changes are clear. Good candidates for a change: the ontology after discovery, review
preset `strict` vs `balanced`, embeddings `local` vs `api`, `search.multi_query` 0 vs 3, more
documents ingested. Change one thing per run, or you will not know what helped.

## 4. Decide with these thresholds

| Question | Keep the design if | If not |
| --- | --- | --- |
| Default search good enough | `fused` hit@10 ≥ 80% (8/10) | look at the per-question table: missing facts, bad ontology, or chunking |
| Approved layers worth it | `wiki+facts` finds most of what `document` finds, and `fused` ≥ `document` | coverage gap: ingest more, widen the ontology, or rely on `fused` (it always includes passages) |
| Rewrites worth the LLM calls | `fused` MRR beats `fused-no-rewrite` by ≥ 0.02 | set `search.multi_query = 0` |
| Embeddings worth the CPU | `fused` MRR beats `fused-no-vectors` by ≥ 0.02 | `embeddings.mode = "none"` is fine |
| Answers trustworthy | correctness ≥ 80%, citation resolution 100%, unanswerable questions answered "not found" | tighten AGENTS.md rules, check the failing answers |
| Citations | all citations in results resolve | run `intelkb check` |
| Duplicates | no duplicate entity pairs | add aliases, lower `facts.fuzzy_merge_threshold` |
| AI reviewer, per kind | agreement ≥ 95% and false approvals ≤ 2% over ≥ 50 audits (`review-audit`) | set that kind to `human`, or follow the recommendation to raise `ai_min_confidence` |

The AI-review thresholds are settings (`[eval]`), so you can make them stricter or looser.

## 5. AI review audit

The review policy sends a share of AI-approved items to a person anyway (`review.audit_rate`).
Every decision, AI and human, is written to `review/decisions.jsonl` in the KB repo.
`intelkb review-audit --md` matches them up per item and shows per kind of change:
agreement, Cohen's kappa (agreement beyond chance: above 0.8 is strong), false approvals (the AI
approved, a person rejected) with examples, agreement by AI confidence, and a recommendation:
*keep ai*, *raise ai_min_confidence to 0.9*, *switch to human* or *need more audits*. Ontology
changes are always recommended for a person.

Run it weekly during the pilot. Until a kind has 50 audits, treat its numbers as a first read.

## 6. Pipeline stats

`intelkb stats` reads the run records each nightly run keeps (`data\<kb>\index\runs\`), the
verified layer, the review decisions, agent usage (`usage.json`) and failed searches
(`gaps.jsonl`): documents per hour, LLM calls and facts per document, share of quotes that failed
verification (above about 10% suggests prompt or parser problems), disputes, review backlog by kind
and age, the most-used facts not yet checked by a person, and the most frequent searches that found
nothing approved.

## 7. What to send back out

Only numbers and structure, never document text or question text that is confidential:

- the "What this means" section and the configuration table from `report.md`
- the per-question table with question text replaced by its id and type
- `intelkb review-audit --md` (remove `item` and `reasons` columns if they quote documents)
- `intelkb stats` without the `top` lists of queries if those are sensitive

## 8. Comparing with other knowledge systems

To compare intelkb with systems friends built (an LLM wiki, plain RAG, GraphRAG, ...) on the same data
chunk, use `bench/` (see [bench/README.md](../bench/README.md)). It fingerprints the data folder, asks
every system the same questions one at a time, and scores correctness, faithfulness of citations,
quotes found in the source, "I don't know" on unanswerable questions, change and conflict handling,
retrieval, and running cost on the same PC, against two baselines (no retrieval, plain chunk RAG).
`intelkb eval` above measures intelkb's own layers; `bench` measures whole systems against each other.

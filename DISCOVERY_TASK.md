# Discovery task (for an agent or a person inside the network)

Goal: fit the knowledge base to the real material before anything is indexed. The starter
ontology and templates are only defaults. Run this once per KB, and again when the material
changes a lot. Any agent can do it (T3 or Claude Code): give it this file and ask for
`discovery/DISCOVERY_REPORT.md` plus the proposed files on a branch.

## Steps

1. **Watchlist.** Confirm `sources.yaml` lists the folders and Confluence spaces for this KB.
2. **Draft the competency questions** (what the KB must answer):
   ```
   intelkb questions-draft --kb <name> --sample 30
   ```
   The draft is a merge request. Nate deletes or edits questions, then merges: merging approves them.
3. **Run discovery** on a representative sample, including Confluence RAG queries for the
   main themes of the KB:
   ```
   intelkb discover --kb <name> --sample 40 --rag-query "<theme 1>" --rag-query "<theme 2>"
   ```
   With approved questions it models one question at a time, reusing the standard vocabularies
   in `ontology/vocab/` (docs/ONTOLOGY_GUIDE.md).
4. **Read the report** `discovery/DISCOVERY_REPORT.md` and `discovery/ontology_trace.md`: source profile,
   proposed terms with the questions they serve and their evidence, what was cut and why, alias patterns,
   topic tree, card fields, chunking advice, risks. Improve the proposal (agent or person):
   - Every class and property needs a one-sentence definition (`rdfs:comment`): the LLM reads it.
   - Each new class sits under a standard class; organisation terms go to `ontology/vocab/local.ttl`.
   - Keep it small: about 25 classes and 40 properties at most; each term serves a question.
   - Fill `needs:` for each question in `ontology/competency_questions.yaml` (the terms it uses).
   - Do NOT mark single-valued properties yet: after the pilot extraction (step 7) run
     `intelkb ontology-stats --kb <name>` and mark them from the data.
5. **Put the approved files in place** on a branch and open a merge request:
   - `discovery/proposed_core.ttl` → `ontology/core.ttl` (version bumped, a line in `ontology/CHANGELOG.md`)
   - `discovery/proposed_tree.yaml` → `wiki/_tree.yaml`
   - card fields / chunking → `config/settings.toml` on the KB PC
   - `intelkb ontology-test --kb <name>` must pass.
6. **A person reviews and merges.** Ontology changes are never auto-merged.
7. **Pilot:** ingest 50-100 documents (`intelkb nightly --ignore-window`), review the merge
   requests, write ~10 real questions into `eval/questions.yaml` with the ids you expect, run
   `intelkb eval eval/questions.yaml`. Target: hit@10 ≥ 8/10, all citations resolving, no
   duplicate entities. Adjust the ontology or settings and repeat once or twice.

## Output expected from an agent

- `discovery/DISCOVERY_REPORT.md` with its own short summary at the top: what the material
  is, the proposed structure in five lines, and the three biggest risks.
- The proposed `core.ttl` and `_tree.yaml`, already improved per step 4.
- A list of open questions for the human reviewer.

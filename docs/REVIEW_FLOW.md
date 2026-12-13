# Review flow

Daily practice for reviewers: [REVIEWER_ROUTINE.md](REVIEWER_ROUTINE.md) (15 minutes each morning).
Who approves each kind of change, and how to hand kinds to the AI: [AI_REVIEW.md](AI_REVIEW.md).

Agents and the pipeline never change the verified layer on their own say-so. The review policy
(`[review] preset`) decides, per kind of change, whether a rule, the AI reviewer or a person
approves it. The default is **shadow**: the AI reviewer gives a verdict on every item, but every
change goes to a merge request and merging it is the approval.

| Change | Kind | Route under `shadow` (default) |
| --- | --- | --- |
| Extra source for an existing fact | `add_source` | merge request (auto-merged under `strict` if `curator.auto_merge` lists it) |
| Recheck that found the quote again | n/a | automatic |
| New fact, new entity, alias | `new_fact`, `new_entity`, `alias` | merge request `facts/<date>-…` (nightly) or `proposal/<agent>/…` (agents) |
| Newer value replaces an older one | `supersede` | same merge request, marked as supersession |
| Contradiction | `dispute` | same merge request, flagged as dispute (always a person) |
| Retiring a fact | `retire` | a person |
| Topic, concept and comparison pages | `wiki_page`, `concept_page`, `comparison` | merge request `wiki/<date>-…` |
| Agent findings | `finding` | merge request `findings/<date>-…` |
| Ontology, `SCHEMA.md` | `ontology`, `schema` | always a person |
| Working wiki pages | n/a | not reviewed: committed to main, logged, checked nightly |
| Cards | n/a | not merged; flagged and sampled cards are listed in the digest |

Items whose source text was flagged as possible hidden instructions, and facts whose claim
checker score is low, always go to a person, whatever the preset.

## Reviewing a merge request

The description lists each change with its quote, a link to the exact passage, how often agents
used it, and (in shadow mode) the AI's verdict. For each item:

1. Open the link and check the quote says what the fact claims.
2. Fix mistakes directly in the branch (edit the entity file's frontmatter), or delete a fact
   you reject from the branch.
3. Dispute: set the correct fact back to `verified`/`single_source`, the wrong one to `retired`
   with `retired_reason`.
4. Supersession: check the dates; the old fact stays as `superseded` with its history.
5. Possible duplicate: merge the two entities by moving facts and aliases into one file and
   deleting the other.
6. Merge. Within 5 minutes `poll` records you as `verified_by`, logs your decision next to the
   AI's (for `review-audit`) and re-indexes.

To reject everything: close the merge request. Closing is logged as a rejection; the candidates
are not proposed again (`intelkb reset-proposed` re-proposes them).

## Morning digest

`digests/<date>.md` in each KB repo: new sources, candidates, failed quotes, merge requests,
disputes and supersessions, rechecks, review backlog (by kind, oldest item, most-used facts
still waiting), gaps, check warnings, safety flags, quarantined files and model replies, stale
findings, flagged cards, LLM calls used.

## Leaving shadow mode

Run `intelkb review-audit --md` weekly. Switch a kind to `ai` only when it says so (see
AI_REVIEW.md); a sample of AI approvals keeps coming to a person as an audit. `intelkb revert`
undoes a period of AI approvals through a merge request if an audit finds a problem.

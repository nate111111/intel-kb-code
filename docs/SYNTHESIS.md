# Synthesis: summaries, concept pages, comparisons and findings

Everything here is written only from approved facts (`[synthesis] use_statuses`, by default
`verified`, `single_source` and `ai_verified`). Every claim and every table cell cites the fact
ids that support it (`[wiki] citation_level = "claim"`: sentences stating something checkable need
ids, short linking or summary sentences may stay without; `"sentence"` makes every sentence need
ids). Sentences that need ids but have none are dropped and counted in the page's
`dropped_unsourced_sentences`. Ids are shown as numbered footnotes naming the fact, its exact quote
and the source (`[wiki] render`); `get_topic` also returns each claim with its fact ids. The
AI-written working wiki (`wiki/working/`) is separate and not reviewed: see ARCHITECTURE.md. Pages regenerate at night when the facts behind them
change, and go through review like every other change (front matter `kind` tells the review
policy what it is).

| Page | Where | Kind | What it is |
| --- | --- | --- | --- |
| Topic page | `wiki/<topic>.md` | `wiki_page` | One page per topic in `wiki/_tree.yaml`. Starts with a 3-6 sentence **Summary**, then overview, key facts, relations, disputed points, gaps. |
| Subtopic page | `wiki/<subtopic>.md` | `wiki_page` | Topics can nest (`subtopics:` in the tree, or `parent:`). Children say "Part of ..."; parents list their subtopics. |
| Knowledge map | `wiki/index.md` | `map` | The whole tree as links. |
| Concept page | `wiki/concepts/<key>.md` | `concept_page` | An idea, theme or pattern shared by at least `concept_min_sources` (default 2) **independent** sources: definition, what the sources agree on, where they differ, related entities and topics. |
| Comparison | `wiki/comparisons/<type>.md` | `comparison` | Entities of one type side by side on the properties they share; every cell cites its facts. No LLM. |
| Finding | `findings/<date>-<slug>.md` | `finding` | A good agent answer saved for reuse (below). |

## How concept pages are found

1. Candidates: facts with the same property and value across several entities ("X depends on
   Core Banking"), and keywords that the document cards of several sources share.
2. A candidate is kept only if its facts come from at least `concept_min_sources` independent
   sources. Exact copies of a document (same content hash) count as one source.
3. The LLM decides whether the facts really share one idea and writes the page. Disputed and
   superseded facts may appear only under "Where they differ".
4. After writing, the sources behind the sentences actually kept are counted again; a page that
   no longer rests on enough sources is discarded.

Ideas the LLM rejects are remembered (by the hash of their facts) and not asked again until the
facts change. At most `max_new_concepts_per_run` concept pages are written per night.

## Findings: answers that feed back in

An agent calls `propose_finding(agent, title, question, answer)`. The answer must pass
`verify_answer` (every factual sentence cited, every quote verbatim) or it is refused with the
problems. Then the review policy (`[review]`, kind `finding`, see AI_REVIEW.md) decides:
- `shadow` (the default preset): the AI reviewer gives its verdict, and the finding goes to a
  person as under `human` below, with that verdict in the merge request.
- `ai` (under `balanced`): the AI reviewer checks the answer against its evidence. Approved with
  enough confidence and not in the audit sample: written to main as `accepted`
  (`accepted_by: ai:<model>`). Otherwise it goes to a person as below.
- `human`: its own branch `findings/<date>-<slug>` and a merge request; searchable (layer
  `finding`) only after it is merged. On the next poll the merger is recorded (`accepted_by`).
- `auto`: written to main as `accepted` at once.

Generated pages are routed the same way by their kind: topic pages `wiki_page`, concept pages
`concept_page`, comparison tables `comparison` (`auto` under `balanced`: they are built
mechanically from approved facts, with no LLM text). Pages a person must see go to one merge
request; the others go to main in the same night.

A finding records the status of every fact it cites. If one of them later changes (superseded,
retired, disputed, re-checked) or a cited source gets a newer version, the finding is **stale**:
it shows `status: stale` in search, `get_topic` explains why, the morning digest lists it, and
`intelkb findings --stale` prints all of them.

## Commands

    intelkb wiki                 regenerate stale topic, concept and comparison pages now
    intelkb findings [--stale]   list findings, or only the stale ones

Settings: `[synthesis]` in `config/settings.toml`; options in `docs/OPTIONS.md`.

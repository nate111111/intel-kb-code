# Conventions

## Files

- Every KB file is markdown with YAML frontmatter (structured fields) and a readable body.
  Edit the frontmatter; bodies of entity files and wiki pages are generated.
- One file per source snapshot version, card, candidate batch (per source), entity and wiki topic.
- UTF-8, LF line endings, ISO dates (`2026-12-05`).

## Identifiers

| Thing | Format | Example |
| --- | --- | --- |
| Source | `doc-` + 10 hex (hash of origin) | `doc-5d991d2f10` |
| Snapshot version | `v<N>` | `v3` |
| Anchor | `<locator>.s<n>` | `p12.s4`, `slide3.s1`, `sec2.s1`, `sheet-budget.s1`, `p4.img1.s1` |
| Citation key | `<source>@v<N>#<anchor>` | `doc-5d991d2f10@v3#p12.s4` |
| Entity | `<type prefix>/<slug>` | `sys/payments-gateway`, `org/finance-it`, `person/jane-doe` |
| Fact | `f-` + 8 hex (hash of entity, property, value) | `f-ac369474` |
| Candidate | `c-` + 8 hex | `c-1f2e3d4c` |

Fact ids are deterministic: the same statement always gets the same id, which is how
duplicates are prevented across nights, branches and agents.

## Statuses

| Status | Meaning |
| --- | --- |
| `candidate` | extracted by AI, quote verified, not reviewed (candidates/) |
| `single_source` | approved by a person, one source |
| `verified` | approved by a person, two or more independent sources |
| `ai_verified` | approved by the AI reviewer, not yet by a person; agents label it "AI-checked" |
| `disputed` | conflicts with another value of a single-valued property; a person decides |
| `superseded` | an older value replaced by a newer source (`superseded_by`, `valid_until`); kept as history |
| `needs_recheck` | a source changed and no supporting quote was found yet |
| `retired` | no longer true or wrong (or reverted); kept for history |

Card status: `draft`, `flagged`, `sample_review`, `approved`. Page status (topic, concept, comparison):
`draft`, `current`, `stale`. Finding status: `proposed`, `accepted`, `stale`.

## Segment kinds

`text` (source text), `ocr` (text read from an image or scan), `vision` (a model's description
of an image: searchable, never quotable).

## Git

- `main` holds approved knowledge plus raw layers. Branches: `facts/<date>-<hash>`,
  `wiki/<date>-<time>`, `proposal/<agent>/<date>-<id>`, `findings/<date>-<slug>`,
  `facts/rereview-<date>-<hash>` (reprocess) and `revert/<date>-<who>-<hash>` (undo).
- Every review decision (AI, person, automatic) is appended to `review/decisions.jsonl`; every
  event to `log.md`.
- The bot commits as `intelkb-bot`. The person who merges a merge request is recorded as
  `verified_by` on the facts it approved; the AI reviewer is recorded as `ai:<model>`.

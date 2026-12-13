# Tradecraft

Standard intelligence practice, built in and on by default: source grading, "verified" only with
independent sources, no circular reporting, careful time handling, fixed probability words, ACH
and re-check dates. Research behind it: [research/11-tradecraft.md](research/11-tradecraft.md).

Every rule is a YAML file in the KB repo, folder `tradecraft/`. You change practice by editing
those files (through a merge request, like any KB change). No code change is needed.

| File | What it sets |
| --- | --- |
| `grading.yaml` | grading scheme(s), grades and their criteria, extra source and fact fields, how credibility is suggested, AI grading |
| `corroboration.yaml` | how many independent originators "verified" needs; the circular-reporting checks |
| `time.yaml` | time words and what they do to a date, ranks, review-by periods |
| `probability.yaml` | likelihood terms (PHIA, ICD 203 or your own), confidence levels, the hedge checker |
| `review.yaml` | owners of facts, pages and topics; the review-by lapse |
| `fields.yaml` | your own extra fields on sources, facts or findings |
| `ach.yaml` | ACH ratings, weights, staleness |

A KB that has no `tradecraft/` folder (made before these files existed) uses the standard
files in `kb-template/tradecraft/`. To customise, copy a file into the KB repo's `tradecraft/`
and change only the keys you need: your file overrides the standard one key by key.
`intelkb doctor` shows which set each KB uses; `intelkb check` reports mistakes in the files.

Switches: `[tradecraft]` in `config\settings.toml` ([OPTIONS.md](OPTIONS.md#tradecraft)).
`enabled = false` turns all of it off.

## Grading

Two grades, kept apart (NATO / Admiralty, AJP-2.1):

- **Source reliability** A-F, per source, in `sources/<id>/source.yaml` under `grading:`.
- **Information credibility** 1-6, per fact (`credibility:` on the fact).

A reliable source can pass on unlikely information, and the reverse. F and 6 mean "cannot be
judged", not "bad".

A source's `grading:` block:

```yaml
grading:
  reliability: B
  rationale: "Liaison officer with direct access; two earlier reports confirmed"
  originator: "Liaison office North"     # who first reported it; sources with the same originator count once
  access: direct                         # direct | indirect | sub-source | open-source | unknown
  source_class: item                     # item | synthesis (filled from source classification)
  motivation: "Wants funding renewed"
  handling: "Internal only"
  status: confirmed                      # proposed (AI) | confirmed (merged by a person)
```

Facts can carry `credibility`, `info_type` (`information` or `assumption`) and
`deception_risk`. When nobody set a credibility, the code suggests one
(`credibility_suggested` in `explain_fact`) from `derive_fact_credibility` in `grading.yaml`:
disputed gives 5, circular reporting 3, two independent originators 1, one originator 3,
otherwise 6. It never overwrites a grade a person gave.

**AI proposals.** Each night the AI grades up to 20 ungraded sources (`ai.max_per_night`) and
opens one merge request (branch `grading/<date>-...`). Check the grades and reasons; edit them on
the branch if needed; merge to confirm. The next run stamps `confirmed_by`. Run it now with
`intelkb grade-sources`. Off: `[tradecraft] ai_grading = false`.

**Change the criteria.** Edit the `criteria:` text of a grade; the AI grader and the merge
request show it.

**Your own scheme.** Copy the `admiralty` block under `schemes:`, rename it, change its grades,
and set `active:` to the new name. A scheme may have any number of dimensions; each grades
either the source (`applies_to: source`) or the information (`applies_to: fact`). The `simple`
scheme is an example.

**Required fields.** `required: true` on a dimension or field lists the sources missing it in
the digest and in `intelkb check`. It never blocks anything.

**Your own fields.** Add them in `fields.yaml` (`on: source | fact | finding`, a type, optional
choices). `ai: true` asks the AI grader to propose a value for source fields.

## Corroboration

"Verified" needs at least two **independent originators**
(`min_independent_originators: 2`), not two documents. Two reports that both repeat the same
original report are one originator.

The code follows each source back to its originators and groups sources that share one:

| Check | Two sources count as one when ... |
| --- | --- |
| `shared_upstream_item` | they are, or are based on, the same intel item (item id, or "based on items" from source classification), have identical content, or have the same `grading.originator` |
| `near_duplicate_quote` | their quotes are near-identical (4-word shingles, Jaccard >= 0.8, quotes of 12+ words) |
| `kb_self_citation` | the source is our own output fed back in (its file lies inside the KB workspace, or its title, path or URL has a marker such as `/repo/findings/`): it does not count at all |
| `after_internal_report` | the source reports the claim only after one of our accepted findings stated it |

Turn any check off in `corroboration.yaml`. With `on_circular: flag` (or
`[tradecraft] downgrade_on_circular = false`) circular reporting is only shown, and every
distinct source still counts.

Each night the code recomputes `verified` / `single_source` for every fact (sources get
classified or graded later). A changed status gets a `status_reason` and a line in the digest.
A status set by hand stays when the fact has `status_manual: true`.

Where you see it: `explain_fact` (`tradecraft.independent_originators`, `circular_reporting`),
each merge request ("Tradecraft:" line under the quotes), the digest, and the source summary of
findings.

## Time

Two clocks, kept apart:

| | Fields | Question |
| --- | --- | --- |
| World time | `valid_from`, `valid_until`; evidence `as_of`, `reported_at` | what was true on date X? |
| KB time | `recorded_at`, `superseded_at`, `retired_at`; evidence `extracted_at` | what did the KB hold on date Y? |

Agents ask with `as_of=` and `known_at=` on `get_entity` and `find_facts`; `intelkb ach` takes
`--as-of` and `--known-at`.

**Ranks.** A fact may carry `rank: preferred | normal | deprecated` (Wikidata style). Preferred
facts come first; deprecated facts are kept but shown only with `include_history`.

**Time words.** `time.yaml` lists words that change what a date means: "about", "since",
"until", "as of", "planned", "reportedly", in English, Hebrew and Arabic. Each new fact records
the words its quote carries (`time_qualifiers`, `date_precision`, `time_effect`); "since" sets
`valid_from`, "until" sets `valid_until`. A value with a soft date (`no_auto_supersede`:
planned, approximate, open) never replaces an older value automatically; a person decides.

Add your own nuance as one more line under `qualifiers:`:

```yaml
  - {name: fiscal_year, pattern: '\bFY\s?\d{2}\b|שנת תקציב', meaning: "a fiscal year, not a calendar year",
     precision: year, effect: none}
```

`precision` is day, month, year, approximate or open; `effect` is none, start, end, ongoing,
planned or reported. Writing prompts get the list too (`[tradecraft] prompt_rules`).

## Probability

Findings and AI-written pages use one likelihood scale. Default: the UK PHIA yardstick.

| Term | Range |
| --- | --- |
| remote chance | 0-5% |
| highly unlikely | 10-20% |
| unlikely | 25-35% |
| realistic possibility | 40-50% |
| likely | 55-75% |
| highly likely | 80-90% |
| almost certain | 95-100% |

The gaps between bands are deliberate. Confidence (high / medium / low) is a separate
statement about the evidence, with its reason.

The checker (`intelkb lint-language <file>`, and on every finding) warns about:

- vague hedges ("may", "might", "could", "ייתכן", "אולי", ...)
- a term from another scale ("very likely" is ICD 203, not PHIA)
- likelihood and confidence in the same sentence
- a confidence level without a reason in the same sentence
- a percentage outside the term's band ("likely (90%)")

Quoted source text, tables and footnotes are not checked. Warnings appear in the finding's
merge request and the `language` field of the result; they do not block. To make a missing
confidence level refuse a finding, set `findings.require_confidence: true` in `probability.yaml`.

Switch scale: `active: icd203` in `probability.yaml`, or `[tradecraft] vocabulary = "icd203"`.
Your own scale: add a block under `vocabularies:` (an example is commented in the file). Add
Hebrew or Arabic terms under `he:` per band, and more hedge words under `vague_hedges:`.

**Findings** also get a source summary ("Sources: 4 facts from 5 sources; 1 of them rests on a
single independent originator; source grades: B x2, ungraded x3; evidence dated ...") and a
change log. To revise a finding, an agent passes `revises=<finding id>` to `propose_finding`.

## ACH

Analysis of Competing Hypotheses from KB facts: `intelkb ach analysis.yaml`.

```yaml
question: "Who runs the payments platform after the reorganisation?"
as_of: 2026-06-01
hypotheses:
  - {id: H1, text: "Finance IT", probability: 60}
  - {id: H2, text: "Group IT", probability: 40}
evidence:
  - {id: E1, fact: f-1a2b3c4d}
  - {id: E2, text: "Budget moved to Group IT", cite: "doc-0123456789@v1#p2", weight: 0.5}
ratings:
  E1: {H1: C, H2: I}
  E2: {H1: I, H2: C}
```

The table ranks hypotheses by weighted inconsistency (least first), shows the most diagnostic
evidence, flags weak evidence (single originator, circular, disputed, needs re-check, past
review-by, stale, not true on the date, assumption) and checks that your probabilities add up
to 100%. Evidence weight = your weight x a factor for its credibility (`ach.yaml`).

ACH is an aid, not an accuracy promise: in a controlled study it did not improve accuracy,
but it helps show which evidence matters. Options, both off: `--ai` lets the AI draft empty
cells (`[tradecraft] ach_ai = true`), and `[tradecraft] ach_mcp_tool = true` offers an `ach`
tool to research agents.

## Owners and review-by

`time.yaml` `review_after_days` sets how long a fact stays current before its owner re-checks
it (default 0 = never, per property under `by_property:`). New facts get `review_by`.

`review.yaml` says who owns what (first matching rule wins; `default` otherwise):

```yaml
owners:
  default: "nate"
  rules:
    - {match: {property: location}, owner: "dana", review_after_days: 90}
    - {match: {entity_type: Person}, owner: "nate"}
```

When `review_by` passes, the nightly run sets the fact to `needs_recheck`
(`recheck_reason: review_by`) and opens one merge request (branch `recheck/<date>-...`) that
restores it with a new review-by date. The owner checks the facts and merges: that re-confirms
them (`reconfirmed_by`). Until then agents see `needs_recheck`. `lapse: false` in
`review.yaml` (or `[tradecraft] lapse_review_by = false`) only lists them in the digest.

## Where it shows

| Place | What |
| --- | --- |
| `explain_fact` | `tradecraft`: independent originators, circular reporting, credibility (given or suggested), info type, owner, review-by, source grades; evidence with `as_of`, `reported_at`, time words |
| Merge requests | a "Tradecraft:" line per fact: originators, source grades, as-of dates, time words, circular reporting |
| Morning digest | graded sources, facts with 2+ independent originators, status changes, circular reporting, review-by lapses, missing required fields, file problems |
| `intelkb check` | wrong grade codes, file mistakes, missing required fields, review-by passed, vague wording on pages |
| `intelkb doctor` | which tradecraft files each KB uses, and whether they are valid |

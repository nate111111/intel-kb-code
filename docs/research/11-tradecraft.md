# Research: intelligence tradecraft for the KB (group F)

2026-12-05. Background for [../TRADECRAFT.md](../TRADECRAFT.md). Draws on report 09 and the
sources below. Nate decided in Dec 2026: standard practice on by default, every rule adjustable
and extendable in `tradecraft/*.yaml`.

## Standards

| Standard | What it asks | Where it is in the KB |
| --- | --- | --- |
| ICD 203, Analytic Standards (US, 2015) | describe source quality; express uncertainty with fixed terms; keep information apart from assumptions; consider alternatives; explain changes in judgement | grading, `info_type`, likelihood checker, ACH, finding change log |
| ICD 206, Sourcing Requirements (US) | cite the most original source; describe sources consistently; keep ephemeral sources | source class item / synthesis, "based on items", originals kept, `grading.originator` |
| NATO AJP-2.1 / STANAG 2511 (Admiralty code) | grade source reliability A-F and information credibility 1-6 separately | `grading.yaml` scheme `admiralty` |
| UK College of Policing 3x5x2 | source evaluation, intelligence assessment, handling code | an alternative scheme you can add (any number of dimensions) |
| UK PHIA probability yardstick (2019) | seven likelihood terms with ranges and deliberate gaps; confidence stated separately | `probability.yaml` `phia` (default) |
| ICD 203 likelihood terms | seven bands from "almost no chance" to "almost certain", no gaps | `probability.yaml` `icd203` |

## What the evidence says

**Two grades, not one.** Reliability (of the source) and credibility (of the information) are
different questions; mixing them inflates weak claims from good sources. Grade inflation and
overuse of "F / 6, cannot be judged" are the common failures. F and 6 are not negative grades.

**Counting documents is not corroboration.** Circular reporting (several reports repeating one
original) has made weak claims look confirmed in real cases. Count independent originators:
follow each report back to who first reported it. Four signals are practical to automate:
a shared upstream item, near-identical wording, a source citing our own product, and a claim
that first appears after our own report.

**Vague words are read inconsistently.** Surveys of analysts and readers (the CIA's work on
estimative words, later replications) find "probable" or "may" read anywhere from 20% to 80%.
Fixed terms with ranges cut that spread. Confidence (how good the evidence is) and likelihood
(how probable the event is) must not share a sentence: "we have high confidence it is likely"
is read as one inflated number.

**ACH is mixed.** Mandel et al. (2018): ACH alone gave no accuracy gain in a controlled study;
coherent probabilities (they add up to 100%) plus averaging several analysts cut error by
35-61%. ACH does help analysts see which evidence is diagnostic. Hence: build it as an aid,
show diagnosticity, check that probabilities add up, make no accuracy promise.

**Verified content goes stale.** Knowledge bases that verify once decay; KCS and Guru-style
practice re-verifies on a schedule and auto-unverifies on expiry. Owners and review-by dates
make the re-check someone's job.

**Optional fields go unused.** Wikidata's deprecation-reason qualifiers are filled in 1-8% of
cases. Tradecraft fields must be filled or derived by default (originators from source
classification, credibility suggested from corroboration, time words matched in code), with
people correcting rather than starting from blank.

**Time has two clocks.** "What was true on date X" (world time) and "what did we believe on
date Y" (KB time) are different questions; bitemporal models keep both. Words like "since",
"until", "planned", "about" and "reportedly" change what a date means; a planned event or an
approximate date must not silently replace a firm one.

## Pitfalls to watch

| Pitfall | Guard in the KB |
| --- | --- |
| fake corroboration (copies, echoes) | independent-originator count, four circular checks, status recomputed nightly |
| grade inflation, F overuse | criteria text per grade, rationale required, AI proposes and a person confirms |
| ambiguous hedges | likelihood checker on findings and pages, rules in writing prompts |
| ACH as ritual | diagnosticity shown, non-diagnostic evidence named, weak evidence flagged |
| stale truth | as-of dates, review-by, lapse to `needs_recheck` until the owner re-confirms |
| verification theatre | grades and counts shown in the review screen, not only stored |

## Sources

- ICD 203: https://archive.dni.gov/files/documents/ICD/ICD-203.pdf
- ICD 206: https://www.dni.gov/files/documents/ICD/ICD-206.pdf
- UK PHIA yardstick: https://www.gov.uk/government/publications/explaining-uncertainty-in-uk-intelligence-assessment/explaining-uncertainty-in-uk-intelligence-assessment
- Admiralty code (NATO AJP-2.1): https://en.wikipedia.org/wiki/Admiralty_code
- College of Policing intelligence report (3x5x2): https://www.college.police.uk/app/intelligence-management/intelligence-report
- Circular reporting: https://en.wikipedia.org/wiki/Circular_reporting
- CIA CSI, Words of Estimative Probability (Kent): https://www.cia.gov/resources/csi/static/Words-of-Estimative-Probability.pdf
- Mandel et al., Boosting intelligence analysts' judgment accuracy (JDM 2018): https://www.cambridge.org/core/journals/judgment-and-decision-making/article/boosting-intelligence-analysts-judgment-accuracy-what-works-what-fails/1530E9DAE8F42B2E8FC2B5FE374DB50F
- Wikidata ranks: https://www.wikidata.org/wiki/Help:Ranking
- KCS v6 practices guide: https://library.serviceinnovation.org/KCS/KCS_v6/KCS_v6_Practices_Guide
- Report 09 in this folder (review workflow and tradecraft) for the full list.

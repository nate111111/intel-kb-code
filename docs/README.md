# Documentation index

## Start here

| Doc | What it is for |
| --- | --- |
| [BRIEF.md](BRIEF.md) ([HTML](BRIEF.html), [PDF](BRIEF.pdf)) | The design in one read: what the KB is, how it works, what is pending |
| [DECISIONS.md](DECISIONS.md) | Every decision so far, why, alternatives, status and where it lives |
| [SETUP_AND_ADJUST.md](SETUP_AND_ADJUST.md) | For Nate: set up once inside, what you can adjust later, on-by-default items to confirm, what must be tested on Windows |
| [research/DECISIONS_PENDING.md](research/DECISIONS_PENDING.md) | Proposals A3–J explained, with the decision table (all decided Dec 2026 and built) |
| [SESSION_HANDOVER.md](SESSION_HANDOVER.md) | For a new working session: decisions and why, what is built and tested, open questions, ground rules |
| [../README.md](../README.md) | Repo overview, quick start, commands |
| [../CLAUDE.md](../CLAUDE.md) | Rules and pointers for a coding agent (Claude Code) working on this repo inside |
| [MAINTAINING.md](MAINTAINING.md) | Handbook for the coding agent inside: diagnose, module map, runbooks, safe changes, tuning, `intelkb report-out` |
| [UPDATING.md](UPDATING.md) | Bring a new version inside, keep inside fixes (`inside/main`), roll back, send fixes out without data; `intelkb version --check-update` |

## Install and run

| Doc | What it is for |
| --- | --- |
| [../INSTALL.md](../INSTALL.md) | Build the offline bundle, install on the KB PC, configure, schedule, update |
| [INSIDE_CHECKLIST.md](INSIDE_CHECKLIST.md) | Step-by-step checks inside the network, with pass criteria |
| [OPTIONS.md](OPTIONS.md) | Every setting, its default and alternatives |
| [PROFILES.md](PROFILES.md) | `pilot` (core only) vs `full` (everything on) |
| [MODELS.md](MODELS.md) | Model tiers, several endpoints, which model or agent does each AI job |
| [AGENT_JOBS.md](AGENT_JOBS.md) | Agent work queue: T3 agents (e.g. Claude-led with GLM 5.3 Flash) doing AI jobs |
| [OPERATIONS.md](OPERATIONS.md) | Locks and branches, `log.md`, gaps, checks, originals, tracing, reprocess, undo, safety, models, logs |
| [GOVERNANCE.md](GOVERNANCE.md) | Agent tokens, audit log, permission labels, retract/purge/holds/retention, releases and rollback, service, watchdog, secrets |
| [INCIDENTS.md](INCIDENTS.md) | Incident runbook: wrong fact, leaked token, bad index or bundle, erasure, outages; post-mortem note |
| [DEVDOCS.md](DEVDOCS.md) | Offline library docs in the bundle for coding agents: API reference, upstream docs, Python docs, search |
| [LICENSES.md](LICENSES.md) | Licences of every dependency and bundled model |
| [DATA_FORMAT.md](DATA_FORMAT.md) | KB data format version, every file and field, `intelkb migrate`, adding a migration |
| [CI_INSIDE.md](CI_INSIDE.md) | The change gate every code change must pass (`scripts\check_change.ps1`), CI pipelines for GitLab, Gitea/Forgejo, Azure DevOps, Jenkins, Bitbucket/Bamboo, the eval baseline |
| [../stress/README.md](../stress/README.md) | Stress test: 100-200 varied documents, faults, load, soak, invariants, report |

## People who use or review the KB

| Doc | What it is for |
| --- | --- |
| [REVIEWER_ROUTINE.md](REVIEWER_ROUTINE.md) | The 15-minute morning review |
| [REVIEW_FLOW.md](REVIEW_FLOW.md) | Which changes go where, and how to review a merge request |
| [AI_REVIEW.md](AI_REVIEW.md) | Review presets (shadow first), kinds of change, audits, meaning check, hidden instructions, undo |
| [OBSIDIAN.md](OBSIDIAN.md) | Reading the KB repo in Obsidian |

## Research agents

| Doc | What it is for |
| --- | --- |
| [AGENTS.md](AGENTS.md) | How agents search, quote, write answers and propose knowledge over MCP |
| [AGENT_EVAL.md](AGENT_EVAL.md) | Measuring how well agents use the KB: `intelkb agent-eval`, runs format, pass^k, judges |
| [TRADECRAFT.md](TRADECRAFT.md) | Source grading, independent originators, time, likelihood terms, ACH, owners and review-by; how to change each rule |
| [CITATIONS.md](CITATIONS.md) | Citation notes (footnotes/endnotes), intel items vs synthesis sources, Word export, aligning with the internal citation skill |

## Design details

| Doc | What it is for |
| --- | --- |
| [ARCHITECTURE.md](ARCHITECTURE.md) | Components, module map, multilingual search, processes, data flow |
| [TRACEABILITY.md](TRACEABILITY.md) | The chain from answer to original file, quote rules |
| [SYNTHESIS.md](SYNTHESIS.md) | Topic summaries, concept and comparison pages, findings |
| [IMPORT_KB.md](IMPORT_KB.md) | Importing KBs built earlier by AI as unverified material, with seeds |
| [NAMES.md](NAMES.md) | Names across scripts: matching keys, merge rules, undo, never-merge, measuring |
| [CONVENTIONS.md](CONVENTIONS.md) | File layout and naming conventions in a KB repo |
| [ONTOLOGY_GUIDE.md](ONTOLOGY_GUIDE.md) | How the ontology is written and changed |
| [../DISCOVERY_TASK.md](../DISCOVERY_TASK.md) | Fitting the KB to real material before the pilot |

## Measurement and research

| Doc | What it is for |
| --- | --- |
| [PILOT_MEASUREMENT.md](PILOT_MEASUREMENT.md) | Pilot questions, per-layer eval, AI review audit, stats |
| [../bench/README.md](../bench/README.md) | Comparing the KB with other knowledge systems on the same data |
| [research/11-tradecraft.md](research/11-tradecraft.md) | Research behind the tradecraft rules: standards, what works, pitfalls, sources |
| [research/RESEARCH.md](research/RESEARCH.md) | Summary of 10 research reports and the proposed changes (pending decisions) |
| [research/](research/) | The 10 full research reports with sources |

# intel-kb-offline

A knowledge base that research agents search, cite and extend, running entirely inside a
closed network. AI builds and maintains it; people approve what counts as true, with an AI
reviewer that starts in shadow mode and takes over kind by kind only when measured as reliable.

- **Runs on** a small Windows PC (no GPU, no Docker), plain Python, from an offline bundle
  (~2.5 GB with models). LLM, OCR and vision are internal APIs; KB repos live on your Git server.
- **Layers:** source snapshots (+ original files) and cards → candidate facts → approved facts
  (one file per entity, no duplicates, history kept) → approved wiki (topics, concepts,
  comparisons, findings) written only from approved facts. Optional AI-owned working wiki.
- **Traceable:** answer → fact → verbatim quote → snapshot passage → source → original file.
  Agents quote only through `cite`; `verify_answer` checks claims and builds an evidence table.
- **Hebrew first:** BGE-M3 vectors, Hebrew/Arabic/Persian normalisation, a prefix-aware keyword
  column, n-gram names, Confluence RAG, fused with RRF.
- **Governed:** the review policy decides who approves each kind of change; merge requests on
  your Git server; every decision logged; `intelkb revert` undoes a period of approvals.
- **Runs itself:** nightly ingestion per KB, rechecks when sources change, morning digest.

## Quick start (pilot)

1. Outside the network: `scripts\build_offline.ps1` (packages, models, Python, MinGit, VC++
   runtime, checksums), then `scripts\windows_selftest.ps1` to test it.
2. Inside: copy the folder, `scripts\install.ps1 -CheckOnly`, then `scripts\install.ps1`;
   edit `config\settings.toml`; `intelkb doctor --all` until it passes.
3. Follow [docs/INSIDE_CHECKLIST.md](docs/INSIDE_CHECKLIST.md) step by step.
4. Discovery: `intelkb discover --sample 40 --rag-query "..."`, approve the ontology and topic
   tree (see [DISCOVERY_TASK.md](DISCOVERY_TASK.md)).
5. `scripts\run_nightly_now.ps1`, review the merge requests, then `scripts\register_tasks.ps1`.
6. Set `INTELKB_MCP_TOKEN`, point T3 agents at `http://<kb-pc>:8765/mcp` with that token, and
   give them [docs/AGENTS.md](docs/AGENTS.md).
7. Measure: `intelkb eval eval\questions.yaml` ([docs/PILOT_MEASUREMENT.md](docs/PILOT_MEASUREMENT.md)).

**Start here:** the brief, as [designed page](docs/BRIEF.html) (works offline), [PDF](docs/BRIEF.pdf)
or [markdown](docs/BRIEF.md). **All docs:** [docs/README.md](docs/README.md). **Decisions so far:** [docs/DECISIONS.md](docs/DECISIONS.md); **waiting for decision:** [docs/research/DECISIONS_PENDING.md](docs/research/DECISIONS_PENDING.md).
**Reviewers:** [docs/REVIEWER_ROUTINE.md](docs/REVIEWER_ROUTINE.md). **Coding agents:** [CLAUDE.md](CLAUDE.md).

## Commands

| Command | What it does |
| --- | --- |
| `intelkb init --all` | Clone or create each KB repo from `kb-template/` |
| `intelkb doctor --all` | Check settings, repos, endpoints, models, profile |
| `intelkb report-out --since 7d` | Status report safe to take outside: no document text, names, hosts or paths (`docs/MAINTAINING.md`) |
| `intelkb version --check-update <new code>` | What a new version changes, before updating (`docs/UPDATING.md`) |
| `intelkb discover` | Study sample sources; propose ontology, topic tree, glossary, settings |
| `intelkb ingest <paths>` | Ingest files now (outside the nightly run) |
| `intelkb nightly --all` | Full nightly cycle; `--ignore-window` to run now |
| `intelkb poll --all` | Pull merged reviews, stamp approvers, rebuild open branches, re-index (every 5 min) |
| `intelkb propose` / `wiki` | Run just the proposal or wiki step |
| `intelkb index [--rebuild]` | Update or rebuild the search index |
| `intelkb search "..."` | Search like an agent |
| `intelkb cite "quote" [--source id]` | Verify a quote, get its citation key |
| `intelkb verify-answer answer.md` | Check an answer's citations, print the evidence table |
| `intelkb check [--shacl]` | Validate the verified layer, plus wider health checks |
| `intelkb gaps [--days N]` | Searches that found nothing approved |
| `intelkb findings [--stale]` | Saved agent findings |
| `intelkb eval questions.yaml` | Per-layer retrieval and answer evaluation |
| `intelkb review-audit` | How often the AI reviewer agrees with people, per kind |
| `intelkb review-session --reviewer NAME` | Review a short batch: evidence first, the AI's verdict after your call |
| `intelkb review-calibrate` | Set the AI reviewer's score threshold per kind from shadow data |
| `intelkb models` | Model tier, endpoints, and which model or agent does each AI job |
| `intelkb jobs` | Agent work queue: jobs waiting for, claimed by, or done by agents |
| `intelkb stats` | Throughput, quotes, backlog, usage, gaps |
| `intelkb calibrate-meaning pairs.csv` | Set the claim checker's threshold from labelled pairs |
| `intelkb revert --by ai --since <date>` | Undo a period of approvals (merge request) |
| `intelkb reprocess --job <job>` | Re-run items made by an older prompt or model |
| `intelkb export kb.ttl` | Verified layer as RDF with provenance |
| `intelkb reset-proposed` | Re-propose candidates next run |
| `intelkb serve` | MCP server for all KBs (token: `[server] token_env`) |
| `intelkb backup --all` / `restore <zip> --target <dir>` | Back up / restore local state with a checksum manifest |
| `intelkb restore-test --all` | Restore drill: backup, restore to a scratch folder, verify |

Benchmark against other knowledge systems: `python -m bench ...` ([bench/README.md](bench/README.md)).

## Repository layout

```
intelkb/        Python package (see docs/ARCHITECTURE.md for the module map)
bench/          system-agnostic benchmark for comparing knowledge systems on the same data
config/         settings.example.toml (every option, with defaults and alternatives)
kb-template/    starting content of each KB repo (ontology, SCHEMA.md, sources.yaml, ...)
scripts/        Windows build, install, self-test, scheduling, backup and probes
docs/           brief, handover, architecture, guides, research (docs/README.md lists them)
eval/           example pilot questions
tests/          pytest suite (no network) and the end-to-end self-test
```

Tests: `python -m pytest -q` (uses a fake LLM and fake embeddings).

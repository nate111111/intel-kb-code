# CLAUDE.md: working on intel-kb inside the network

This repo is intel-kb: a knowledge base that T3 research agents search, cite and extend,
running offline on one Windows PC. AI builds and maintains it; people approve what counts as true.

## Read first
1. `docs/SESSION_HANDOVER.md`: decisions so far and why, what is built, what is open.
2. `docs/MAINTAINING.md`: the maintainer's handbook: diagnose, module map, runbooks, safe changes,
   tuning with evidence, when to stop and run `intelkb report-out`. Updates: `docs/UPDATING.md`.
   `docs/INSIDE_CHECKLIST.md`: the step-by-step install and test plan; work through it in order.
3. `docs/BRIEF.md`: the design. `docs/README.md` lists every doc.
4. `docs/DECISIONS.md`: every decision so far and why. Follow it; do not reopen a decision without asking Nate.
5. `docs/SETUP_AND_ADJUST.md`: what Nate sets up once inside, every knob by group, on-by-default items
   (confirmed by Nate Dec 6, 2026), and what must be tested on the Windows PC.
6. `docs/research/DECISIONS_PENDING.md`: proposals A3–J explained; all decided (Dec 2026) and built.
   Research behind them: `docs/research/RESEARCH.md` and the reports next to it.

## Ground rules from Nate
- Ask Nate before anything that cannot be undone: deleting data, force-pushing, rewriting Git
  history, changing the Git server's settings, registering or removing scheduled tasks.
- Never write secrets (tokens, keys, passwords) into files, commits, logs or chat. Use
  environment variables (`setx NAME "value"`), as the settings file names them.
- Never send confidential document text out of the network: summaries for outside use carry
  no document text, internal host names or people's data.
- Write plainly and briefly; Nate often reads on a phone.
- Do not build proposals Nate has not decided on (see the decisions list in the handover).
- Record each checklist step in `checklist-results.md`: `step | PASS/FAIL/SKIP | what you saw | what you changed`.

## Where things are
- Settings: `config\settings.toml` (every option with comments: `config\settings.example.toml`,
  explained in `docs/OPTIONS.md`). Secrets only in environment variables.
- Profile: `[kb_profile] name = "pilot"` (core only) or `"full"`; see `docs/PROFILES.md`.
- Review: `[review] preset` (shadow by default); see `docs/AI_REVIEW.md`.
- Per-KB data: `data\<kb>\repo` (Git clone of the KB repo), `data\<kb>\index`, `data\<kb>\originals`.
- Logs: `logs\` (scheduled tasks), `data\<kb>\repo\log.md`, morning digest in `data\<kb>\repo\digests\`.
- Library docs (offline, for fixing code that uses lancedb, mcp, docling, ...): `offline\devdocs\`;
  search with `.\.venv\Scripts\python.exe scripts\devdocs_search.py "<query>" [-p <package>]`; see `docs/DEVDOCS.md`.
- `docs/AGENTS.md` is for research agents that USE the KB over MCP, not for coding agents.

## Commands
- Tests: `.\.venv\Scripts\python.exe -m pytest -q` (offline, fake LLM).
- Change gate (tests, lint, audit, stress, eval): `scripts\check_change.ps1` (`-Quick`, `-Full`).
- End-to-end self-test: `.\.venv\Scripts\python.exe tests\windows_selftest.py --out selftest-inside --phase all`.
- Whole install test: `powershell -ExecutionPolicy Bypass -File scripts\windows_selftest.ps1 -SkipBuild`.
- Health: `.\.venv\Scripts\intelkb.exe doctor --all`; checks: `intelkb check`; measure: `intelkb eval`.
- Restore drill: `scripts\restore_test.ps1`. Backup: `scripts\backup.ps1`.
- Pre-merge check: `powershell -ExecutionPolicy Bypass -File scripts\check_change.ps1`.
- Report for outside help (no document text): `intelkb report-out --since 7d --out reports`.
- Before an update: `intelkb version --check-update <new code folder>` (`docs/UPDATING.md`).

## When changing code
- **Run the change gate before every merge; never merge on FAIL:**
  `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1` (summary in
  `check-results\<time>\summary.md`). `-Quick` is for feedback only, not for a merge. Never make it
  pass by weakening a test or a `[check]` setting, and never save a new eval baseline without Nate.
  See `docs/CI_INSIDE.md` (also: setting up the pipeline on the Git server).
- Small changes on a branch (`fix/<name>` from `inside/main`), a failing test first, then the fix.
- Run the pre-merge check `scripts\check_change.ps1` before every merge; merge only when it is green.
  Never weaken, skip or delete a test or check to pass it; never disable safety, the injection guard
  or quote verification (`docs/MAINTAINING.md` section 4).
- Data format changes only through a migration (`docs/DATA_FORMAT.md`), and only after asking Nate.
- Keep Windows PowerShell 5.1 compatibility: `.ps1` files ASCII only; check `$LASTEXITCODE`
  after every native command.
- Read and write text as UTF-8; KB files keep LF line endings (`kb-template/.gitattributes`).
- New options go into `config\settings.example.toml` (with alternatives in a comment) and
  `docs/OPTIONS.md`. Run the tests before committing; do not push without asking Nate.

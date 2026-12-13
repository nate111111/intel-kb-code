# Governance, security and operations

Built from research group I (decided by Nate, Dec 2026). Rule: **nothing is closed by default**.
Every control exists and is switchable; agents and people keep full access until Nate issues
tokens, sets labels or turns a switch on. Settings: `config/settings.example.toml` (sections
`[agents]`, `[audit]`, `[access]`, `[secrets]`, `[reports]`, `[retention]`, `[watchdog]`,
`[service]`), explained in [OPTIONS.md](OPTIONS.md#governance-security-and-operations).
Incidents: [INCIDENTS.md](INCIDENTS.md). Research: [research/10-governance-ops.md](research/10-governance-ops.md).

| # | What | Default |
| --- | --- | --- |
| I1 | One token per agent (scopes, expiry, rate limit, stored hashed); audit log of every tool call | no tokens (open); audit on |
| I2 | Signed bundles enforced; side-by-side releases; one-step rollback with a data snapshot | enforced only once a public key is placed; releases optional |
| I3 | Retract (history kept) and purge (legal erasure); legal holds; retention classes | commands only; retention off |
| I4 | Permission labels on sources and facts (facts inherit the strictest) | labels stored, filtering off |
| I5 | Server as a Windows service (WinSW); watchdog | scheduled task; watchdog task on request |
| I6 | Incident runbook; `report_wrong_fact` tool | tool on; reports never change facts by themselves |
| I7 | Secrets in Windows Credential Manager | environment variables |

## Tokens

Without tokens, every caller is "anonymous" with `[agents] anonymous_scopes` (read and propose).

```
intelkb agent-token add t3-lead --scopes read,propose --days 90 [--rate 120]
intelkb agent-token list
intelkb agent-token revoke t3-lead          (or a token id: tok-1a2b3c)
```

- `add` prints the token once. Put it in that agent's MCP configuration as
  `Authorization: Bearer <token>`. Only its SHA-256 is stored (`config/agent_tokens.json`, not in Git).
- Once any agent token has been issued, `require_token = "auto"` requires a token from every caller
  (the shared `INTELKB_MCP_TOKEN` still works, with `shared_token_scopes`). This is checked per
  request: the first `add` closes a running server, no restart needed. It stays closed when every
  token has expired or was revoked (callers then get 401); only `require_token = "off"` reopens it.
- Scopes: `read` (all read tools) and `propose` (`propose_change`, `propose_finding`,
  `report_wrong_fact`, `export_docx`; also `next_job` and `submit_job` when `[agent_jobs] enabled`).
  No tool merges or deletes.
- Pointer-only tokens (`[server] pointer_tokens_env`, research J5) work alongside: such a caller is
  `pointer` with the `read` scope only and gets ids, locations and hashes but no text. Shared and
  agent tokens get full text; callers without a token get `[server] default_scope` (`full`).
- Rate limit per token (`--rate`, calls per minute; 0 = none). Expiry: `default_days` (90).
  `intelkb doctor` and the watchdog warn when a token expires within 14 days, or when tokens
  were issued but none is active.
- `bind_agent_name = true`: an agent cannot propose under another agent's name.

## Audit log

`logs/audit/audit-YYYY-MM-DD.jsonl`: one line per tool call (agent, token id, client IP, tool, KB,
hash of the arguments and query, fact and source ids returned, ok/error, time) and per failed
login. No query text unless `include_args = true`; never a token. Lines are hash-chained:

```
intelkb audit verify          chain intact? (doctor runs it too)
intelkb audit report --days 7 calls, denials and errors per agent; failed logins per client
intelkb audit anchor          write the chain's last hash into each KB repo (also nightly with anchor_in_git = true)
```

## Labels

Each source can carry `classification`, `compartments` (need-to-know tags) and `owner` in
`source.yaml`; a fact can carry its own. A fact's effective label is the strictest of its own and
its evidence sources'.

```
intelkb label show doc-1a2b3c4d5e | f-1a2b3c4d
intelkb label set doc-1a2b3c4d5e --classification confidential --compartments ops --owner "Dana"
```

New sources get labels from `[[access.label_rules]]` (by origin path) or `default_classification`.
`intelkb check` reports unknown levels. With `[access] enforce = true` every MCP result is filtered
for the caller: list items that mention a fact or source above the caller's clearance (or outside
its compartments) are dropped, and a single restricted item is refused. Clearance comes from the
agent's token (`agent-token add --clearance secret --compartments ops`); callers without one get
`anonymous_clearance`. Limits: filtering happens after search, so a search can return fewer
than k hits; topic tree titles are not filtered.

## Deleting: retract, purge, holds, retention

- **Retract (Tier A)**, history kept: `intelkb retract doc-... [f-...] --reason "..." --by Nate`
  opens a merge request. When merged, the source leaves search, facts lose its evidence and those
  left without evidence are retired. Undo: revert the merge.
- **Purge (Tier B)**, legal erasure: `intelkb purge doc-... --reason "..." --by Nate` prints the
  plan. The source must be retracted (merged) and not on hold. `--execute` deletes the local
  originals, removes the files from main, rebuilds the index without it, cleans old index versions
  and adds a content-free line to `governance/erasures.jsonl`. History is NOT rewritten by the
  command: `data/<kb>/purge-<id>.txt` has the exact steps (mirror backup, `git filter-repo
  --sensitive-data-removal`, force push, server housekeeping, LFS clean-up, re-clone, backups).
  Ask Nate before each of them.
- **Legal hold**: `intelkb hold add --source doc-... --reason "case 17" --by Nate` (or
  `--path-glob`), `hold list`, `hold remove <id>`. Held sources are never purged or expired.
  Stored in `governance/holds.yaml` in the KB repo.
- **Retention** (off): classes in `[retention.classes]` (days after first ingest), per source
  `retention_class` (`intelkb label set doc-... --retention-class short`) or `[[retention.rules]]`.
  `intelkb retention` lists what is due; `--propose`, or every night with `enabled = true`, opens one
  retraction merge request. Nothing is deleted without people.

## Releases and rollback

`scripts/release.ps1` (optional) keeps each bundle in its own folder:

```
release.ps1 -Action Init -Base C:\intelkb -From C:\Users\<user>\dev\intelkb   (copies config, data, logs once)
release.ps1 -Action Install -Base C:\intelkb -Source E:\intelkb-bundle [-RequireSignature]
release.ps1 -Action Rollback -Base C:\intelkb
release.ps1 -Action List | Prune -Base C:\intelkb
```

Install verifies checksums and the signature, builds the release's own `.venv`, runs `doctor`,
stops the server, snapshots `shared\data` and `shared\config`, switches the `current` junction and
starts the server. Rollback switches back and restores that snapshot. Prune keeps the newest two
releases. Tasks and the service must point at `<Base>\current`.

**Signed bundles enforced**: put the trusted minisign public key in `config\bundle-signing.pub`
(from a trusted place, never from the bundle). From then on `install.ps1` refuses an unsigned
bundle or a bad signature. `-RequireSignature` enforces it without the key file present.

## Service and watchdog

- `scripts\service.ps1 -Action Install [-Account]` (admin, once; ask Nate) installs the server as
  the Windows service `intelkb-server` with WinSW (bundled, pinned by SHA-256): starts with Windows,
  restarts on failure, logs in `logs\service\`. Then set `[service] mode = "winsw"` and run
  `register_tasks.ps1 -NoServerTask`. A service does not see your user environment variables:
  use `[secrets] store = "keyring_then_env"` and store secrets as the service account.
- `intelkb watchdog` checks last successes (nightly, poll, backup), disk (70% warn, 85% fail),
  `GET /health`, test questions (`[[watchdog.canary]]`, once a day), failed logins and open
  reports. `register_tasks.ps1 -Watchdog` runs it hourly; results in `logs\watchdog.json`;
  optional Windows Event Log entry (`event_log = true`).

## Secrets

`[secrets] store = "env"` (default) reads the environment variables the settings name.
`keyring` reads only Windows Credential Manager; `keyring_then_env` tries it first.

```
intelkb secret set INTELKB_LLM_KEY      (asks for the value; never shown or logged)
intelkb secret check INTELKB_LLM_KEY    (says where it was found, not the value)
intelkb secret delete INTELKB_LLM_KEY
```

Credential Manager is per Windows account: under a service account, run these as that account
(`runas /user:<account> ...`). To test before switching: store a secret, run `intelkb secret check`
as the account the server runs as, then `intelkb doctor`.

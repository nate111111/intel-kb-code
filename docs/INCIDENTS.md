# Incident runbook

What to do when something goes wrong. Each case: notice, contain, fix, check, write it up.
Ask Nate before anything that cannot be undone (deleting data, force pushes, history rewrites,
scheduled tasks, the service). Tools: [GOVERNANCE.md](GOVERNANCE.md), [OPERATIONS.md](OPERATIONS.md).

## A wrong fact

Noticed by: an agent's `report_wrong_fact`, `intelkb reports list`, the digest, a person.

1. `intelkb reports list`; `explain_fact` (or `intelkb search`) to see the evidence and who approved it.
2. Wrong quote or wrong reading: fix it with a merge request (edit the entity file), or
   `intelkb retract f-... --reason "..." --by <you>`.
3. Wrong source: `intelkb retract doc-... --reason ... --by ...` (all its facts lose that evidence).
4. Many wrong facts from one reviewer or one night: `intelkb revert --by ai --since ... --until ...`.
5. Findings that cited it turn stale by themselves (`intelkb findings --stale`).
6. `intelkb reports close r-... --note "..." --by <you>`.

## A leaked token

1. `intelkb agent-token revoke <agent or tok-id>` (works at once, no restart). Shared token:
   change `INTELKB_MCP_TOKEN` and restart the server.
2. `intelkb audit report --days 30` and the audit files: which calls used it, from which client.
3. Issue a new token: `intelkb agent-token add <agent>`.
4. If the token could propose: check open merge requests from that agent and close bad ones.

## Corrupt or missing search index

The index is rebuilt from the KB repo: `intelkb index --rebuild --all` (hours for large KBs).
Stop the server first (search fails during a rebuild), rebuild, start. Check with `intelkb doctor --all` and a test
question (`intelkb watchdog --canary`).

## A bad bundle or a bad update

1. `scripts\release.ps1 -Action Rollback -Base <base>` (side-by-side releases), or reinstall the
   previous bundle with `install.ps1`.
2. Signature or checksum failure during install: do not use `-SkipSignature`; get the bundle again.
3. Data format newer than the code after a rollback: restore the snapshot (Rollback does) or
   `intelkb restore`.

## Instructions hidden in a document (prompt injection)

Flagged items always go to a person (docs/AI_REVIEW.md). If one got through: retract the source,
revert what the AI approved from it (`intelkb revert --by ai --since <date>`), add a hold if it is
evidence.

## Data that must be erased (legal request)

`intelkb hold list` (a hold wins: talk to whoever set it), then retract, merge, `intelkb purge
doc-... --reason ... --by ...` (plan), `--execute`, then the history steps in
`data\<kb>\purge-<id>.txt` with Nate. The erasure register keeps a content-free record.

## Server down, nightly not running, disk full

`intelkb watchdog` (or `logs\watchdog.json`) says which. Server: `scripts\service.ps1 -Action
Status` or the "intel-kb server" task; `logs\serve.log`. Nightly: `logs\nightly.log`, the
digest. Disk: the index drops old table versions after syncs (`[index] keep_versions_hours`, 24);
old releases and snapshots: `release.ps1 -Action Prune`; old backups by hand.

## After every incident

Write a short note in the KB repo (`governance/incidents/YYYY-MM-DD-<slug>.md`):

```
# <date> <what happened>
Noticed: when, how
Impact: what was wrong, for how long, who used it (audit log)
Fixed: what was done, by whom
Prevent: what changes (setting, check, test, routine)
```

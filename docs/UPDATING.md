# Updating: bringing a new version inside, keeping inside fixes

How a new version from GitHub gets into the closed network without losing the fixes made inside,
and how inside fixes go back out without any document content. For Nate and the coding agent inside.
Ask Nate before any step marked **(ask Nate)**.

## The pieces

| Piece | What it holds | Where |
| --- | --- | --- |
| Code repo | the intel-kb source (this repo): `intelkb\`, `scripts\`, `docs\`, `config\settings.example.toml`, tests | a repo on the inside Git server, and the working copy on the KB PC |
| Bundle | what the build adds: `offline\` (wheels, models, Python, MinGit, security reports, `manifest.json`) | a folder from the transfer medium, or a separate "bundle repo" (Git LFS) on the inside Git server if you keep one |
| Your settings and data | `config\settings.toml`, `data\`, `logs\`, `backups\` | only on the KB PC; never in either repo |

Branches in the inside code repo:

| Branch | Rule |
| --- | --- |
| `outside/main` | exactly what came from outside, one commit per import. Never edited inside. |
| `inside/main` | what runs: `outside/main` plus the inside fixes. Deployed from here. |
| `fix/<name>` | one inside fix at a time, branched from `inside/main` ([MAINTAINING.md](MAINTAINING.md#4-make-a-change-safely)) |
| `update/<date>` | a new outside version being merged into `inside/main` |

Tag each deployed state: `git tag deployed/2026-12-20` on `inside/main`. Rollback goes back to a tag.

## One-time setup inside

```powershell
cd C:\Users\<you>\dev\intelkb                     # the install folder (a Git working copy)
git switch -c outside/main                        # what came in on day one
git switch -c inside/main                         # what runs
git remote add origin <inside Git server URL of the code repo>
git push -u origin outside/main inside/main
```

If the install folder was copied without `.git`, run `git init` there first, commit everything except
`offline\`, `data\`, `logs\`, `config\settings.toml` (they are in `.gitignore`), then the lines above.

## Outside: prepare the new version

1. Build the bundle on the internet PC as usual (`scripts\build_offline.ps1`; [INSTALL.md](../INSTALL.md)).
2. Put the code as a Git bundle file next to it, so history comes in too:
   `git bundle create intelkb-code-<date>.bundle <branch>` (for example `windows-and-review` or `main`).
3. Carry in: the `.bundle` file and the `offline\` folder (or the whole built folder).

## Inside: bring it in, step by step

**1. Look before changing anything.** Unpack the new code into a separate folder (never over the
running one), for example `C:\intelkb-new`:

```powershell
git clone E:\intelkb-code-2026-12-20.bundle C:\intelkb-new
.\.venv\Scripts\intelkb.exe version --check-update C:\intelkb-new
```

`version --check-update` reads the new code as files and lists: the new data format and which KBs
will need `intelkb migrate`, settings keys added or removed, defaults that changed (and which of them
you set yourself), keys in your `settings.toml` the new code ignores, whether the search index will be
rebuilt, package changes, prompt changes (reprocess), new commands and changed scripts, and the steps
to take. `PROBLEM:` lines (for example the new code is older than your data) mean stop.

**2. Import into `outside/main`.**

```powershell
git fetch E:\intelkb-code-2026-12-20.bundle <branch>:incoming
git switch outside/main
git merge --ff-only incoming                      # outside/main only ever moves forward
git branch -d incoming
```

If `--ff-only` fails, outside history was rewritten: stop and ask outside which commit to use.

**3. Merge into an update branch.**

```powershell
git switch -c update/2026-12-20 inside/main
git merge outside/main
```

Conflicts: `git status` lists them. For each file, keep the outside change and re-apply the inside fix
on top of it, unless the outside version already fixes the same problem (then drop the inside fix).
Never resolve by deleting a test. `git add <file>` each, then `git commit`.

**4. Install the new packages and models** if step 1 listed package changes or a new bundle:
`install.ps1` from the new `offline\` (or `release.ps1 -Action Install` for side-by-side releases,
[GOVERNANCE.md](GOVERNANCE.md#releases-and-rollback)). Keep `config\settings.toml` and `data\`.

**5. Run the pre-merge check** on the update branch:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\check_change.ps1
.\.venv\Scripts\intelkb.exe doctor --all
```

All green, or stop and fix on the update branch (a failing test from outside that fails only
inside is a finding for `report-out`, [MAINTAINING.md](MAINTAINING.md#8-when-to-stop-and-report-out)).

**6. Back up, then switch.**

```powershell
powershell -ExecutionPolicy Bypass -File scripts\backup.ps1
scripts\stop.ps1
git switch inside/main
git merge --ff-only update/2026-12-20
git tag deployed/2026-12-20
scripts\start.ps1
```

**7. Data format** (only if step 1 said so):

```powershell
intelkb migrate --all --dry-run
intelkb migrate --all            # one branch + merge request per KB, never main
```

Review and merge each migration merge request, then `intelkb poll --all` and `intelkb doctor --all`
(each KB shows its data format as current). Until merged, that KB is read-only. See [DATA_FORMAT.md](DATA_FORMAT.md).

**8. Search index** (only if step 1 said a rebuild is likely): the next sync builds a new generation
beside the old one and switches when it is complete; or start it at once with
`intelkb index --all --rebuild` (server stopped on Windows). It needs twice the index disk space.

**9. Settings:** add any new keys you want from the new `config\settings.example.toml`
([OPTIONS.md](OPTIONS.md)); rename keys the check listed as unknown. Defaults that changed follow
DECISIONS.md; do not override them back without asking Nate.

**10. Watch** the next nightly (`logs\nightly.log`, digest), then `intelkb eval` against the last
result (`--compare`) if search code changed.

## Roll back if it is bad

| What is bad | Do |
| --- | --- |
| Code | `scripts\stop.ps1`; `git switch inside/main`; `git reset --hard deployed/<previous date>` **(ask Nate: moves the branch back)**; or `release.ps1 -Action Rollback`; `scripts\start.ps1` |
| Packages | reinstall the previous bundle (`install.ps1` from the previous `offline\`), or `release.ps1 -Action Rollback` |
| Search index | `intelkb index --rollback` (one step back; change the settings back first if they caused it) |
| Data format already migrated | the old code refuses newer data (exit 3). Restore the backup from step 6 (`intelkb restore`, [INCIDENTS.md](INCIDENTS.md#a-bad-bundle-or-a-bad-update)) **(ask Nate)**, or stay on the new code and fix forward |

## Send inside fixes back out (no document content)

Inside fixes must reach outside, or the next update reverts them. Nothing with data may leave.

1. List them: `git log --oneline outside/main..inside/main`.
2. For each fix, write a short note in report-out style (Nate retypes or photographs it):

   ```
   Fix: <one line, e.g. "Excel walker crashed on merged header cells">
   Symptom: <error type and scrubbed message, from intelkb report-out>
   Where: intelkb/<file>.py, function <name>
   Change: <what the code does now, in words, 2-5 lines>
   Test: tests/<file>.py::<test name>, what it builds and checks
   Version: code commit <hash> on inside/main, based on outside <hash>
   ```

3. The diff itself may go out **only if it holds no data**: code and tests with made-up test data.
   Check before: `git diff outside/main inside/main --stat`, then read the whole diff. No document
   text, quotes, entity or people's names, host names, internal URLs, paths, user names, or anything
   copied from real files. If in doubt, send only the note; outside re-implements it from the note.
4. Outside, the fix is re-applied on GitHub; the next bundle brings it back, and step 3 above
   merges cleanly (the change is already there).

Related: [MAINTAINING.md](MAINTAINING.md) (how to make a fix), [INSTALL.md](../INSTALL.md#updating)
(the short install-side list), [GOVERNANCE.md](GOVERNANCE.md#releases-and-rollback) (side-by-side releases).

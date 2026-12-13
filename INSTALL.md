# Installing intel-kb in the closed network

## 0. What you need

| Item | Notes |
| --- | --- |
| KB PC | Windows 10/11 **64-bit**, 16 GB RAM is fine. Nothing else: Python 3.12, Git (MinGit) and the Visual C++ runtime are in the bundle and installed only if missing |
| GLM endpoint | OpenAI-compatible `/v1/chat/completions`, inside the network |
| OCR API, vision API | optional; only for scanned pages and images in documents |
| Embedding API | optional; default is the bundled local multilingual model |
| Confluence REST + RAG MCP | optional; `[confluence] mode` |
| Git server | one empty repo per KB and a bot (service) account, see "Git server rights" below. Git LFS on the server is recommended (second copy of the original files) |

### Git server rights

- **The bot account needs push rights to `main`.** Sources, cards and candidates go to `main`
  directly, and once a kind of change is switched from shadow to `ai` (see docs/AI_REVIEW.md),
  AI-approved changes go straight to `main` too. It also pushes branches and opens merge requests,
  so give its token those rights as well.
- **Protect `main` for people:** nobody pushes to it directly except the bot; reviewers merge
  merge requests. (GitLab: protected branch, "Allowed to push" = the bot only, "Allowed to merge"
  = reviewers.) The bot must be able to push to `main`: a mode
  where it never pushes to `main` (`raw_layers = "mr"`) is reserved but not built yet, and
  `intelkb doctor` reports it as FAIL if set.
- **Git LFS** (optional): with `keep_originals = "both"` (default) the original files are also
  stored in the repo via LFS when the server accepts it. The KB checks this once by itself;
  `intelkb doctor` shows the result.

## 1. Build the offline bundle (internet-connected PC)

```powershell
git clone <this repo> intel-kb-offline
cd intel-kb-offline
powershell -ExecutionPolicy Bypass -File scripts\build_offline.ps1
```

This fills `offline\` (about 2.5 GB) with everything the KB PC needs:

| File | Used on the KB PC only if |
| --- | --- |
| `wheels\` | always: Python packages for Windows, Python 3.12 64-bit (built with `pip wheel` on the build PC) |
| `requirements.lock` | always: every wheel pinned with its SHA-256; installed with `--require-hashes` |
| `models\` + `models\manifest.json` | always: BGE-M3 embeddings (`bge-m3\`, int8 ONNX, from Xenova/bge-m3), Docling PDF models (`docling\`), HHEM-2.1-Open claim checker (`hhem\`), fastembed MiniLM (fallback). Sizes and SHA-256 of every file are checked when intelkb starts |
| `python-installer.exe` (3.12.10) | no 64-bit Python 3.12 is found |
| `mingit.zip` (latest Git for Windows, portable) | `git` is not on PATH |
| `vc_redist.x64.exe` (Visual C++ 2015-2022) | the runtime is missing or older than 14.30 |
| `security\` | `sbom.cdx.json` (CycloneDX software bill of materials), `pip-audit.json` + `pip-audit.txt` (readable table), `osv\` (offline vulnerability scanner + PyPI database, if it could be downloaded), `osv-report.txt` |
| `alias_lists\`, `tools\WinSW-x64.exe` | standard name lists (off until named in `[names] alias_tables`); WinSW for the optional Windows service |
| `devdocs\` | never by intelkb: offline library docs for coding agents (API reference of the installed packages, upstream docs, Python docs; search with `scripts\devdocs_search.py`). Optional; see docs/DEVDOCS.md |
| `manifest.json`, `versions.txt`, `checksums.txt` | always: what is in the bundle, and integrity |
| `completeness.txt` | the build's last check: every item with its size, `RESULT: PASS` or `FAIL` |
| `checksums.txt.minisig` | only if the bundle was signed (`-MinisignKey`) |

The build proves the lock before you carry anything in: it installs every package from
`offline\wheels` with `--require-hashes` and loads the models with the network switched off.
`pip-audit` and `osv-scanner` results are warnings, not failures: read `security\pip-audit.txt`
(package, version, advisory, fixed version, and whether it is accepted in `config\security_exceptions.toml`)
before carrying the bundle in. The install repeats the osv-scanner check offline; it never stops the install. Build-time tools (cyclonedx-bom, pip-audit) are not in the bundle.

**Signing (optional).** With [minisign](https://github.com/jedisct1/minisign) (Ed25519, runs on
Windows) and a key kept off the build PC: `scripts\build_offline.ps1 -MinisignKey D:\keys\intelkb.key`
writes `offline\checksums.txt.minisig`. Inside, put the **public** key in `config\bundle-signing.pub`
(committed in a trusted place, never taken from the bundle itself) and `minisign.exe` on PATH or in
`tools\`; `install.ps1` then refuses a bundle whose signature does not match, **and refuses unsigned
bundles** (signed bundles enforced; `-RequireSignature` does the same without the key file). Without
the key file, unsigned bundles are checked with checksums only. Side-by-side releases with one-step
rollback, the Windows service and the watchdog: docs/GOVERNANCE.md.

Re-runs reuse finished downloads (installers, MinGit, models, pip's cache), so running the same
command again after a failure continues where it stopped. Options for faster re-runs:

| Option | Effect |
| --- | --- |
| `-KeepWheels` | do not empty `offline\wheels` first (stale versions make the lock step fail) |
| `-SkipModels` | keep `offline\models` as it is (only the model manifest is rewritten) |
| `-OnlyModels` | redo only the model downloads, the model manifest and the checksums (needs an earlier full build) |
| `-SkipSecurity` | leave out the SBOM, pip-audit and osv-scanner steps |
| `-SkipDevDocs` | leave out `offline\devdocs` (library docs for coding agents; `-DevDocsArgs` passes options, see docs/DEVDOCS.md) |
| `-OsvScannerVersion v2.x.y -OsvScannerSha256 <hash>` | pin osv-scanner; the download is refused if the hash differs. Unpinned builds print the downloaded hash and store it in `offline\security\osv\osv-scanner.sha256` |

Models are downloaded at a fixed commit of each Hugging Face repo; the commits are recorded in
`offline\models\revisions.json`. To rebuild a bundle with exactly the same models:
`python scripts\fetch_models.py offline\models --revisions-from <old bundle>\offline\models\revisions.json`.
| `-MinFreeGB 6` | free space required before the build starts |

Each of the 11 steps prints `[n/11]` with the time since the start. If one fails, the script prints
the step, the exact command that failed and a hint, then stops.

**Everything is in by default:** the re-ranker, the sparse head, the alias lists and the osv
database are included unless you pass `-SkipReranker`, `-SkipAliasLists` or `-SkipSecurity`.
Docs, tests and the test data are in the code. Step 10 lists every item with its size and **fails
if a required item is missing** (MinGit only warns: it is needed only on a KB PC without Git).
The build also writes `bundle-pins\` (small, committed): the hash lock, the model and tools
manifests and any wheels the build PC made itself. Commit it after each build; way B needs it.

Installers are signature-checked. If this PC has no 64-bit Python 3.12, the bundled one is
installed for this user (PATH unchanged) and used for the build; or pass `-Python C:\path\to\python.exe`.
Copy the whole folder to the transfer medium.

To test everything on this PC first (build, install, doctor, tests, an end-to-end run with fake
and with the real embedding model), run:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows_selftest.ps1 [-TestTasks]
```

It writes one log per step and `summary.md` to `selftest-logs\<time>\`. `-TestTasks` also
registers the Task Scheduler tasks, runs the poll task once and removes them again.
`-SkipBuild`, `-SkipInstall`, `-SkipModels`, `-OnlyModels` and `-SkipSecurity` shorten re-runs.

### What to expect on the first run

| | Build (`build_offline.ps1`) | Install (`install.ps1`) | Self-test (`windows_selftest.ps1`) |
| --- | --- | --- | --- |
| Time | 20-60 min (wheels, then models) | 5-15 min (checksums, then packages) | 30-90 min with the build; 10-20 min with `-SkipBuild` |
| Downloads | about 3 GB | none | as the build |
| Disk | `offline\` about 2.5 GB, plus about 3 GB of pip cache and build venvs in `%TEMP%` | `.venv` about 2.5 GB | both, plus logs |
| Prompts | none | one Windows admin prompt, only if the Visual C++ runtime is missing | as install |

Red warning lines from pip or from `doctor` (endpoints not reachable outside the closed network)
are expected. The run is fine when the summary says `ALL PASSED`, or when the only `INFO` lines
are `pc_check_before` and `doctor`. Send `selftest-logs\<time>\summary.md` and the logs of any
failed step: they hold no document content.

## 1b. Two ways into the closed network

Only Git crosses into the network (GitHub, then the inside Git server). The bundle is about 3 GB;
GitHub refuses files over 100 MB and pushes over 2 GB. Pick one way:

| | A. Bundle repo (everything through Git) | B. Inside mirrors (only code through Git) |
| --- | --- | --- |
| What crosses | the code plus all of `offline\`, split into 90 MB parts | the code, with `bundle-pins\` committed |
| Needs inside | nothing else | a PyPI mirror; a Hugging Face mirror or a file server for models; a file server for the installers |
| Size through Git | about 3 GB per first build, then only what changed | a few MB |

### A. Bundle repo

Outside, after a build that ended with `RESULT: PASS`:

```powershell
cd C:\intel-kb-offline
powershell -ExecutionPolicy Bypass -File scripts\bundle_to_git.ps1 -SelftestSummary selftest-logs\<time>\summary.md
```

It puts `code.zip` (`git archive HEAD`, so commit first) and every file of `offline\` into a clone
of `https://github.com/nate111111/intel-kb-bundle.git` (next to this folder, `-WorkDir` to change),
splits files over 90 MB into parts (`-PartMB`), writes `bundle-manifest.json` (size and SHA-256 of
every file and part) and a README, and commits and pushes in batches of at most 1.5 GB
(`-BatchMB`). It uses this PC's saved Git login; no token is written anywhere. Run it again after
the next build: only changed files are added, removed files are deleted in a new commit, history
is never rewritten and nothing is force-pushed. Each rebuild adds to the repo's history; when it
grows past about 10 GB, ask Nate about starting a fresh bundle repo.

Bring the bundle repo into the inside Git server, then on the KB PC:

```powershell
git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-bundle> C:\kb-bundle
powershell -ExecutionPolicy Bypass -File C:\kb-bundle\bundle_from_git.ps1 -Target C:\intel-kb-offline
```

`bundle_from_git.ps1` uses only built-in Windows tools. It checks every part's SHA-256, rejoins
the files, checks each file's SHA-256 and stops on any mismatch with the names; then it unpacks
the code into `C:\intel-kb-offline` and puts `offline\` under it (an older `offline\` is renamed,
never deleted). No Git on the KB PC yet: clone on any inside PC and copy `C:\kb-bundle` over.
`-VerifyOnly` only checks. Then go on with section 2 as usual.

### B. Inside mirrors

Outside: build as usual, then commit and push the code with `bundle-pins\`
(`git add bundle-pins; git commit -m "bundle pins"; git push`). Bring the code repo in through Git
and clone it to `C:\intel-kb-offline`. Then:

```powershell
cd C:\intel-kb-offline
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -CheckOnly -PipIndexUrl https://<pypi-mirror>/simple -HfEndpoint https://<hf-mirror> -ToolsMirror https://<file-server>/intelkb
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -PipIndexUrl https://<pypi-mirror>/simple -HfEndpoint https://<hf-mirror> -ToolsMirror https://<file-server>/intelkb
```

| Option | What it fetches | Checked against |
| --- | --- | --- |
| `-PipIndexUrl` (+ `-PipTrustedHost` only if IT says so) | every package, `pip --require-hashes`; wheels the build PC made itself come from `bundle-pins\wheels` | `bundle-pins\requirements.lock` |
| `-HfEndpoint` | model files by repo and commit from a Hugging Face mirror (`HF_TOKEN` is sent if set) | `bundle-pins\models-manifest.json` |
| `-ModelMirror` | model files from a plain file server holding a copy of `offline\models` (`<base>/<path>`) | the same |
| `-ToolsMirror` | the Python installer, MinGit, VC++ runtime (each only if the PC lacks it), WinSW, alias lists, osv database: `<base>/<path under offline\>` or `<base>/<upstream file name>` | `bundle-pins\tools-manifest.json` |

Anything that cannot be fetched (not on the mirror, or a different SHA-256) is listed at the end,
and in `logs\install-summary.txt`, with what to bring instead from a bundle (way A). A model file
that is missing makes intelkb refuse to start until it is in `offline\models`.

## 2. Install on the KB PC

```powershell
cd C:\intel-kb-offline
powershell -ExecutionPolicy Bypass -File scripts\install.ps1
```

To see first what is on the PC and what would be installed, without changing anything:

```powershell
powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -CheckOnly
```

The script reports what the PC has (Pythons, Git, Visual C++ runtime, an existing `.venv`,
settings), prints a plan, then installs **only what is missing**: Python 3.12 for this user into
`%LOCALAPPDATA%\Programs\Python\Python312` without touching PATH, file associations or other
Pythons; MinGit into `tools\mingit` (intelkb finds it there; PATH unchanged); the Visual C++
runtime (asks for admin approval). It then verifies checksums (and the signature, if the bundle
is signed), runs the offline vulnerability scan if the bundle has one, creates or reuses `.venv`,
installs from `offline\wheels` only with `--require-hashes` against `offline\requirements.lock`, creates `config\settings.toml` from the example if there
is none, and runs `init` and `doctor`. Nothing is written to the user's environment variables
(intelkb sets `HF_HUB_OFFLINE` and `PYTHONUTF8` for its own processes). It ends with a list of
what it changed and what it reused (also in `logs\install-summary.txt`). Until the settings point at your endpoints, FAIL lines from
`doctor` are expected; the install itself has succeeded.

If it stops, it prints which part failed (bundle checks, Python, Git, VC++ runtime, packages) and
a hint; run the same command again after fixing the cause.

## 3. Configure

Edit `config\settings.toml`. At minimum:

- `[[kb]]`: `name`, `git_remote`, `web_file_url` (link pattern to a file on your Git server; `{path}` and `{anchor}` are filled in)
- `[git]`: `provider` (gitlab, gitea, github, bitbucket_server, azure_devops, none), `api_url`, `project`
- `[llm]`: `base_url`, `model`
- `[ocr]`, `[vision]`: URLs and response field names, or `mode = "none"` / `"off"`
- `[confluence]`: `base_url`, RAG MCP `rag_mcp_url`, `rag_tool`, result field names

Secrets are never stored in files: set the environment variables named in the settings, e.g.

```powershell
setx INTELKB_LLM_KEY "..."
setx INTELKB_GIT_TOKEN "..."
setx INTELKB_CONFLUENCE_TOKEN "..."
```

Then run `.\.venv\Scripts\intelkb doctor --all` until every required line is OK.

## 4. Watchlist and discovery

Edit `data\<kb>\repo\sources.yaml` (folders and Confluence spaces), commit and push it. Then
follow [DISCOVERY_TASK.md](DISCOVERY_TASK.md).

## 5. First run and scheduling

```powershell
scripts\run_nightly_now.ps1          # first ingestion now, ignoring the time window
# review the merge requests on the Git server, merge what is right
.\.venv\Scripts\intelkb poll --all     # pulls the merges, stamps approvers, re-indexes
scripts\register_tasks.ps1           # server at logon, nightly at 01:00, poll every 5 min
```

Little new material each night? Run the nightly cycle less often, e.g. every second day:
`scripts\register_tasks.ps1 -NightlyEveryDays 2` (`-NightlyAt 02:00` changes the time).

The profile decides which features run: `[kb_profile] name = "pilot"` (default: core only) or
`"full"`; see `docs/PROFILES.md`. `intelkb doctor` shows what is on.

The tasks run without a console window (`pythonw.exe scripts\run_hidden.py ...`) and log to
`logs\serve.log`, `logs\nightly.log` and `logs\poll.log`. Remove them with
`scripts\register_tasks.ps1 -Unregister`.

For a dedicated KB machine, change the server task's trigger to "At startup" with the
service account's credentials in Task Scheduler, so it runs without anyone logged on.

## 6. Connect agents

MCP endpoint: `http://<kb-pc>:8765/mcp` (streamable HTTP). Give agents `docs/AGENTS.md`.
Allow inbound TCP 8765 in Windows Firewall for the agent hosts only.

Protect the endpoint with a token. Generate one and store it for the user the server runs as:

```powershell
$t = -join ((48..57) + (65..90) + (97..122) | Get-Random -Count 40 | ForEach-Object {[char]$_})
setx INTELKB_MCP_TOKEN $t
```

Restart the server (`scripts\stop.ps1`, `scripts\start.ps1`; a new logon also works) and give
the token to the T3 agents' configuration: they send `Authorization: Bearer <token>`.
Requests without it get 401. `[server] require_token = true` refuses to start without a token;
`[server] allowed_hosts` limits which client IPs may connect. Test it:
`.\.venv\Scripts\python.exe scripts\probe_mcp.py http://localhost:8765/mcp --kb-token`.

## 7. Backups and the restore drill

`scripts\backup.ps1` zips each KB's index and queues (with a checksum manifest) and copies new
original files to `backups\`. The KB repos are backed up by the Git server. Once a month run
`scripts\restore_test.ps1`: it restores a fresh backup into a scratch folder and checks it opens
and answers a search; nothing in `data\` is touched.

## Updating

Build a new bundle outside and bring it in (way A: run `bundle_to_git.ps1` again; inside `git pull` in `C:\kb-bundle` and run `bundle_from_git.ps1` again. Way B: commit `bundle-pins\` with the code; inside `git pull`), run `install.ps1` again (way B: with the mirror options), then:
Full procedure, with inside fixes kept on `inside/main`, conflicts, rollback and sending fixes back
out: [docs/UPDATING.md](docs/UPDATING.md). First see what changes: `intelkb version --check-update <new code folder>`.

Build a new bundle outside, copy it in, run `install.ps1` again, then:

1. `intelkb migrate --all --dry-run`: shows whether the new code needs a newer data format.
2. `intelkb migrate --all`: one branch + merge request per KB that needs it (never `main`).
3. Review and merge the merge requests on the Git server, then `intelkb poll --all`.
4. `intelkb doctor --all`: every KB shows its data format as current. Until then that KB is
   read-only (search works; the nightly run and agent proposals are refused).
5. `intelkb index --all`.

See `docs/DATA_FORMAT.md`. If the embedding model changed, the index rebuilds itself automatically on the next run.
If a model file is missing or changed, `intelkb serve`, `nightly`, `ingest`, `index` and
`reprocess` refuse to start and name the file: copy `offline\models` again from the bundle.
A damaged search index is never a data loss: `intelkb index --rebuild` rebuilds it from the KB repo.

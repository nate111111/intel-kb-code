# The change gate and CI inside

Every code change must pass one check before it is merged: `scripts\check_change.ps1`.
It runs offline on the PC that has the intel-kb venv. **Never merge on FAIL.**
The same check runs automatically on the Git server for every merge request and every night,
once a pipeline is set up (Part 3).

---

## 1. What the gate checks

| Step | What it does | Fails when |
| --- | --- | --- |
| `pytest` | the whole test suite, fake LLM, no network | any test fails |
| `ps_lint` | PowerShell 5.1 checks on `scripts\*.ps1`: ASCII only, known pitfalls | a `.ps1` breaks a rule |
| `settings_docs` | every setting is read by the code, written in `settings.example.toml` and explained in `docs/OPTIONS.md` | a setting is missing somewhere |
| `stress_quick` | `python -m stress.run --quick` on a small corpus (`[check] stress_n`, 20 documents): ingest, guarantees, faults, load, restore | a stress check fails that is not a listed known failure |
| `e2e_fake` | `tests\windows_selftest.py --phase fake`: the real CLI end to end | a step fails (only with `-Full`, and every night) |
| `eval_regression` | `intelkb eval` on your pilot questions, compared with the saved baseline | hit@10 or MRR of `fused` or `document` drops more than `[check] max_drop_points` (2 points) |

Results: `check-results\<date-time>\summary.md` (the PASS/FAIL table), `summary.json`,
`junit.xml` (for the CI's test view) and one log per step. Exit code 0 = pass, 1 = fail.

Rules the gate keeps:

- **Nothing is skipped silently.** A check that does not run is listed as SKIP with the reason
  (e.g. "no eval baseline yet"). Before the pilot, `eval_regression` is always SKIP.
- **Changed gate settings are flagged.** The summary shows every `[check]` value next to the
  shipped one and marks differences **CHANGED**.
- **Known failures are named, not hidden.** `[check] stress_known_failures` lists stress checks
  that fail because of an open bug (empty today: the same-name bug it once listed is fixed). Each one is printed in the summary. When the bug is fixed
  the summary says "now pass, remove": then take it off the list.
- If a baseline exists but the eval cannot run (no questions file, no KB), that is a FAIL, not a SKIP.

Times on the KB PC: quick about 10-15 minutes, standard about 20-30, full about 30-45.

## 2. Run it by hand (agents: before every merge)

From the repo folder:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1          # standard: before a merge
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1 -Quick   # fast feedback while working
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1 -Full    # standard + end-to-end
```

| Option | Meaning |
| --- | --- |
| `-Quick` | pytest and quick stress only. Says "not enough for a merge" in the summary |
| `-Full` | adds the end-to-end self-test (the nightly pipeline uses this) |
| `-E2E` | adds the end-to-end self-test to a standard run |
| `-SaveBaseline -Reason "..."` | saves this run's eval as the new baseline (Part 4) |
| `-Python <path>` | the venv's `python.exe`; default `$env:INTELKB_PYTHON`, else `.venv\Scripts\python.exe` |
| `-Settings <path>` | settings with `[check]` and the KB for the eval; default `$env:INTELKB_CHECK_SETTINGS`, `$env:INTELKB_SETTINGS`, else `config\settings.toml` |

On Linux: `python scripts/check_change.py [--mode quick|standard|full]` or `ci/linux_check.sh`.

**Rules for coding agents:**
1. Run the standard check before every merge request is merged. Attach or paste `summary.md`.
2. Never merge on FAIL. Never merge on a `-Quick` run.
3. Never make a check pass by weakening it: do not delete or skip tests, loosen asserts, raise
   `max_drop_points`, add to `stress_known_failures`, narrow `eval_configs`, or replace the
   baseline. Only Nate may loosen the gate.

## 3. Set up the pipeline (once, per server type)

The files are in `ci\`. Each one runs the check on every merge request and every night
(19:30, outside the KB's 01:00-06:00 window), and keeps `check-results\` as a downloadable
artifact with the test view from `junit.xml`. Nothing is downloaded; no containers are pulled;
no secrets are in the files.

**Common to all: the runner.** The pipeline runs on a "runner" (also called agent): a small
program from your Git server installed on the Windows PC that has intel-kb. It uses the venv
that `install.ps1` made from the bundle. On that PC set, once, in PowerShell (not secrets):

```powershell
setx INTELKB_PYTHON "C:\intel-kb\.venv\Scripts\python.exe"
setx INTELKB_CHECK_SETTINGS "C:\intel-kb\config\settings.toml"   # turns on the eval gate there
```

(Use your real install folder.) Then restart the runner service. Installing a runner and
changing server settings are server changes: an agent asks Nate first; Nate may need IT.

The runner program must come from inside: ask IT for the installer of your server's version
(it is usually on the server itself, e.g. GitLab Runner from the GitLab admin page, or the
Azure DevOps agent zip from Agent pools > New agent).

### GitLab (self-managed)

1. Install GitLab Runner on the KB PC; register it with executor **shell** and tag
   `intelkb-windows` (Admin or project > Settings > CI/CD > Runners > New runner).
2. In a merge request, copy `ci\.gitlab-ci.yml` to the repo root as `.gitlab-ci.yml`.
   (Or keep it in `ci\` and set Settings > CI/CD > General pipelines > CI/CD configuration file
   to `ci/.gitlab-ci.yml`.)
3. Nightly: Build > Pipeline schedules > New schedule, `30 19 * * *`, your time zone, branch `main`.
4. Require it: Settings > Merge requests > "Pipelines must succeed".
5. Results: the pipeline's job > Browse artifacts > `check-results\...\summary.md`; the
   merge request shows the test summary.

### Gitea or Forgejo (Actions)

1. Actions must be on (`[actions] ENABLED = true` in the server's app.ini; IT or Nate).
2. Install `act_runner` (Gitea) or `forgejo-runner` on the KB PC; register it with the label
   `intelkb-windows:host` (host mode: no containers).
3. In a pull request, copy `ci\.gitea\workflows\check.yml` to the repo root as
   `.gitea\workflows\check.yml` (Forgejo: `.forgejo\workflows\` also works).
4. The workflow uses **no** `uses:` actions, because those would be fetched from github.com.
   It checks out with plain git. Its summary is printed in the job log; the full
   `check-results\` stays in the runner's work folder. To get a downloadable artifact, mirror
   `actions/upload-artifact` into the server and enable the commented step (needs the server
   setting `DEFAULT_ACTIONS_URL = self`; ask Nate).
5. Nightly: the `schedule` in the file (17:30 UTC). Require it: repo Settings > Branches >
   protect `main` > "Enable status check", pick `change check / check`.

### Azure DevOps Server

1. Project settings > Agent pools > add a pool `intel-kb`; install a self-hosted agent on the KB PC
   in that pool.
2. Pipelines > New pipeline > Azure Repos Git > your repo > Existing YAML file > `/ci/azure-pipelines.yml`.
   Edit > Variables: add `INTELKB_PYTHON` (and `INTELKB_CHECK_SETTINGS`) if not set on the PC.
3. Pull requests: Repos > Branches > `main` > Branch policies > Build validation > add this pipeline
   (required). The `pr:` lines in the file only work for GitHub-hosted repos.
4. Nightly: the `schedules` block (17:30 UTC). Results: the run's Tests tab and the
   `check-results` artifact.

### Jenkins

1. Add the KB PC as a Jenkins agent with the label `intelkb-windows`; set `INTELKB_PYTHON` (and
   `INTELKB_CHECK_SETTINGS`) under the node's environment variables.
2. New Item > Multibranch Pipeline. Branch source: your Git server (the GitLab, Gitea or
   Bitbucket Server plugins add merge requests as branches). Build configuration: by Jenkinsfile,
   Script Path `ci/Jenkinsfile`.
3. Nightly: `cron` in the file (19:30-19:45 server time). Results: the build's Test Result and
   Artifacts. Your Git server shows the build status on the merge request.

### Bitbucket Server / Data Center

Bitbucket Server has no pipelines of its own (`bitbucket-pipelines.yml` is Bitbucket Cloud only,
on the internet). Use one of:

- **Jenkins** (simplest if you have it): as above, with the "Bitbucket Server Integration" plugin
  as branch source. Then in Bitbucket: repo settings > Merge checks > "Minimum successful builds" = 1.
- **Bamboo**: copy `ci\bamboo-specs\` to the repo root as `bamboo-specs\`, link the repository in
  Bamboo and turn on "Scan for Bamboo Specs". Add a remote agent on the KB PC with the custom
  capability `intelkb`. The plan builds `main` nightly (full) and a plan branch for every pull
  request (standard). Check the YAML keys against your Bamboo version.

### Linux runner instead of the KB PC

Only if IT gives you a Linux runner. It cannot run the eval gate (no KB there): that step shows
SKIP. It needs a venv: set `INTELKB_PYTHON` to one, or put **Linux** wheels for its Python in
`offline/wheels-linux` (the bundle's `offline\wheels` are Windows wheels). Get them outside with
`pip download -r requirements.txt pytest reportlab setuptools wheel --dest wheels-linux
--only-binary=:all: --platform manylinux2014_x86_64 --python-version 3.12` and carry them in with the bundle. Each
template has a Linux variant (GitLab: variable `CHECK_ON_LINUX = 1`; Azure: parameter `onLinux`;
Jenkins: `CHECK_AGENT = 'intelkb-linux'`); it runs `ci/linux_check.sh`.

## 4. Save the eval baseline (after the pilot)

The eval gate starts once a baseline exists. Do this when the pilot questions are final
(`eval/questions.yaml`, about 60 questions, see [PILOT_MEASUREMENT.md](PILOT_MEASUREMENT.md)) and
`intelkb eval` gives results you accept:

```powershell
powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1 -SaveBaseline -Reason "pilot questions final, 60 questions"
```

- It runs the standard check, then the eval, and saves it as `eval\baseline.json`
  (`[check] eval_baseline`) **only if every other check passed**.
- An existing baseline is never deleted: it is kept as `eval\baseline-<date-time>.json`.
- Every save is logged in `eval\baseline-log.md`: when, commit, your reason, numbers before and after.
- `baseline.json` holds question text, so it is not committed (`.gitignore`). Keep it on the KB PC.

Save a new baseline only on purpose, with Nate: when the questions change, after a change that
was meant to trade quality (and Nate agreed), or after more documents are ingested and the numbers
rose. Never to make a failing change pass.

## 5. When it fails

1. Open `summary.md`: the failed step, its log file and a hint are under "What to do".
2. Read the end of that step's log.

| Failed step | Usual cause | Do |
| --- | --- | --- |
| `pytest` | the change broke behaviour a test protects | fix the code; change a test only if the behaviour change was decided, and say so in the merge request |
| `ps_lint` | non-ASCII character or a PowerShell 5.1 pitfall in a `.ps1` | the log names file and line |
| `settings_docs` | new setting not in `settings.example.toml` or `docs/OPTIONS.md` | add it to both, with alternatives |
| `stress_quick` | a guarantee broke (quotes, merges, recovery ...) | read `stress\report.md` in the results folder |
| `stress_quick` "exit code 137" or similar | out of memory or killed | close other programs and rerun; tell Nate if it repeats |
| `e2e_fake` | a CLI command broke end to end | `e2e-fake\selftest_summary.md` |
| `eval_regression` | search finds fewer answers than the baseline | the table in `summary.md` and `eval\report.md` ("Compared with": which questions were lost); fix the change |
| `eval_regression` "question set changed" | `eval/questions.yaml` changed since the baseline | save a new baseline on purpose (Part 4) |

3. Fix, run the check again, merge only on PASS.
4. If the check itself is wrong (a bug in the gate), say so to Nate; do not edit the gate in the
   same merge request as the change it blocks.

A run that took the eval gate's numbers can be noisy if query rewrites use the LLM: with about 60
questions one question is about 1.7 points of hit@10. If it flaps, Nate can choose
`eval_configs = ["fused-no-rewrite", "document"]` or a larger margin (`docs/OPTIONS.md`, "Change gate").

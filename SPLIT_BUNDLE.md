# Installing intel-kb inside: the four repos

The offline bundle is split into four Git repos, one per kind of file, so you can see which kinds the
network's filter lets through. Nothing is renamed or disguised. Files over 90 MB are cut into numbered parts
(`.part001`, `.part002`); `join_parts.ps1` puts them back together and checks every part and every joined file
by SHA-256. Every piece contains its own `join_parts.ps1` and `piece-manifest.json`.

| Repo | Holds | Size | Needed for |
| --- | --- | --- | --- |
| `intel-kb-code` | the code, docs, library docs and name lists (text only) | about 46 MB | everything: this is the install folder |
| `intel-kb-wheels` | Python packages (`.whl`) | about 0.5 GB | install |
| `intel-kb-models` | AI models (`.onnx`, `.safetensors` and others, in parts) | about 2.9 GB | search, re-ranking, PDF parsing, claim checking |
| `intel-kb-tools` | installers (`.exe`, `.zip`), security reports, `BRIEF.pdf`, one test `.docx` | about 0.25 GB | install |

## Before you start

- Windows PowerShell 5.1 or later, and Git (any inside PC with Git can do the cloning; copy the folders over).
- About 4 GB free beyond the clones for the models, and about 9 GB in total on the target drive.
- `<inside URL of ...>` below means the address of that repo on the inside Git server. Put each of the four
  repos there first (mirror or push). If one cannot be brought in, see "If a piece is blocked" at the end.
- Use short folder names (`C:\kb-wheels`, not a long path): the models have deep folders.

## Step 1: the code (this is the install folder)

    git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-code> C:\intel-kb-offline
    powershell -ExecutionPolicy Bypass -File C:\intel-kb-offline\join_parts.ps1

Expected: "all N parts OK" and "This clone is the install folder: files checked in place". It checks the offline
library docs and name lists that are part of this repo.

## Step 2: the other three, in any order

Clone each next to the install folder, then join it into the install folder with `-Target`:

    git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-wheels> C:\kb-wheels
    powershell -ExecutionPolicy Bypass -File C:\kb-wheels\join_parts.ps1 -Target C:\intel-kb-offline

    git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-tools> C:\kb-tools
    powershell -ExecutionPolicy Bypass -File C:\kb-tools\join_parts.ps1 -Target C:\intel-kb-offline

    git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-models> C:\kb-models
    powershell -ExecutionPolicy Bypass -File C:\kb-models\join_parts.ps1 -Target C:\intel-kb-offline

Each run does three things: checks every part of that piece, joins split files into the install folder
(same folder layout), and checks every joined file. Expected last line: "N files joined, M already in place and
correct". It is safe to run again; files already correct are skipped. To only check without joining, add
`-VerifyOnly`.

When all four are done you may delete `C:\kb-wheels`, `C:\kb-tools` and `C:\kb-models` to free space (keep them
until the install works).

## Step 3: check the result

    dir C:\intel-kb-offline\offline

You should see: `alias_lists`, `devdocs`, `models`, `security`, `tools`, `wheels`, `mingit.zip`,
`python-installer.exe`, `vc_redist.x64.exe` and a few text files (`checksums.txt`, `requirements.lock`, ...).
`C:\intel-kb-offline\docs\BRIEF.pdf` comes from the tools piece. `git status` in the install folder may list
`docs\BRIEF.pdf` and one test `.docx` as untracked: that is expected, do not commit them.

## Step 4: install

    cd C:\intel-kb-offline
    powershell -ExecutionPolicy Bypass -File scripts\install.ps1

Then follow `docs\INSIDE_CHECKLIST.md` in order and record each step in `checklist-results.md`.
`docs\SETUP_AND_ADJUST.md` Part 1 says what to set up once.

## Updating later

A new code version comes as a new commit in `intel-kb-code`: `git pull` in `C:\intel-kb-offline`, then follow
`docs\UPDATING.md`. Wheels, models and tools only change when the lock file or the models change; the code
repo says so in its commit message, and you then pull that piece and run its `join_parts.ps1` again.

## If a piece does not get through the filter

Try the pieces one at a time and write down which kind is blocked (wheels = `.whl`; models = `.onnx` and
`.safetensors`; tools = `.exe` and `.zip`). Do not rename, re-pack or disguise files to get past the filter:
ask the security team to allow that kind, or take that part from an inside mirror (Python packages from the
inside package mirror, installers from the inside software share). `piece-manifest.json` in each piece lists
every file with its SHA-256, so anything taken from a mirror can be compared against it.

## If a check fails

| What you see | What to do |
| --- | --- |
| "missing part" | the clone is incomplete: `git pull` in that piece's clone, or clone it again |
| "SHA-256 mismatch" or "wrong size" | the transfer changed a file: clone again with `-c core.autocrlf=false`; if it persists, note the part names and tell Nate |
| "Only N GB free" | free space on the target drive, or delete the other pieces' clones that are already joined |
| "JOIN FAILED ... path too long" | use shorter clone folders and make sure `core.longpaths=true`; enable long paths in Windows if needed |
| `piece-manifest.json not found` | you are not in the root of a piece's clone: pass `-PieceDir <clone folder>` |

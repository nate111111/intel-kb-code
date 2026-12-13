# Installing from the four pieces

The offline bundle is split by kind of file, so you can see which kinds the network's filter lets through.
Nothing is renamed or disguised: files over 90 MB are cut into numbered parts (`.part001`, `.part002`) and
joined again by `join_parts.ps1`, which checks every part and every joined file against its SHA-256.

| Piece (repo) | Holds | Size |
| --- | --- | --- |
| `intel-kb-code` | the code, docs, and offline library docs and name lists (text only) | about 46 MB |
| `intel-kb-wheels` | Python packages (`.whl`) | about 0.5 GB |
| `intel-kb-models` | AI models (`.onnx`, `.safetensors` and others, in parts) | about 2.9 GB |
| `intel-kb-tools` | installers (`.exe`, `.zip`), security reports, `BRIEF.pdf`, one test `.docx` | about 0.25 GB |

## Steps (Windows PowerShell, with Git)

1. The code piece is the install folder:

       git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-code> C:\intel-kb-offline
       powershell -ExecutionPolicy Bypass -File C:\intel-kb-offline\join_parts.ps1

   (Run from the folder it checks the offline text files in place.)

2. For each other piece, in any order, clone it next to the install folder and join it in:

       git clone -c core.longpaths=true -c core.autocrlf=false <inside URL of intel-kb-wheels> C:\kb-wheels
       powershell -ExecutionPolicy Bypass -File C:\kb-wheels\join_parts.ps1 -Target C:\intel-kb-offline

   Same for `intel-kb-models` (C:\kb-models) and `intel-kb-tools` (C:\kb-tools). Needs about 4 GB free on top
   of the clones for the models.

3. Install:

       cd C:\intel-kb-offline
       powershell -ExecutionPolicy Bypass -File scripts\install.ps1

## If a piece does not get through the filter

Try the pieces one at a time and note which kind is blocked. Do not rename, re-pack or disguise files to get
past the filter: ask the security team to allow that kind, or take that part from an inside mirror (Python
packages from the inside package mirror; installers from the inside software share). `piece-manifest.json`
in each piece lists every file with its SHA-256, so anything taken from a mirror can be compared against it.

## If a check fails

Run `git pull` in that piece's clone, or clone it again with `-c core.autocrlf=false`. If it still fails, the
transfer changed the files: note which parts and tell Nate.

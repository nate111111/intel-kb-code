# Offline library docs for coding agents (devdocs)

Inside the network nothing can be looked up online. To fix code that uses third-party libraries,
coding agents (and people) use `offline\devdocs\`, built with the bundle.

## What is in it

| Folder | What | Where it comes from |
| --- | --- | --- |
| `api\<package>.md` | Version and licence; every library name intelkb uses, with "used at intelkb/file.py:line"; signatures and docstrings of those names, their classes' public methods, the classes they return, and the public names of each module used | Generated **offline** from the installed packages (same versions as the lock) |
| `api\usage.json` | The usage scan as data: library name -> places in intelkb | Same |
| `upstream\<package>\` | The project's own docs at the installed version: `docs/` folder, README, CHANGELOG, migration notes, licence (text files only) | PyPI sdist; the GitHub source archive at the version tag when the sdist has no docs folder |
| `python\` | Python 3.12 docs, plain text | docs.python.org download archive |
| `README.md` | Index: every package, version, licence, what is there, what is missing | |
| `manifest.json` | Per package: version, licence, source URL and SHA-256 of each download, each file with size and SHA-256, warnings | |

Packages: lancedb, pyarrow, docling, docling-core, markitdown, python-docx, python-pptx, openpyxl,
pypdf, transformers, tokenizers, onnxruntime, fastembed, mcp, httpx, uvicorn, starlette, rdflib,
pyshacl, rapidfuzz, keyring, psutil, truststore, PyYAML, concurrent-log-handler, and also numpy,
lxml, safetensors, huggingface-hub, torch (torch: API reference only). The list is `PACKAGES` in
`scripts\build_devdocs.py`; keep it in step with `requirements.txt`.

Size: about 10-15 MB from PyPI alone; with GitHub archives and the Python docs expect roughly
50-120 MB. Limits: 15 MB per package and 150 MB for upstream plus Python docs (`--per-package-mb`,
`--total-mb`); archives over 200 MB are not downloaded (`--max-download-mb`). A package cut at the
limit is marked in README.md.

## Searching (offline)

```powershell
.\.venv\Scripts\python.exe scripts\devdocs_search.py "open_table"
.\.venv\Scripts\python.exe scripts\devdocs_search.py "merge_insert when_matched" --package lancedb
.\.venv\Scripts\python.exe scripts\devdocs_search.py "streamable http" -p mcp --context 3
.\.venv\Scripts\python.exe scripts\devdocs_search.py "def connect" --regex -p lancedb --files
.\.venv\Scripts\python.exe scripts\devdocs_search.py "subprocess.run timeout" -p python
```

All words must be in a file; files are ranked with the API reference first. `--phrase` and
`--regex` change the matching; `--package` (`-p`) limits to one package or `python`.
Without Python: `Select-String -Path offline\devdocs\api\*.md -Pattern "open_table"`.

Order of trust: `api\<package>.md` (generated from the exact installed code), then `upstream\`
(the CHANGELOG says what changed between versions), then the installed source in
`.venv\Lib\site-packages\<package>\`, which is always the final word.

## Building

`scripts\build_offline.ps1` step 7c runs `scripts\build_devdocs.py offline\devdocs` with the build
venv's Python. It never stops the build: what fails is listed under "What is missing" in
`offline\devdocs\README.md` and in `manifest.json`. Re-runs keep upstream docs whose version did not change.

| Option | Effect |
| --- | --- |
| `-SkipDevDocs` | do not build `offline\devdocs` (kept as it is) |
| `-DevDocsArgs "..."` | extra arguments for build_devdocs.py, e.g. `"--no-github"`, `"--total-mb 80"`, `"--only lancedb,mcp"` |

build_devdocs.py options: `--no-api`, `--no-upstream`, `--no-github`, `--no-python-docs`, `--only`,
`--per-package-mb`, `--total-mb`, `--max-download-mb`, `--python-version`, `--pypi` (a PyPI mirror's
JSON API). `build_offline.sh`: `SKIP_DEVDOCS=1`, `DEVDOCS_PYTHON` (a Python with requirements.txt
installed, for the API reference), `DEVDOCS_ARGS`.

Archives are never unpacked whole: only chosen text files are copied out, with checked names (no
`..`, links, reserved Windows names or paths over 150 characters). PyPI sdists are checked
against PyPI's SHA-256.

## On the KB PC

Nothing to install: `install.ps1` leaves `offline\devdocs` where it is and lists it in the install
summary; `release.ps1` copies it with each release's `offline\`. Its files are covered by
`offline\checksums.txt`. A bundle without devdocs installs normally (the build warns).

Licences: each package's docs keep their own licence (README.md table and the LICENSE file under
`upstream\<package>\`); they are bundled unchanged for internal reference.

Tested (Linux sandbox): the API reference for the installed packages, the usage scan, the search
script, the manifest format, and upstream docs from PyPI sdists. Not tested: GitHub archives (blocked
in the sandbox) and the Python docs download (docs.python.org not reachable there); test them on
the build PC.

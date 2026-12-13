# Offline library documentation (devdocs)

For coding agents and people fixing intelkb inside the closed network, where nothing can be looked up
online. Built on the internet PC by `scripts/build_devdocs.py` (build_offline.ps1 step 7c) on 2026-12-06, for Python 3.12.10. About 31 MB.
Background and how to rebuild: `docs/DEVDOCS.md` in the repo.

## How to search

From the repo folder (no internet, standard library only):

```powershell
.\.venv\Scripts\python.exe scripts\devdocs_search.py "open_table"
.\.venv\Scripts\python.exe scripts\devdocs_search.py "merge_insert when_matched" --package lancedb
.\.venv\Scripts\python.exe scripts\devdocs_search.py "streamable http" --package mcp --context 3
.\.venv\Scripts\python.exe scripts\devdocs_search.py "subprocess.run timeout" --package python
```

Without Python: `Select-String -Path offline\devdocs\api\*.md -Pattern "open_table"` (PowerShell), or
`findstr /s /i /n "open_table" offline\devdocs\*.md`.

Where to look first:

1. `api/<package>.md`: the installed version, every name intelkb uses with the file and line that
   uses it, and its signature and docstring. Generated from the exact installed code, so it is right for
   this version even where the upstream docs describe a newer one.
2. `upstream/<package>/`: the project's own docs, README and CHANGELOG at the installed version
   (CHANGELOG and migration notes tell what changed between versions).
3. `python/`: the Python standard library and language docs (plain text).
4. The installed source itself: `.venv\Lib\site-packages\<package>\` is always the final word.

`api/usage.json` lists every library name intelkb uses with its places; `manifest.json` records versions,
licences, source URLs and SHA-256 of every download and file.

## Packages

| Package | Version | Licence | API reference | Upstream docs |
| --- | --- | --- | --- | --- |
| concurrent-log-handler | 0.9.31 | Apache-2.0 | [api/concurrent-log-handler.md](api/concurrent-log-handler.md) (1 names) | [upstream/concurrent-log-handler/](upstream/concurrent-log-handler/) (2 files, 36 KB) |
| docling | 2.156.0 | MIT | [api/docling.md](api/docling.md) (11 names) | [upstream/docling/](upstream/docling/) (75 files, 794 KB) |
| docling-core | 2.109.0 | MIT | [api/docling-core.md](api/docling-core.md) (0 names) | [upstream/docling-core/](upstream/docling-core/) (6 files, 172 KB) |
| fastembed | 0.9.1 | Apache-2.0 | [api/fastembed.md](api/fastembed.md) (1 names) | [upstream/fastembed/](upstream/fastembed/) (5 files, 23 KB) |
| httpx | 0.29.0 | BSD-3-Clause | [api/httpx.md](api/httpx.md) (13 names) | [upstream/httpx/](upstream/httpx/) (26 files, 185 KB) |
| huggingface-hub | 1.33.0 | Apache-2.0 | [api/huggingface-hub.md](api/huggingface-hub.md) (0 names) | [upstream/huggingface-hub/](upstream/huggingface-hub/) (80 files, 974 KB) |
| keyring | 25.7.0 | MIT | [api/keyring.md](api/keyring.md) (1 names) | [upstream/keyring/](upstream/keyring/) (6 files, 60 KB) |
| lancedb | 0.42.1 | Apache Software License | [api/lancedb.md](api/lancedb.md) (2 names) | [upstream/lancedb/](upstream/lancedb/) (6 files, 25 KB) |
| lxml | 6.2.1 | BSD-3-Clause | [api/lxml.md](api/lxml.md) (8 names) | [upstream/lxml/](upstream/lxml/) (52 files, 626 KB) |
| markitdown | 0.1.10 | MIT | [api/markitdown.md](api/markitdown.md) (2 names) | [upstream/markitdown/](upstream/markitdown/) (7 files, 23 KB) |
| mcp | 2.3.0 | MIT | [api/mcp.md](api/mcp.md) (12 names) | [upstream/mcp/](upstream/mcp/) (62 files, 655 KB) |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0 | [api/numpy.md](api/numpy.md) (21 names) | [upstream/numpy/](upstream/numpy/) (533 files, 5233 KB) |
| onnxruntime | 1.32.0 | MIT License | [api/onnxruntime.md](api/onnxruntime.md) (3 names) | failed |
| openpyxl | 3.1.5 | MIT | [api/openpyxl.md](api/openpyxl.md) (1 names) | [upstream/openpyxl/](upstream/openpyxl/) (3 files, 4 KB) |
| psutil | 7.2.2 | BSD-3-Clause | [api/psutil.md](api/psutil.md) (3 names) | [upstream/psutil/](upstream/psutil/) (8 files, 466 KB) |
| pyarrow | 26.0.1 | Apache-2.0 | [api/pyarrow.md](api/pyarrow.md) (8 names) | [upstream/pyarrow/](upstream/pyarrow/) (6 files, 226 KB) |
| pypdf | 7.3.0 | BSD-3-Clause | [api/pypdf.md](api/pypdf.md) (5 names) | [upstream/pypdf/](upstream/pypdf/) (63 files, 298 KB) |
| pyshacl | 0.40.2 | Apache Software License | [api/pyshacl.md](api/pyshacl.md) (1 names) | [upstream/pyshacl/](upstream/pyshacl/) (3 files, 98 KB) |
| python-docx | 1.2.0 | MIT | [api/python-docx.md](api/python-docx.md) (16 names) | [upstream/python-docx/](upstream/python-docx/) (78 files, 406 KB) |
| python-pptx | 1.0.2 | MIT | [api/python-pptx.md](api/python-pptx.md) (3 names) | [upstream/python-pptx/](upstream/python-pptx/) (153 files, 946 KB) |
| PyYAML | 6.0.4 | MIT | [api/PyYAML.md](api/PyYAML.md) (4 names) | [upstream/PyYAML/](upstream/PyYAML/) (3 files, 14 KB) |
| rapidfuzz | 3.14.7 | MIT | [api/rapidfuzz.md](api/rapidfuzz.md) (10 names) | [upstream/rapidfuzz/](upstream/rapidfuzz/) (26 files, 65 KB) |
| rdflib | 7.6.0 | BSD-3-Clause | [api/rdflib.md](api/rdflib.md) (37 names) | [upstream/rdflib/](upstream/rdflib/) (30 files, 169 KB) |
| safetensors | 0.8.0 | Apache Software License | [api/safetensors.md](api/safetensors.md) (1 names) | [upstream/safetensors/](upstream/safetensors/) (3 files, 22 KB) |
| starlette | 1.10.0 | BSD-3-Clause | [api/starlette.md](api/starlette.md) (0 names) | [upstream/starlette/](upstream/starlette/) (28 files, 220 KB) |
| tokenizers | 0.23.3 | Apache Software License | [api/tokenizers.md](api/tokenizers.md) (2 names) | [upstream/tokenizers/](upstream/tokenizers/) (5 files, 47 KB) |
| torch | 2.15.0 | Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib | [api/torch.md](api/torch.md) (4 names) | skipped |
| transformers | 5.24.1 | Apache 2.0 License | [api/transformers.md](api/transformers.md) (7 names) | [upstream/transformers/](upstream/transformers/) (861 files, 6476 KB) |
| truststore | 0.10.5 | MIT | [api/truststore.md](api/truststore.md) (2 names) | [upstream/truststore/](upstream/truststore/) (4 files, 10 KB) |
| uvicorn | 0.55.0 | BSD-3-Clause | [api/uvicorn.md](api/uvicorn.md) (2 names) | [upstream/uvicorn/](upstream/uvicorn/) (17 files, 126 KB) |

## Python standard library

`python/`: Python 3.12 documentation, plain text, 501 files, from https://docs.python.org/3.12/archives/python-3.12-docs-text.zip.

## What is missing

- onnxruntime: no sdist on PyPI for this version
- onnxruntime: GitHub archive microsoft/onnxruntime: onnxruntime-1.32.0: HTTP 404; onnxruntime-v1.32.0: HTTP 404; onnxruntime-1.32.0: HTTP 404

Licences: each package's docs keep their own licence (column above, and the LICENSE file under
`upstream/<package>/` where the archive had one). They are bundled unchanged for internal reference.

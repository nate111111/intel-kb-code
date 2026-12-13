# Licences of bundled dependencies

All dependencies are open source and permissively licensed (MIT, Apache 2.0, BSD, PSF, MPL 2.0, W3C). Generated from the Windows wheel bundle; re-run `scripts/build_offline` to refresh.

| Package | Version | Licence |
| --- | --- | --- |
| annotated_types | 0.8.0 | MIT |
| anyio | 4.16.0 | MIT |
| attrs | 26.1.0 | MIT |
| beautifulsoup4 | 4.15.0 | MIT License |
| certifi | 2026.11.20 | MPL-2.0 |
| cffi | 2.1.1 | MIT-0
 |
| charset_normalizer | 3.5.3 | MIT
 |
| click | 8.5.1 | BSD-3-Clause |
| cobble | 0.1.4 | BSD License |
| cryptography | 51.0.1 | Apache-2.0 OR BSD-3-Clause |
| defusedxml | 0.7.1 | PSFL |
| deprecation | 2.1.0 | Apache 2 |
| et_xmlfile | 2.0.0 | MIT |
| fastembed | 0.9.1 | Apache-2.0 |
| filelock | 4.3.3 | MIT |
| flatbuffers | 25.12.19 | Apache 2.0 |
| fsspec | 2026.9.0 | BSD-3-Clause |
| h11 | 0.16.0 | MIT |
| hf_xet | 1.8.0 | Apache-2.0 |
| html5rdf | 1.2.1 | MIT |
| httpcore2 | 2.18.0 | BSD-3-Clause |
| httpcore | 1.0.9 | BSD-3-Clause |
| httpx2 | 2.18.0 | BSD-3-Clause |
| httpx | 0.29.0 | BSD-3-Clause |
| huggingface_hub | 1.33.0 | Apache-2.0 |
| idna | 3.21 | BSD-3-Clause |
| iniconfig | 2.3.1 | MIT |
| jsonschema_specifications | 2025.9.1 | MIT |
| jsonschema | 4.26.0 | MIT |
| lancedb | 0.42.1 | Apache Software License |
| lance_namespace_urllib3_client | 0.13.0 | Apache-2.0 |
| lance_namespace | 0.13.0 | Apache-2.0 |
| loguru | 0.7.3 | MIT License |
| lxml | 6.2.1 | BSD-3-Clause
 |
| magika | 1.0.3 | Apache-2.0 |
| mammoth | 1.13.0 | BSD-2-Clause |
| markdownify | 1.2.4 | MIT License |
| markitdown | 0.1.10 | MIT |
| mcp_types | 2.3.0 | MIT |
| mcp | 2.3.0 | MIT |
| mmh3 | 5.3.2 | MIT License
 |
| numpy | 2.5.5 | BSD-3-Clause AND 0BSD AND MIT AND Zlib  |
| onnxruntime | 1.32.0 | MIT License
 |
| openpyxl | 3.1.5 | MIT |
| opentelemetry_api | 1.46.1 | Apache-2.0 |
| owlrl | 7.6.2 | W3C Software License (permissive) |
| packaging | 26.4 | Apache-2.0 OR BSD-2-Clause |
| pandas | 3.1.2 | BSD-3-Clause |
| pillow | 13.0.0 | MIT-CMU
 |
| pluggy | 1.7.0 | MIT |
| prettytable | 3.19.0 | BSD-3-Clause |
| protobuf | 7.36.2 | 3-Clause BSD License |
| psutil | 7.2.2 | BSD-3-Clause
 |
| python-docx | 1.x | MIT |
| pyarrow | 26.0.1 | Apache-2.0 |
| pycparser | 3.12 | BSD-3-Clause |
| pydantic_core | 2.50.5 | MIT |
| pydantic | 2.14.4 | MIT |
| pygments | 2.21.0 | BSD-2-Clause |
| pyjwt | 2.15.1 | MIT |
| pyparsing | 3.3.3 | MIT |
| pypdf | 7.2.0 | BSD-3-Clause |
| pyshacl | 0.40.2 | Apache License |
| pytest | 9.2.0 | MIT |
| reportlab | 4.x | BSD-3-Clause (tests only) |
| python_dateutil | 4.0.0 | BSD-3-Clause |
| python_multipart | 0.0.34 | Apache-2.0 |
| python_pptx | 1.0.2 | MIT |
| pyyaml | 6.0.4 | MIT
 |
| py_rust_stemmers | 0.1.8 | MIT |
| rapidfuzz | 3.14.7 | MIT |
| rdflib | 7.6.0 | BSD-3-Clause |
| referencing | 0.37.0 | MIT |
| requests | 2.34.2 | Apache-2.0 |
| rpds_py | 2026.9.1 | MIT |
| soupsieve | 4.1.4 | MIT |
| sse_starlette | 3.7.1 | BSD-3-Clause |
| starlette | 1.10.0 | BSD-3-Clause |
| tokenizers | 0.23.3 | Apache Software License |
| tqdm | 4.70.1 | MPL-2.0 AND MIT |
| truststore | 0.10.5 | MIT |
| typing_extensions | 4.16.0 | PSF-2.0 |
| typing_inspection | 0.4.5 | MIT |
| tzdata | 2026.6 | Apache-2.0 |
| urllib3 | 2.8.0 | MIT |
| uvicorn | 0.55.0 | BSD-3-Clause |
| wcwidth | 0.9.6 | MIT License
 |
| xlsxwriter | 3.3.5 | BSD-2-Clause |

Embedding models: BAAI/bge-m3 (default, ONNX export), MIT; optional sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2, Apache 2.0.


Added for the research fixes (docs/research/RESEARCH.md); exact versions are in `offline\requirements.lock`
and the full list with licences in `offline\security\sbom.cdx.json` of each bundle:

| Package | Licence | Why |
| --- | --- | --- |
| concurrent-log-handler (+ portalocker, pywin32 on Windows) | Apache-2.0 (portalocker BSD-3-Clause, pywin32 PSF) | log files shared safely between processes |
| onnxruntime | MIT | BGE-M3 embeddings (ONNX) |
| tokenizers, huggingface_hub, transformers | Apache-2.0 | tokenizers and model loading (BGE-M3, HHEM) |
| torch (CPU build from PyPI) | BSD-3-Clause | Docling and HHEM |
| docling (+ docling-core, docling-parse, docling-ibm-models) | MIT | PDF layout and tables |
| keyring (+ jaraco.*, pywin32-ctypes on Windows) | MIT (pywin32-ctypes BSD-3-Clause) | optional secrets store: Windows Credential Manager (docs/GOVERNANCE.md) |

Tool in the bundle: WinSW 2.12.0 (`offline\tools\WinSW-x64.exe`, MIT, pinned by SHA-256) for the optional
Windows service (`scripts\service.ps1`).

Models: BGE-M3 int8 ONNX (Xenova/bge-m3, MIT) and its learned-sparse head `sparse_linear.pt`
(BAAI/bge-m3, MIT); re-ranker bge-reranker-v2-m3 int8 ONNX (onnx-community/bge-reranker-v2-m3-ONNX,
from BAAI/bge-reranker-v2-m3, Apache-2.0); Docling layout and TableFormer models (MIT, Apache-2.0,
CDLA-Permissive-2.0); HHEM-2.1-Open (vectara/hallucination_evaluation_model, Apache-2.0) with the
google/flan-t5-base tokenizer (Apache-2.0). Build-time only, not in the bundle: cyclonedx-bom
(Apache-2.0), pip-audit (Apache-2.0), osv-scanner (Apache-2.0, bundled as a tool only if downloaded).

`intelkb/nli.py` re-creates HHEM-2.1-Open's model wiring (a Flan-T5 `T5ForTokenClassification` with two
labels, scored on the first token) and its prompt text from Vectara's Apache-2.0 model code; HHEM's own
Python files are bundled but not executed.

Data in the bundle (optional name lists, `offline\alias_lists\`, made by `scripts/fetch_alias_lists.py`;
all off until named in `[names] alias_tables`; per-list source, date and row count in its `manifest.json`):

| Data | Licence | What we must do |
| --- | --- | --- |
| Wikidata labels (countries, cities, international organisations, militaries, ministries) | CC0 1.0 | nothing; credit is polite ("Data from Wikidata") |
| GeoNames (per-country dumps, alternate names, `cities15000`) | CC BY 4.0 | attribution: "Contains data from GeoNames (geonames.org), CC BY 4.0", kept in `offline\alias_lists\README.txt` and the manifest; say that we selected rows and columns |
| ISO 3166 / ISO 639 names from Unicode CLDR (via `kb-template/ontology/vocab`, made by `scripts/gen_vocab_iso.py` from Debian iso-codes, LGPL-2.1+) | Unicode License v3 (CLDR names) | keep the licence notice; the lists carry names only, not iso-codes files |

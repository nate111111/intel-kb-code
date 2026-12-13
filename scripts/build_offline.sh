#!/usr/bin/env bash
# Same as build_offline.ps1 but from a Linux/macOS machine with internet: downloads Windows wheels.
# The embedding model download needs Python + fastembed on this machine.
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"; OFF="$ROOT/offline"; PYV="${PYV:-3.12}"
MODEL="${MODEL:-sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2}"
mkdir -p "$OFF/wheels" "$OFF/models"
python3 -m pip download --dest "$OFF/wheels" --only-binary=:all: --platform win_amd64 --python-version "$PYV" \
  --implementation cp -r "$ROOT/requirements.txt" "setuptools>=68" wheel pip
python3 -c "from fastembed import TextEmbedding; TextEmbedding(model_name='$MODEL', cache_dir='$OFF/models')" \
  || echo "WARNING: model download failed; run build_offline.ps1 on Windows or copy the model into offline/models"
# standard name lists for alias tables (all off until named in [names] alias_tables); SKIP_ALIAS_LISTS=1 skips
if [ "${SKIP_ALIAS_LISTS:-0}" != "1" ]; then
  python3 "$ROOT/scripts/fetch_alias_lists.py" "$OFF/alias_lists" ${ALIAS_LIST_ARGS:-} \
    || echo "WARNING: some alias lists failed; see offline/alias_lists/manifest.json"
fi
# developer docs for coding agents inside (optional, warnings only; docs/DEVDOCS.md). The API reference covers the
# packages installed in DEVDOCS_PYTHON (default python3): use a venv with requirements.txt installed. SKIP_DEVDOCS=1 skips.
if [ "${SKIP_DEVDOCS:-0}" != "1" ]; then
  "${DEVDOCS_PYTHON:-python3}" "$ROOT/scripts/build_devdocs.py" "$OFF/devdocs" ${DEVDOCS_ARGS:-} \
    || echo "WARNING: developer docs incomplete; see offline/devdocs/README.md"
fi
(cd "$ROOT" && find offline -type f ! -name checksums.txt -exec sha256sum {} \; | sed 's#  offline/#  offline\\#; s#/#\\#g' > offline/checksums.txt)
echo "Done: $OFF"

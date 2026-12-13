#!/usr/bin/env bash
# Runs the change gate on a Linux CI runner, offline.
#   ci/linux_check.sh [standard|quick|full]
# Python: $INTELKB_PYTHON if set (a venv already on the runner), otherwise a venv .venv-ci is built
# from local wheels only (pip --no-index): $INTELKB_WHEELS, default offline/wheels-linux.
# The bundle's offline\wheels are Windows wheels; Linux wheels must be downloaded outside for the
# runner's Python (see docs/CI_INSIDE.md, "Linux runner"). Nothing is fetched from the internet.
set -euo pipefail
cd "$(dirname "$0")/.."
MODE="${1:-standard}"
export PYTHONUTF8=1 HF_HUB_OFFLINE=1 PIP_NO_INDEX=1 PIP_DISABLE_PIP_VERSION_CHECK=1

PY="${INTELKB_PYTHON:-}"
if [ -z "$PY" ]; then
  WHEELS="${INTELKB_WHEELS:-offline/wheels-linux}"
  if [ ! -d "$WHEELS" ]; then
    echo "No Python venv: set INTELKB_PYTHON, or put Linux wheels in $WHEELS (or set INTELKB_WHEELS)." >&2
    exit 1
  fi
  BASE="${INTELKB_BASE_PYTHON:-python3.12}"
  if [ ! -x .venv-ci/bin/python ]; then
    "$BASE" -m venv .venv-ci
  fi
  .venv-ci/bin/python -m pip install -q --no-index --find-links "$WHEELS" setuptools wheel
  .venv-ci/bin/python -m pip install -q --no-index --find-links "$WHEELS" -r requirements.txt pytest reportlab
  .venv-ci/bin/python -m pip install -q --no-index --no-deps --no-build-isolation -e .
  PY=.venv-ci/bin/python
fi

ARGS=(--mode "$MODE" --python "$PY")
"$PY" scripts/check_change.py "${ARGS[@]}"

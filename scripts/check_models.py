"""Offline load test of the claim checker (HHEM) and Docling, run by scripts/build_offline.ps1 after the
model downloads, in the build venv (which has the same pinned packages as the bundle).

  python scripts/check_models.py offline/models [--out offline/model-check.json] [--threads 2]

HHEM is loaded the way intel-kb loads it (transformers' own T5 classes + HHEM's weights, no remote code)
and scores a supported pair against its negation; Docling's PDF pipeline is initialised from the bundled
artifacts with downloads switched off. Never fails the build: problems are printed as WARNING lines and
written to the JSON file; the KB then uses its fallbacks (LLM meaning check; pypdf for PDFs).
"""
from __future__ import annotations

import argparse
import json
import os
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def check_hhem(models: Path, threads: int) -> dict:
    sys.path.insert(0, str(ROOT))
    from intelkb.nli import smoke_test
    t = time.time()
    res = smoke_test(models / "hhem", threads=threads)
    res["seconds"] = round(time.time() - t, 1)
    try:
        import transformers
        res["transformers"] = transformers.__version__
    except Exception:
        pass
    return res


def check_docling(models: Path, threads: int) -> dict:
    t = time.time()
    try:
        sys.path.insert(0, str(ROOT))
        from docling.datamodel.base_models import InputFormat

        from intelkb.parsers import docling_converter
        conv = docling_converter(models / "docling", threads)
        conv.initialize_pipeline(InputFormat.PDF)          # loads layout + table models from the artifacts
        return {"ok": True, "error": None, "seconds": round(time.time() - t, 1)}
    except Exception as e:
        return {"ok": False, "error": f"{type(e).__name__}: {e}"[:300], "seconds": round(time.time() - t, 1)}


def main() -> int:
    ap = argparse.ArgumentParser()
    ap.add_argument("models")
    ap.add_argument("--out", default="")
    ap.add_argument("--threads", type=int, default=2)
    a = ap.parse_args()
    os.environ["HF_HUB_OFFLINE"] = "1"
    os.environ["TRANSFORMERS_OFFLINE"] = "1"
    models = Path(a.models)
    out = {"hhem": check_hhem(models, a.threads), "docling": check_docling(models, a.threads)}
    h, d = out["hhem"], out["docling"]
    if h["ok"]:
        print(f"HHEM claim checker loads OK on transformers {h.get('transformers', '?')}: supported pair "
              f"{h['supported']}, negated {h['negated']} ({h['seconds']} s)")
    else:
        print(f"WARNING: HHEM claim checker check failed: {h['error']}. The KB will use the LLM meaning "
              "check instead (intelkb doctor shows it).")
    if d["ok"]:
        print(f"Docling PDF pipeline loads OK offline ({d['seconds']} s)")
    else:
        print(f"WARNING: Docling did not load offline: {d['error']}. PDFs will be read with pypdf (text layer only).")
    if a.out:
        Path(a.out).write_text(json.dumps(out, indent=1), encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())

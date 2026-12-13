"""Download the bundled Hugging Face models into offline/models (run by scripts/build_offline.ps1
in a build venv that has huggingface_hub; needs internet).

  python scripts/fetch_models.py offline/models [--only bge-m3,hhem] [--skip reranker]

Layout (intelkb/models.py and the loaders expect exactly this):
  offline/models/bge-m3/                 Xenova/bge-m3 (MIT): onnx/model_int8.onnx + tokenizer files.
                                         Dense BGE-M3, int8 ONNX; CLS pooling + L2 normalisation.
                                         + sparse_linear.pt from BAAI/bge-m3 (MIT, 3.5 kB): the learned-
                                         sparse head ([search] sparse_lane), applied to the ONNX model's
                                         last_hidden_state; read without PyTorch (intelkb/embed.py)
  offline/models/reranker/               onnx-community/bge-reranker-v2-m3-ONNX (Apache-2.0):
                                         onnx/model_int8.onnx (~0.6 GB) + tokenizer ([search] rerank;
                                         off by default, bundled so it can be switched on offline).
                                         Leave it out with --skip reranker.
  offline/models/hhem/model/             vectara/hallucination_evaluation_model (Apache-2.0), HHEM-2.1-Open
  offline/models/hhem/flan-t5-base/      google/flan-t5-base config + tokenizer only (Apache-2.0); HHEM's
                                         code loads its tokenizer from this base model
Docling's own models are fetched separately with `docling-tools models download`.

Reproducibility: each repo is downloaded at a fixed commit. Pin one with --revision REPO=COMMIT
(repeatable) or in REVISIONS below; otherwise the current commit of "main" is resolved first and
used for every file. The resolved commits are written to offline/models/revisions.json, so a
bundle can be rebuilt exactly with --revisions-from that file.

Inside mirrors (route B, no bundle; standard library only, no huggingface_hub needed):
  python scripts/fetch_models.py offline/models --from-pins bundle-pins --hf-endpoint https://hf.internal
  python scripts/fetch_models.py offline/models --from-pins bundle-pins --mirror https://files.internal/intelkb/models
bundle-pins/models-manifest.json (a committed copy of offline/models/manifest.json) lists every
model file with its size and SHA-256; bundle-pins/model-sources.json says where each file lives on
Hugging Face (repo, commit, path; tiny files inline). --mirror is a plain file server holding a copy
of offline/models (URL = <mirror>/<path under offline/models>). Each file is checked against its
SHA-256; files that cannot be fetched are listed with what to bring instead (exit code 3).
HF_TOKEN (environment), if set, is sent to the Hugging Face mirror.
The build writes the sources with --write-sources (scripts/bundle_pins.py does this).
"""
from __future__ import annotations

import argparse
import base64
import hashlib
import json
import os
import shutil
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

MODELS = {
    "bge-m3": [("Xenova/bge-m3", "bge-m3",
                ["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                 "sentencepiece.bpe.model", "onnx/model_int8.onnx"]),
               ("BAAI/bge-m3", "bge-m3", ["sparse_linear.pt"])],
    "reranker": [("onnx-community/bge-reranker-v2-m3-ONNX", "reranker",
                  ["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json",
                   "onnx/model_int8.onnx"])],
    "hhem": [("vectara/hallucination_evaluation_model", "hhem/model",
              ["config.json", "configuration_hhem_v2.py", "modeling_hhem_v2.py", "model.safetensors", "README.md"]),
             ("google/flan-t5-base", "hhem/flan-t5-base",
              ["config.json", "tokenizer.json", "tokenizer_config.json", "special_tokens_map.json", "spiece.model"])],
}


# Pinned commits (repo -> commit sha). Empty = resolve "main" at build time and record it.
REVISIONS: dict[str, str] = {}


def _resolve(repo: str, pinned: dict[str, str]) -> str:
    """The commit to download: the pinned one, else the current commit of main (recorded)."""
    if pinned.get(repo):
        return pinned[repo]
    try:
        from huggingface_hub import HfApi
        return HfApi().model_info(repo, revision="main").sha or "main"
    except Exception as e:                                # offline API hiccup: fall back to main
        print(f"  {repo}: could not resolve the commit of main ({e}); using 'main'", file=sys.stderr)
        return "main"


def check_sparse_head(root: Path) -> None:
    """Read bge-m3/sparse_linear.pt the way the KB will (no PyTorch); print what it found."""
    f = root / "bge-m3" / "sparse_linear.pt"
    if not f.exists():
        return
    try:
        sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
        from intelkb.embed import read_sparse_head
        w, b = read_sparse_head(f)
        print(f"  sparse head OK: W {w.shape[0]} values, b {float(b if not hasattr(b, '__len__') else b[0]):.4f}")
    except Exception as e:                                # the dense model still works without it
        print(f"  WARNING: {f} could not be read ({type(e).__name__}: {e}); [search] sparse_lane will not work",
              file=sys.stderr)


def fetch(root: Path, only: list[str] | None = None, pinned: dict[str, str] | None = None,
          skip: list[str] | None = None) -> dict:
    from huggingface_hub import snapshot_download

    pinned = {**REVISIONS, **(pinned or {})}
    rev_file = root / "revisions.json"
    try:
        resolved = json.loads(rev_file.read_text(encoding="utf-8")) if rev_file.exists() else {}
    except ValueError:
        resolved = {}

    for name, parts in MODELS.items():
        if (only and name not in only) or (skip and name in skip):
            continue
        for repo, sub, files in parts:
            dest = root / sub
            dest.mkdir(parents=True, exist_ok=True)
            rev = _resolve(repo, pinned)
            for attempt in range(1, 4):
                try:
                    snapshot_download(repo_id=repo, allow_patterns=files, local_dir=str(dest), revision=rev)
                    break
                except Exception as e:                        # network hiccup: retry
                    print(f"  {repo}: attempt {attempt} failed: {e}", file=sys.stderr)
                    if attempt == 3:
                        raise
                    time.sleep(10)
            missing = [f for f in files if not (dest / f).is_file() and f != "README.md"]
            if missing:
                raise SystemExit(f"{repo}: files missing after download: {missing}")
            resolved[repo] = rev
            print(f"  {repo}@{rev[:12]} -> {dest}")
    root.mkdir(parents=True, exist_ok=True)
    rev_file.write_text(json.dumps(resolved, indent=1, sort_keys=True) + "\n", encoding="utf-8")
    check_sparse_head(root)
    return resolved


# ---------------------------------------------------------------- inside mirrors (route B)

INLINE_MAX = 8192          # files up to this size are stored inline (base64) in model-sources.json


def _sha256(p: Path) -> str:
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for chunk in iter(lambda: f.read(4 << 20), b""):
            h.update(chunk)
    return h.hexdigest()


def _repo_for(base_rel: str, rest: str) -> str:
    """The Hugging Face repo of a local_dir download rooted at base_rel (path under offline/models)."""
    for parts in MODELS.values():
        for repo, sub, files in parts:
            if sub == base_rel and rest in files:
                return repo
    last = base_rel.rsplit("/", 1)[-1]
    if "--" in last:                                   # docling-tools: <org>--<name>
        return last.replace("--", "/", 1)
    return ""


def _hf_source(root: Path, full: str, revisions: dict) -> dict | None:
    """Where a file under offline/models lives on Hugging Face: {repo, rev, path}, or None."""
    parts = full.split("/")
    for i, p in enumerate(parts):                      # HF cache layout (fastembed)
        if p.startswith("models--") and i + 3 < len(parts) and parts[i + 1] == "snapshots":
            return {"repo": p[len("models--"):].replace("--", "/", 1), "rev": parts[i + 2],
                    "path": "/".join(parts[i + 3:])}
    for k in range(len(parts) - 1, -1, -1):            # local_dir layout: .cache/.../<path>.metadata
        base = root.joinpath(*parts[:k]) if k else root
        rest = "/".join(parts[k:])
        meta = base / ".cache" / "huggingface" / "download" / (rest + ".metadata")
        if meta.is_file():
            try:
                rev = meta.read_text(encoding="utf-8").splitlines()[0].strip()
            except (OSError, IndexError):
                rev = ""
            repo = _repo_for("/".join(parts[:k]), rest)
            if repo and rev:
                return {"repo": repo, "rev": rev, "path": rest}
    for entries in MODELS.values():                    # fetch_models table + revisions.json
        for repo, sub, files in entries:
            for f in files:
                if full == f"{sub}/{f}" and revisions.get(repo):
                    return {"repo": repo, "rev": revisions[repo], "path": f}
    return None


def build_sources(root: Path, manifest: dict, revisions: dict | None = None,
                  inline_max: int = INLINE_MAX) -> dict:
    """model-sources.json: for every file in the models manifest, where an inside Hugging Face
    mirror has it (or its bytes inline when tiny). Files with neither can only come from the
    bundle or a plain file mirror (--mirror)."""
    root = Path(root)
    revisions = revisions or {}
    files: dict[str, dict] = {}
    by_sha: dict[str, dict] = {}
    for _name, m in sorted(manifest.get("models", {}).items()):
        d = m.get("dir", ".")
        for rel, info in sorted(m.get("files", {}).items()):
            full = rel if d in (".", "") else f"{d}/{rel}"
            e = {"size": info["size"], "sha256": info["sha256"]}
            src = _hf_source(root, full, revisions)
            if src:
                e["hf"] = src
                by_sha.setdefault(info["sha256"], src)
            files[full] = e
    for full, e in files.items():
        if "hf" in e:
            continue
        if e["sha256"] in by_sha:                       # e.g. an HF cache blob = a snapshot file
            e["hf"] = by_sha[e["sha256"]]
        elif e["size"] <= inline_max and (root / full).is_file():
            e["b64"] = base64.b64encode((root / full).read_bytes()).decode("ascii")
    return {"created": time.strftime("%Y-%m-%dT%H:%M:%S"), "files": files}


def _download(url: str, dest: Path, sha: str, headers: dict | None = None, opener=None) -> str:
    """Download url to dest (via dest.part) and check its SHA-256. Returns '' or the reason it failed."""
    opener = opener or urllib.request.urlopen
    tmp = dest.with_name(dest.name + ".part")
    dest.parent.mkdir(parents=True, exist_ok=True)
    reason = ""
    for attempt in range(1, 3):
        try:
            h = hashlib.sha256()
            with opener(urllib.request.Request(url, headers=headers or {}), timeout=120) as r, open(tmp, "wb") as f:
                for chunk in iter(lambda: r.read(1 << 20), b""):
                    h.update(chunk)
                    f.write(chunk)
            if h.hexdigest() != sha:
                tmp.unlink(missing_ok=True)
                return f"SHA-256 differs at {url}"
            os.replace(tmp, dest)
            return ""
        except Exception as e:                          # not on the mirror, network, ...
            tmp.unlink(missing_ok=True)
            reason = f"{type(e).__name__}: {e}"
            if "404" in reason or "No such file" in reason or isinstance(e, FileNotFoundError):
                break
            time.sleep(1)
    return reason


def fetch_from_mirror(root: Path, pins: Path, hf_endpoint: str = "", mirror: str = "",
                      token: str = "", opener=None, log=print) -> dict:
    """Fill offline/models from inside mirrors, checked against the committed manifest.
    Returns {"fetched": [...], "kept": [...], "missing": [(path, size, reason)]}."""
    root, pins = Path(root), Path(pins)
    man_file = pins / "models-manifest.json"
    if not man_file.is_file():
        raise SystemExit(f"{man_file} not found: commit bundle-pins/ from the build PC (scripts/bundle_pins.py).")
    manifest = json.loads(man_file.read_text(encoding="utf-8"))
    src_file = pins / "model-sources.json"
    sources = json.loads(src_file.read_text(encoding="utf-8")).get("files", {}) if src_file.is_file() else {}
    hdr = {"Authorization": f"Bearer {token}"} if token else {}
    out = {"fetched": [], "kept": [], "missing": []}
    for _name, m in sorted(manifest.get("models", {}).items()):
        d = m.get("dir", ".")
        for rel, info in sorted(m.get("files", {}).items()):
            full = rel if d in (".", "") else f"{d}/{rel}"
            dest = root / full
            if dest.is_file() and dest.stat().st_size == info["size"] and _sha256(dest) == info["sha256"]:
                out["kept"].append(full)
                continue
            src = sources.get(full, {})
            reasons = []
            if mirror:
                r = _download(mirror.rstrip("/") + "/" + urllib.parse.quote(full), dest, info["sha256"], opener=opener)
                if not r:
                    out["fetched"].append(full)
                    continue
                reasons.append(f"mirror: {r}")
            if hf_endpoint and src.get("hf"):
                s = src["hf"]
                url = (f"{hf_endpoint.rstrip('/')}/{s['repo']}/resolve/{urllib.parse.quote(s['rev'], safe='')}/"
                       f"{urllib.parse.quote(s['path'])}")
                r = _download(url, dest, info["sha256"], headers=hdr, opener=opener)
                if not r:
                    out["fetched"].append(full)
                    continue
                reasons.append(f"hf: {r}")
            elif hf_endpoint:
                reasons.append("hf: no Hugging Face source recorded for this file")
            if src.get("b64"):
                data = base64.b64decode(src["b64"])
                if hashlib.sha256(data).hexdigest() == info["sha256"]:
                    dest.parent.mkdir(parents=True, exist_ok=True)
                    dest.write_bytes(data)
                    out["fetched"].append(full)
                    continue
                reasons.append("inline copy has the wrong SHA-256")
            if not (mirror or hf_endpoint):
                reasons.append("no mirror given")
            out["missing"].append((full, info["size"], "; ".join(reasons)))
    root.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(man_file, root / "manifest.json")      # intelkb checks the files against it at start
    if (pins / "model-revisions.json").is_file():
        shutil.copyfile(pins / "model-revisions.json", root / "revisions.json")
    log(f"models: {len(out['fetched'])} fetched, {len(out['kept'])} already present and correct, "
        f"{len(out['missing'])} missing")
    if out["missing"]:
        total = sum(sz for _, sz, _ in out["missing"])
        log(f"Could not fetch {len(out['missing'])} model files ({total / 1e6:.1f} MB). Bring instead "
            "(from a bundle, route A, or put them on the file mirror):")
        for full, sz, why in out["missing"]:
            log(f"  offline\\models\\{full.replace('/', chr(92))}  ({sz / 1e6:.1f} MB)  [{why}]")
    return out


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("root")
    ap.add_argument("--only", default="")
    ap.add_argument("--skip", default="", help="models to leave out, e.g. reranker")
    ap.add_argument("--revision", action="append", default=[], help="REPO=COMMIT, repeatable")
    ap.add_argument("--revisions-from", help="a revisions.json from an earlier bundle (exact rebuild)")
    ap.add_argument("--from-pins", help="inside: fill ROOT from mirrors, checked against <dir>/models-manifest.json")
    ap.add_argument("--hf-endpoint", default="", help="inside Hugging Face mirror, e.g. https://hf.internal")
    ap.add_argument("--mirror", default="", help="plain file server with a copy of offline/models")
    ap.add_argument("--write-sources", help="build PC: write model-sources.json for ROOT's manifest.json")
    a = ap.parse_args()
    if a.write_sources:
        r = Path(a.root)
        man = json.loads((r / "manifest.json").read_text(encoding="utf-8"))
        revs = json.loads((r / "revisions.json").read_text(encoding="utf-8")) if (r / "revisions.json").is_file() else {}
        Path(a.write_sources).write_text(json.dumps(build_sources(r, man, revs), indent=1) + "\n", encoding="utf-8")
        sys.exit(0)
    if a.from_pins:
        if not (a.hf_endpoint or a.mirror):
            raise SystemExit("--from-pins needs --hf-endpoint or --mirror")
        res = fetch_from_mirror(Path(a.root), Path(a.from_pins), a.hf_endpoint, a.mirror,
                                os.environ.get("HF_TOKEN", ""))
        sys.exit(3 if res["missing"] else 0)
    pins: dict[str, str] = {}
    if a.revisions_from:
        pins.update(json.loads(Path(a.revisions_from).read_text(encoding="utf-8")))
    for item in a.revision:
        repo, _, sha = item.partition("=")
        if repo and sha:
            pins[repo] = sha
    fetch(Path(a.root), [x for x in a.only.split(",") if x] or None, pins, [x for x in a.skip.split(",") if x] or None)

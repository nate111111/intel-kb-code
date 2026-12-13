"""Getting the bundle into the network through Git (route A: split bundle repo) and installing from
inside mirrors (route B), plus the build's completeness check. The PowerShell scripts
(bundle_to_git.ps1, bundle_from_git.ps1) have Python twins (bundle_split.py, bundle_join.py) that
write and read the same bundle-manifest.json; these tests run the twins against real Git repos."""
from __future__ import annotations

import base64
import hashlib
import json
import os
import re
import subprocess
import sys
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import bundle_check  # noqa: E402
import bundle_join  # noqa: E402
import bundle_pins  # noqa: E402
import bundle_split  # noqa: E402
import fetch_models  # noqa: E402

KB = 1024 / (1024 * 1024)            # part_mb value for 1 kB parts


def sha(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


def git(cwd, *a):
    r = subprocess.run(["git", "-C", str(cwd), *a], capture_output=True, text=True)
    assert r.returncode == 0, r.stderr
    return r.stdout


def make_sources(tmp: Path) -> dict[str, Path]:
    src = tmp / "src"
    (src / "offline" / "models").mkdir(parents=True)
    files = {
        "code.zip": os.urandom(2500),
        "offline/wheels/a-1.0-py3-none-any.whl": os.urandom(5000),
        "offline/models/big.onnx": os.urandom(4096),            # exactly 4 parts of 1 kB
        "offline/small.txt": b"hello\r\nworld\n",                # CRLF must survive byte for byte
        "offline/empty.txt": b"",
    }
    out = {}
    for rel, data in files.items():
        p = src / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
        out[rel] = p
    return out


@pytest.fixture
def bundle_repo(tmp_path):
    """A bare 'GitHub' repo and a clone of it as the working tree."""
    remote = tmp_path / "remote.git"
    subprocess.run(["git", "init", "-q", "--bare", "-b", "main", str(remote)], check=True)
    work = tmp_path / "work"
    subprocess.run(["git", "clone", "-q", str(remote), str(work)], check=True, capture_output=True)
    git(work, "config", "user.email", "t@example.invalid")
    git(work, "config", "user.name", "t")
    git(work, "symbolic-ref", "HEAD", "refs/heads/main")
    return remote, work


def test_split_join_round_trip(tmp_path):
    sources = make_sources(tmp_path)
    work = tmp_path / "work"
    res = bundle_split.sync(sources, work, part_mb=KB, meta={"code_commit": "abc"})
    man = res["manifest"]
    (work / bundle_split.MANIFEST).write_text(json.dumps(man), encoding="utf-8")
    by = {e["path"]: e for e in man["files"]}
    assert len(by["offline/models/big.onnx"]["parts"]) == 4
    assert len(by["offline/wheels/a-1.0-py3-none-any.whl"]["parts"]) == 5
    assert by["offline/small.txt"]["parts"][0]["name"] == "files/offline/small.txt"
    assert all(p["size"] <= 1024 for e in man["files"] for p in e["parts"])
    for e in man["files"]:
        assert e["sha256"] == sha(sources[e["path"]].read_bytes())
        for p in e["parts"]:
            assert p["sha256"] == sha((work / p["name"]).read_bytes())
    out = tmp_path / "out"
    _, errs = bundle_join.verify_parts(work)
    assert not errs
    assert not bundle_join.join(work, out, man)
    for rel, p in sources.items():
        assert (out / rel).read_bytes() == p.read_bytes(), rel


def test_unpack_places_code_and_offline(tmp_path):
    import zipfile
    src = tmp_path / "s"
    (src / "offline").mkdir(parents=True)
    with zipfile.ZipFile(src / "code.zip", "w") as z:
        z.writestr("scripts/install.ps1", "# install\n")
        z.writestr("docs/INSTALL.md", "x\n")
    (src / "offline" / "w.whl").write_bytes(os.urandom(3000))
    work = tmp_path / "work"
    res = bundle_split.sync({"code.zip": src / "code.zip", "offline/w.whl": src / "offline" / "w.whl"}, work, KB)
    (work / bundle_split.MANIFEST).write_text(json.dumps(res["manifest"]), encoding="utf-8")
    target = tmp_path / "C_intel-kb-offline"
    (target / "offline").mkdir(parents=True)
    (target / "offline" / "old.txt").write_text("old")
    bundle_join.unpack(work, target)
    assert (target / "scripts" / "install.ps1").is_file()
    assert (target / "offline" / "w.whl").read_bytes() == (src / "offline" / "w.whl").read_bytes()
    assert (target / "offline.old1" / "old.txt").read_text() == "old"     # renamed, never deleted
    assert not (target / ".bundle-new").exists()


@pytest.mark.parametrize("damage", ["flip", "truncate", "delete"])
def test_mismatch_is_detected_and_nothing_unpacked(tmp_path, damage):
    sources = make_sources(tmp_path)
    work = tmp_path / "work"
    res = bundle_split.sync(sources, work, KB)
    (work / bundle_split.MANIFEST).write_text(json.dumps(res["manifest"]), encoding="utf-8")
    part = work / "files" / "offline" / "models" / "big.onnx.part002"
    data = bytearray(part.read_bytes())
    if damage == "flip":
        data[10] ^= 0xFF
        part.write_bytes(bytes(data))
    elif damage == "truncate":
        part.write_bytes(bytes(data[:-1]))
    else:
        part.unlink()
    target = tmp_path / "t"
    with pytest.raises(bundle_join.BundleError) as ei:
        bundle_join.unpack(work, target)
    assert "big.onnx.part002" in str(ei.value)
    assert not (target / "offline").exists()


def test_crlf_conversion_would_be_caught(tmp_path):
    """What core.autocrlf would do to a text file in transit: the hash check stops it."""
    sources = make_sources(tmp_path)
    work = tmp_path / "work"
    res = bundle_split.sync(sources, work, part_mb=1)
    (work / bundle_split.MANIFEST).write_text(json.dumps(res["manifest"]), encoding="utf-8")
    f = work / "files" / "offline" / "small.txt"
    f.write_bytes(f.read_bytes().replace(b"\r\n", b"\n"))
    _, errs = bundle_join.verify_parts(work)
    assert any("small.txt" in e for e in errs)


def test_rerun_is_idempotent_and_never_rewrites_history(tmp_path, bundle_repo):
    remote, work = bundle_repo
    sources = make_sources(tmp_path)
    res = bundle_split.sync(sources, work, KB, {"code_commit": "c1"})
    msgs = bundle_split.commit(work, res, batch_mb=1500, push=True)
    assert msgs and msgs[-1].startswith("bundle: manifest")
    assert (work / ".gitattributes").read_text() == "* -text\n"
    first = git(remote, "rev-list", "main").split()
    # Same input again: nothing re-added, no new commit.
    res2 = bundle_split.sync(sources, work, KB, {"code_commit": "c1"})
    assert res2["changed"] == [] and res2["removed"] == []
    res2["manifest"]["created"] = res["manifest"]["created"]
    assert bundle_split.commit(work, res2, push=True) == []
    assert git(remote, "rev-list", "main").split() == first
    # A changed file replaces only its own parts; a removed file is deleted in a new commit.
    sources["offline/models/big.onnx"].write_bytes(os.urandom(2100))         # 4 parts -> 3
    del sources["offline/empty.txt"]
    res3 = bundle_split.sync(sources, work, KB, {"code_commit": "c2"})
    assert {n.rsplit(".part", 1)[0] for n, _ in res3["changed"]} == {"files/offline/models/big.onnx"}
    assert "files/offline/models/big.onnx.part004" in res3["removed"]
    assert "files/offline/empty.txt" in res3["removed"]
    bundle_split.commit(work, res3, push=True)
    after = git(remote, "rev-list", "main").split()
    assert after[-len(first):] == first                                       # old history kept
    assert len(after) > len(first)
    tracked = git(remote, "ls-tree", "-r", "--name-only", "main").split()
    assert "files/offline/empty.txt" not in tracked
    assert "files/offline/models/big.onnx.part004" not in tracked
    # A fresh clone joins to exactly the current sources.
    clone = tmp_path / "inside"
    subprocess.run(["git", "clone", "-q", str(remote), str(clone)], check=True, capture_output=True)
    man, errs = bundle_join.verify_parts(clone)
    assert not errs
    out = tmp_path / "joined"
    assert not bundle_join.join(clone, out, man)
    for rel, p in sources.items():
        assert (out / rel).read_bytes() == p.read_bytes()


def test_interrupted_run_strays_are_cleaned(tmp_path):
    sources = make_sources(tmp_path)
    work = tmp_path / "work"
    stray = work / "files" / "offline" / "half-written.bin.part001"
    stray.parent.mkdir(parents=True)
    stray.write_bytes(b"x")
    res = bundle_split.sync(sources, work, KB)
    assert not stray.exists()
    assert "files/offline/half-written.bin.part001" in res["removed"]


def test_batches_stay_under_the_limit():
    items = [(f"p{i}", s) for i, s in enumerate([90, 90, 90, 40, 10, 90, 5, 90, 90, 90, 90, 90, 90, 90, 90, 90, 90])]
    bl = bundle_split.batches(items, 300)
    assert [n for b in bl for n, _ in b] == [n for n, _ in items]               # order kept, nothing lost
    assert all(sum(s for _, s in b) <= 300 for b in bl)
    assert bundle_split.batches([("big", 500)], 300) == [[("big", 500)]]
    assert bundle_split.batches([], 300) == []


def test_each_push_carries_one_batch(tmp_path, bundle_repo):
    remote, work = bundle_repo
    sources = make_sources(tmp_path)
    total = sum(p.stat().st_size for p in sources.values())
    res = bundle_split.sync(sources, work, KB)
    msgs = bundle_split.commit(work, res, batch_mb=4 * KB, push=True)       # 4 kB per batch
    data_commits = [m for m in msgs if m.startswith("bundle: data batch")]
    assert len(data_commits) >= total // 4096
    for sha_ in git(remote, "rev-list", "main").split():
        paths = git(remote, "diff-tree", "-r", "--root", "--no-commit-id", "--name-only", "--diff-filter=AM", sha_).split()
        added = sum(int(git(remote, "cat-file", "-s", f"{sha_}:{p}").strip()) for p in paths if p.startswith("files/"))
        assert added <= 4096


def test_ps_scripts_use_the_same_manifest_keys():
    split_ps = (ROOT / "scripts" / "bundle_to_git.ps1").read_text(encoding="ascii")
    join_ps = (ROOT / "scripts" / "bundle_from_git.ps1").read_text(encoding="ascii")
    for key in ("path", "size", "sha256", "parts", "name", "code_commit", "build_date"):
        assert re.search(rf"\b{key}\s*=", split_ps), key
    for key in ("$man.files", "$e.parts", "$p.name", "$p.size", "$p.sha256", "$e.sha256", "$e.path"):
        assert key in join_ps, key
    assert ".part{1:D3}" in split_ps                       # same part names as the Python twin (.part001)
    assert "* -text" in split_ps                           # no line-ending conversion of bundle files
    assert "--force" not in split_ps and "push -f" not in split_ps
    assert "LASTEXITCODE" in split_ps
    for forbidden in ("python", "git "):                   # inside: built-in Windows tools only
        assert not re.search(rf"^\s*&\s*{forbidden}", join_ps, re.M | re.I)


# ---------------------------------------------------------------- completeness check

def fake_offline(tmp: Path, skip=()) -> Path:
    off = tmp / "offline"
    files = {
        "wheels/a-1-py3-none-any.whl": b"w", "requirements.lock": b"l", "requirements.pins.txt": b"p",
        "models/bge-m3/onnx/model_int8.onnx": b"m", "models/bge-m3/sparse_linear.pt": b"s",
        "models/reranker/onnx/model_int8.onnx": b"r", "models/hhem/model/model.safetensors": b"h",
        "models/hhem/flan-t5-base/tokenizer.json": b"t", "models/docling/x/model.pt": b"d",
        "models/models--q--mini/snapshots/abc/model.onnx": b"f",
        "python-installer.exe": b"py", "vc_redist.x64.exe": b"vc", "tools/WinSW-x64.exe": b"ws",
        "alias_lists/manifest.json": b"{}", "alias_lists/wikidata.tsv": b"a",
        "security/osv/osv-scanner.exe": b"o", "security/osv/osv-scanner/PyPI/all.zip": b"z",
        "manifest.json": b"{}", "versions.txt": b"v",
    }
    for rel, data in files.items():
        if any(rel.startswith(s) for s in skip):
            continue
        p = off / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    models = {}
    for name, d in (("bge-m3", "bge-m3"), ("reranker", "reranker"), ("hhem", "hhem"), ("docling", "docling"), ("fastembed", ".")):
        base = off / "models" / d
        fl = {}
        for f in base.rglob("*"):
            if f.is_file() and f.name != "manifest.json":
                rel = f.relative_to(base).as_posix()
                if d == "." and rel.split("/")[0] in ("bge-m3", "reranker", "hhem", "docling"):
                    continue
                fl[rel] = {"size": f.stat().st_size, "sha256": sha(f.read_bytes())}
        if fl:
            models[name] = {"dir": d, "files": fl}
    (off / "models" / "manifest.json").write_text(json.dumps({"models": models}), encoding="utf-8")
    return off


def test_completeness_pass_fail_and_skip(tmp_path):
    off = fake_offline(tmp_path)
    ok, rows = bundle_check.check(off)
    assert ok, rows
    assert any(r.startswith("WARN") and "MinGit" in r for r in rows)          # recommended only
    (off / "models" / "reranker" / "onnx" / "model_int8.onnx").unlink()
    ok, rows = bundle_check.check(off)
    assert not ok
    miss = [r for r in rows if r.startswith("MISSING")]
    assert any("re-ranker" in r and "usually about 0.6 GB" in r for r in miss)
    assert any("model files as in the manifest" in r for r in miss)           # the manifest names it too


def test_completeness_skips_on_purpose(tmp_path):
    off = fake_offline(tmp_path, skip=("models/reranker", "alias_lists", "security"))
    assert not bundle_check.check(off)[0]
    ok, rows = bundle_check.check(off, skip={"reranker", "alias_lists", "security"})
    assert ok, rows
    assert sum(r.startswith("SKIP") for r in rows) >= 4


def test_completeness_checks_the_code_snapshot():
    off_ok, rows = bundle_check.check(Path("/nonexistent"), repo=ROOT)
    code = [r for r in rows if "code:" in r]
    assert code and all(r.startswith("OK") for r in code), code


def test_test_data_is_not_git_ignored():
    """`data/` in .gitignore used to hide tests/data, so the alias-list samples never reached Git."""
    r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "tests/data/alias_lists/IL.txt"])
    assert r.returncode == 1
    r = subprocess.run(["git", "-C", str(ROOT), "check-ignore", "-q", "data/kb1/index/x"])
    assert r.returncode == 0


# ---------------------------------------------------------------- route B: pins and mirrors

def fake_models(tmp: Path) -> Path:
    """offline/models in the three layouts the build produces."""
    root = tmp / "models"
    w = {
        "bge-m3/onnx/model_int8.onnx": os.urandom(9000),       # local_dir + metadata
        "bge-m3/sparse_linear.pt": os.urandom(3000),           # local_dir, no metadata -> revisions.json
        "docling/ds4sd--docling-models/model_artifacts/layout/model.safetensors": os.urandom(9500),
        "models--qdrant--mini-onnx/snapshots/c0ffee/model.onnx": os.urandom(9100),   # HF cache layout
        "models--qdrant--mini-onnx/refs/main": b"c0ffee",      # tiny, no HF source -> inline
        "orphan.bin": os.urandom(10000),                       # no source at all
    }
    for rel, data in w.items():
        p = root / rel
        p.parent.mkdir(parents=True, exist_ok=True)
        p.write_bytes(data)
    blob = root / "models--qdrant--mini-onnx" / "blobs" / sha(w["models--qdrant--mini-onnx/snapshots/c0ffee/model.onnx"])
    blob.parent.mkdir(parents=True)
    blob.write_bytes(w["models--qdrant--mini-onnx/snapshots/c0ffee/model.onnx"])
    for base, rest, rev in (("bge-m3", "onnx/model_int8.onnx", "x" * 40),
                            ("docling/ds4sd--docling-models", "model_artifacts/layout/model.safetensors", "d" * 40)):
        m = root / base / ".cache" / "huggingface" / "download" / (rest + ".metadata")
        m.parent.mkdir(parents=True, exist_ok=True)
        m.write_text(f"{rev}\netag\n123\n", encoding="utf-8")
    sys.path.insert(0, str(ROOT / "scripts"))
    import model_manifest
    man = model_manifest.build(root, ["bge-m3=bge-m3@Xenova/bge-m3", "docling=docling", "fastembed=."])
    (root / "manifest.json").write_text(json.dumps(man), encoding="utf-8")
    (root / "revisions.json").write_text(json.dumps({"BAAI/bge-m3": "b" * 40, "Xenova/bge-m3": "x" * 40}), encoding="utf-8")
    return root


def test_model_sources_cover_every_layout(tmp_path):
    root = fake_models(tmp_path)
    man = json.loads((root / "manifest.json").read_text())
    src = fetch_models.build_sources(root, man, json.loads((root / "revisions.json").read_text()))["files"]
    assert src["bge-m3/onnx/model_int8.onnx"]["hf"] == {"repo": "Xenova/bge-m3", "rev": "x" * 40, "path": "onnx/model_int8.onnx"}
    assert src["bge-m3/sparse_linear.pt"]["hf"] == {"repo": "BAAI/bge-m3", "rev": "b" * 40, "path": "sparse_linear.pt"}
    assert src["docling/ds4sd--docling-models/model_artifacts/layout/model.safetensors"]["hf"]["repo"] == "ds4sd/docling-models"
    snap = src["models--qdrant--mini-onnx/snapshots/c0ffee/model.onnx"]["hf"]
    assert snap == {"repo": "qdrant/mini-onnx", "rev": "c0ffee", "path": "model.onnx"}
    blob = [k for k in src if "/blobs/" in k][0]
    assert src[blob]["hf"] == snap                                     # same bytes as the snapshot file
    assert base64.b64decode(src["models--qdrant--mini-onnx/refs/main"]["b64"]) == b"c0ffee"
    assert "hf" not in src["orphan.bin"] and "b64" not in src["orphan.bin"]


def _hf_mirror(tmp: Path, root: Path, sources: dict) -> Path:
    """A fake inside Hugging Face mirror: <endpoint>/<repo>/resolve/<rev>/<path>, served as file://."""
    hf = tmp / "hf"
    for rel, e in sources.items():
        if "hf" in e:
            s = e["hf"]
            p = hf / s["repo"] / "resolve" / s["rev"] / s["path"]
            p.parent.mkdir(parents=True, exist_ok=True)
            p.write_bytes((root / rel).read_bytes())
    return hf


def test_pins_and_fetch_from_hf_mirror(tmp_path):
    root = fake_models(tmp_path / "build")
    off = root.parent
    (off / "requirements.lock").write_text("a==1 --hash=sha256:00\n")
    (off / "python-installer.exe").write_bytes(b"PY")
    (off / "checksums.txt").write_text("x")
    pins = tmp_path / "repo" / "bundle-pins"
    bundle_pins.write(off, pins, {"python-installer.exe": "https://www.python.org/ftp/python/3.12.10/python-3.12.10-amd64.exe"})
    tools = json.loads((pins / "tools-manifest.json").read_text())["tools"]
    t = {x["path"]: x for x in tools}
    assert t["python-installer.exe"]["upstream_name"] == "python-3.12.10-amd64.exe"
    assert t["python-installer.exe"]["sha256"] == sha(b"PY")
    assert "checksums.txt" not in t and not any(p.startswith(("models/", "wheels/")) for p in t)
    assert (pins / "requirements.lock").is_file() and (pins / "models-manifest.json").is_file()
    sources = json.loads((pins / "model-sources.json").read_text())["files"]
    hf = _hf_mirror(tmp_path, root, sources)
    # One file on the mirror is damaged: the hash check refuses it.
    s = sources["bge-m3/sparse_linear.pt"]["hf"]
    (hf / s["repo"] / "resolve" / s["rev"] / s["path"]).write_bytes(b"tampered")
    inside = tmp_path / "inside" / "models"
    logs = []
    res = fetch_models.fetch_from_mirror(inside, pins, hf_endpoint=hf.as_uri(), log=logs.append)
    missing = {m[0] for m in res["missing"]}
    assert missing == {"orphan.bin", "bge-m3/sparse_linear.pt"}
    assert not (inside / "bge-m3" / "sparse_linear.pt").exists()
    assert not list(inside.rglob("*.part"))
    for rel in res["fetched"]:
        assert (inside / rel).read_bytes() == (root / rel).read_bytes()
    assert (inside / "manifest.json").read_bytes() == (pins / "models-manifest.json").read_bytes()
    text = "\n".join(logs)
    assert "Bring instead" in text and "offline\\models\\orphan.bin" in text
    # A plain file mirror with a copy of offline/models fills the rest; present files are kept.
    plain = tmp_path / "files" / "models"
    import shutil
    shutil.copytree(root, plain)
    res2 = fetch_models.fetch_from_mirror(inside, pins, mirror=plain.as_uri(), log=logs.append)
    assert not res2["missing"]
    assert set(res2["fetched"]) == missing
    assert len(res2["kept"]) == len(res["fetched"])


def test_local_wheels_found_and_kept(tmp_path):
    off = tmp_path / "offline"
    (off / "wheels").mkdir(parents=True)
    pub = off / "wheels" / "requests-2.32.3-py3-none-any.whl"
    pub.write_bytes(b"published")
    local = off / "wheels" / "sgmllib3k-1.0.0-py3-none-any.whl"
    local.write_bytes(b"built here")
    pins = tmp_path / "bundle-pins"
    (pins / "wheels").mkdir(parents=True)
    (pins / "wheels" / "old-0.1-py3-none-any.whl").write_bytes(b"stale")

    class R:
        def __init__(self, body):
            self.body = body

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

        def read(self):
            return self.body

    def opener(url, timeout=0):
        if "/requests/" in url:
            return R(json.dumps({"urls": [{"digests": {"sha256": sha(b"published")}}]}).encode())
        if "/sgmllib3k/" in url:
            return R(json.dumps({"urls": [{"digests": {"sha256": "other"}}]}).encode())
        raise OSError("HTTP Error 404")

    r = bundle_pins.write(off, pins, check_pypi=True, opener=opener)
    assert r["local_wheels"] == [local.name]
    assert sorted(p.name for p in (pins / "wheels").glob("*.whl")) == [local.name]
    assert local.name in (pins / "local-wheels.txt").read_text()


def test_install_ps1_has_the_mirror_options():
    s = (ROOT / "scripts" / "install.ps1").read_text(encoding="ascii")
    for opt in ("PipIndexUrl", "PipTrustedHost", "HfEndpoint", "ModelMirror", "ToolsMirror"):
        assert f"${opt}" in s
    assert '"--require-hashes", "-r", $lock' in s
    assert "--from-pins" in s and "bring" in s.lower()
    b = (ROOT / "scripts" / "build_offline.ps1").read_text(encoding="ascii")
    assert "bundle_check.py" in b and "bundle_pins.py" in b


def test_hf_cache_folders_are_left_out(tmp_path):
    """Hugging Face .cache folders carry their own .gitignore ("*"), which made `git add` fail on
    GitHub's Windows runner; they are not needed offline, so the bundle leaves them out."""
    import importlib.util
    spec = importlib.util.spec_from_file_location("bundle_split", Path(__file__).resolve().parents[1] / "scripts" / "bundle_split.py")
    bs = importlib.util.module_from_spec(spec); spec.loader.exec_module(bs)
    off = tmp_path / "offline"
    (off / "models" / "m" / ".cache" / "huggingface").mkdir(parents=True)
    (off / "models" / "m" / ".cache" / "huggingface" / ".gitignore").write_text("*\n")
    (off / "models" / "m" / "model.onnx").write_bytes(b"x")
    names = [n for n in bs.collect(off)] if hasattr(bs, "collect") else None
    if names is None:
        import inspect
        fn = next(f for n, f in inspect.getmembers(bs, inspect.isfunction)
                  if "offline/" in inspect.getsource(f) and "rglob" in inspect.getsource(f))
        names = list(fn(off))
    assert "offline/models/m/model.onnx" in names
    assert not any(".cache" in n for n in names)


def test_rehearsal_and_readme_clone_the_main_branch():
    """A bare repo whose HEAD names another branch clones with no files
    (run 47659666490). The rehearsal and the inside README must name main."""
    root = Path(__file__).resolve().parents[1]
    wf = (root / ".github" / "workflows" / "bundle.yml").read_text(encoding="utf-8")
    assert "init -q --bare -b main" in wf
    assert "clone -q -b main" in wf
    ps = (root / "scripts" / "bundle_to_git.ps1").read_text(encoding="utf-8")
    assert "git clone -b main" in ps
    chk = (root / "docs" / "INSIDE_CHECKLIST.md").read_text(encoding="utf-8")
    assert "git clone -b main" in chk


def test_bundle_sizes_follow_symbolic_links():
    """Get-Item .Length is 0 for a symbolic link (Hugging Face snapshots link to blobs), while
    copy and hash follow the link: the manifest said 0 bytes and the check failed (run
    47662856462). Sizes must come from opening the file."""
    root = Path(__file__).resolve().parents[1]
    ps = (root / "scripts" / "bundle_to_git.ps1").read_text(encoding="utf-8")
    assert "(Get-Item -LiteralPath $s.path).Length" not in ps
    assert "$size = FileLen $s.path" in ps
    assert "[IO.File]::OpenRead($p)" in ps

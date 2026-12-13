"""Offline library docs for coding agents (scripts/build_devdocs.py, scripts/devdocs_search.py; docs/DEVDOCS.md).
Offline: the API reference from installed packages, the usage scan, archive selection, search and manifest format.
The PyPI sdist download runs only with INTELKB_NET_TESTS=1 (needs pypi.org). GitHub archives and the Python docs
download are not tested here. Run: python -m pytest -q tests/test_devdocs.py"""
from __future__ import annotations

import io
import json
import os
import sys
import tarfile
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT / "scripts"))
import build_devdocs as bd  # noqa: E402
import devdocs_search as ds  # noqa: E402


def test_usage_scan_finds_imports_and_attribute_chains(tmp_path):
    src = tmp_path / "intelkb"
    src.mkdir()
    (src / "a.py").write_text(
        "import yaml\nimport pyarrow as pa\nfrom rapidfuzz import fuzz as fz\n\n"
        "def f():\n    import json\n    t = pa.table({})\n    yaml.safe_load('x')\n    return fz.ratio('a', 'b')\n",
        encoding="utf-8")
    (src / "b.py").write_text("from yaml import safe_dump\nx = safe_dump({})\n", encoding="utf-8")
    u = bd.scan_usage(src, {"yaml", "pyarrow", "rapidfuzz"}, tmp_path)
    assert u["pyarrow.table"] == ["intelkb/a.py:7"]
    assert u["yaml.safe_load"] == ["intelkb/a.py:8"]
    assert u["rapidfuzz.fuzz.ratio"] == ["intelkb/a.py:9"]
    assert u["yaml.safe_dump"] == ["intelkb/b.py:1"]
    assert u["yaml"] == ["intelkb/a.py:1"]
    assert not any(k.startswith("json") for k in u)


def test_usage_scan_of_the_real_code():
    mods = {m for _, names, _ in bd.PACKAGES for m in names}
    u = bd.scan_usage(ROOT / "intelkb", mods, ROOT)
    assert any(k.startswith("lancedb") for k in u)
    assert any(k.startswith("mcp") for k in u)
    loc = next(iter(u.values()))[0]
    assert loc.startswith("intelkb/") and loc.rsplit(":", 1)[1].isdigit()


@pytest.mark.parametrize("dist,names", [("PyYAML", ["yaml"]), ("rapidfuzz", ["rapidfuzz"])])
def test_api_markdown_for_installed_packages(dist, names):
    pytest.importorskip(names[0])
    usage = {f"{names[0]}.safe_load" if dist == "PyYAML" else "rapidfuzz.fuzz.ratio": ["intelkb/x.py:3"],
             f"{names[0]}.no_such_name_here": ["intelkb/x.py:9"]}
    text = bd.api_markdown(dist, names, usage, {"ratio"})
    version = bd.dist_info(dist)["version"]
    assert text.startswith(f"# {dist} {version}")
    assert "intelkb/x.py:3" in text
    assert "## Names intelkb uses" in text and "Signature:" in text
    assert "no_such_name_here" in text.split("## Names intelkb uses")[0]   # listed as missing, not documented
    assert f"### `{names[0]}`" in text                                        # top-level module listing


def test_build_api_runs_each_package_in_its_own_process(tmp_path):
    src = tmp_path / "intelkb"
    src.mkdir()
    (src / "m.py").write_text("import yaml\nyaml.safe_load('a: 1')\n", encoding="utf-8")
    out = tmp_path / "devdocs"
    rc = bd.main([str(out), "--src", str(src), "--only", "PyYAML",
                  "--no-upstream", "--no-python-docs"])
    assert rc == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["format"] == 1 and m["generated"] and m["python"]
    e = m["packages"]["PyYAML"]
    assert e["api"]["status"] == "ok" and e["api"]["file"] == "api/PyYAML.md" and e["api"]["used_names"] >= 1
    assert e["version"] and e["import_names"] == ["yaml"]
    assert "intelkb/m.py:2" in (out / "api" / "PyYAML.md").read_text(encoding="utf-8")
    assert json.loads((out / "api" / "usage.json").read_text(encoding="utf-8"))["yaml.safe_load"] == ["intelkb/m.py:2"]
    readme = (out / "README.md").read_text(encoding="utf-8")
    assert "devdocs_search.py" in readme and "| PyYAML |" in readme


def test_missing_package_only_warns(tmp_path, monkeypatch):
    monkeypatch.setattr(bd, "PACKAGES", [("no-such-dist-xyz", ["no_such_mod_xyz"], True)])
    out = tmp_path / "dd"
    assert bd.main([str(out), "--src", str(ROOT / "intelkb"), "--no-upstream", "--no-python-docs"]) == 0
    m = json.loads((out / "manifest.json").read_text(encoding="utf-8"))
    assert m["packages"]["no-such-dist-xyz"]["api"]["status"] == "not installed"
    assert any("no-such-dist-xyz" in w for w in m["warnings"])


def _tar(files: dict[str, bytes], links=()) -> bytes:
    buf = io.BytesIO()
    with tarfile.open(fileobj=buf, mode="w:gz") as t:
        for name, body in files.items():
            ti = tarfile.TarInfo(name)
            ti.size = len(body)
            t.addfile(ti, io.BytesIO(body))
        for name, target in links:
            ti = tarfile.TarInfo(name)
            ti.type = tarfile.SYMTYPE
            ti.linkname = target
            t.addfile(ti)
    return buf.getvalue()


def test_archive_selection_is_safe_and_capped(tmp_path):
    data = _tar({
        "pkg-1.0/README.md": b"readme",
        "pkg-1.0/CHANGELOG.rst": b"changes",
        "pkg-1.0/LICENSE": b"MIT",
        "pkg-1.0/setup.py": b"code",
        "pkg-1.0/docs/index.md": b"docs index",
        "pkg-1.0/docs/guide/usage.rst": b"usage " * 10,
        "pkg-1.0/docs/ja/index.md": b"japanese",
        "pkg-1.0/docs/_build/html.txt": b"built",
        "pkg-1.0/docs/logo.png": b"\x89PNG",
        "pkg-1.0/src/pkg/core.py": b"code",
        "pkg-1.0/../../evil.md": b"x",
        "pkg-1.0/docs/" + "d" * 200 + ".md": b"too long",
        "pkg-1.0/docs/con.md": b"reserved",
    }, links=[("pkg-1.0/docs/link.md", "/etc/passwd")])
    dest = tmp_path / "up"
    files, trunc = bd.extract_docs(data, "pkg-1.0.tar.gz", dest, 10_000, set())
    got = {f["path"] for f in files}
    assert got == {"README.md", "CHANGELOG.rst", "LICENSE", "docs/index.md", "docs/guide/usage.rst"}
    assert not trunc
    assert not (tmp_path / "evil.md").exists() and not list(tmp_path.rglob("link.md"))
    assert all(len(f["sha256"]) == 64 for f in files)
    # the cap: top-level files first, then docs; what does not fit is left out and marked
    dest2 = tmp_path / "up2"
    files2, trunc2 = bd.extract_docs(data, "pkg-1.0.tar.gz", dest2, 20, set())
    assert trunc2 and {f["path"] for f in files2} <= {"README.md", "CHANGELOG.rst", "LICENSE", "docs/index.md"}
    assert sum(f["bytes"] for f in files2) <= 20


def test_upstream_from_a_fake_pypi(tmp_path, monkeypatch):
    sdist = _tar({"tiny-0.1/README.md": b"# tiny\nuse tiny.go()", "tiny-0.1/docs/api.md": b"go() runs"})
    meta = {"info": {"license_expression": "MIT", "project_urls": {}},
            "urls": [{"packagetype": "sdist", "url": "https://files.example/tiny-0.1.tar.gz", "filename": "tiny-0.1.tar.gz",
                      "size": len(sdist), "digests": {"sha256": bd.sha256_bytes(sdist)}}]}

    def fake_get(url, max_bytes, timeout=60, tries=3):
        return json.dumps(meta).encode() if url.endswith("/json") else sdist
    monkeypatch.setattr(bd, "http_get", fake_get)
    e = bd.fetch_upstream("tiny", "0.1", tmp_path, 10_000, 10_000, 10_000, "https://pypi.example/pypi", True)
    assert e["status"] == "ok" and e["licence"] == "MIT" and len(e["files"]) == 2
    assert e["sources"][0]["kind"] == "pypi-sdist" and e["sources"][0]["sha256"] == bd.sha256_bytes(sdist)
    assert (tmp_path / "upstream" / "tiny" / "docs" / "api.md").read_text() == "go() runs"
    # a tampered sdist is refused (SHA-256 differs from PyPI's) and only warns
    meta["urls"][0]["digests"]["sha256"] = "0" * 64
    e2 = bd.fetch_upstream("tiny", "0.1", tmp_path, 10_000, 10_000, 10_000, "https://pypi.example/pypi", False)
    assert e2["status"] == "failed" and any("does not match" in w for w in e2["warnings"])


@pytest.mark.skipif(os.environ.get("INTELKB_NET_TESTS") != "1", reason="needs pypi.org (set INTELKB_NET_TESTS=1)")
def test_upstream_real_pypi_sdist(tmp_path):
    e = bd.fetch_upstream("truststore", "0.10.5", tmp_path, 5 * 2**20, 20 * 2**20, 5 * 2**20, "https://pypi.org/pypi", False)
    assert e["status"] == "ok", e
    assert any(f["path"] == "README.md" for f in e["files"]) and e["sources"][0]["url"].startswith("https://files.pythonhosted.org/")


def test_python_docs_from_a_fake_download_page(tmp_path, monkeypatch):
    """(c) logic only: the real docs.python.org download is untested here (not reachable)."""
    import zipfile
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as z:
        z.writestr("python-3.12-docs-text/library/subprocess.txt", "subprocess.run(args, timeout=None)")
        z.writestr("python-3.12-docs-text/library/logo.png", "x")
        z.writestr("python-3.12-docs-text/../evil.txt", "x")
    page = b'<a href="archives/python-3.12-docs-text.zip">text</a>'
    seen = []

    def fake_get(url, max_bytes, timeout=60, tries=3):
        seen.append(url)
        return page if url.endswith(".html") else buf.getvalue()
    monkeypatch.setattr(bd, "http_get", fake_get)
    e = bd.python_docs(tmp_path, "3.12", "https://docs.python.org/3.12/download.html", {}, 10 * 2**20)
    assert e["status"] == "ok" and e["files"] == 1 and len(e["sha256"]) == 64
    assert e["source_url"] == "https://docs.python.org/3.12/archives/python-3.12-docs-text.zip" == seen[1]
    assert (tmp_path / "python" / "library" / "subprocess.txt").is_file() and not (tmp_path / "evil.txt").exists()


def _docs(tmp_path) -> Path:
    root = tmp_path / "devdocs"
    (root / "api").mkdir(parents=True)
    (root / "upstream" / "lancedb" / "docs").mkdir(parents=True)
    (root / "python" / "library").mkdir(parents=True)
    (root / "api" / "lancedb.md").write_text("# lancedb\n\n#### `DBConnection.open_table(self, name)`\nOpen a table.\n", encoding="utf-8")
    (root / "api" / "mcp.md").write_text("# mcp\nstreamable http client\n", encoding="utf-8")
    (root / "upstream" / "lancedb" / "docs" / "tables.md").write_text("Use db.open_table('t') to open.\nmerge_insert x\n", encoding="utf-8")
    (root / "python" / "library" / "subprocess.txt").write_text("subprocess.run(args, timeout=None)\n", encoding="utf-8")
    (root / "README.md").write_text("open_table example\n", encoding="utf-8")
    return root


def test_search_ranks_api_first_and_filters(tmp_path, capsys):
    root = _docs(tmp_path)
    hits = ds.search(root, "open_table")
    assert [h["file"] for h in hits] == ["api/lancedb.md", "upstream/lancedb/docs/tables.md"]   # index README left out
    assert hits[0]["lines"][0][0] == 3
    assert ds.search(root, "open_table merge_insert")[0]["file"] == "upstream/lancedb/docs/tables.md"   # all words
    assert ds.search(root, "open_table", package="mcp") == []
    assert [h["file"] for h in ds.search(root, "timeout", package="python")] == ["python/library/subprocess.txt"]
    assert ds.search(root, "client http", mode="phrase") == [] and ds.search(root, "client http")   # words in any order
    assert ds.search(root, "http client", mode="phrase")[0]["file"] == "api/mcp.md"
    assert ds.search(root, r"open_\w+\(", mode="regex")
    assert ds.main(["open_table", "--root", str(root), "-C", "1"]) == 0
    out = capsys.readouterr().out
    assert "api/lancedb.md" in out and ">     3:" in out
    assert ds.main(["nothing-like-this", "--root", str(root)]) == 1
    assert ds.main(["x", "--root", str(tmp_path / "missing")]) == 2


def test_build_scripts_have_the_devdocs_step():
    ps = (ROOT / "scripts" / "build_offline.ps1").read_text(encoding="utf-8")
    assert "-SkipDevDocs" in ps
    call = next(line for line in ps.splitlines() if "build_devdocs.py" in line and "Invoke-Native" in line)
    assert "-NoThrow" in call                                    # warning only, never fatal
    sh = (ROOT / "scripts" / "build_offline.sh").read_text(encoding="utf-8")
    assert "SKIP_DEVDOCS" in sh and "build_devdocs.py" in sh
    assert "devdocs" in (ROOT / "scripts" / "install.ps1").read_text(encoding="utf-8")
    assert "DEVDOCS.md" in (ROOT / "CLAUDE.md").read_text(encoding="utf-8")
    assert "DEVDOCS.md" in (ROOT / "docs" / "README.md").read_text(encoding="utf-8")

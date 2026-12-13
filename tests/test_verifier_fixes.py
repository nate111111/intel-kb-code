"""Fixes for the independent verifier's findings: export_docx stays inside the KB, revert takes bare
names, doctor warns about an open server, restore checks the KB name, manual runs leave main clean."""
from __future__ import annotations

import asyncio
import json
import zipfile

import pytest

from intelkb import backup, docx_export, doctor, revert, server
from intelkb.pipeline import nightly
from test_review import _call, make_env
from test_language_citations import DOCS


def _env(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n")
    nightly(kb, ignore_window=True)
    kb.reload()
    return s, kb


def test_export_docx_tool_refuses_paths_outside_the_kb(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    secret = tmp_path / "secret.md"
    secret.write_text("# Secret\n\nnot in the KB\n", encoding="utf-8")
    srv = server.build(s)
    for bad in (str(secret), str(secret).replace("/", "\\"), "C:/Windows/x.md", "wiki/../../secret", "~/x.md"):
        with pytest.raises(Exception):
            asyncio.run(srv.call_tool("export_docx", {"page_id": bad}))
    # the library function refuses file paths when allow_files is False, and accepts them for the CLI
    with pytest.raises((ValueError, FileNotFoundError)):
        docx_export.load_input(kb, str(secret), allow_files=False)
    body, _ = docx_export.load_input(kb, str(secret))
    assert "not in the KB" in body
    # a symlinked page pointing outside the repo is refused
    (kb.repo_path / "wiki").mkdir(exist_ok=True)
    link = kb.repo_path / "wiki" / "outside.md"
    try:
        link.symlink_to(secret)
    except OSError:
        pytest.skip("symlinks not available")
    with pytest.raises(ValueError):
        docx_export.load_input(kb, "wiki/outside", allow_files=False)


def test_revert_bare_name_and_hint(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    assert revert.normalize_by("Nate") == "human:Nate"
    assert revert.normalize_by("ai") == "ai" and revert.normalize_by("ai:glm") == "ai:glm"
    res = revert.run(kb, "Nobody", dry_run=True)
    assert res["by"] == "human:Nobody" and "hint" in res and "Reviewers in the decision log" in res["hint"]


def test_doctor_warns_open_server(tmp_path, monkeypatch, capsys):
    s, kb = _env(tmp_path, monkeypatch)
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    s.data.setdefault("server", {})["host"] = "0.0.0.0"
    doctor._server_token_row(s)
    assert "[WARN] MCP server open to the network" in capsys.readouterr().out
    s.data["server"]["host"] = "127.0.0.1"
    doctor._server_token_row(s)
    assert "[WARN]" not in capsys.readouterr().out


def test_restore_rejects_unsafe_kb_name(tmp_path):
    z = tmp_path / "bad.zip"
    with zipfile.ZipFile(z, "w") as f:
        f.writestr(backup.MANIFEST, json.dumps({"kb": "../escape", "files": {}}))
    with pytest.raises(ValueError):
        backup.restore(z, tmp_path / "target")


def test_manual_wiki_and_propose_leave_main_clean(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    from intelkb import cli
    cli._commit_leftovers(kb, "test")                    # nothing to commit: no error
    with open(kb.repo_path / "log.md", "a", encoding="utf-8") as f:
        f.write("## [2026-12-05 10:00] wiki | test line\n")
    assert kb.git.dirty()
    cli._commit_leftovers(kb, "Wiki run: log and review decisions")
    assert not kb.git.dirty()

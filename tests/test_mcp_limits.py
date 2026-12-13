"""MCP tool results stay small, errors tell the agent what to do next, read-only hints, Origin/Host check."""
from __future__ import annotations

import asyncio

import pytest

from intelkb import auth, config, server
from intelkb.pipeline import nightly
from test_profiles import _get, _ok_app
from test_review import _call, make_env
from test_language_citations import DOCS


def _env(tmp_path, monkeypatch, extra=""):
    s, kb = make_env(tmp_path, monkeypatch, DOCS,
                     "[review]\npreset = \"balanced\"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n" + extra)
    (kb.repo_path / "wiki").mkdir(exist_ok=True)
    (kb.repo_path / "wiki" / "_tree.yaml").write_text(
        "topics:\n  - id: systems\n    title: Systems\n    types: [System]\n", encoding="utf-8")
    kb.git.commit_all("tree")
    nightly(kb, ignore_window=True)
    kb.reload()
    return s, kb


def _err(srv, name, args) -> str:
    with pytest.raises(Exception) as ei:
        asyncio.run(srv.call_tool(name, args))
    return str(ei.value)


def test_errors_say_what_to_do(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    srv = server.build(s)
    assert "search(query=" in _err(srv, "get_entity", {"entity_id_or_name": "Nonexistent Thing"})
    assert "Format: doc-" in _err(srv, "read_source", {"cite_key": "not-a-key"})
    msg = _err(srv, "get_topic", {"topic_id": "systemz"})
    assert "systems" in msg and "topic_tree" in msg                      # close page ids
    assert "f-1a2b3c4d" in _err(srv, "explain_fact", {"fact_id": "f-00000000"})
    assert "list_kbs" in _err(srv, "search", {"query": "x", "kb": "nope"})
    res = _call(srv, "cite", {"quote": "Payments Gateway depend on Core Banking"})   # near miss
    assert not res["ok"] and "read_source" in res["next_step"]


def test_results_are_capped_with_cursor_and_sections(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, "[server]\nmax_result_chars = 2500")
    srv = server.build(s)
    ff = _call(srv, "find_facts", {"limit": 1})
    ff = ff if isinstance(ff, list) else [ff]
    assert len(ff) == 2 and ff[-1]["truncated"] and ff[-1]["next_cursor"] == 1 and "hint" in ff[-1]
    nxt = _call(srv, "find_facts", {"limit": 1, "cursor": 1})
    nxt = nxt if isinstance(nxt, list) else [nxt]
    assert nxt[0]["id"] != ff[0]["id"]
    # a big page is cut and lists its sections; one section on request
    p = kb.repo_path / "wiki" / "big.md"
    from intelkb import mdstore
    mdstore.write(p, {"title": "Big", "kind": "wiki_page"},
                  "# Big\n\n## One\n\n" + ("word " * 800) + "\n\n## Two\n\nshort section text\n")
    big = _call(srv, "get_topic", {"topic_id": "big"})
    assert big["truncated"] and "One" in big["sections"] and len(big["page"]) < 2500
    two = _call(srv, "get_topic", {"topic_id": "big", "section": "Two"})
    assert "short section text" in two["page"] and "word word" not in two["page"]
    sch = _call(srv, "get_schema", {})
    assert sch.get("truncated") and sch["sections"]
    for name, args in (("search", {"query": "Core Banking"}), ("get_entity", {"entity_id_or_name": "sys/core-banking"}),
                       ("topic_tree", {}), ("list_pages", {})):
        assert len(str(_call(srv, name, args))) < 5000


def test_read_only_hints_and_instructions(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    srv = server.build(s)
    tools = {t.name: t for t in asyncio.run(srv.list_tools())}

    def ro(t):
        a = getattr(t, "annotations", None)
        return getattr(a, "read_only_hint", getattr(a, "readOnlyHint", None)) if a else None
    assert ro(tools["search"]) is True and ro(tools["get_entity"]) is True and ro(tools["cite"]) is True
    assert ro(tools["propose_change"]) is False and ro(tools["export_docx"]) is False
    assert len(server.INSTRUCTIONS) < 4096 and server.INSTRUCTIONS.startswith("Knowledge base")


def test_origin_and_host_checks(monkeypatch):
    monkeypatch.delenv("INTELKB_MCP_TOKEN", raising=False)
    app = auth.wrap(_ok_app, config.load(overrides={}))
    assert _get(app).status_code == 200                                    # agents send no Origin
    assert _get(app, {"Origin": "http://evil.example"}).status_code == 403   # browsers / DNS rebinding
    app = auth.wrap(_ok_app, config.load(overrides={"server": {"allowed_origins": ["http://kb-ui"],
                                                                "allowed_host_headers": ["kb"]}}))
    assert _get(app, {"Origin": "http://kb-ui"}).status_code == 200
    assert _get(app, {"Origin": "http://other"}).status_code == 403
    app = auth.wrap(_ok_app, config.load(overrides={"server": {"allowed_host_headers": ["kb-pc:8765"]}}))
    assert _get(app).status_code == 403                                    # Host header 'kb' not listed


def _served_chars(srv, name, args) -> int:
    """Characters of the text the MCP server sends (indented JSON), as the stress test measures."""
    res = asyncio.run(srv.call_tool(name, args))
    blocks = res[0] if isinstance(res, tuple) else res
    return sum(len(getattr(b, "text", "")) for b in getattr(blocks, "content", blocks if isinstance(blocks, list) else []))


def test_served_results_respect_the_cap_after_proofs_and_explain(tmp_path, monkeypatch):
    """Stress finding: search sent 37,825 characters against a cap of 30,000 (the cap was checked on
    compact JSON before proofs etc.; the server sends indented JSON)."""
    s, kb = _env(tmp_path, monkeypatch, "[server]\nmax_result_chars = 3000")
    srv = server.build(s)
    for name, args in (("search", {"query": "Core Banking", "top_k": 20}),
                       ("search", {"query": "Payments Gateway depends", "top_k": 20, "explain": True}),
                       ("search", {"query": "Core Banking", "top_k": 20, "response_format": "concise"}),
                       ("find_facts", {"limit": 100}),
                       ("get_entity", {"entity_id_or_name": "sys/core-banking", "include_history": True})):
        assert _served_chars(srv, name, args) <= 3000, (name, args)
    res = _call(srv, "search", {"query": "Core Banking", "top_k": 20})
    if res.get("truncated"):
        assert "hint" in res
    assert server._size({"a": "אבג"}) == len('{\n  "a": "אבג"\n}')


def test_fit_hits_cuts_texts_proofs_then_tail():
    big = {"query": "q", "results": [{"id": f"h{i}", "text": "x" * 2000, "cites": ["doc-a@v1#p1"],
                                      "proof": [{"ok": True, "key": "doc-a@v1#p1", "passage_sha256": "0" * 64,
                                                 "snapshot": "sources/doc-a/v1.md", "snapshot_sha256": "1" * 64,
                                                 "provenance": "sources/doc-a/source.yaml"}] * 3}
                                     for i in range(20)],
           "explain": {"lanes": ["bm25"] * 200}}
    out = server._fit_hits(big, 6000, "cut", cursor=0)
    assert server._size(out) <= 6000 and out["truncated"] and out["hint"] == "cut"
    assert out["next_cursor"] == len(out["results"]) and 1 <= len(out["results"]) < 20
    assert all(len(h["text"]) <= 400 for h in out["results"]) and isinstance(out["results"][0]["proof"], dict)
    small = {"results": [{"id": "h", "text": "short"}]}
    assert server._fit_hits(small, 6000, "cut") == {"results": [{"id": "h", "text": "short"}]}

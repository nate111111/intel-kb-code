"""Tools for research agents (research G1-G3, J3, J5): concise results, paging, fixed value lists,
the KB in every result, did-you-mean errors, tool names, proofs on hits and passages, pointer-only scope."""
from __future__ import annotations

import asyncio
import json

import pytest

from intelkb import agent_access as aa
from intelkb import config, server
from test_mcp_limits import _env, _err
from test_review import _call


def _tools(srv) -> dict:
    return {t.name: t for t in asyncio.run(srv.list_tools())}


def _schema(t) -> str:
    return json.dumps(getattr(t, "input_schema", None) or getattr(t, "inputSchema", None))


def _list(x):
    return x if isinstance(x, list) else [x]


def test_concise_results_enums_kb_echo_and_proofs(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    srv = server.build(s)
    tools = _tools(srv)
    # G3: fixed value lists in the schemas
    sch = _schema(tools["search"])
    assert '"verified"' in sch and '"document"' in sch and "concise" in sch
    assert "single_source" in _schema(tools["find_facts"])
    assert "concept_page" in _schema(tools["list_pages"])
    # classic names by default: no browse / renamed tools
    assert "browse" not in tools and "read_passage" not in tools and "get_topic" in tools

    full = _call(srv, "search", {"query": "Core Banking"})
    short = _call(srv, "search", {"query": "Core Banking", "response_format": "concise"})
    assert full["kb"] == kb.name and short["kb"] == kb.name and short["response_format"] == "concise"
    assert len(json.dumps(short)) < len(json.dumps(full))
    assert all(len(h["snippet"]) <= aa.SNIPPET for h in short["results"])
    # J3: every hit that cites a passage carries a proof that checks out
    proved = [h for h in full["results"] if h.get("proof")]
    assert proved
    for h in proved:
        for p in _list(h["proof"]):
            assert p["ok"], p
            assert len(p["passage_sha256"]) == 64 and p["provenance"].endswith("source.yaml")
            assert p["snapshot_sha256"]
    assert any("proof_ok" in h for h in short["results"])
    # passages carry proofs too, and the text came from the snapshot
    key = next(c["key"] if isinstance(c, dict) else c for h in proved for c in h["cites"])
    rs = _call(srv, "read_source", {"cite_key": key, "context": 0})
    assert rs["passages"][0]["proof"]["ok"] and rs["passages"][0]["proof"]["text_from_snapshot"]
    # explain (J7)
    ex = _call(srv, "search", {"query": "Core Banking", "explain": True})
    assert ex["explain"]["lanes"] and ex["explain"]["counts"]["returned"] == len(ex["results"])
    # paging on search
    one = _call(srv, "search", {"query": "Core Banking", "top_k": 1})
    assert len(one["results"]) == 1 and one.get("next_cursor") == 1
    two = _call(srv, "search", {"query": "Core Banking", "top_k": 1, "cursor": 1})
    assert two["results"][0]["id"] != one["results"][0]["id"]

    # get_entity: property filter, did-you-mean on property, concise
    ent = _call(srv, "get_entity", {"entity_id_or_name": "sys/core-banking", "response_format": "concise"})
    assert ent["kb"] == kb.name and ent["facts"] and set(ent["facts"][0]) <= set(aa.FACT_CONCISE)
    prop = ent["facts"][0]["property"]
    only = _call(srv, "get_entity", {"entity_id_or_name": "sys/core-banking", "property": prop})
    assert {f["property"] for f in only["facts"]} == {prop}
    msg = _err(srv, "get_entity", {"entity_id_or_name": "sys/core-banking", "property": prop + "x"})
    assert "Did you mean" in msg and prop in msg
    # find_facts concise, kb named on each item
    ff = _list(_call(srv, "find_facts", {"response_format": "concise"}))
    assert ff and all(x["kb"] == kb.name for x in ff) and "evidence" not in ff[0]
    # bad enum value is refused by the schema
    with pytest.raises(Exception):
        asyncio.run(srv.call_tool("find_facts", {"status": "verifed"}))
    # verify_answer concise: problems only
    fid = ff[0]["id"]
    va = _call(srv, "verify_answer", {"answer": f"Core Banking is owned by Finance IT [{fid}].",
                                      "response_format": "concise"})
    assert "evidence_table" not in va and "answer_with_notes" not in va and "problems" in va
    # did-you-mean on the kb name
    assert "Did you mean" in _err(srv, "search", {"query": "x", "kb": kb.name + "x"})
    # get_topic concise
    tp = _call(srv, "get_topic", {"topic_id": "systems", "response_format": "concise"})
    assert tp["response_format"] == "concise" and "page" not in tp


def test_tool_names_new_and_both(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, '[server]\ntool_names = "new"')
    srv = server.build(s)
    tools = _tools(srv)
    for gone in ("topic_tree", "list_pages", "list_kbs", "get_topic", "read_source", "cite"):
        assert gone not in tools
    for new in ("browse", "read_page", "read_passage", "cite_quote", "search", "verify_answer", "report_wrong_fact"):
        assert new in tools
    assert len(tools) == 14                         # 16 classic tools: 3 list tools become one browse
    # texts name the tools that exist
    assert "read_source" not in tools["search"].description and "read_passage" in tools["search"].description
    assert "list_kbs" not in _err(srv, "search", {"query": "x", "kb": "nope"})
    res = _call(srv, "cite_quote", {"quote": "Payments Gateway depend on Core Banking"})
    assert not res["ok"] and "read_passage" in res["next_step"] and "read_source" not in res["next_step"]
    assert "browse(kind=" in _err(srv, "read_page", {"topic_id": "systemz"})
    b = _call(srv, "browse", {"kind": "topics"})
    assert b["kind"] == "topics" and b["items"][0]["id"] == "systems" and b["kb"] == kb.name
    kbs = _call(srv, "browse", {"kind": "kbs"})
    assert kbs["items"][0]["name"] == kb.name
    page = _call(srv, "read_page", {"topic_id": "systems"})
    assert page["found"]
    s2 = config.load(tmp_path / "settings.toml", overrides={"server": {"tool_names": "both"}})
    both = _tools(server.build(s2))
    assert {"cite", "cite_quote", "browse", "topic_tree", "get_topic", "read_page"} <= set(both)
    with pytest.raises(ValueError):
        server.build(config.load(tmp_path / "settings.toml", overrides={"server": {"tool_names": "neww"}}))
    # instructions per mode, always under Claude Code's 4,096-character cut
    assert len(aa.rename_text(server.INSTRUCTIONS, "new")) < 4096
    assert "read_passage" in aa.rename_text(server.INSTRUCTIONS, "new")
    ins = str(getattr(srv, "instructions", None) or getattr(getattr(srv, "_mcp_server", None), "instructions", ""))
    assert "read_source" not in ins and "get_topic" not in ins


def test_pointer_only_scope(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch)
    srv = server.build(s)
    monkeypatch.setattr(aa, "request_scope", lambda ctx, default="full": "pointers")
    res = _call(srv, "search", {"query": "Core Banking"})
    assert res["scope"] == "pointers" and res["results"]
    blob = json.dumps(res, ensure_ascii=False)
    assert "Finance IT" not in blob and '"text"' not in blob and '"snippet"' not in blob
    assert all("id" in h for h in res["results"])
    assert any("proof" in h and h["proof"] for h in res["results"])           # hashes kept
    key = next(c["key"] if isinstance(c, dict) else c for h in res["results"] for c in h.get("cites") or [])
    rs = _call(srv, "read_source", {"cite_key": key})
    assert "Core Banking" not in json.dumps(rs, ensure_ascii=False) and rs["passages"][0]["key"]
    msg = _err(srv, "propose_change", {"agent": "a", "subject": "x", "subject_type": "System", "property": "owner",
                                       "value": "y", "quote": "q", "source": key})
    assert "pointer-only" in msg


def test_pointer_scope_default_setting(tmp_path, monkeypatch):
    s, kb = _env(tmp_path, monkeypatch, '[server]\ndefault_scope = "pointers"')
    res = _call(server.build(s), "search", {"query": "Core Banking"})
    assert res["scope"] == "pointers"


def test_request_scope_and_pointers_only_units():
    class Ctx:
        def __init__(self, h):
            self.headers = h
    assert aa.request_scope(None) == "full" and aa.request_scope(None, "pointers") == "pointers"
    assert aa.request_scope(Ctx({aa.SCOPE_HEADER: "pointers"})) == "pointers"
    assert aa.request_scope(Ctx({aa.SCOPE_HEADER: "full"}), "pointers") == "full"
    assert aa.request_scope(Ctx({}), "pointers") == "pointers"
    out = aa.pointers_only({"results": [{"id": "f-1", "text": "secret", "cites": ["doc-1@v1#a"],
                                         "proof": {"passage_sha256": "ab", "problem": "x"}}], "query": "q"})
    assert out == {"results": [{"id": "f-1", "cites": ["doc-1@v1#a"], "proof": {"passage_sha256": "ab"}}]}
    assert "Did you mean: wiki" in aa.did_you_mean("layer", "wikki", ["wiki", "verified"])
    assert aa.rename_text("call read_source(k) then cite again; see topic_tree", "new") == \
        "call read_passage(k) then cite_quote again; see browse(kind='topics')"
    assert aa.rename_text("read_source", "classic") == "read_source"


def test_pointer_tokens_over_http(monkeypatch):
    """The middleware sets the scope from the token; a client-sent scope header is ignored."""
    import httpx
    from intelkb import auth
    seen = {}

    async def echo(scope, receive, send):
        seen["scope"] = dict((k.decode(), v.decode()) for k, v in scope["headers"]).get(aa.SCOPE_HEADER)
        await send({"type": "http.response.start", "status": 200, "headers": []})
        await send({"type": "http.response.body", "body": b"ok"})

    def get(app, headers):
        async def go():
            t = httpx.ASGITransport(app=app, client=("10.0.0.5", 1))
            async with httpx.AsyncClient(transport=t, base_url="http://kb") as c:
                return await c.post("/mcp", headers=headers, json={})
        return asyncio.run(go()).status_code

    monkeypatch.setenv("INTELKB_MCP_TOKEN", "main-tok")
    monkeypatch.setenv("TEST_PTR", "ptr-a, ptr-b")
    s = config.load(overrides={"server": {"pointer_tokens_env": "TEST_PTR"}})
    app = auth.wrap(echo, s)
    assert get(app, {"Authorization": "Bearer ptr-b"}) == 200 and seen["scope"] == "pointers"
    assert get(app, {"Authorization": "Bearer main-tok", aa.SCOPE_HEADER: "pointers"}) == 200
    assert seen["scope"] == "full"
    assert get(app, {"Authorization": "Bearer nope"}) == 401
    assert "pointer-only" in auth.token_mode(s)[1]
    # open server (no main token), pointers by default; a client cannot raise its level
    monkeypatch.delenv("INTELKB_MCP_TOKEN")
    s = config.load(overrides={"server": {"default_scope": "pointers"}})
    app = auth.wrap(echo, s)
    assert get(app, {aa.SCOPE_HEADER: "full"}) == 200 and seen["scope"] == "pointers"
    # off by default: the header is left alone; a client can only lower its own level, never raise it
    app = auth.wrap(echo, config.load(overrides={}))
    assert get(app, {}) == 200 and seen["scope"] is None
    assert get(app, {aa.SCOPE_HEADER: "pointers"}) == 200 and seen["scope"] == "pointers"


def test_unknown_settings_keys_are_reported(tmp_path):
    """J7: a misspelled key does nothing, so doctor names it with a did-you-mean."""
    import tomllib
    from intelkb import settings_check
    from intelkb.config import DEFAULTS_FILE
    assert settings_check.unknown_keys(tomllib.loads(DEFAULTS_FILE.read_text(encoding="utf-8"))) == []
    p = tmp_path / "settings.toml"
    p.write_text('[search]\ntop_kk = 5\nproofs = false\n[server]\ntool_names = "new"\n'
                 '[review.kinds]\nfact = "ai"\n[nosuch]\nx = 1\n', encoding="utf-8")
    s = config.load(p)
    lines = settings_check.report(s)
    assert any("search.top_kk" in l and "search.top_k" in l for l in lines)
    assert any("nosuch" in l for l in lines)
    assert not any("proofs" in l or "tool_names" in l or "review.kinds" in l for l in lines)


# Keys documented in settings.example.toml but not yet in docs/OPTIONS.md (before research J7).
# Ratchet: do not add to this list; document new keys in OPTIONS.md instead.
OPTIONS_BASELINE = {
    'workspace.root', 'workspace.inbox', 'kb.name', 'kb.git_remote', 'kb.web_file_url', 'git.api_url',
    'git.token_env', 'git.project', 'git.main_branch', 'git.author_name', 'git.author_email', 'git.poll_minutes',
    'llm.provider', 'llm.fake_multilingual', 'llm.base_url', 'llm.model', 'llm.api_key_env', 'llm.timeout_s',
    'llm.max_input_chars', 'llm.prompt_version', 'llm.temperature', 'embeddings.api_base_url',
    'embeddings.api_model', 'embeddings.api_key_env', 'embeddings.batch_size', 'ocr.url', 'ocr.file_field',
    'ocr.text_path', 'ocr.pages_path', 'ocr.page_text_key', 'ocr.api_key_env', 'ocr.min_chars_per_page',
    'vision.base_url', 'vision.model', 'vision.api_key_env', 'vision.min_image_px', 'vision.max_images_per_doc',
    'confluence.base_url', 'confluence.api_flavor', 'confluence.token_env', 'confluence.rag_mcp_url',
    'confluence.rag_tool', 'confluence.rag_query_arg', 'confluence.rag_limit_arg', 'confluence.rag_result_fields',
    'ingest.chunk_chars', 'ingest.chunk_overlap', 'ingest.section_card_threshold_chars', 'cards.fields',
    'cards.sample_rate', 'facts.extract', 'facts.min_sources_for_auto', 'facts.fuzzy_merge_threshold',
    'facts.fuzzy_review_threshold', 'wiki.enabled', 'wiki.max_facts_per_page', 'search.rrf_k', 'search.top_k',
    'search.graph_expand', 'search.external_label', 'schedule.priority', 'schedule.wake_pc', 'limits.cpu_threads',
    'limits.max_ram_gb', 'limits.llm_calls_per_night', 'access.default', 'server.port',
    'synthesis.concept_max_facts', 'synthesis.max_concepts', 'synthesis.comparison_min_entities',
    'synthesis.comparison_max_properties', 'review.kinds', 'safety.detect',
}


def test_new_settings_are_documented_in_options_md():
    """J7 docs-vs-code: every option in settings.example.toml is explained in docs/OPTIONS.md."""
    import tomllib
    from intelkb.config import DEFAULTS_FILE, REPO_ROOT
    from test_settings_audit import _keys
    doc = (REPO_ROOT / "docs" / "OPTIONS.md").read_text(encoding="utf-8")
    cfg = tomllib.loads(DEFAULTS_FILE.read_text(encoding="utf-8"))
    missing = {".".join(p) for p in _keys(cfg)
               if f"`{'.'.join(p)}`" not in doc and f"`{p[-1]}`" not in doc} - OPTIONS_BASELINE
    assert not missing, f"document these in docs/OPTIONS.md: {sorted(missing)}"


def test_agent_eval_grades_runs_and_transcripts(tmp_path, monkeypatch):
    """G5: code graders, pass@k / pass^k per agent model, Claude Code transcripts, judges."""
    from intelkb import agent_eval
    s, kb = _env(tmp_path, monkeypatch)
    srv = server.build(s)
    fact = next(f for f in _list(_call(srv, "find_facts", {"entity": "Core Banking"})) if "id" in f)
    good = f"Core Banking: {fact['property']} {fact['value']} [{fact['id']}]."
    qf = tmp_path / "q.yaml"
    qf.write_text(f"""
- id: own
  q: Who owns Core Banking?
  required: ["{fact['id']}"]
  outdated: ["Old Team"]
  reference_answer: Finance IT.
- id: none
  q: What is the moon base budget?
  answerable: false
""", encoding="utf-8")
    tr = tmp_path / "t1.jsonl"
    tr.write_text("\n".join(json.dumps(x) for x in [
        {"type": "assistant", "message": {"model": "glm-5.3-flash", "usage": {"input_tokens": 100, "output_tokens": 20},
                                          "content": [{"type": "tool_use", "id": "a", "name": "mcp__intel-kb__search"},
                                                      {"type": "tool_use", "id": "b", "name": "mcp__intel-kb__nosuch"}]}},
        {"type": "user", "message": {"content": [{"type": "tool_result", "tool_use_id": "a", "content": "ok"},
                                                 {"type": "tool_result", "tool_use_id": "b", "is_error": True,
                                                  "content": "unknown tool"}]}},
        {"type": "result", "result": "The KB does not contain an answer: not in the KB.", "duration_ms": 4200},
    ]), encoding="utf-8")
    runs = tmp_path / "runs.jsonl"
    rows = [
        {"question_id": "own", "trial": 1, "agent_model": "big", "answer": good,
         "tool_calls": [{"name": "search", "ok": True}, {"name": "verify_answer", "ok": True}],
         "tokens": {"input": 1000, "output": 100}, "seconds": 10},
        {"question_id": "own", "trial": 2, "agent_model": "big", "answer": good},
        {"question_id": "own", "trial": 1, "agent_model": "small", "answer": "Old Team owns it."},
        {"question_id": "own", "trial": 2, "agent_model": "small", "answer": "Not in the KB."},
        {"question_id": "none", "trial": 1, "transcript": "t1.jsonl"},
    ]
    runs.write_text("\n".join(json.dumps(r) for r in rows), encoding="utf-8")
    res = agent_eval.run(kb, qf, runs, "t", tmp_path / "out")
    by = {(r["question_id"], r["trial"], r["agent_model"]): r for r in res["runs"]}
    assert by[("own", 1, "big")]["pass"] and by[("own", 2, "big")]["pass"]
    assert agent_eval._outdated("Until 2020 it was Old Team. Now X.", ["Old Team"]) == []   # history is fine
    assert agent_eval._outdated("Old Team owns it.", ["Old Team"]) == ["Old Team"]
    assert by[("own", 1, "small")]["outdated_values"] == ["Old Team"] and not by[("own", 1, "small")]["pass"]
    assert not by[("own", 2, "small")]["refusal_ok"]                            # false "not in KB"
    t = by[("none", 1, "glm-5.3-flash")]
    assert t["pass"] and t["calls"] == 2 and t["unknown_tools"] == 1 and t["wrong_tool_rate"] == 1.0
    assert t["tokens"] == 120 and t["seconds"] == 4.2
    sm = res["summary"]
    assert sm["big"]["pass_all_k"] == 1.0 and sm["small"]["pass_at_k"] == 0.0
    rep = (tmp_path / "out" / "report.md").read_text(encoding="utf-8")
    assert "pass^k" in rep and "outdated as current: Old Team" in rep
    # judges are off by default; external writes tasks and reads grades back
    s.data.setdefault("agent_eval", {})["judge"] = "external"
    (tmp_path / "judge_grades.jsonl").write_text(json.dumps({"question_id": "own", "trial": 1, "score": 2}) + "\n",
                                                 encoding="utf-8")
    res = agent_eval.run(kb, qf, runs, "t", tmp_path / "out2")
    assert (tmp_path / "out2" / "judge_tasks.jsonl").exists()
    assert any(r.get("judge", {}).get("score") == 2 for r in res["runs"])
    s.data["agent_eval"]["judge"] = "llm"                                       # fake LLM: runs, scores
    res = agent_eval.run(kb, qf, runs, "t", tmp_path / "out3")
    assert all("judge" in r for r in res["runs"])
    assert "read_passage" in agent_eval.known_tools(config.load(overrides={"server": {"tool_names": "new"}}))

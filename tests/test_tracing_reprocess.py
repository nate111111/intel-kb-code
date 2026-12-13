"""Langfuse tracing, RAG login token, reprocess. Offline: httpx MockTransport, fake LLM, fake embeddings.
Run: python -m pytest -q tests/test_tracing_reprocess.py"""
from __future__ import annotations

import asyncio
import base64
import json
import subprocess

import httpx
import pytest

from intelkb import config, prompts, rag_client, reprocess, tracing
from intelkb.llm import FakeLLM

from test_review import make_env

DOCS = {"notes.md": ("# Core Banking\n\nCore Banking is owned by Finance IT.\n\n## Links\n\n"
                     "Payments Gateway depends on Core Banking.\n", "2026-01-10"),
        "other.md": ("# Payments\n\nRisk Engine depends on Core Banking.\n", "2026-02-10")}


# ------------------------------------------------------------------ Langfuse
class Capture:
    def __init__(self, fail: bool = False):
        self.batches, self.auth, self.fail = [], [], fail

    def __call__(self, request: httpx.Request) -> httpx.Response:
        if self.fail:
            raise httpx.ConnectError("down", request=request)
        assert request.url.path == "/api/public/ingestion"
        self.auth.append(request.headers.get("authorization"))
        self.batches.append(json.loads(request.content)["batch"])
        return httpx.Response(207, json={"successes": [], "errors": []})

    @property
    def events(self) -> list[dict]:
        return [e for b in self.batches for e in b]


def _tracer(monkeypatch, cap, **lf) -> tracing.Tracer:
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-1")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-1")
    s = config.load(overrides={"langfuse": {"host": "http://lf.test", **lf}})
    return tracing.Tracer().configure(s, transport=httpx.MockTransport(cap))


def test_tracing_auto_on_batches_and_auth(monkeypatch):
    cap = Capture()
    t = _tracer(monkeypatch, cap)
    assert t.enabled
    with t.trace("nightly", kb="main"):
        with t.trace("ingest", source_id="doc-1"):
            t.generation("facts", model="glm", prompt_version="1/facts-1", input="SYS+USER", output='{"facts": []}',
                         usage={"prompt_tokens": 10, "completion_tokens": 3, "total_tokens": 13})
    t.flush()
    types = [e["type"] for e in cap.events]
    assert types.count("trace-create") == 1 and "span-create" in types and "generation-create" in types
    trace_id = next(e["body"]["id"] for e in cap.events if e["type"] == "trace-create")
    gen = next(e["body"] for e in cap.events if e["type"] == "generation-create")
    span = next(e["body"] for e in cap.events if e["type"] == "span-create")
    assert gen["traceId"] == trace_id and gen["parentObservationId"] == span["id"]
    assert gen["model"] == "glm" and gen["usage"]["total"] == 13 and gen["input"] == "SYS+USER"
    assert gen["metadata"]["kb"] == "main" and gen["metadata"]["source_id"] == "doc-1"
    assert cap.auth[0] == "Basic " + base64.b64encode(b"pk-1:sk-1").decode()


def test_tracing_off_without_keys_and_hashes_when_no_text(monkeypatch):
    monkeypatch.delenv("LANGFUSE_PUBLIC_KEY", raising=False)
    monkeypatch.delenv("LANGFUSE_SECRET_KEY", raising=False)
    off = tracing.Tracer().configure(config.load(overrides={"langfuse": {"host": "http://lf.test"}}))
    assert not off.enabled
    assert not tracing.Tracer().configure(config.load()).enabled          # default: no host -> off
    cap = Capture()
    t = _tracer(monkeypatch, cap, include_text=False)
    t.generation("card", model="glm", input="secret prompt text", output="secret answer")
    t.flush()
    gen = next(e["body"] for e in cap.events if e["type"] == "generation-create")
    assert gen["input"]["chars"] == len("secret prompt text") and "secret" not in json.dumps(gen)
    assert any(e["type"] == "trace-create" for e in cap.events)          # one-off trace outside a job


def test_tracing_failures_never_break_the_caller(monkeypatch):
    cap = Capture(fail=True)
    t = _tracer(monkeypatch, cap)
    with t.trace("nightly"):
        t.generation("facts", model="glm", input="x", output="y")
    t.flush()                                     # must not raise
    assert t.failures >= 1 and t.sent == 0
    with pytest.raises(ValueError):               # errors inside a trace still propagate unchanged
        with t.trace("ingest"):
            raise ValueError("boom")


def test_fake_llm_calls_are_generations(monkeypatch):
    cap = Capture()
    t = _tracer(monkeypatch, cap)
    monkeypatch.setattr(tracing, "TRACER", t)
    monkeypatch.setattr(tracing, "generation", t.generation)
    with t.trace("review", kb="t"):
        FakeLLM().json("rewrite", "SYS", "QUESTION: who owns core banking")
    t.flush()
    gen = next(e["body"] for e in cap.events if e["type"] == "generation-create")
    assert gen["name"] == "rewrite" and gen["model"] == "fake" and gen["version"].endswith("rewrite-1")


def test_mcp_tools_traced_and_schema_kept(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, '[langfuse]\nhost = "http://lf.test"\n')
    monkeypatch.setenv("LANGFUSE_PUBLIC_KEY", "pk-1")
    monkeypatch.setenv("LANGFUSE_SECRET_KEY", "sk-1")
    cap = Capture()
    monkeypatch.setattr(tracing.TRACER, "transport", httpx.MockTransport(cap))
    from intelkb.server import build
    srv = build(s)
    try:
        tools = {t.name: t for t in asyncio.run(srv.list_tools())}
        schema = getattr(tools["search"], "input_schema", None) or getattr(tools["search"], "inputSchema")
        assert {"query", "kb", "top_k"} <= set(schema["properties"])
        out = asyncio.run(srv.call_tool("list_kbs", {}))
        assert out is not None
        tracing.TRACER.flush()
        assert any(e["type"] == "trace-create" and e["body"]["name"] == "mcp:list_kbs" for e in cap.events)
    finally:
        tracing.TRACER.configure(config.load())   # back to off for the other tests


# ------------------------------------------------------------------ RAG login token
def test_rag_auth_headers(monkeypatch):
    monkeypatch.setenv("INTELKB_RAG_TOKEN", "tok")
    s = config.load(overrides={"confluence": {"rag_headers": {"X-Client": "intelkb"}}})
    assert rag_client.auth_headers(s) == {"X-Client": "intelkb", "Authorization": "Bearer tok"}
    s = config.load(overrides={"confluence": {"rag_auth_header": "X-Api-Key", "rag_auth_scheme": ""}})
    assert rag_client.auth_headers(s) == {"X-Api-Key": "tok"}
    monkeypatch.delenv("INTELKB_RAG_TOKEN")
    assert rag_client.auth_headers(config.load()) == {}


def test_rag_headers_reach_both_mcp_client_versions(monkeypatch):
    import mcp.client.streamable_http as sh
    import mcp.shared._httpx_utils as hu
    seen = {}
    monkeypatch.setattr(hu, "create_mcp_http_client", lambda headers=None, **k: ("client", headers))
    monkeypatch.setattr(sh, "streamable_http_client", lambda url, http_client=None, **k: ("v2", url, http_client),
                        raising=False)
    assert rag_client._client("http://rag/mcp", {"Authorization": "Bearer t"}) == \
        ("v2", "http://rag/mcp", ("client", {"Authorization": "Bearer t"}))
    # mcp 1.x: no streamable_http_client, headers go straight to streamablehttp_client
    monkeypatch.delattr(sh, "streamable_http_client")
    monkeypatch.setattr(sh, "streamablehttp_client", lambda url, headers=None, **k: seen.setdefault("v1", headers),
                        raising=False)
    rag_client._client("http://rag/mcp", {"Authorization": "Bearer t"})
    assert seen["v1"] == {"Authorization": "Bearer t"}
    import mcp.client.sse as sse
    monkeypatch.setattr(sse, "sse_client", lambda url, headers=None, **k: ("sse", headers))
    assert rag_client._client("http://rag/mcp", {"A": "b"}, "sse") == ("sse", {"A": "b"})


# ------------------------------------------------------------------ prompt versions and reprocess
def test_every_product_records_its_prompt_version(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, '[review]\npreset = "balanced"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n')
    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)
    kb.reload()
    from intelkb import mdstore
    card = mdstore.read(next((kb.repo_path / "cards").glob("*.md")))[0]
    assert card["generated_by"]["job"] == "card" and card["generated_by"]["prompt"] == prompts.prompt_version("card")
    f = next(f for e in kb.store.all() for f in e.facts)
    assert f["extracted_by"]["prompt"] == __import__("intelkb.prompts", fromlist=["x"]).prompt_version("facts")
    assert prompts.version_number("facts-12") == 12 and prompts.version_number(None) is None
    # nothing is outdated right after a run
    assert all(r["selected"] == 0 for r in reprocess.run(kb, "all", dry_run=True) if r["job"] != "working")


def test_reprocess_cards_facts_review(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, '[review]\npreset = "balanced"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n')
    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)
    kb.reload()
    n_ai = sum(1 for e in kb.store.all() for f in e.facts if f["status"] == "ai_verified")
    assert n_ai >= 2
    # a newer facts prompt: both sources are outdated; the fake extractor finds the same facts -> no-op
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "facts",
                        f"facts-{prompts.version_number(prompts.PROMPT_VERSIONS['facts']) + 1}")
    sel = reprocess.run(kb, "facts", dry_run=True)[0]
    assert sel["selected"] == 2
    res = reprocess.run(kb, "facts")[0]
    assert res["done"] == 2 and res["unchanged"] == 2 and not res["changed"]
    assert reprocess.run(kb, "facts", dry_run=True)[0]["selected"] == 0          # stamps refreshed
    # by model, with a source filter
    sid = sorted(kb.registry.all_ids())[0]
    assert reprocess.run(kb, "cards", model="fake", source=sid, dry_run=True)[0]["selected"] == 1
    assert reprocess.run(kb, "cards", model="other-model", dry_run=True)[0]["selected"] == 0
    res = reprocess.run(kb, "cards", model="fake")[0]
    assert res["done"] == 2 and res["unchanged"] == 2
    # a newer review prompt; the new reviewer rejects -> facts keep ai_verified, get a note, go to a person
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "review", "review-2")
    monkeypatch.setattr(FakeLLM, "review_reply", {"decision": "reject", "confidence": 0.95, "reasons": ["no"]})
    res = reprocess.run(kb, "review", below=2)[0]
    assert res["selected"] == n_ai and len(res["to_person"]) == n_ai
    kb.reload()
    doubted = [f for e in kb.store.all() for f in e.facts if f.get("rereview")]
    assert len(doubted) == n_ai and all(f["status"] == "ai_verified" for f in doubted)
    branches = subprocess.run(["git", "ls-remote", "--heads", str(tmp_path / "remote.git")], capture_output=True,
                              text=True).stdout
    assert "facts/rereview-" in branches
    from intelkb import review
    pend = json.loads(review.pending_path(kb).read_text(encoding="utf-8"))
    assert all(f["id"] in pend for f in doubted)
    assert "] reprocess | review:" in (kb.repo_path / "log.md").read_text(encoding="utf-8")


def test_reprocess_review_confirms_and_wiki_pages(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, '[review]\npreset = "balanced"\naudit_rate = 0.0\naudit_min_per_week = 0\naudit_new_sources = false\naudit_borderline_margin = 0\n')
    (kb.repo_path / "wiki" / "_tree.yaml").write_text(
        "topics:\n  - id: systems\n    title: Systems\n    types: [System]\n", encoding="utf-8")
    kb.git.commit_all("tree")
    kb.git.push_main()
    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)
    kb.reload()
    assert (kb.repo_path / "wiki" / "systems.md").exists()
    # the reviewer still approves under the new prompt -> new stamp, no person needed
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "review", "review-2")
    res = reprocess.run(kb, "review", below=2)[0]
    assert res["done"] >= 2 and not res["to_person"]
    kb.reload()
    f = next(f for e in kb.store.all() for f in e.facts if f["status"] == "ai_verified")
    assert f["review"]["previous"]["prompt_version"] == "review-1" and f["review"]["prompt_version"] == "review-2"
    assert reprocess.run(kb, "review", below=2, dry_run=True)[0]["selected"] == 0
    # a newer wiki prompt: the topic page is regenerated through the normal wiki routing
    wiki_next = f"wiki-{prompts.version_number(prompts.prompt_version('wiki')) + 1}"
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "wiki", wiki_next)
    sel = reprocess.run(kb, "wiki", dry_run=True)[0]
    assert "systems" in " ".join(sel["items"])
    res = reprocess.run(kb, "wiki")[0]
    assert "systems" in res["changed"]
    kb.reload()
    from intelkb import mdstore
    meta = mdstore.read(kb.repo_path / "wiki" / "systems.md")[0]
    assert meta["generated_by"]["prompt"] == wiki_next and meta["facts_hash"] != "reprocess"


def test_reprocess_nightly_auto(tmp_path, monkeypatch):
    s, kb = make_env(tmp_path, monkeypatch, DOCS, '[reprocess]\nauto = true\nper_night = 1\njobs = ["cards"]\n')
    from intelkb.pipeline import nightly
    nightly(kb, ignore_window=True)
    kb.reload()
    monkeypatch.setitem(prompts.PROMPT_VERSIONS, "card",
                        f"card-{prompts.version_number(prompts.prompt_version('card')) + 1}")
    log = nightly(kb, ignore_window=True)
    assert log.reprocessed and log.reprocessed[0]["done"] == 1           # one per night
    assert reprocess.run(kb, "cards", dry_run=True)[0]["selected"] == 1

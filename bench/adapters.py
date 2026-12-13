"""Adapters: one per way of asking a system. Each turns a question into the common answer record.

  answers_file  a system's owner runs it however they like and hands back answers.jsonl (primary path)
  mcp           any MCP server (tool name + argument and result-field mapping)
  http          any HTTP JSON API (request template + result-field mapping)
  command       any command line (prints JSON to stdout)
  intelkb       our KB: its search (directly or over MCP) + the shared answer writer
  llm_only      baseline: the answer writer with no retrieval
  bm25_chunks   baseline: classic chunk RAG over the shared corpus text
  full_context  baseline: as much of the corpus as fits, pasted into the prompt
  imported_kb   an AI-built KB folder (intelkb import-kb): BM25 over its pages + the shared answer writer;
                citations mapped to the raw files each page links to
"""
from __future__ import annotations

import asyncio
import json
import os
import re
import shlex
import subprocess
import time
from pathlib import Path
from typing import Any

from . import questions as Q
from . import util
from .bm25 import ChunkIndex
from .llm import make_answerer


# ---------------------------------------------------------------- field mapping helpers

def get_path(obj: Any, path: str | None, default: Any = None) -> Any:
    """Tiny JSONPath: 'a.b[0].c', 'results[*].text' (returns a list), '' or '$' = obj itself."""
    if path in (None, "", "$"):
        return obj
    cur: list[Any] = [obj]
    for part in re.findall(r"[^.\[\]]+|\[\*\]|\[\d+\]", path.lstrip("$.")):
        nxt: list[Any] = []
        for c in cur:
            if part == "[*]":
                if isinstance(c, list):
                    nxt.extend(c)
            elif part.startswith("["):
                i = int(part[1:-1])
                if isinstance(c, list) and -len(c) <= i < len(c):
                    nxt.append(c[i])
            elif isinstance(c, dict) and part in c:
                nxt.append(c[part])
        cur = nxt
        if not cur:
            return default
    return cur if "[*]" in path else cur[0]


def _fill(template: Any, values: dict) -> Any:
    """Replace {question}, {question_id}, ${ENV} in strings anywhere inside a JSON template."""
    if isinstance(template, str):
        s = re.sub(r"\$\{(\w+)\}", lambda m: os.environ.get(m.group(1), ""), template)
        if s in ("{question}", "{question_id}"):
            return values[s[1:-1]]
        for k, v in values.items():
            s = s.replace("{" + k + "}", str(v))
        return s
    if isinstance(template, dict):
        return {k: _fill(v, values) for k, v in template.items()}
    if isinstance(template, list):
        return [_fill(v, values) for v in template]
    return template


def _parse_payload(payload: Any) -> Any:
    if isinstance(payload, str):
        try:
            return json.loads(payload)
        except ValueError:
            return {"answer": payload}
    return payload


def map_response(payload: Any, m: dict) -> dict:
    """Map a system's JSON reply to the common record using the adapter's `response` mapping."""
    payload = _parse_payload(payload)
    if isinstance(payload, str):
        payload = {"answer": payload}
    ans = get_path(payload, m.get("answer", "answer"), "")
    if isinstance(ans, (dict, list)):
        ans = json.dumps(ans, ensure_ascii=False)
    out = {"answer": str(ans or ""), "citations": [], "retrieved": []}
    cits = get_path(payload, m.get("citations", "citations"), []) or []
    for c in cits if isinstance(cits, list) else [cits]:
        if isinstance(c, str):
            out["citations"].append({"file": c})
        elif isinstance(c, dict):
            out["citations"].append({"file": get_path(c, m.get("citation_file", "file")),
                                     "quote": get_path(c, m.get("citation_quote", "quote")),
                                     "locator": get_path(c, m.get("citation_locator", "locator")),
                                     "url": get_path(c, m.get("citation_url", "url"))})
    ret = get_path(payload, m.get("retrieved", "retrieved"), []) or []
    for r in ret if isinstance(ret, list) else [ret]:
        if isinstance(r, str):
            out["retrieved"].append({"file": r})
        elif isinstance(r, dict):
            out["retrieved"].append({"file": get_path(r, m.get("retrieved_file", "file")),
                                     "text": get_path(r, m.get("retrieved_text", "text")),
                                     "score": get_path(r, m.get("retrieved_score", "score"))})
    for k in ("tokens", "cost", "model", "error"):
        v = get_path(payload, m.get(k, k)) if isinstance(payload, dict) else None
        if v not in (None, ""):
            out[k] = v
    return out


# ---------------------------------------------------------------- adapters

class Adapter:
    kind = "base"

    def __init__(self, name: str, options: dict, ctx: dict):
        self.name, self.options, self.ctx = name, options or {}, ctx

    def answer(self, q: dict) -> dict:
        raise NotImplementedError

    def run(self, q: dict) -> dict:
        t0 = time.perf_counter()
        try:
            rec = self.answer(q)
        except Exception as e:  # one failing question never stops a run
            rec = {"answer": "", "error": f"{type(e).__name__}: {e}"[:500]}
        rec["latency_s"] = round(time.perf_counter() - t0, 3)   # measured by bench, same way for every system
        rec["question_id"] = q["id"]
        return Q.normalize_answer(rec)


class AnswersFile(Adapter):
    kind = "answers_file"

    def __init__(self, name, options, ctx):
        super().__init__(name, options, ctx)
        p = Path(options["path"])
        if not p.is_absolute():
            p = Path(ctx.get("config_dir", ".")) / p
        self.rows = {str(r.get("question_id")): r for r in util.read_jsonl(p)}

    def run(self, q: dict) -> dict:
        r = self.rows.get(q["id"])
        if r is None:
            return Q.normalize_answer({"question_id": q["id"], "answer": "", "error": "no answer in file"})
        return Q.normalize_answer(r)


class Command(Adapter):
    kind = "command"

    def answer(self, q):
        quoted = subprocess.list2cmdline([q["question"]]) if os.name == "nt" else shlex.quote(q["question"])
        cmd = self.options["cmd"].replace("{question}", quoted).replace("{question_id}", q["id"])
        env = {**os.environ, "BENCH_QUESTION": q["question"], "BENCH_QUESTION_ID": q["id"], "PYTHONUTF8": "1",
               "PYTHONIOENCODING": "utf-8"}
        p = subprocess.Popen(cmd, shell=True, stdin=subprocess.PIPE, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                             text=True, encoding="utf-8", errors="replace", env=env, cwd=self.options.get("cwd"))
        mon = self.ctx.get("monitor")
        if mon is not None:
            mon.add(p)
        try:
            stdout, stderr = p.communicate(json.dumps({"question_id": q["id"], "question": q["question"]},
                                                      ensure_ascii=False),
                                           timeout=float(self.options.get("timeout_s", 300)))
        except subprocess.TimeoutExpired:
            p.kill()
            p.communicate()
            raise RuntimeError(f"timed out after {self.options.get('timeout_s', 300)} s")
        if p.returncode != 0:
            raise RuntimeError(f"exit {p.returncode}: {stderr.strip()[-300:]}")
        out = stdout.strip()
        i = out.find("{")
        payload = json.loads(out[i:]) if i != -1 else {"answer": out}
        return map_response(payload, self.options.get("response", {}))


class Http(Adapter):
    kind = "http"

    def answer(self, q):
        import httpx
        values = {"question": q["question"], "question_id": q["id"]}
        body = _fill(self.options.get("body", {"question": "{question}"}), values)
        headers = _fill(self.options.get("headers", {}), values)
        r = httpx.request(self.options.get("method", "POST"), _fill(self.options["url"], values),
                          json=body if self.options.get("method", "POST").upper() != "GET" else None,
                          params=body if self.options.get("method", "POST").upper() == "GET" else None,
                          headers=headers, timeout=float(self.options.get("timeout_s", 300)))
        r.raise_for_status()
        return map_response(r.json(), self.options.get("response", {}))


async def mcp_call(url: str, tool: str, args: dict, headers: dict | None = None, sse: bool = False) -> Any:
    """Call one MCP tool; returns structured content, parsed JSON text, or plain text. mcp 1.x and 2.x."""
    from mcp import ClientSession
    if sse:
        from mcp.client.sse import sse_client
        cm = sse_client(url, headers=headers or None)
    else:
        try:
            from mcp.client.streamable_http import streamable_http_client
            from mcp.shared._httpx_utils import create_mcp_http_client
            cm = streamable_http_client(url, http_client=create_mcp_http_client(headers=headers or None))
        except ImportError:
            from mcp.client.streamable_http import streamablehttp_client
            cm = streamablehttp_client(url, headers=headers or None)
    async with cm as streams:
        async with ClientSession(streams[0], streams[1]) as s:
            await s.initialize()
            res = await s.call_tool(tool, args)
    sc = getattr(res, "structured_content", None) or getattr(res, "structuredContent", None)
    if sc:
        return sc.get("result", sc) if isinstance(sc, dict) and set(sc) == {"result"} else sc
    texts = [getattr(c, "text", "") for c in getattr(res, "content", []) if getattr(c, "text", None) is not None]
    joined = "\n".join(texts)
    try:
        return json.loads(joined)
    except ValueError:
        return joined


class Mcp(Adapter):
    kind = "mcp"

    def answer(self, q):
        values = {"question": q["question"], "question_id": q["id"]}
        args = _fill(self.options.get("args", {"question": "{question}"}), values)
        headers = _fill(self.options.get("headers", {}), values)
        payload = asyncio.run(mcp_call(self.options["url"], self.options["tool"], args, headers,
                                       bool(self.options.get("sse"))))
        return map_response(payload, self.options.get("response", {}))


class LlmOnly(Adapter):
    kind = "llm_only"

    def answer(self, q):
        return make_answerer(self.ctx.get("llm")).answer(q["question"], [])


class Bm25Chunks(Adapter):
    kind = "bm25_chunks"
    _index_cache: dict = {}

    def answer(self, q):
        corpus = self.ctx["corpus"]
        key = (corpus.hash, int(self.options.get("chunk_chars", 1500)), int(self.options.get("overlap", 200)))
        if key not in Bm25Chunks._index_cache:
            Bm25Chunks._index_cache[key] = ChunkIndex(corpus, key[1], key[2])
        hits = Bm25Chunks._index_cache[key].search(q["question"], int(self.options.get("top_k", 8)))
        rec = make_answerer(self.ctx.get("llm")).answer(q["question"], hits)
        rec["retrieved"] = [{"file": h["file"], "score": h["score"]} for h in hits]
        return rec


class FullContext(Adapter):
    kind = "full_context"

    def answer(self, q):
        corpus, budget = self.ctx["corpus"], int(self.options.get("max_chars", 100000))
        ctxs, used = [], 0
        for p in corpus.paths:
            t = corpus.text(p)
            if used >= budget:
                break
            t = t[: budget - used]
            used += len(t)
            ctxs.append({"file": p, "text": t})
        cfg = dict(self.ctx.get("llm") or {})
        cfg["max_context_chars"] = budget
        rec = make_answerer(cfg).answer(q["question"], ctxs)
        rec["extra"] = {"files_in_context": len(ctxs), "truncated": used >= budget}
        return rec


class IntelKB(Adapter):
    """Our KB: retrieval by intelkb search, answer by the shared answer writer, citations mapped back
    to corpus files through each passage's original file. mode: direct (import intelkb) | mcp."""

    kind = "intelkb"

    def __init__(self, name, options, ctx):
        super().__init__(name, options, ctx)
        self._kb = None

    def _direct_kb(self):
        if self._kb is None:
            from intelkb import config
            from intelkb.kb import KB, Shared
            s = config.load(self.options.get("settings"))
            self._kb = KB(self.options.get("kb") or s.kb_names()[0], Shared(s)).ensure()
        return self._kb

    def _search(self, query: str, k: int) -> dict:
        if self.options.get("mode", "direct") == "mcp":
            args = {"query": query, "top_k": k}
            if self.options.get("kb"):
                args["kb"] = self.options["kb"]
            return asyncio.run(mcp_call(self.options["url"], "search", args))
        kb = self._direct_kb()
        try:
            searcher = kb.searcher(log_gaps=False)
        except TypeError:
            searcher = kb.searcher()
        return searcher.search(query, k, include_external=False)

    def _describe(self, key: str) -> dict:
        if self.options.get("mode", "direct") == "mcp":
            args = {"cite_key": key, "context": 0}
            if self.options.get("kb"):
                args["kb"] = self.options["kb"]
            d = asyncio.run(mcp_call(self.options["url"], "read_source", args))
            return d if isinstance(d, dict) else {}
        return self._direct_kb().citer.describe(key)

    def answer(self, q):
        corpus = self.ctx["corpus"]
        res = self._search(q["question"], int(self.options.get("top_k", 10)))
        results = (res or {}).get("results", []) if isinstance(res, dict) else []
        contexts, retrieved, file_of = [], [], {}
        for h in results:
            keys = [c["key"] for c in h.get("cites") or [] if isinstance(c, dict) and c.get("key")]
            if h.get("layer") == "document" and h.get("id") and not keys:
                keys = [h["id"]]
            files = []
            for key in keys[:3]:
                if key not in file_of:
                    try:
                        d = self._describe(key)
                        file_of[key] = corpus.resolve(d.get("original_url") or d.get("original_path")
                                                      or d.get("title"))
                    except Exception:
                        file_of[key] = None
                if file_of[key]:
                    files.append(file_of[key])
            f = files[0] if files else None
            label = f"{h.get('layer')} {h.get('status') or ''} {h.get('id')}".strip()
            contexts.append({"file": f, "text": h.get("text") or "", "label": label, "locator": h.get("id")})
            retrieved.append({"file": f, "score": h.get("score"), "layer": h.get("layer"),
                              "text": (h.get("text") or "") if h.get("layer") == "fact" else None})
        rec = make_answerer(self.ctx.get("llm")).answer(q["question"], contexts)
        rec["retrieved"] = retrieved
        return rec


class ImportedKB(Adapter):
    """An AI-built KB folder as one of the compared systems: a simple retrieval baseline over its own pages
    (BM25 over page chunks, same answer writer as the other baselines). Each hit is cited as the raw corpus
    file the page links to (front matter, markdown, [[wiki]] or path references, resolved with the corpus);
    a page that links to no corpus file is cited by its own path, which grounds as unresolved. For answers
    an agent wrote by reading the folder, use adapter answers_file instead.
    options: folder (required), top_k, chunk_chars, overlap, include, exclude, front_matter, link_patterns."""

    kind = "imported_kb"
    _cache: dict = {}

    def _index(self):
        from intelkb import importkb
        folder = Path(self.options["folder"])
        if not folder.is_absolute():
            folder = Path(self.ctx.get("config_dir", ".")) / folder
        key = (str(folder.resolve()), int(self.options.get("chunk_chars", 1500)), int(self.options.get("overlap", 200)))
        if key in ImportedKB._cache:
            return ImportedKB._cache[key]
        o = importkb.opts(None, {k: self.options[k] for k in ("include", "exclude", "front_matter", "link_patterns")
                                 if self.options.get(k)})
        pages, _skipped = importkb.scan_folder(folder, o)
        corpus = self.ctx.get("corpus")
        from .bm25 import BM25, chunk
        chunks = []
        for pg in pages:
            files = []
            for r in pg.refs:
                if r.internal or corpus is None:
                    continue
                f = corpus.resolve(r.target) or corpus.resolve(str((pg.path.parent / r.target).resolve())
                                                              if not re.match(r"^\w+://", r.target) else None)
                if f and f not in files:
                    files.append(f)
            for off, text in chunk(f"{pg.title}\n\n{pg.text}", key[1], key[2]):
                chunks.append({"file": files[0] if files else None, "files": files, "page": pg.rel,
                               "text": text, "locator": f"{pg.rel} chars {off}-{off + len(text)}"})
        idx = {"chunks": chunks, "bm25": BM25([util.tokens(c["text"]) for c in chunks]), "pages": len(pages)}
        ImportedKB._cache[key] = idx
        return idx

    def answer(self, q):
        idx = self._index()
        sc = idx["bm25"].scores(util.tokens(q["question"]))
        order = [i for i in sorted(range(len(sc)), key=lambda i: -sc[i])[: int(self.options.get("top_k", 8))] if sc[i] > 0]
        hits = [idx["chunks"][i] for i in order]
        contexts = [{"file": h["file"] or h["page"], "text": h["text"], "locator": h["locator"],
                     "label": f"imported page {h['page']}"} for h in hits]
        rec = make_answerer(self.ctx.get("llm")).answer(q["question"], contexts)
        rec["retrieved"] = [{"file": f, "score": round(sc[i], 4)} for i, h in zip(order, hits)
                            for f in (h["files"] or [h["page"]])]
        rec["extra"] = {"pages": idx["pages"], "hits_with_raw_file": sum(1 for h in hits if h["files"])}
        return rec


ADAPTERS = {c.kind: c for c in (AnswersFile, Command, Http, Mcp, LlmOnly, Bm25Chunks, FullContext, IntelKB,
                                ImportedKB)}


def make(system: dict, ctx: dict) -> Adapter:
    kind = system.get("adapter", "answers_file")
    if kind not in ADAPTERS:
        raise ValueError(f"unknown adapter '{kind}' (use one of {', '.join(ADAPTERS)})")
    return ADAPTERS[kind](system["name"], system.get("options") or {}, ctx)

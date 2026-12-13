"""MCP server: one HTTP endpoint for all KBs and all agents.

Reads run in parallel; the only write is propose_change, which goes to a Git branch + merge request.
"""
from __future__ import annotations

import functools
import inspect
import threading
from typing import Literal, Optional

from . import agent_access as _aa
from . import curator, mdstore, originals, proposals, synthesis, tradecraft, wiki
from .locks import LockBusy, kb_write_lock
from .answers import verify_answer as _verify
from .config import Settings
from .kb import KB, open_all

try:  # mcp >= 2
    from mcp.server.mcpserver import MCPServer as _Server
    from mcp.server.mcpserver.exceptions import ToolError
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import FastMCP as _Server
    from mcp.server.fastmcp.exceptions import ToolError
try:
    from mcp.types import ToolAnnotations
    READ = {"annotations": ToolAnnotations(readOnlyHint=True)}
    WRITE = {"annotations": ToolAnnotations(readOnlyHint=False, destructiveHint=False)}
except Exception:  # noqa: BLE001  older SDK without annotations
    READ = WRITE = {}
try:  # Context injection: the request's headers carry the token scope (auth.py, research J5)
    from mcp.server.mcpserver.context import Context
except ImportError:  # mcp 1.x
    from mcp.server.fastmcp import Context

# ---- enums shown to agents in the tool schemas (research G3) ----
Layer = Literal["wiki", "concept", "finding", "verified", "candidate", "card", "document", "working", "imported"]
FactStatus = Literal["verified", "single_source", "ai_verified", "disputed", "superseded", "retired",
                     "needs_recheck"]
PageKind = Literal["concept_page", "comparison", "finding"]
BrowseKind = Literal["topics", "pages", "concepts", "comparisons", "findings", "kbs"]
Format = Literal["concise", "detailed"]


# ---- result size (Claude Code saves results over 50,000 characters to a file; aim well below) ----
def _size(obj) -> int:
    """Characters of obj as the MCP server sends it: JSON with indent 2, non-ASCII kept (FastMCP
    _convert_to_content; a list is one text block per item). Measured the same way, so the caps hold
    for what the agent receives, not for a compact form."""
    import json as _json
    if isinstance(obj, list):
        return sum(len(_json.dumps(x, ensure_ascii=False, indent=2, default=str)) for x in obj)
    return len(_json.dumps(obj, ensure_ascii=False, indent=2, default=str))


_PROOF_KEEP = ("ok", "key", "passage_sha256", "snapshot_version", "outdated", "quote_verified", "problem")


def _fit_hits(res: dict, max_chars: int, hint: str, cursor: int | None = None) -> dict:
    """Make a search result fit max_chars after everything was added (proofs, explain, translations):
    shorten hit texts, then shorten proofs to their key fields, then shorten the explain block, then
    drop hits from the tail (next_cursor then points at the first hit left out, when cursor is given).
    Sets truncated=true and a hint when anything was cut."""
    if _size(res) <= max_chars:
        return res
    res["truncated"] = True                          # set first: they count toward the size too
    res["hint"] = hint
    hits = res.get("results") or []

    def texts(n):
        for h in hits:
            if "text" in h:
                h["text"] = str(h.get("text") or "")[:n]

    def proofs():
        for h in hits:
            p = h.get("proof")
            if p:
                first = p[0] if isinstance(p, list) else p
                h["proof"] = {k: first.get(k) for k in _PROOF_KEEP if k in first} if isinstance(first, dict) else first

    def explain():
        if "explain" in res:
            res["explain"] = {"cut": "explain left out to fit the size limit; ask for fewer hits"}

    for step in (lambda: texts(400), proofs, explain, lambda: texts(150)):
        step()
        if _size(res) <= max_chars:
            break
    while _size(res) > max_chars and len(hits) > 1:
        hits.pop()
        if cursor is not None:
            res["next_cursor"] = cursor + len(hits)
    if _size(res) > max_chars:                       # one hit still too big: keep only its short fields
        for h in hits:
            for k in list(h):
                if isinstance(h[k], (list, dict)) and k not in ("proof", "cites"):
                    h.pop(k)
    return res


def _page_list(items: list, cursor: int, limit: int, max_chars: int, hint: str) -> tuple[list, dict | None]:
    """One page of a list: at most `limit` items and `max_chars`; returns (items, more-info or None)."""
    start = max(0, int(cursor or 0))
    out, used = [], 0
    for x in items[start:start + max(1, int(limit))]:
        n = _size(x)
        if out and used + n > max_chars:
            break
        out.append(x)
        used += n
    end = start + len(out)
    if end < len(items):
        return out, {"truncated": True, "next_cursor": end, "total": len(items), "hint": hint}
    return out, None


def _cut_text(text: str, max_chars: int, hint: str) -> tuple[str, dict | None]:
    if len(text) <= max_chars:
        return text, None
    cut = text[:max_chars]
    cut = cut[: cut.rfind("\n") if cut.rfind("\n") > max_chars * 0.6 else max_chars]
    return cut, {"truncated": True, "chars_total": len(text), "hint": hint}


def _sections(body: str) -> list[str]:
    import re as _re
    return [m.group(1).strip() for m in _re.finditer(r"^#{1,3}\s+(.+)$", body, _re.M)]


def _section(body: str, name: str) -> str | None:
    """The text under a heading (up to the next heading of the same or higher level)."""
    import re as _re
    lines, out, level = body.splitlines(), None, 0
    for line in lines:
        m = _re.match(r"^(#{1,6})\s+(.+)$", line)
        if m and out is not None and len(m.group(1)) <= level:
            break
        if m and out is None and m.group(2).strip().lower() == name.strip().lower():
            out, level = [line], len(m.group(1))
            continue
        if out is not None:
            out.append(line)
    if out is None:
        return None
    notes = [l for l in lines if l.startswith("[^")]           # keep the notes the section refers to
    return "\n".join(out + ([""] + notes if notes else []))
# ------------------------------------------------------------------------------------------------

INSTRUCTIONS = """Knowledge base of approved facts, wiki pages and source documents (Hebrew, English and
other languages). Use it for any question about the material this KB covers. Rules:
1. Facts: verified / single_source = approved by a person; ai_verified = approved by the AI
   reviewer (say 'AI-checked'); disputed / needs_recheck = give both sides; superseded = history
   only, never state as current. candidate, card, working and external results are UNVERIFIED;
   a finding with status stale cites facts that changed since: re-check them.
2. Quote only text that `cite` accepted (it checks the words exist verbatim and gives the key).
   Never quote text labelled 'model description'.
3. End each factual sentence or clause with its ids: [f-xxxxxxxx] for facts, [doc-…@vN#anchor] for
   passages, [page:wiki/<id>] for one of our pages. Put quotes in double quotes before their key.
4. Run verify_answer on every answer, fix all problems, then deliver its answer_with_notes (numbered
   notes in the organisation's citation format) plus the evidence_table.
5. Add or correct knowledge only with propose_change (verbatim quote); never call it verified.
   A fact you believe is wrong: report_wrong_fact (a person checks it).
   Save good reusable answers with propose_finding (must pass verify_answer).
Workflow (scale effort: 3-10 calls for a simple fact; broad first, then narrow): get_schema once
(the KB's rulebook) -> topic_tree / list_pages / get_topic -> search (then narrow with layers=:
wiki, concept, finding, verified, candidate, card, document, working, imported) -> get_entity / find_facts /
explain_fact -> read_source -> cite(quote) -> verify_answer. "No fact found" is not "not true".
response_format='concise' (ids, titles, status, 300-character snippets) is the cheap first look;
'detailed' the full result. Lists page with cursor / next_cursor; large results are cut and say
how to narrow them. Every result names its kb. Hits and passages carry a `proof` (passage and
snapshot hashes, original file sha256, provenance file); search(explain=true) shows the ranking.
search(deep=true) re-ranks the top results for hard questions (when the server allows it);
low_relevance=true means nothing clearly answers: say so. Document hits carry page numbers.
Pages may exist in Hebrew and English: get_topic(..., lang='en').
export_docx writes a page or an answer as a Word file with real footnotes or endnotes."""


def build(settings: Settings) -> _Server:
    shared, kbs = open_all(settings)
    write_lock = threading.Lock()
    names_mode = _aa.tool_names_mode(settings)     # [server] tool_names (G2): texts name the tools that exist
    srv = _Server("intel-kb", instructions=_aa.rename_text(INSTRUCTIONS, names_mode))
    try:                                   # start-up report of the search lanes (J7); stderr: stdio safe
        import sys as _sys

        from .search import lane_report
        for ok_, what, detail in lane_report(settings, list(kbs.values())):
            tag = "OK  " if ok_ else ("off " if ok_ is None else "FAIL")
            print(f"[search] {tag} {what}: {detail}", file=_sys.stderr, flush=True)
    except Exception as e:                 # noqa: BLE001  a report must never stop the server
        print(f"[search] lane report failed: {e}", file=__import__("sys").stderr)

    # ---- Langfuse: each MCP tool call becomes a trace ([langfuse] trace_mcp_tools; tracing.py) ----
    from . import tracing as _tr
    _tr.configure(settings)
    if _tr.TRACER.enabled and _tr.TRACER.trace_mcp_tools:
        _orig_tool = srv.tool
        srv.tool = lambda *a, **k: (lambda fn: _orig_tool(*a, **k)(_tr.TRACER.wrap_tool(fn)))
    # -----------------------------------------------------------------------------------------------
    # ---- governance: scopes, rate limits, audit log, permission labels (guard.py; research I1, I4) ----
    from . import guard as _guard
    _tool_before_guard = srv.tool
    srv.tool = lambda *a, **k: (lambda fn: _tool_before_guard(*a, **k)(_guard.wrap(fn, settings, kbs, ToolError)))
    # -----------------------------------------------------------------------------------------------

    marks: dict[str, float] = {}
    MAX = int(settings.get("server.max_result_chars", 30000))        # well under Claude Code's 50,000

    # ---- usage tracking (review queue sorted by use; see usage.py) -----------------------
    def _used(k: KB, ids) -> None:
        """Count fact ids agents touched. Never fails a tool call."""
        try:
            from . import usage
            usage.record(k, list(ids))
        except Exception:
            pass
    # --------------------------------------------------------------------------------------

    def K(kb: str | None) -> KB:
        name = kb or settings.kb_names()[0]
        if name not in kbs:
            raise ToolError(_aa.did_you_mean("kb", name, kbs, f"Available: {', '.join(kbs)}. Call list_kbs, "
                                             "or leave kb out for the first."))
        k = kbs[name]
        m = k.git.head_marker()           # the nightly job or a poll changed the checkout -> reload
        if marks.get(name) != m:
            k.reload()
            marks[name] = m
        from .migrations import check as format_check   # data newer than this code -> refuse (DATA_FORMAT.md)
        format_check(k, "read")
        k.activate_schema()               # this KB's SCHEMA.md in any AI prompt of this call (schema.py)
        return k

    # ---- every tool goes through `tool()`: kb echoed in each result (G3), pointer-only scope (J5:
    # ids / locators / hashes / scores, no text, no writes), tool names per [server] tool_names (G2).
    scope_default = _aa.default_scope(settings)

    def _wrap(fn, read: bool, echo: bool, shown: str):
        sig = inspect.signature(fn, eval_str=True)
        params = [*sig.parameters.values(),
                  inspect.Parameter("ctx", inspect.Parameter.KEYWORD_ONLY, default=None,
                                    annotation=Optional[Context])]

        @functools.wraps(fn)
        def w(*a, ctx=None, **kw):
            scope = _aa.request_scope(ctx, scope_default)
            if scope == "pointers" and not read:
                raise ToolError(f"{shown} is not available at the pointer-only access level (ids and "
                                "locators only, no writes). Ask the KB admin for a full token.")
            try:
                out = fn(*a, **kw)
            except ToolError as e:
                raise ToolError(_aa.rename_text(str(e), names_mode)) from None
            out = _aa.rename_fields(out, names_mode)
            if echo:
                out = _aa.echo_kb(out, kw.get("kb") or settings.kb_names()[0])
            if scope == "pointers":
                out = _aa.pointers_only(out)
                if isinstance(out, dict):
                    out["scope"] = "pointers"
            return out
        w.__name__ = shown
        w.__signature__ = sig.replace(parameters=params)
        w.__annotations__ = {**{p.name: p.annotation for p in sig.parameters.values()},
                             "ctx": Optional[Context], "return": sig.return_annotation}
        w.__dict__.pop("__wrapped__", None)
        return w

    def tool(read: bool = True, echo: bool = True, alias: str | None = None, only: str | None = None):
        """Register a tool. alias: its new name (G2), registered in tool_names = new / both, the
        classic name in classic / both. only='classic' / 'new': registered in that mode (and both)."""
        def deco(fn):
            names = []
            if only is None and alias is None:
                names.append(fn.__name__)
            else:
                if names_mode in ("classic", "both") and only != "new":
                    names.append(fn.__name__)
                if names_mode in ("new", "both") and (alias or only == "new"):
                    names.append(alias or fn.__name__)
            desc = _aa.rename_text(inspect.cleandoc(fn.__doc__ or ""), names_mode)
            for n in names:
                srv.tool(name=n, description=desc, **(READ if read else WRITE))(_wrap(fn, read, echo, n))
            return fn
        return deco

    default_format = str(settings.get("server.response_format", "detailed") or "detailed")
    if default_format not in ("concise", "detailed"):
        raise ValueError(_aa.did_you_mean("[server] response_format", default_format, ("concise", "detailed")))

    def _fmt(response_format) -> str:
        return response_format or default_format

    @tool(echo=False, only="classic")
    def list_kbs() -> list[dict]:
        """List the knowledge bases this server hosts (name, entities, sources, topics).
        Not for pages inside a KB: use topic_tree or list_pages."""
        return _kbs_rows()

    @tool(only="new")
    def browse(kind: BrowseKind = "topics", kb: str | None = None, cursor: int = 0,
               response_format: Format | None = None) -> dict:
        """List what a KB holds, one kind at a time: 'topics' (the topic tree with each page's status),
        'pages' (concept, comparison and finding pages), 'concepts', 'comparisons', 'findings', or
        'kbs' (the knowledge bases on this server). Read a page with read_page(id).
        Example: browse(kind='findings'). Long lists page: cursor=next_cursor.
        Not for searching by meaning or words: use search."""
        if kind == "kbs":
            rows = _kbs_rows()
        elif kind == "topics":
            k = K(kb)
            rows = [{"id": t["id"], "title": t["title"], "parent": t.get("parent"),
                     "page": wiki.page_status(k.repo_path, k.store, t)} for t in wiki.load_tree(k.repo_path)]
        else:
            pk = {"pages": None, "concepts": "concept_page", "comparisons": "comparison", "findings": "finding"}[kind]
            rows = synthesis.list_pages(K(kb).repo_path, pk)
        if _fmt(response_format) == "concise":
            rows = [{x: r.get(x) for x in ("id", "name", "title", "kind", "status", "parent") if r.get(x) is not None}
                    for r in rows]
        page, more = _page_list(rows, cursor, 300, MAX - 1000, "Call browse again with cursor=next_cursor.")
        out = {"kind": kind, "items": page, "count": len(page)}
        if kind == "kbs":
            out["kb"] = None
        out.update(more or {})
        return out

    def _kbs_rows() -> list[dict]:
        out = []
        for n, k in kbs.items():
            out.append({"name": n, "entities": len(k.store.all()), "sources": len(k.registry.all_ids()),
                        "topics": len(wiki.load_tree(k.repo_path))})
        return out

    @tool()
    def search(query: str, kb: str | None = None, top_k: int = 10, layers: list[Layer] | None = None,
               include_external: bool = True, cursor: int = 0, deep: bool = False, explain: bool = False,
               response_format: Format | None = None, include_history: bool = False) -> dict:
        """Find knowledge by meaning and words: fused search (BM25 + names + vectors + Confluence RAG, RRF)
        across all KB layers. Start broad, then narrow with layers=.
        Example: search(query='payment limits for exporters', layers=['verified','wiki'], response_format='concise').
        layers: wiki, concept, finding, verified (approved facts), candidate, card, working, imported (unverified AI
        output; imported = pages of an AI-built KB), document (source passages). top_k 1-20 per page; cursor=next_cursor for the next page
        (at most 50 hits in all). explain=true adds lanes run, weights, counts per stage, timings and query
        expansions. deep=true re-ranks the top results with a cross-encoder for hard questions (slower, a
        few seconds; works when the server allows it, else a warning says so); with it, low_relevance=true
        means nothing clearly answers the question. Document hits carry page numbers. Superseded (outdated) facts are left out and listed in superseded_hidden;
        include_history=true adds up to 5 of them after every current hit (on the last page).
        Hits with passages carry `proof` (hashes and provenance). Returns citation keys and links.
        Not for reading a passage in full: use read_source(key)."""
        k = K(kb)
        from .index import IndexDamaged
        top_k = max(1, min(int(top_k or 10), 20))
        cursor = max(0, int(cursor or 0))
        want = min(cursor + top_k, 50)
        if cursor >= want:
            raise ToolError("cursor past the last page (search returns at most 50 hits); narrow the query or use layers=.")
        try:
            res = k.searcher(log_gaps=cursor == 0).search(query, want, layers, include_external, deep=bool(deep),
                                                          explain=bool(explain),
                                                          include_history=bool(include_history),
                                                          pool=150)   # same ranking on every page (50 x 3)
        except IndexDamaged as e:            # one clear line for the agent, not a stack trace
            raise ToolError(f"{e}. Meanwhile use get_entity, find_facts and read_source.") from e
        allhits = res.get("results", [])
        history = [h for h in allhits if h.get("status") == "superseded"] if include_history else []
        hits = [h for h in allhits if h.get("status") != "superseded"] if include_history else allhits
        res["results"] = hits[cursor:want]
        if len(hits) >= want and want < 50:
            res.update({"next_cursor": want, "hint": "More hits: call search again with cursor=next_cursor."})
        elif history:                        # last page: outdated facts after every current hit
            res["results"] += history
        if k.s.get("search.proofs", True):
            from . import proofs
            proofs.attach(k, res["results"])
        _used(k, [r.get("id") for r in res.get("results", [])[:5] if r.get("layer") == "verified"])
        hint = ("Hit texts shortened or later hits left out to fit the size limit: read_source(cite_key) or "
                "get_topic(id) for the full text; use layers=, top_k=, response_format='concise' or a narrower query.")
        if _fmt(response_format) == "concise":
            return _fit_hits(_aa.concise_search(res), MAX, hint, cursor)
        return _fit_hits(res, MAX, hint, cursor)          # after proofs, explain and translations were added

    @tool()
    def get_entity(entity_id_or_name: str, kb: str | None = None, include_history: bool = False,
                   fact_cursor: int = 0, property: str | None = None,
                   response_format: Format | None = None, as_of: str | None = None,
                   known_at: str | None = None) -> dict:
        """An entity's facts (with status and evidence), aliases and graph neighbours, by id or name.
        Example: get_entity('Acme Ltd', property='headquarters', response_format='concise').
        property= keeps only facts of that property. Superseded facts (older values replaced by newer
        sources) are left out unless include_history.
        as_of=YYYY[-MM[-DD]]: what was true in the world on that date (history included);
        known_at=date: what the KB held as current on that date. Preferred-rank facts come first.
        Many facts come in pages: fact_cursor=next_cursor.
        Unknown names get did-you-mean suggestions; for free text use search.
        A name that several entities share (two people called Mohammed Ali) returns all of them
        with what tells them apart (found: false, matches); call again with one id."""
        k = K(kb)
        many = k.store.find_all(entity_id_or_name)
        if len(many) > 1:
            return {"found": False, "ambiguous": True, "name": entity_id_or_name,
                    "matches": [{"id": x.id, "type": x.type, "name": x.name, "qualifier": k.store.qualifier(x),
                                 "aliases": x.aliases[:10], "facts": len(x.live_facts())} for x in many],
                    "hint": f"{len(many)} entities share the name '{entity_id_or_name}'. Did you mean: "
                            + "; ".join(f"{x.id} ({k.store.qualifier(x) or 'no description'})" for x in many)
                            + "? Call get_entity again with one id."}
        e = k.store.find(entity_id_or_name)
        if e is None:
            res = k.store.resolve(entity_id_or_name, None)
            e = k.store.get(res["match"]) if res["match"] else None
            if e is None:
                sim = [str(x.get("id") if isinstance(x, dict) else x) for x in res.get("ambiguous") or []][:5]
                if not sim:
                    import difflib
                    names = {x.name: x.id for x in k.store.all()}
                    sim = [names[n] for n in difflib.get_close_matches(entity_id_or_name, list(names), n=5, cutoff=0.6)]
                raise ToolError(f"Unknown entity '{entity_id_or_name}'." + (f" Did you mean: {', '.join(sim)}?" if sim else "")
                                + f" Or call search(query='{entity_id_or_name}').")
        hidden = {"retired"} if (include_history or as_of or known_at) else {"retired", "superseded"}
        fs = [f for f in e.facts if f.get("status") not in hidden
              and (include_history or as_of or known_at or f.get("rank") != "deprecated")]
        fs = _time(fs, as_of, known_at, k)
        if property:
            props = sorted({f.get("property") for f in fs})
            fs = [f for f in fs if f.get("property") == property]
            if not fs:
                raise ToolError(_aa.did_you_mean(f"property for {e.id}", property, props,
                                                 f"Properties: {', '.join(map(str, props[:30]))}."))
        concise = _fmt(response_format) == "concise"
        if concise:
            fs = [_aa.concise_fact(f) for f in fs]
        page, more = _page_list(fs, fact_cursor, 100 if concise else 60, MAX - 4000,
                                "More facts: call get_entity again with fact_cursor=next_cursor, or property=.")
        _used(k, [f["id"] for f in page])
        out = {"found": True, "id": e.id, "type": e.type, "name": e.name, "aliases": e.aliases,
               "facts": page, "neighbours": k.store.neighbours(e.id)[: 10 if concise else 40]}
        if concise:
            out["response_format"] = "concise"
            out["more"] = "Evidence for a fact: explain_fact(fact_id); full output: response_format='detailed'."
        if more:
            out.update(more)
        return out

    @tool()
    def find_facts(entity: str | None = None, property: str | None = None, value: str | None = None,
                   status: FactStatus | None = None, kb: str | None = None, limit: int = 20,
                   include_history: bool = False, cursor: int = 0,
                   response_format: Format | None = None, as_of: str | None = None,
                   known_at: str | None = None) -> list[dict]:
        """Filter verified-layer facts by entity id/name, property, value and status (approved facts only;
        for free text use search). Example: find_facts(property='owner', status='disputed').
        Superseded facts are left out unless include_history (or status='superseded').
        as_of=YYYY[-MM[-DD]]: what was true in the world on that date; known_at=date: what the KB
        held as current on that date.
        At most `limit` (default 20) per call; when more exist the last item is
        {truncated, next_cursor, hint}: call again with cursor=next_cursor."""
        k = K(kb)
        if entity:
            entity = k.store.redirect(entity)          # an id that was merged into another entity
        out = []
        limit = max(1, min(int(limit or 20), 100))
        need = int(cursor or 0) + limit + 1
        # several entities match the name (same-name people): every match is listed, each with what
        # tells it apart (entity_qualifier), never silently one
        quals: dict[str, str] = {}
        if entity:
            hits = [e for e in k.store.all() if entity == e.id
                    or mdstore.fold(entity) in mdstore.fold(" ".join([e.name, *e.aliases]))]
            if len({(e.type, mdstore.fold(e.name)) for e in hits}) < len(hits):
                quals = {e.id: k.store.qualifier(e) or "no description" for e in hits}
        for e in k.store.all():
            if entity and entity not in (e.id,) and mdstore.fold(entity) not in mdstore.fold(" ".join([e.name, *e.aliases])):
                continue
            for f in e.facts:
                if property and f["property"] != property:
                    continue
                if value and mdstore.fold(value) not in mdstore.fold(str(f.get("value"))):
                    continue
                if status and f.get("status") != status:
                    continue
                if not status and f.get("status") == "retired":
                    continue
                if not status and not (include_history or as_of or known_at) and f.get("status") == "superseded":
                    continue
                if not (status or include_history) and f.get("rank") == "deprecated":
                    continue                     # Wikidata-style rank: kept, but not shown as current
                if (as_of or known_at) and not _time([f], as_of, known_at, k):
                    continue
                out.append({"entity": e.id, "entity_name": e.name,
                            **({"entity_qualifier": quals[e.id]} if quals.get(e.id) else {}),
                            **{x: f.get(x) for x in
                            ("id", "property", "value", "status", "verified_by", "valid_from", "valid_until",
                             "superseded_by")}, **{x: f[x] for x in ("rank", "review_by") if f.get(x)}})
                if len(out) >= need:
                    break
            if len(out) >= need:
                break
        if _fmt(response_format) == "concise":
            out = [{"entity": o["entity"], **({"entity_qualifier": o["entity_qualifier"]}
                                              if o.get("entity_qualifier") else {}), **_aa.concise_fact(o)}
                   for o in out]
        page, more = _page_list(out, cursor, limit, MAX - 1000,
                                "Narrow with entity=, property=, value= or status=, or call again with cursor=next_cursor.")
        _used(k, [o["id"] for o in page])
        if more:
            more["total"] = f"more than {len(out) - 1}" if len(out) >= need else len(out)
            page.append(more)
        return page

    @tool()
    def explain_fact(fact_id: str, kb: str | None = None) -> dict:
        """The evidence behind a fact: verbatim quotes, sources with locations and links, approver."""
        k = K(kb)
        hit = k.store.find_fact(fact_id)
        if not hit:
            raise ToolError(f"No fact '{fact_id}'. Fact ids look like f-1a2b3c4d; get them from search, get_entity or find_facts.")
        e, f = hit
        _used(k, [fact_id])
        ev = []
        for x in f.get("evidence", []):
            try:
                d = k.citer.describe(x["cite"])
            except Exception as ex:
                d = {"error": str(ex)}
            ev.append({"quote": x["quote"], "cite": x["cite"], "source": d.get("title"), "location": d.get("label"),
                       "link": d.get("link"), "original_url": d.get("original_url"), "outdated": d.get("outdated"),
                       "original_path": _orig(k, x["cite"]),
                       **{t: x[t] for t in ("as_of", "reported_at", "time_qualifiers") if x.get(t)}})
        out = {"found": True, "entity": e.id, "entity_name": e.name, "fact": f, "evidence": ev,
               "sources": {x["cite"].split("@", 1)[0]: _links(k, x["cite"]) for x in f.get("evidence", [])}}
        if tradecraft.on(k.s, "enabled"):        # grades, independent originators, credibility, owner (F1-F6)
            try:
                out["tradecraft"] = tradecraft.fact_view(k, e, f)
            except Exception as ex:              # never fail the tool on tradecraft
                out["tradecraft"] = {"error": f"{type(ex).__name__}: {ex}"}
        if _size(out) > MAX:
            out["evidence"], more = _page_list(ev, 0, len(ev), MAX - 4000, "Long evidence list cut; read_source(cite) for each.")
            out["sources"] = {}
            out.update(more or {})
        return out

    @tool(alias="read_passage")
    def read_source(cite_key: str, context: int = 1, kb: str | None = None) -> dict:
        """Read a source passage in full by citation key (doc-<10 hex>@v<N>#<anchor>), with `context`
        neighbouring passages each side (0-5). Example: read_source('doc-1a2b3c4d5e@v3#p12.s4', context=0).
        Copy quotes from here, then cite them. Each passage carries a `proof` (hashes, provenance)."""
        k = K(kb)
        try:
            d = k.citer.describe(cite_key)
        except Exception as ex:                     # noqa: BLE001
            raise ToolError(f"Unknown citation key '{cite_key}' ({ex}). Format: doc-<10 hex>@v<N>#<anchor>, "
                            "e.g. doc-1a2b3c4d5e@v3#p12.s4; get keys from search, cite or explain_fact.")
        sid = cite_key.split("@")[0]
        snap = k.citer.snap(sid, d["version"])
        idx = next((i for i, g in enumerate(snap.segments) if cite_key.endswith("#" + g.anchor)), None)
        if idx is None:
            raise ToolError(f"Anchor of '{cite_key}' not found in {sid} v{d['version']}. "
                            f"First anchors: {', '.join(g.anchor for g in snap.segments[:5])}")
        context = max(0, min(int(context or 0), 5))
        around = snap.segments[max(0, idx - context): idx + context + 1]
        d["passages"] = [{"key": f"{sid}@v{d['version']}#{g.anchor}", "label": g.label, "kind": g.kind,
                          "text": g.text} for g in around]
        if k.s.get("search.proofs", True):        # J3: hashes and provenance, text re-read from the snapshot
            from . import proofs
            for ps in d["passages"]:
                ps["proof"] = proofs.for_key(k, ps["key"], text=ps["text"])
        d["original_path"] = _orig(k, cite_key)
        d["source"] = _links(k, cite_key)           # item / synthesis, item id, items it is based on
        while _size(d) > MAX and len(d["passages"]) > 1:
            d["passages"] = d["passages"][1:-1] if len(d["passages"]) > 2 else d["passages"][:1]
            d["truncated"], d["hint"] = True, "Context reduced to fit; call again with context=0 or 1."
        if _size(d) > MAX:
            d["text"] = str(d.get("text") or "")[: MAX // 3]
            d["passages"][0]["text"] = str(d["passages"][0]["text"])[: MAX // 3]
            d["truncated"] = True
        return d

    @tool(alias="cite_quote")
    def cite(quote: str, source: str | None = None, kb: str | None = None) -> dict:
        """Verify a quote word for word and get its citation key and link. source: a source id or a
        citation key (faster, and pins the version). Paraphrases are refused; near misses are suggested.
        Example: cite(quote='The gateway is owned by Finance IT.', source='doc-5d991d2f10@v1#sec1.s1')."""
        out = K(kb).citer.verify(quote, source).as_dict()
        if not out.get("ok"):
            sug = out.get("suggestions") or []
            out["next_step"] = (f"Quote not found word for word. Closest: \"{sug[0].get('closest_text', '')[:160]}\" in "
                                f"{sug[0].get('key')}. Copy the exact text from read_source('{sug[0].get('key')}') and cite again."
                                if sug else "Copy the exact text from read_source(cite_key) or search(layers=['document']); "
                                "paraphrases cannot be quoted.")
        return out

    @tool()
    def verify_answer(answer: str, kb: str | None = None, response_format: Format | None = None) -> dict:
        """Check every claim, fact id, citation and quote in a draft answer; returns problems and an
        evidence table (claim | exact quote | source and location | status) to append to the answer.
        response_format='concise': pass/fail and problems only (use it while fixing drafts; the final
        call 'detailed' returns answer_with_notes and evidence_table to deliver)."""
        k = K(kb)
        from .usage import ids_in
        _used(k, ids_in(answer))
        out = _verify(k, answer)
        if _fmt(response_format) == "concise":
            return _aa.concise_verify(out)
        if _size(out) > MAX:
            out["evidence_table"], m1 = _cut_text(out["evidence_table"], MAX // 3, "Evidence table cut; verify a shorter answer part by part.")
            out["answer_with_notes"], m2 = _cut_text(out.get("answer_with_notes", ""), MAX // 3, "Answer with notes cut.")
            out["problems"] = out["problems"][:40]
            out["truncated"] = True
        return out

    @tool(only="classic")
    def topic_tree(kb: str | None = None, cursor: int = 0) -> list[dict]:
        """The KB's topic tree with each page's status (current, stale, missing). Topic pages only:
        concept, comparison and finding pages are in list_pages. Large trees come in pages: the last
        item is then {truncated, next_cursor, hint}."""
        k = K(kb)
        rows = [{"id": t["id"], "title": t["title"], "parent": t.get("parent"),
                 "page": wiki.page_status(k.repo_path, k.store, t)} for t in wiki.load_tree(k.repo_path)]
        page, more = _page_list(rows, cursor, 300, MAX - 1000, "Call again with cursor=next_cursor.")
        return page + ([more] if more else [])

    @tool(alias="read_page")
    def get_topic(topic_id: str, kb: str | None = None, lang: str | None = None, section: str | None = None,
                  response_format: Format | None = None) -> dict:
        """A topic wiki page, or a page id from list_pages ('concepts/...', 'comparisons/...',
        'findings/...'), or a working wiki page ('working/overview', 'working/synthesis',
        'working/index', 'working/<slug>'; AI-written, orientation only). Returns the readable page
        (fact ids may be shown as footnotes) and `claims`: each cited sentence with its fact ids.
        lang: 'he' / 'en' for that language version when the page exists in two languages.
        section: one heading's text only (long pages are cut; the result lists their sections).
        response_format='concise': title, status, a short summary, the sections and the fact ids cited.
        Example: get_topic('payments', section='Summary')."""
        k = K(kb)
        tid = topic_id.strip().strip("/").removesuffix(".md")
        if ".." in tid.split("/"):
            raise ToolError("Page ids are relative, e.g. 'payments', 'concepts/x', 'findings/2026-…', 'working/overview'.")
        p = k.repo_path / (tid if tid.startswith("findings/") else f"wiki/{tid}")
        if lang:
            from . import language as _lg
            alt = p.with_name(p.name + _lg.page_suffix(lang) + ".md")
            p = alt if alt.exists() else p.with_name(p.name + ".md")
        else:
            p = p.with_name(p.name + ".md")
        if not p.exists():
            raise ToolError(f"No page '{topic_id}'." + _close_pages(k, tid))
        meta, body = mdstore.read(p)
        if section:
            part = _section(body, section)
            if part is None:
                raise ToolError(f"No section '{section}' in '{topic_id}'. Sections: {', '.join(_sections(body)[:30])}")
            body = part
        from .citations import claims as _claims
        out = {"found": True, **meta, "page": body, "claims": _claims(body)}   # claims: text + fact ids
        if meta.get("kind") == "working_page":
            out["trust_note"] = "AI-written working page: orientation only; verify before stating"
        if meta.get("kind") == "finding":
            out["stale_because"] = synthesis.finding_problems(k.store, meta, k.citer)
        if _size(out) > MAX:
            out["page"], more = _cut_text(body, MAX // 2, "Page cut: call get_topic again with section='<heading>'.")
            out["claims"] = out["claims"][:60]
            out["sections"] = _sections(body)[:60]
            out.update(more or {})
        if _fmt(response_format) == "concise":
            return _aa.concise_page(out)
        return out

    # --- schema (schema.py): the KB's rulebook
    @tool()
    def get_schema(kb: str | None = None, section: str | None = None) -> dict:
        """This KB's SCHEMA.md: how the knowledge base is laid out, page types, naming, citation and
        writing conventions, and the workflows for answering, maintaining and reviewing. Read it first."""
        k = K(kb)
        from . import schema as _schema
        text = _schema.load(k.repo_path)
        out = {"found": bool(text), "path": _schema.FILE, "schema": text,
               "glossary": _schema.glossary_entries(text)}
        if section:
            part = _section(text, section)
            if part is None:
                raise ToolError(f"No section '{section}' in SCHEMA.md. Sections: {', '.join(_sections(text)[:30])}")
            out["schema"] = part
        if _size(out) > MAX:
            out["schema"], more = _cut_text(out["schema"], MAX // 2, "SCHEMA.md cut: call get_schema(section='<heading>').")
            out["glossary"] = out["glossary"][:100]
            out["sections"] = _sections(text)[:60]
            out.update(more or {})
        return out

    # --- synthesis: concept / comparison pages and findings (see synthesis.py)
    @tool(only="classic")
    def list_pages(kind: PageKind | None = None, kb: str | None = None, cursor: int = 0) -> list[dict]:
        """Concept pages (ideas shared by several independent sources), comparison pages and
        findings (saved, verified answers). kind: concept_page, comparison or finding. Read one with
        get_topic. Not topic pages: those are in topic_tree."""
        rows = synthesis.list_pages(K(kb).repo_path, kind)
        page, more = _page_list(rows, cursor, 200, MAX - 1000, "Filter with kind=, or call again with cursor=next_cursor.")
        return page + ([more] if more else [])

    @tool(read=False)
    def propose_finding(agent: str, title: str, question: str, answer: str, kb: str | None = None,
                        revises: str | None = None) -> dict:
        """Save a good answer as a finding so it is not lost. The answer must pass verify_answer
        (every factual sentence cited, quotes verbatim); otherwise it is refused with the problems.
        Judge likelihood with the KB's fixed terms (get_schema) and give confidence separately, with a reason;
        `language` in the result lists wording to fix. revises = id of an earlier finding you replace.
        The review policy decides who approves it: the AI reviewer (accepted at once), or a person
        (merge request; searchable only after it is merged). The result says which."""
        k = K(kb)
        if not k.s.get("synthesis.findings", True):     # off in the pilot profile
            return synthesis.propose_finding(k, agent, title, question, answer, revises)
        with write_lock:
            try:            # the nightly run holds the KB for hours: then ask the agent to retry later
                with kb_write_lock(k, timeout=float(settings.get("concurrency.proposal_lock_wait_s", 20)),
                                   what="finding"):
                    return synthesis.propose_finding(k, agent, title, question, answer, revises)
            except LockBusy as e:
                return {"ok": False, "status": "busy",
                        "reason": f"the knowledge base is busy ({e}); propose the finding again later"}

    @tool(read=False)
    def propose_change(agent: str, subject: str, subject_type: str, property: str, value: str, quote: str,
                       source: str, value_type: str | None = None, note: str = "", kb: str | None = None) -> dict:
        """Propose a fact for the verified layer. Requires a verbatim quote (checked) from `source`
        (source id or citation key). The review policy decides: a person (merge request) or the AI
        reviewer (status ai_verified). Never describe your own proposal as verified."""
        k = K(kb)
        res = curator.agent_proposal(k, agent, subject, subject_type, property, value, quote, source, value_type, note,
                                     shared.llm)
        if not res["ok"]:
            return res
        # Branch + MR with recorded base (proposals.py). The nightly task holds the KB write lock
        # for hours: then the proposal is queued and opened when the run ends.
        with write_lock:
            try:            # wait briefly for the nightly run; then queue (routed when the run ends)
                with kb_write_lock(k, timeout=float(settings.get("concurrency.proposal_lock_wait_s", 20)),
                                   what="proposal"):
                    return proposals.submit_agent_proposal(k, agent, res, note)
            except LockBusy:
                return proposals.enqueue(k, agent, res, note)

    # --- reports of wrong facts (reports.py; research I6)
    @tool(read=False)
    def report_wrong_fact(agent: str, fact_id: str, problem: str, correct_value: str = "", quote: str = "",
                          source: str | None = None, kb: str | None = None) -> dict:
        """Report a fact you believe is wrong, outdated or mis-cited. problem: what is wrong and why.
        Optional correct_value, and a verbatim quote (+ source id or citation key) that shows it.
        Nothing changes at once: a person checks every report. Do not restate the fact as certain meanwhile."""
        from . import reports
        return reports.add(K(kb), agent, fact_id, problem, correct_value, quote, source or "")

    # --- Word export (docx_export.py): real footnotes / endnotes, the organisation's citation format
    if tradecraft.on(settings, "ach_mcp_tool"):     # optional, off by default ([tradecraft] ach_mcp_tool)
        @tool()
        def ach(hypotheses: list, evidence: list[dict], ratings: dict | None = None, question: str = "",
                as_of: str | None = None, known_at: str | None = None, kb: str | None = None) -> dict:
            """Analysis of Competing Hypotheses from KB facts (an analyst aid, not an accuracy promise).
            hypotheses: texts (ids H1, H2, ... in order) or {id, text, probability}. evidence: {fact: f-...}
            or {text, cite}, optional weight; ids E1, E2, ... ratings: {E1: {H1: "C", H2: "I"}} with CC C N I II NA.
            Returns hypotheses ranked by inconsistency, diagnostic evidence, weak evidence and a markdown table."""
            from . import ach as ach_mod
            k = K(kb)
            spec = {"question": question, "hypotheses": hypotheses, "evidence": evidence, "ratings": ratings or {},
                    "as_of": as_of, "known_at": known_at}
            try:
                res = ach_mod.build(k, spec)
            except ValueError as e:
                raise ToolError(str(e))
            _used(k, [e.get("fact") for e in res["evidence"] if e.get("fact")])
            res["markdown"] = ach_mod.markdown(res)
            return res

    @tool(read=False)
    def export_docx(page_id: str | None = None, answer: str | None = None, title: str | None = None,
                    style: str | None = None, kb: str | None = None) -> dict:
        """Write one of our pages (page_id as in get_topic) or a verified answer (markdown with [f-…] /
        [doc-…] markers) as a Word file with real footnotes (style='footnote') or endnotes
        ('endnote'); default from the KB's citation settings. Returns the file path on the KB server."""
        import datetime as _dt
        from . import docx_export
        k = K(kb)
        if bool(page_id) == bool(answer):
            raise ToolError("Give exactly one of page_id (e.g. 'payments', 'findings/…') or answer (markdown text).")
        if page_id:
            try:
                md, ttl = docx_export.load_input(k, page_id if "/" in page_id or page_id.startswith("wiki")
                                                 else f"wiki/{page_id}", allow_files=False)
            except (FileNotFoundError, ValueError) as ex:
                raise ToolError(str(ex) + _close_pages(k, page_id))
        else:
            md, ttl = answer, None
        name = mdstore.slug(title or ttl or page_id or "answer", 40) or "export"
        out = settings.kb_index(k.name).parent / "exports" / f"{name}-{_dt.datetime.now().strftime('%Y%m%d-%H%M%S')}.docx"
        res = docx_export.export(md, out, style, None, title or ttl, k)
        return {"path": str(out), **res}

    # --- agent work queue (agentjobs.py, docs/AGENT_JOBS.md): only when [agent_jobs] enabled = true.
    # An agent (e.g. a Claude-led "KB worker" using GLM 5.3 Flash) does AI jobs the routing sends to
    # "agents": take one, do it, submit the JSON. Results are checked like API replies.
    if settings.get("agent_jobs.enabled", False):
        from . import agentjobs

        def _q(k: KB):
            return agentjobs.Queue(agentjobs.jobs_dir(settings, k.name), settings)

        def _job_agent(agent: str) -> str:
            """With a per-agent token the job is held by the token's agent; another name is refused."""
            from . import agents as _ag
            ident = _ag.current(settings)
            if ident.kind == "agent":
                if agent and str(agent) != ident.agent:
                    raise ToolError(f"agent='{agent}' does not match your token's agent '{ident.agent}'")
                return ident.agent
            if not str(agent or "").strip():
                raise ToolError("agent is empty: pass your agent id")
            return str(agent)

        @tool(read=False, echo=False)
        def next_job(agent: str, jobs: list[str] | None = None, kb: str | None = None) -> dict:
            """Take the next waiting AI job (card, facts, review, judge, ...) for `agent`. Returns the whole
            task: 'system' (instructions), 'user' (the text to work on), 'schema' (the JSON to return) and a
            lease time. Do it, then call submit_job. {'job_id': null} means nothing waits."""
            k = K(kb)
            rec = _q(k).claim(jobs or None, _job_agent(agent))
            return agentjobs.prompt_for(rec) if rec else {"job_id": None, "status": _q(k).status()}

        @tool(read=False, echo=False)
        def submit_job(job_id: str, result: dict | list | str, agent: str, model: str | None = None,
                       kb: str | None = None) -> dict:
            """Submit the JSON result of a job from next_job. It is checked against the job's schema, and
            every quote must be copied exactly from the job text. Problems come back; fix and submit again.
            Only the agent that took the job with next_job can submit it, within its lease."""
            return _q(K(kb)).submit(job_id, result, _job_agent(agent), model)

        @tool(echo=False)
        def job_status(kb: str | None = None) -> dict:
            """How many AI jobs wait, are claimed, done or failed, per job type."""
            return _q(K(kb)).status()

    return srv


def _time(fs: list[dict], as_of, known_at, k: KB) -> list[dict]:
    """World time (as_of) and KB time (known_at) filters, then preferred rank first (tradecraft F3)."""
    try:
        fs = tradecraft.time_filter(fs, as_of, known_at)
    except ValueError as e:
        raise ToolError(str(e))
    return tradecraft.rank_sort(fs, tradecraft.load(k.repo_path))


def _links(k: KB, cite_key: str) -> dict:
    """Source class, item id and the items a synthesis source is based on (sourceinfo.py)."""
    try:
        from .sourceinfo import links
        return links(k.registry, cite_key.split("@", 1)[0])
    except Exception:                               # noqa: BLE001
        return {}


def _close_pages(k: KB, tid: str) -> str:
    """' Close page ids: …' for a page that does not exist."""
    import difflib
    ids = [t["id"] for t in wiki.load_tree(k.repo_path)] + [p["id"] for p in synthesis.list_pages(k.repo_path)]
    wdir = k.repo_path / "wiki" / "working"
    ids += [f"working/{p.stem}" for p in wdir.glob("*.md")] if wdir.exists() else []
    close = difflib.get_close_matches(tid, ids, n=5, cutoff=0.4)
    return (f" Close page ids: {', '.join(close)}." if close else "") + " See topic_tree and list_pages."


def _orig(k: KB, cite_key: str) -> str | None:
    """Local path of the original file behind a citation key, if kept ([sources] keep_originals)."""
    try:
        sid, rest = cite_key.split("@v", 1)
        return originals.original_path(k, sid, int(rest.split("#", 1)[0]))
    except Exception:
        return None


def run(settings: Settings) -> None:
    srv = build(settings)
    t = settings.get("server.transport", "streamable-http")
    if t == "stdio":
        srv.run("stdio")
        return
    # ---- HTTP transports: our own uvicorn so the token/allowlist middleware sits in front ----
    import uvicorn

    from . import auth
    host, port = settings.get("server.host", "0.0.0.0"), int(settings.get("server.port", 8765))
    app = http_app(srv, t, host, port)
    mode, detail = auth.token_mode(settings)
    print(f"intel-kb MCP server on {host}:{port} ({t}); token: {detail}", flush=True)
    uvicorn.run(auth.wrap(app, settings), host=host, port=port,
                log_level=str(getattr(getattr(srv, "settings", None), "log_level", "info")).lower())


def http_app(srv, transport: str, host: str = "127.0.0.1", port: int = 8765):
    """The server's Starlette app for streamable-http or sse (mcp 2.x takes host=, 1.x reads settings)."""
    maker = srv.sse_app if transport == "sse" else srv.streamable_http_app
    try:
        return maker(host=host)
    except TypeError:                       # mcp 1.x: host/port live in srv.settings
        st = getattr(srv, "settings", None)
        if st is not None:
            for k, v in (("host", host), ("port", port)):
                try:
                    setattr(st, k, v)
                except Exception:
                    pass
        return maker()

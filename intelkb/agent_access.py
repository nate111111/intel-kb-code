"""Helpers for the MCP tools used by research agents (research G1, G2, G3, J5).

- `response_format`: "concise" trims results to ids, titles, status and a 300-character snippet;
  "detailed" is the full output (default: [server] response_format).
- tool names (G2): [server] tool_names = classic | new | both. `new` offers browse, read_page,
  read_passage and cite_quote instead of list_kbs / topic_tree / list_pages, get_topic,
  read_source and cite; texts shown to agents name the tools that exist.
- pointer-only scope (J5): a token in the variable named by [server] pointer_tokens_env gets only
  ids, locators, hashes and scores, never document text. Off by default: no token has it unless
  configured; [server] default_scope = "pointers" makes it the level for requests without a full token.
- did-you-mean: one wording for every "unknown X" error.
"""
from __future__ import annotations

import difflib
import re
from typing import Any

SNIPPET = 300
SCOPE_HEADER = "x-intelkb-scope"

# ---- G3: did-you-mean ------------------------------------------------------------------------


def did_you_mean(what: str, given: str, choices, hint: str = "") -> str:
    """'Unknown <what> '<given>'. Did you mean: a, b? <hint>' (one wording for all tools)."""
    choices = [str(c) for c in choices if c is not None]
    close = difflib.get_close_matches(str(given), choices, n=5, cutoff=0.5)
    if not close:
        low = str(given).lower()
        close = [c for c in choices if low and low in c.lower()][:5]
    msg = f"Unknown {what} '{given}'."
    if close:
        msg += f" Did you mean: {', '.join(close)}?"
    return msg + (f" {hint}" if hint else "")


# ---- G2: tool names ---------------------------------------------------------------------------

TOOL_NAME_MODES = ("classic", "new", "both")
# classic name -> new name (same implementation)
RENAMES = {"get_topic": "read_page", "read_source": "read_passage", "cite": "cite_quote"}
# classic list tools replaced by one browse(kind=...) tool
BROWSE_OF = {"topic_tree": "topics", "list_pages": "pages", "list_kbs": "kbs"}
_NAME_RX = [(re.compile(r"\b(get_topic|read_source)\b"), lambda m: RENAMES[m.group(1)]),
            (re.compile(r"\bcite(?=\(|`|'|\s+(?:again|accepted|\(|with))"), lambda m: "cite_quote"),
            (re.compile(r"\b(topic_tree|list_pages|list_kbs)\b(?:\(\))?"),
             lambda m: f"browse(kind='{BROWSE_OF[m.group(1)]}')")]


def tool_names_mode(settings) -> str:
    v = str(settings.get("server.tool_names", "classic") or "classic").strip().lower()
    if v not in TOOL_NAME_MODES:
        raise ValueError(did_you_mean("[server] tool_names", v, TOOL_NAME_MODES, "Use classic, new or both."))
    return v


def rename_text(text: str, mode: str) -> str:
    """Name the tools that agents should call: classic names in classic mode, new names otherwise."""
    if mode == "classic" or not isinstance(text, str):
        return text
    for rx, rep in _NAME_RX:
        text = rx.sub(rep, text)
    return text


def rename_fields(out: Any, mode: str) -> Any:
    """rename_text on the guidance fields of a result (hint, next_step, more)."""
    if mode == "classic":
        return out
    items = out if isinstance(out, list) else [out]
    for x in items:
        if isinstance(x, dict):
            for key in ("hint", "next_step", "more"):
                if isinstance(x.get(key), str):
                    x[key] = rename_text(x[key], mode)
    return out


# ---- J5: pointer-only scope -----------------------------------------------------------------

# Scalar keys kept under the pointer scope: ids, locators, hashes, scores, paging. No text.
POINTER_KEYS = {
    "id", "key", "cite", "cite_key", "layer", "score", "status", "kind", "type", "name", "title",
    "entity", "entity_id", "fact_id", "source_id", "version", "snapshot_version", "current_version",
    "anchor", "label", "location", "link", "original_url", "original_path", "item_id", "page_id",
    "topic_id", "parent", "property", "from", "direction", "next_cursor", "truncated", "total", "found",
    "ok", "kb", "scope", "path", "snapshot", "provenance", "outdated", "quote_verified", "valid_from",
    "valid_until", "superseded_by", "verified_by", "lang", "claims_checked", "hint", "lane", "hits",
    "ms", "weight", "lang", "page_status", "sources_count", "entities", "sources", "topics",
}
# Lists of plain strings kept under these keys (they hold ids, not text).
POINTER_LISTS = {"cites", "fact_ids", "ids", "aliases", "sections", "queries_used", "based_on"}


def _keep_scalar(key: str) -> bool:
    return key in POINTER_KEYS or key.endswith("sha256") or key.endswith("_sha") or key.endswith("_ms")


def pointers_only(obj: Any, key: str | None = None) -> Any:
    """Strip every text field: keep ids, locators, hashes, scores and paging info (recursive)."""
    if isinstance(obj, dict):
        out = {}
        for k, v in obj.items():
            if isinstance(v, (dict, list)):
                v2 = pointers_only(v, k)
                if v2 not in ({}, []):
                    out[k] = v2
            elif _keep_scalar(str(k)):
                out[k] = v
        return out
    if isinstance(obj, list):
        out = []
        for x in obj:
            if isinstance(x, (dict, list)):
                x2 = pointers_only(x, key)
                if x2 not in ({}, []):
                    out.append(x2)
            elif key in POINTER_LISTS:
                out.append(x)
        return out
    return obj


SCOPES = ("full", "pointers")


def default_scope(settings) -> str:
    v = str(settings.get("server.default_scope", "full") or "full").strip().lower()
    return v if v in SCOPES else "full"


def request_scope(ctx, default: str = "full") -> str:
    """The access level of this request: 'pointers' or 'full'.

    Over HTTP the middleware (auth.py) removes any client-sent scope header and sets it from the
    token, so a client cannot choose its own scope. Without the header (stdio, in-process calls)
    `default` ([server] default_scope) applies."""
    if ctx is None:
        return default
    headers = None
    try:
        headers = ctx.headers                                   # mcp >= 2
    except Exception:                                           # noqa: BLE001
        headers = None
    if headers is None:
        try:                                                    # mcp 1.x
            headers = getattr(ctx.request_context.request, "headers", None)
        except Exception:                                       # noqa: BLE001
            headers = None
    try:
        val = (headers or {}).get(SCOPE_HEADER)
    except Exception:                                           # noqa: BLE001
        val = None
    val = str(val or "").strip().lower()
    return val if val in SCOPES else default


def echo_kb(out: Any, kb: str) -> Any:
    """Name the KB in every result (G3): on a dict, and on each dict item of a list."""
    if isinstance(out, dict):
        out.setdefault("kb", kb)
    elif isinstance(out, list):
        for x in out:
            if isinstance(x, dict):
                x.setdefault("kb", kb)
    return out


# ---- G1: concise results --------------------------------------------------------------------


def snippet(text: Any, n: int = SNIPPET) -> str:
    t = " ".join(str(text or "").split())
    return t if len(t) <= n else t[: n - 1].rstrip() + "…"


def concise_hit(h: dict) -> dict:
    d = {x: h[x] for x in ("layer", "id", "title", "status", "score", "entity_id", "label", "verification",
                           "page", "slide", "rerank_score")
         if h.get(x) is not None}
    if h.get("cites"):
        d["cites"] = [c.get("key") if isinstance(c, dict) else c for c in h["cites"]]
    d["snippet"] = snippet(h.get("text"))
    p = h.get("proof")
    if p:
        ps = p if isinstance(p, list) else [p]
        d["proof_ok"] = all(x.get("ok") for x in ps)
    return d


def concise_search(res: dict) -> dict:
    out = {k: res[k] for k in ("query", "kb", "truncated", "next_cursor", "total", "hint", "warnings", "explain",
                                  "superseded_hidden", "reranked", "low_relevance", "translations_used",
                                  "synonyms_used")
           if k in res}
    out["results"] = [concise_hit(h) for h in res.get("results", [])]
    out["related_facts"] = [{k: r.get(k) for k in ("from", "property", "entity", "fact_id", "status")}
                            for r in res.get("related_facts", [])[:10]]
    out["response_format"] = "concise"
    out["more"] = "response_format='detailed' for full hit texts and links; read_source(key) for a passage."
    return out


FACT_CONCISE = ("id", "entity", "property", "value", "status", "valid_from")


def concise_fact(f: dict) -> dict:
    return {k: f.get(k) for k in FACT_CONCISE if f.get(k) is not None}


def concise_page(out: dict) -> dict:
    """A page as title, kind, status, a 300-character summary, its sections and the fact ids it cites."""
    import re as _re
    body = str(out.get("page") or "")
    from_heads = [m.group(1).strip() for m in _re.finditer(r"^#{1,3}\s+(.+)$", body, _re.M)]
    text = "\n".join(l for l in body.splitlines() if l.strip() and not l.startswith(("#", "[^", "---")))
    ids: list[str] = []
    for c in out.get("claims") or []:
        for i in (c.get("ids") or c.get("fact_ids") or []) if isinstance(c, dict) else []:
            if i not in ids:
                ids.append(i)
    d = {k: out[k] for k in ("found", "id", "title", "kind", "status", "page_status", "lang", "kb", "trust_note",
                             "stale_because", "truncated") if out.get(k) not in (None, "", [])}
    d.update({"summary": snippet(text), "sections": (out.get("sections") or from_heads)[:40],
              "claims": len(out.get("claims") or []), "fact_ids": ids[:50], "response_format": "concise",
              "more": "get_topic(id, section='<heading>') or response_format='detailed' for the text."})
    return d


def concise_verify(out: dict) -> dict:
    """verify_answer: pass / fail and the problems only (no notes, no evidence table)."""
    d = {k: out[k] for k in ("ok", "claims_checked", "kb", "truncated") if k in out}
    d["problems"] = out.get("problems", [])[:40]
    d["uncited_sentences"] = out.get("uncited_sentences", [])[:20]
    d["response_format"] = "concise"
    d["more"] = ("Fix the problems and verify again; response_format='detailed' returns answer_with_notes "
                 "and evidence_table to deliver.")
    return d

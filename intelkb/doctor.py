"""intelkb doctor: check that everything the KB needs is reachable, before the first night."""
from __future__ import annotations

import shutil
import subprocess

import httpx


def _row(ok: bool | None, what: str, detail: str = "") -> bool:
    mark = {True: "OK  ", False: "FAIL", None: "skip"}[ok]
    print(f"[{mark}] {what}" + (f"  - {detail}" if detail else ""))
    return ok is not False


def _reach(url: str, headers: dict | None = None) -> tuple[bool, str]:
    try:
        r = httpx.get(url, headers=headers or {}, timeout=10)
        return r.status_code < 500, f"HTTP {r.status_code}"
    except Exception as e:
        return False, type(e).__name__


def _server_token_row(s) -> bool:
    """MCP endpoint token ([server] token_env / require_token)."""
    from .auth import token_mode
    mode, detail = token_mode(s)
    if mode == "error":
        return _row(False, "MCP server token", detail)
    ok = _row(True if mode == "on" else None, "MCP server token", detail)
    host = str(s.get("server.host", "127.0.0.1") or "127.0.0.1")
    loopback = host in ("127.0.0.1", "localhost", "::1") or host.startswith("127.")
    if mode != "on" and not loopback and str(s.get("server.transport", "streamable-http")) != "stdio":
        print(f"[WARN] MCP server open to the network  - host {host} with no token required: anyone who "
              f"can reach port {s.get('server.port', 8765)} can search and propose. Set "
              f"{s.get('server.token_env', 'INTELKB_MCP_TOKEN')} (see INSTALL.md), or bind to 127.0.0.1")
    return ok


# Options listed in settings.example.toml whose alternatives exist only as reserved names.
NOT_BUILT = [
    ("git.raw_layers", "direct", "sources, cards and candidates always go to main; the bot needs push rights to main"),
    ("writes.mode", "curator", "only the curator write flow exists"),
    ("search.hebrew_lemmatizer", "none", "only prefix variants are built"),
]


def run(s, kbs) -> bool:
    ok = True
    # ---- settings whose non-default values are documented but not built yet ----
    for key, default, why in NOT_BUILT:
        val = s.get(key, default)
        if val != default:
            ok &= _row(False, f"setting {key} = {val!r}", f"not implemented yet: {why}; use {default!r}")
    try:                                           # misspelled / unknown keys do nothing (research J7)
        from .settings_check import report as _keys_report
        for line in _keys_report(s):
            print(f"[WARN] {line}")
    except Exception as e:                         # noqa: BLE001
        _row(None, "settings keys", str(e)[:120])
    # ---- profile and features ([kb_profile], docs/PROFILES.md) ----
    from .config import feature_report
    feats = ", ".join(f"{label} {state}" for label, state in feature_report(s))
    _row(None, f"profile '{s.get('kb_profile.name', 'custom')}'", feats)
    ok &= _server_token_row(s)
    ok &= _governance_rows(s)                      # tokens, audit, labels, secrets, service (GOVERNANCE.md)
    _writing_rows(s, kbs)                          # [language], [citations] (language.py, notes.py)
    ok &= _row(shutil.which("git") is not None, "git installed")
    for k in kbs:
        ok &= _row((k.repo_path / ".git").exists(), f"KB '{k.name}' repo", str(k.repo_path))
        try:                                            # index generations (indexgen.py)
            st = k.index.stats()
            mb = (st.get("bytes") or 0) / 2**20
            _row(None, f"KB '{k.name}' search index",
                 f"generation {st.get('current')}, {st.get('files')} files, {mb:.1f} MB, versions "
                 f"{st.get('versions') or {}}; previous {st.get('previous') or 'none'}"
                 + (f"; being built: {st['building']}" if st.get("building") else "")
                 + (f"; waiting to delete: {st['pending_delete']}" if st.get("pending_delete") else ""))
        except Exception as e:
            ok &= _row(False, f"KB '{k.name}' search index", f"{type(e).__name__}: {e}"[:160])
        try:                                            # data format (migrations/, docs/DATA_FORMAT.md)
            from . import migrations
            st = migrations.status(k)
            ok &= _row(st.state == "ok", f"KB '{k.name}' data format",
                       f"repo {st.repo}, local {st.local if st.local is not None else 'not stamped yet'}, "
                       f"code {st.code}" + ("" if st.state == "ok" else f" - {st.message(k.name)}"))
        except Exception as e:
            ok &= _row(False, f"KB '{k.name}' data format", str(e))
        try:
            _onto = k.ontology                       # loading it is the check
            ok &= _row(True, f"KB '{k.name}' ontology", f"{len(k.ontology.classes)} classes, {len(k.ontology.props)} properties")
        except Exception as e:
            ok &= _row(False, f"KB '{k.name}' ontology", str(e))
        try:                                            # tradecraft rule files (tradecraft.py)
            from . import tradecraft
            if tradecraft.on(s, "enabled"):
                tc = tradecraft.load(k.repo_path)
                probs = tradecraft.validate(tc)
                own = (k.repo_path / "tradecraft").is_dir()
                ok &= _row(not probs, f"KB '{k.name}' tradecraft",
                           "; ".join(probs[:3]) if probs else
                           f"grading {tradecraft.scheme(tc)[0]}, likelihood terms {tradecraft.vocabulary(tc, s)[0]}, "
                           + ("KB's own tradecraft/ files" if own else "standard defaults (kb-template/tradecraft)"))
            else:
                _row(None, f"KB '{k.name}' tradecraft", "off ([tradecraft] enabled = false)")
        except Exception as e:
            ok &= _row(False, f"KB '{k.name}' tradecraft", str(e)[:200])
        try:                                            # the search index reads back (index.py)
            good, detail = k.index.health()
            ok &= _row(good, f"KB '{k.name}' search index", detail)
        except Exception as e:                          # noqa: BLE001
            ok &= _row(False, f"KB '{k.name}' search index",
                       f"{type(e).__name__}: {str(e)[:120]}; run: intelkb index --all --rebuild")
        if s.kb(k.name).get("git_remote"):
            r = subprocess.run(["git", "ls-remote", "--heads", "origin"], cwd=k.repo_path, capture_output=True, text=True, encoding="utf-8", errors="replace")
            ok &= _row(r.returncode == 0, f"KB '{k.name}' git remote", r.stderr.strip()[:120])
    if s.get("llm.provider") != "fake":
        good, d = _reach(s.get("llm.base_url").rstrip("/") + "/models")
        ok &= _row(good, "LLM endpoint", d)
        ok &= _row(bool(s.secret("llm.api_key_env")) or None, "LLM key env var", s.get("llm.api_key_env"))
    try:                                              # model tiers and routing (routing.py, docs/MODELS.md)
        from . import agentjobs, routing
        if routing.enabled(s):
            _row(None, "model routing", "; ".join(routing.describe(s)[:2]))
            for name, ep in routing.endpoints(s).items():
                if name == "main" or s.get("llm.provider") == "fake":
                    continue
                good, d = _reach(ep.base_url.rstrip("/") + "/models")
                ok &= _row(good, f"LLM endpoint '{name}' ({ep.model})", d)
                if ep.api_key_env:
                    from . import secrets as _sec
                    ok &= _row(bool(_sec.get(s, ep.api_key_env)) or None, f"LLM key for '{name}'", ep.api_key_env)
            _row(None, "LLM rate limits", "; ".join(
                f"{n}: {e.max_calls_per_second or 'no limit'}/s" + (f", {e.max_concurrent} at once" if e.max_concurrent else "")
                for n, e in routing.endpoints(s).items()))
            for prob in routing.problems(s):
                ok &= _row(False, "model routing", prob)
        else:
            _row(None, "model routing", "off: one endpoint does every AI job ([llm] tier / [llm.jobs] unset)")
            _row(None, "LLM rate limit", f"{s.get('llm.max_calls_per_second', 0) or 'no limit'} calls/s"
                 + (f", {s.get('llm.max_concurrent')} at once" if s.get("llm.max_concurrent") else ""))
        if agentjobs.enabled(s):
            for k in kbs:
                st = agentjobs.Queue(agentjobs.jobs_dir(s, k.name), s).status()
                _row(None, f"KB '{k.name}' agent jobs", ", ".join(f"{x} {v['total']}" for x, v in st.items()))
    except Exception as e:                            # noqa: BLE001
        _row(None, "model routing", f"{type(e).__name__}: {e}"[:200])
    mode = s.get("embeddings.mode")
    if mode == "local":
        try:
            from .embed import get_embedder
            e = get_embedder(s)
            ok &= _row(True, "local embedding model", f"{e.model_id} dim {e.dim}")
        except Exception as ex:
            ok &= _row(False, "local embedding model", f"{type(ex).__name__}: {ex}"[:200])
    elif mode == "api":
        good, d = _reach(s.get("embeddings.api_base_url").rstrip("/") + "/models")
        ok &= _row(good, "embedding API", d)
    elif mode == "fake":
        _row(None, "embeddings", "mode fake: hashed test vectors (tests only, not for real use)")
    else:
        _row(None, "embeddings", "mode none: BM25 + rewrites + graph only")
    try:                                              # search lanes (A3, A4, A5, J1, J4, J6; search.lane_report)
        from .search import lane_report
        for good, what, detail in lane_report(s, kbs):
            ok &= _row(good, what, detail) if good is not None else _row(None, what, detail)
    except Exception as e:                            # noqa: BLE001
        ok &= _row(False, "search lanes", f"{type(e).__name__}: {e}"[:200])
    for name, key, url in (("OCR API", "ocr.mode", s.get("ocr.url")), ("vision API", "vision.mode", s.get("vision.base_url")),
                           ("Confluence", "confluence.mode", s.get("confluence.base_url")),
                           ("Confluence RAG MCP", "confluence.mode", s.get("confluence.rag_mcp_url"))):
        if s.get(key) in ("none", "off", None):
            _row(None, name, "disabled"); continue
        good, d = _reach(url)
        ok &= _row(good, name, f"{url} {d}")
    ok &= _row(s.get("git.provider") == "none" or bool(s.secret("git.token_env")) or None,
               "git server token env var", s.get("git.token_env"))
    if s.get("confluence.mode") in ("rag_mcp", "both") and s.get("confluence.rag_mcp_url"):   # RAG login token
        env = s.get("confluence.rag_token_env")
        _row(True if s.secret("confluence.rag_token_env") else None, "Confluence RAG token env var",
             f"{env} set" if s.secret("confluence.rag_token_env") else f"{env} not set (no auth header is sent)")
    try:                                              # Langfuse tracing ([langfuse])
        from .tracing import reachable
        good, d = reachable(s)
        ok &= _row(good, "Langfuse tracing", d) if good is not None else _row(None, "Langfuse tracing", d)
    except Exception as e:
        _row(None, "Langfuse tracing", str(e)[:120])
    try:                                              # bundled model files (models.py, [models])
        from . import models as _models
        if _models.manifest(s):
            bad = _models.verify(s, full=True)
            ok &= _row(not bad, "bundled model files (SHA-256)",
                       "; ".join(bad)[:300] if bad else ", ".join(f"{n} {d}" for n, d in _models.summary(s))[:300])
        else:
            _row(None, "bundled model files", f"no {_models.models_dir(s) / _models.MANIFEST} (not an offline bundle)")
    except Exception as e:
        _row(False, "bundled model files", f"{type(e).__name__}: {e}"[:200])
    _row(True if s.get("ingest.parse_isolation", True) else None, "file parsing isolation",
         f"own process, {s.get('ingest.parse_timeout_s', 300)} s, {s.get('ingest.parse_max_mb', 2048)} MB cap"
         if s.get("ingest.parse_isolation", True) else "off: files are parsed in the main process")
    for k in kbs:                                     # originals store ([sources] keep_originals)
        mode = s.get("sources.keep_originals", "both")
        if mode == "none":
            _row(None, f"KB '{k.name}' originals", "keep_originals = none: only text snapshots are kept")
            continue
        try:
            from .originals import store_size
            n, b = store_size(k)
            _row(True, f"KB '{k.name}' originals", f"{mode}: {n} files, {b / 2**20:.1f} MB")
            if mode in ("both", "git_lfs"):
                from .originals import lfs_probe, lfs_warning
                st = lfs_probe(k)                      # checked once, then cached
                warn = lfs_warning(k)
                _row(None if warn else True, f"KB '{k.name}' originals in Git LFS",
                     warn or st.get("detail", ""))
        except Exception as e:
            _row(None, f"KB '{k.name}' originals", str(e)[:120])
    print("\nAll required checks passed." if ok else "\nSome checks failed; see FAIL lines.")
    # --- parsers and claim checker (Y3)
    try:
        from . import nli
        from .parsers import docling_status
        good, why = docling_status(s)
        _row(True if good else None, "PDF parser", "docling" if good else f"pypdf (text layer only): {why}")
        eng = nli.engine(s)
        if eng in ("hhem", "fake"):
            sc = nli.get_scorer(s)
            err = nli.load_error(s)
            _row(True if sc is not None else None, "claim checker",
                 f"{getattr(sc, 'name', eng)}, threshold {nli.threshold(s)}" if sc is not None
                 else f"model did not load ({err}); the LLM meaning check is used")
        elif eng == "llm" and str(s.get("meaning.engine", "hhem")) == "hhem" and nli.model_available(s):
            _row(None, "claim checker", f"HHEM did not load ({nli.load_error(s)}); "
                 "the LLM meaning check on a sample is used instead")
        else:
            _row(None, "claim checker",
                 "off" if eng == "off" else f"no model in {nli.model_path(s)}: LLM meaning check on a sample")
    except Exception as e:
        _row(None, "parsers / claim checker", str(e)[:120])
    return ok


def _writing_rows(s, kbs) -> None:
    """Writing language, citation note style, item types and sources that matched none."""
    import os
    lang = os.environ.get("INTELKB_LANGUAGE") or s.get("language.output", "he")
    _row(None, "writing language", f"output = {lang}" + (f", wiki = {s.get('language.wiki', 'he')}" if lang == "mixed" else ""))
    types = [t.get("name") for t in s.get("citations.item_types", []) or [] if isinstance(t, dict)]
    _row(None, "citation notes", f"{s.get('citations.style', 'footnote')}s, placed per {s.get('citations.placement', 'claim')}; "
         f"item types: {', '.join(types) if types else 'none set (every source is cited as a synthesis source)'}")
    if not types:
        return
    from .sourceinfo import unclassified
    for k in kbs:
        try:
            miss = unclassified(k.registry)
        except Exception as e:                        # noqa: BLE001
            _row(None, f"KB '{k.name}' source types", f"{type(e).__name__}: {e}")
            continue
        _row(None if miss else True, f"KB '{k.name}' source types",
             f"{len(miss)} sources matched no item type" + (f", e.g. {miss[0][:100]}" if miss else ""))


def _governance_rows(s) -> bool:
    """Agent tokens, audit chain, permission labels, secrets store, service mode (docs/GOVERNANCE.md)."""
    import datetime as _dt
    ok = True
    from . import agents, audit, secrets
    toks = agents.listing(s)
    act = [t for t in toks if t["state"] == "active"]
    limit = (_dt.date.today() + _dt.timedelta(days=14)).isoformat()
    soon = [t for t in act if t.get("expires") and t["expires"] <= limit]
    _row(None if not toks else True, "agent tokens",
         f"{len(act)} active, {len(toks) - len(act)} revoked/expired" + (f"; expiring within 14 days: "
                                                                          f"{', '.join(t['id'] for t in soon)}" if soon else "")
         if toks else "none issued (every caller is anonymous with [agents] anonymous_scopes)")
    for w in agents.warnings(s):
        print(f"[WARN] agent tokens  - {w}")
    if audit.enabled(s):
        v = audit.verify(s)
        ok &= _row(v["ok"], "audit log", f"{v['lines']} lines in {v['files']} files, chain "
                   + ("intact" if v["ok"] else f"BROKEN: {v['problems'][:3]}"))
    else:
        _row(None, "audit log", "off ([audit] enabled = false)")
    _row(None, "permission labels", "filtering ON ([access] enforce = true)" if s.get("access.enforce", False)
         else "stored, not filtered ([access] enforce = false)")
    st = str(s.get("secrets.store", "env"))
    if st != "env":
        ok &= _row(not secrets.backend(s).startswith("keyring not"), "secrets store", f"{st}; backend {secrets.backend(s)}")
    mode = str(s.get("service.mode", "task"))
    if mode == "winsw":
        import subprocess as _sp
        import sys as _sys
        name = str(s.get("service.name", "intelkb-server"))
        state = "not checked (not Windows)"
        if _sys.platform.startswith("win"):
            r = _sp.run(["sc", "query", name], capture_output=True, text=True, errors="replace")
            state = "running" if "RUNNING" in r.stdout else ("installed, not running" if r.returncode == 0 else "not installed")
        ok &= _row(state in ("running", "not checked (not Windows)") or None, f"service {name}", state)
    else:
        _row(None, "server runs as", "scheduled task ([service] mode = task)")
    return ok

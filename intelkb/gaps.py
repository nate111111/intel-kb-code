"""Gap log: searches that found no approved knowledge.

When a search returns nothing from an approved layer (verified facts, wiki, AI-verified facts,
concept or finding pages) in its top results, one line goes to <workspace>/<kb>/gaps.jsonl:
  {"at", "query", "agent", "top_layers", "document_hits"}
The morning digest groups similar queries and suggests what to do:
  facts missing  - source documents mention it, but no approved fact covers it yet
  not covered    - no ingested source seems to cover it
CLI: intelkb gaps [--days 7]
"""
from __future__ import annotations

import datetime as dt
import json
import re
import threading
from pathlib import Path

from rapidfuzz import fuzz

from . import mdstore

APPROVED_LAYERS = {"wiki", "concept", "finding"}
APPROVED_STATUS = {"verified", "single_source", "ai_verified"}
_lock = threading.Lock()


def gaps_path(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "gaps.jsonl"


def is_approved(r: dict) -> bool:
    """Approved = verified, single_source or ai_verified facts, wiki and concept pages, and
    accepted findings (a stale finding no longer counts)."""
    if r.get("layer") == "finding":
        return r.get("status") not in ("stale", "proposed")
    if r.get("layer") in APPROVED_LAYERS:
        return True
    return r.get("layer") in ("verified", "ai_verified") and r.get("status") in APPROVED_STATUS


def record(path: Path, query: str, results: list[dict], agent: str | None = None) -> bool:
    """Append a gap line if no approved result is in `results`. Never raises."""
    if not query or not query.strip() or any(is_approved(r) for r in results):
        return False
    terms = {t for t in re.findall(r"\w{3,}", mdstore.fold(query))}
    # a document hit counts only if it shares a word with the query (vector search always returns something)
    mentions = lambda r: bool(terms & set(re.findall(r"\w{3,}", mdstore.fold(f"{r.get('title')} {r.get('text')}"))))
    row = {"at": dt.datetime.now().isoformat(timespec="seconds"), "query": query.strip()[:500], "agent": agent,
           "top_layers": [r.get("layer") for r in results[:10]],
           "document_hits": sum(1 for r in results if r.get("layer") in ("document", "card", "candidate")
                                and mentions(r))}
    try:
        path.parent.mkdir(parents=True, exist_ok=True)
        with _lock, open(path, "a", encoding="utf-8", newline="\n") as fh:
            fh.write(json.dumps(row, ensure_ascii=False) + "\n")
        return True
    except OSError:
        return False


def load(path: Path, days: float | None = 7, since: dt.datetime | None = None) -> list[dict]:
    if not path.exists():
        return []
    cut = since or (dt.datetime.now() - dt.timedelta(days=days) if days else None)
    out = []
    for line in path.read_text(encoding="utf-8").splitlines():
        try:
            r = json.loads(line)
        except ValueError:
            continue
        if cut and dt.datetime.fromisoformat(r["at"]) < cut:
            continue
        out.append(r)
    return out


def _norm(q: str) -> str:
    return " ".join(sorted(set(re.sub(r"[^\w\s-]", " ", mdstore.fold(q)).split())))


def group(rows: list[dict], threshold: int = 85) -> list[dict]:
    """Cluster similar queries; most asked first."""
    groups: list[dict] = []
    for r in sorted(rows, key=lambda x: x["at"]):
        key = _norm(r["query"])
        g = next((g for g in groups if fuzz.token_set_ratio(key, g["key"]) >= threshold), None)
        if g is None:
            g = {"key": key, "query": r["query"], "variants": [], "count": 0, "last": r["at"], "agents": set(),
                 "document_hits": 0}
            groups.append(g)
        g["count"] += 1
        g["last"] = max(g["last"], r["at"])
        g["document_hits"] = max(g["document_hits"], int(r.get("document_hits") or 0))
        if r["query"] != g["query"] and r["query"] not in g["variants"]:
            g["variants"].append(r["query"])
        if r.get("agent"):
            g["agents"].add(r["agent"])
    out = []
    groups.sort(key=lambda g: g["last"], reverse=True)       # recent first among equal counts
    for g in sorted(groups, key=lambda g: -g["count"]):
        out.append({"query": g["query"], "count": g["count"], "last_asked": g["last"],
                    "variants": g["variants"][:5], "agents": sorted(g["agents"]),
                    "suggestion": "facts missing: documents mention it; review or extract facts"
                    if g["document_hits"] else "not covered: no source found; ingest a source"})
    return out


def report(kb, days: float | None = 7, since: dt.datetime | None = None, threshold: int | None = None) -> list[dict]:
    t = int(threshold or kb.s.get("gaps.group_threshold", 85))
    return group(load(gaps_path(kb), days, since), t)


def digest_lines(kb, since: dt.datetime | None = None, limit: int = 20) -> list[str]:
    groups = report(kb, days=1 if since is None else None, since=since)
    return [f"{g['count']}x \"{g['query']}\" (last {g['last_asked'][:16].replace('T', ' ')}): {g['suggestion']}"
            + (f"; also asked as: {'; '.join(g['variants'][:2])}" if g["variants"] else "")
            for g in groups[:limit]]

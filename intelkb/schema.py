"""SCHEMA.md: the rulebook every AI job reads (Karpathy's "schema" layer).

The KB repo's SCHEMA.md tells the maintaining AI how the KB is laid out, how pages are written and
linked, how citations work and which workflows to follow. It is injected, trimmed to
[schema] max_chars, into the system prompt of the AI jobs listed in TASKS (see llm.py), and agents
read it with the MCP tool get_schema. Changes go through review kind `schema` (always a person
unless overridden).
"""
from __future__ import annotations

import re
from pathlib import Path

from . import llm as llm_mod

FILE = "SCHEMA.md"
TASKS = llm_mod.SCHEMA_TASKS      # AI jobs that receive the schema in their system prompt
GLOSSARY_MARK = "<!-- glossary entries below -->"


def path(repo: Path) -> Path:
    return Path(repo) / FILE


def load(repo: Path) -> str:
    p = path(repo)
    return p.read_text(encoding="utf-8") if p.exists() else ""


def trimmed(text: str, max_chars: int) -> str:
    """Keep the start (hard rules come first); cut at a section boundary when possible."""
    text = text.strip()
    if not text or max_chars <= 0 or len(text) <= max_chars:
        return text
    cut = text[:max_chars]
    k = cut.rfind("\n## ")                  # a section break near the end: cut there ...
    if k < int(max_chars * 0.8):
        k = cut.rfind("\n")                 # ... otherwise at the last full line
    if k > 0:
        cut = cut[:k]
    return cut.rstrip() + "\n\n[... schema shortened to fit; agents can read all of it with get_schema]"


def prompt_text(settings, repo: Path) -> str:
    if not settings.get("schema.enabled", True):
        return ""
    return trimmed(load(repo), int(settings.get("schema.max_chars", 6000)))


def activate(settings, repo: Path) -> None:
    """Make this KB's schema the one injected into AI prompts in the current context
    (thread / task). Call at the start of a KB's work: nightly, poll, an MCP tool call, eval."""
    llm_mod.SCHEMA.set(prompt_text(settings, repo))


def glossary_entries(text: str) -> list[str]:
    tail = text.split(GLOSSARY_MARK, 1)[-1] if GLOSSARY_MARK in text else ""
    return [ln.strip() for ln in tail.splitlines() if ln.strip().startswith("- **")]


def glossary_proposal(existing: str, items: list[dict]) -> list[str]:
    """Format proposed glossary entries ({term, meaning, aliases}) not yet in SCHEMA.md."""
    have = {re.sub(r"\W+", "", e.split("**")[1].lower()) for e in glossary_entries(existing) if e.count("**") >= 2}
    out = []
    for it in items or []:
        if not isinstance(it, dict) or not it.get("term"):
            continue
        key = re.sub(r"\W+", "", str(it["term"]).lower())
        if not key or key in have:
            continue
        have.add(key)
        al = [str(a) for a in (it.get("aliases") or []) if a]
        out.append(f"- **{str(it['term']).strip()}**: {str(it.get('meaning', '')).strip()}"
                   + (f" (aliases: {', '.join(al)})" if al else ""))
    return out

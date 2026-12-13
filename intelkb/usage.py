"""How often agents use each fact: data/<kb>/usage.json = {fact_id: count}.

Local to the KB PC (not in Git). Written atomically under a lock file, so the MCP server and the
nightly job can both update it. Used to sort review queues: facts agents rely on are reviewed first.
"""
from __future__ import annotations

import re
from pathlib import Path

FACT_ID = re.compile(r"\bf-[0-9a-f]{8}\b")


def path(kb) -> Path:
    return kb.s.kb_index(kb.name).parent / "usage.json"


def load(kb) -> dict[str, int]:
    from .review import _read_json
    d = _read_json(path(kb), {})
    return d if isinstance(d, dict) else {}


def record(kb, fact_ids) -> None:
    ids = [i for i in dict.fromkeys(fact_ids) if isinstance(i, str) and FACT_ID.fullmatch(i)]
    if not ids:
        return
    from .review import update_json

    def bump(d: dict) -> None:
        for i in ids:
            d[i] = int(d.get(i, 0)) + 1
    update_json(path(kb), bump, {})


def ids_in(text: str) -> list[str]:
    return FACT_ID.findall(text or "")

"""Settings that cannot silently do nothing (research J7).

`unknown_keys` lists keys in the user's settings.toml that no option has (usually a typo), with a
did-you-mean. Doctor prints them as WARN; `intelkb search --explain` shows what a search really ran.
Known keys = every key in config/settings.example.toml, also those shown there commented out.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

from .config import DEFAULTS_FILE

# Tables whose inner keys are data (field maps, per-kind modes, per-job values), not settings.
DATA_TABLES = {"confluence.rag_result_fields", "confluence.rag_headers", "review.kinds", "llm.temperature",
               "eval.plan", "import_kb.front_matter", "import_kb.folders"}
_SECTION = re.compile(r"^\s*\[\[?([A-Za-z0-9_.]+)\]\]?")
_KEY = re.compile(r"^\s*#?\s*([a-z_][a-z0-9_]*)\s*=")


def known_keys(example: Path = DEFAULTS_FILE) -> set[str]:
    """Dotted keys documented in settings.example.toml (set or commented)."""
    out, sec = set(), ""
    for line in example.read_text(encoding="utf-8").splitlines():
        m = _SECTION.match(line)
        if m:
            sec = m.group(1)
            out.add(sec)
            continue
        m = _KEY.match(line)
        if m and sec:
            out.add(f"{sec}.{m.group(1)}")
    return out


def _walk(d: dict, pre: str = ""):
    for k, v in d.items():
        path = f"{pre}.{k}" if pre else str(k)
        if isinstance(v, dict) and path not in DATA_TABLES:
            yield path
            yield from _walk(v, path)
        elif isinstance(v, list) and v and all(isinstance(x, dict) for x in v):
            yield path
            for x in v:
                yield from _walk(x, path)
        else:
            yield path


def unknown_keys(user: dict, example: Path = DEFAULTS_FILE) -> list[tuple[str, list[str]]]:
    """[(key, close known keys)] for every key in `user` that is not a documented option."""
    import difflib
    known = known_keys(example)
    out = []
    for key in _walk(user):
        if key in known or any(key.startswith(t + ".") for t in DATA_TABLES):
            continue
        sec = key.rsplit(".", 1)[0] if "." in key else ""
        pool = [k for k in known if k.rsplit(".", 1)[0] == sec] or sorted(known)
        out.append((key, difflib.get_close_matches(key, pool, n=3, cutoff=0.6)))
    return out


def user_file(s) -> Path | None:
    p = getattr(s, "source", None)
    return Path(p) if p else None


def report(s) -> list[str]:
    """WARN lines for doctor (empty when every key is known or there is no settings.toml)."""
    p = user_file(s)
    if p is None or not p.exists():
        return []
    try:
        user = tomllib.loads(p.read_text(encoding="utf-8"))
    except Exception as e:                       # noqa: BLE001  doctor reports, never crashes
        return [f"{p.name} does not parse: {e}"]
    lines = []
    for key, close in unknown_keys(user):
        lines.append(f"unknown setting {key} in {p.name}: no code reads it, so it does nothing"
                     + (f"; did you mean {' or '.join(close)}?" if close else "; see config/settings.example.toml"))
    return lines

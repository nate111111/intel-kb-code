"""Settings audit: every key in config/settings.example.toml is read somewhere in intelkb/, and every
dotted key the code reads has a documented default there.

A friend's retrieval system shipped weights in its config that no code read; this test stops that here.
"""
from __future__ import annotations

import re
import tomllib
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
EXAMPLE = ROOT / "config" / "settings.example.toml"

# Keys documented on purpose but not read by Python code, with the reason. Reserved alternatives that
# are not built (git.raw_layers, writes.mode, search.hebrew_lemmatizer) are read by
# doctor.NOT_BUILT, which reports FAIL when they are set.
ALLOW_UNREAD = {
    "git.poll_minutes": "documents the poll interval; the task itself uses register_tasks.ps1 -PollMinutes (keep them equal)",
    "graph.engine": "export target only (intelkb export); no runtime graph engine",
    "schedule.wake_pc": "register_tasks.ps1 always sets WakeToRun on the nightly task",
    "check.max_drop_points": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.eval_baseline": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.eval_questions": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.eval_configs": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.eval_kb": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.min_shared_questions": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.stress_n": "read by scripts/check_change.py (the change gate), not by intelkb",
    "check.stress_known_failures": "read by scripts/check_change.py (the change gate), not by intelkb",
}
# Tables whose inner keys are data (field maps, per-kind modes), not individual settings.
DATA_TABLES = {("confluence", "rag_result_fields"), ("confluence", "rag_headers"), ("review", "kinds"),
               ("llm", "temperature"), ("eval", "plan"), ("llm", "jobs"), ("retention", "classes")}
# Dotted keys read in code that are runtime-only or computed, not settings to document.
ALLOW_UNDOCUMENTED = {
    "safety.self_subject_terms",
    "index.cleanup_days",          # old name of index.keep_versions_hours, still honoured (kb.py)   # optional regex; shown commented in the example (default lives in safety.py)
}


def _keys(d: dict, pre: tuple = ()):
    for k, v in d.items():
        path = pre + (k,)
        if isinstance(v, dict):
            if path in DATA_TABLES:
                yield path
            else:
                yield from _keys(v, path)
        elif isinstance(v, list) and v and isinstance(v[0], dict):
            for item in v:
                yield from _keys(item, path)
        else:
            yield path


def _sources() -> dict[Path, str]:
    return {p: p.read_text(encoding="utf-8") for p in (ROOT / "intelkb").rglob("*.py")}


def _is_read(path: tuple, src: dict[Path, str]) -> bool:
    dotted, key, sec = ".".join(path), path[-1], path[0]
    allsrc = "\n".join(src.values())
    if f'"{dotted}"' in allsrc or f"'{dotted}'" in allsrc:
        return True
    for t in src.values():
        if (f'"{key}"' in t or f"'{key}'" in t) and (f'"{sec}' in t or f"'{sec}" in t or f"{sec}." in t):
            return True
    return False


def unread_keys() -> list[str]:
    cfg = tomllib.loads(EXAMPLE.read_text(encoding="utf-8"))
    src = _sources()
    return sorted({".".join(p) for p in _keys(cfg) if not _is_read(p, src)})


def test_every_documented_setting_is_read():
    unread = [k for k in unread_keys() if k not in ALLOW_UNREAD]
    assert not unread, f"settings documented in settings.example.toml but read nowhere: {unread}"


def test_allowlist_is_not_stale():
    stale = [k for k in ALLOW_UNREAD if k not in unread_keys()]
    assert not stale, f"these keys are read now; remove them from ALLOW_UNREAD: {stale}"


def test_every_read_setting_is_documented():
    cfg = tomllib.loads(EXAMPLE.read_text(encoding="utf-8"))
    documented = {".".join(p) for p in _keys(cfg)}
    prefixes = {".".join(p[:i]) for p in _keys(cfg) for i in range(1, len(p))}
    sections = set(cfg)
    missing = set()
    pat = re.compile(r"""\bs(?:ettings)?\.get\(\s*["']([a-z_]+(?:\.[a-z_0-9]+)+)["']""")
    for p, t in _sources().items():
        for m in pat.finditer(t):
            key = m.group(1)
            if key.split(".")[0] not in sections:
                continue          # not a settings section (e.g. a dict that happens to be named s)
            if key in documented or key in prefixes or key in ALLOW_UNDOCUMENTED:
                continue
            missing.add(f"{key} ({p.relative_to(ROOT).as_posix()})")
    assert not missing, f"settings read in code but missing from settings.example.toml: {sorted(missing)}"

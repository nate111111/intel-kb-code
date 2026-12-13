"""log.md: an append-only, greppable history of what happened to a KB.

One line per event, written to the KB repo's main checkout and committed with the next
commit of the run (nightly, poll):

  ## [2026-12-05 01:14] ingest | Architecture review 2026 | doc-5d991d2f10 v2
  ## [2026-12-05 08:30] merge | facts/2026-12-05-a1b2c3 by Nate

Find events with:  grep "^## \\[" log.md   or   grep "] merge |" log.md
Kinds used: ingest, review, merge, supersede, wiki, finding, gap, check, rebuild, close, reprocess.
Other modules call log_event(kb, kind, text).
"""
from __future__ import annotations

import datetime as dt
import re
import threading
from pathlib import Path

HEADER = ("# Log\n\nAppend-only history of this knowledge base, one line per event.\n"
          "Search it with: grep \"^## \\[\" log.md   (or grep \"] merge |\" log.md)\n\n")
_lock = threading.Lock()
_LINE = re.compile(r"^## \[(\d{4}-\d{2}-\d{2} \d{2}:\d{2})\] (\w[\w-]*) \| (.*)$")


def _clean(text: str) -> str:
    return " ".join(str(text).split())[:500]


def log_path(kb_or_repo) -> Path:
    repo = getattr(kb_or_repo, "repo_path", kb_or_repo)
    return Path(repo) / "log.md"


def enabled(kb) -> bool:
    s = getattr(kb, "s", None)
    return True if s is None else bool(s.get("log.enabled", True))


def log_event(kb, kind: str, text: str, when: dt.datetime | None = None) -> str | None:
    """Append one event line. kb may be a KB or a repo path. Never raises."""
    if not enabled(kb):
        return None
    line = f"## [{(when or dt.datetime.now()).strftime('%Y-%m-%d %H:%M')}] {kind} | {_clean(text)}"
    try:
        p = log_path(kb)
        with _lock:
            new = not p.exists()
            with open(p, "a", encoding="utf-8", newline="\n") as fh:
                if new:
                    fh.write(HEADER)
                fh.write(line + "\n")
    except OSError:
        return None
    return line


def read_events(kb_or_repo, kind: str | None = None, since: dt.datetime | None = None) -> list[dict]:
    p = log_path(kb_or_repo)
    out = []
    if not p.exists():
        return out
    for raw in p.read_text(encoding="utf-8").splitlines():
        m = _LINE.match(raw)
        if not m:
            continue
        at = dt.datetime.strptime(m.group(1), "%Y-%m-%d %H:%M")
        if (kind and m.group(2) != kind) or (since and at < since):
            continue
        out.append({"at": at, "kind": m.group(2), "text": m.group(3)})
    return out

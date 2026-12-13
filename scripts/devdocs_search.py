"""Search the offline library docs (offline/devdocs, built by scripts/build_devdocs.py). No internet,
standard library only. See docs/DEVDOCS.md.

    python scripts/devdocs_search.py "open_table"
    python scripts/devdocs_search.py "merge_insert when_matched" --package lancedb
    python scripts/devdocs_search.py "streamable http" --package mcp --context 3
    python scripts/devdocs_search.py "def connect" --regex --package lancedb --files

A file matches when it contains every word of the query (case-insensitive; --phrase: the exact phrase,
--regex: a Python regular expression). Files are ranked by how often the words occur, with the API
reference (api/) and headings first; for each file the best lines are shown with their line numbers.
--package limits the search to api/<package>.md and upstream/<package>/ ("python" = the Python docs).
"""
from __future__ import annotations

import argparse
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
TEXT_EXT = {".md", ".markdown", ".rst", ".txt", ".mdx"}


def default_root() -> Path:
    return ROOT / "offline" / "devdocs"


def files_for(root: Path, package: str | None):
    if not package:
        top = root / "README.md"      # the index itself only repeats example queries
        yield from (f for f in sorted(root.rglob("*")) if f.is_file() and f.suffix.lower() in TEXT_EXT and f != top)
        return
    p = package.lower()
    if p == "python":
        yield from sorted(f for f in (root / "python").rglob("*") if f.is_file())
        return
    for f in sorted((root / "api").glob("*.md")):
        if f.stem.lower() == p:
            yield f
    up = root / "upstream"
    if up.is_dir():
        for d in up.iterdir():
            if d.is_dir() and d.name.lower() == p:
                yield from sorted(f for f in d.rglob("*") if f.is_file() and f.suffix.lower() in TEXT_EXT | {""})


def search(root: Path, query: str, package: str | None = None, mode: str = "words", limit: int = 10,
           lines_per_file: int = 3) -> list[dict]:
    """Ranked hits: [{file, score, lines: [(line number, text)]}]."""
    if mode == "regex":
        pats = [re.compile(query, re.I)]
    elif mode == "phrase":
        pats = [re.compile(re.escape(query), re.I)]
    else:
        words = [w for w in query.split() if w]
        if not words:
            return []
        pats = [re.compile(re.escape(w), re.I) for w in words]
    hits = []
    for f in files_for(root, package):
        try:
            text = f.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue
        if not all(p.search(text) for p in pats):
            continue
        rel = f.relative_to(root).as_posix()
        score = sum(len(p.findall(text)) for p in pats)
        if rel.startswith("api/"):
            score = score * 3 + 20
        scored = []
        for n, line in enumerate(text.splitlines(), 1):
            k = sum(1 for p in pats if p.search(line))
            if k:
                bonus = 2 if line.lstrip().startswith(("#", "def ", "class ", "Signature:")) else 0
                scored.append((k * 10 + bonus, n, line.strip()))
                score += bonus
        best = sorted(scored, key=lambda t: (-t[0], t[1]))[:lines_per_file]
        hits.append({"file": rel, "score": score, "lines": sorted((n, s[:220]) for _, n, s in best)})
    hits.sort(key=lambda h: (-h["score"], h["file"]))
    return hits[:limit]


def show_context(root: Path, rel: str, line: int, context: int) -> list[str]:
    lines = (root / rel).read_text(encoding="utf-8", errors="replace").splitlines()
    lo, hi = max(1, line - context), min(len(lines), line + context)
    return [f"    {'>' if i == line else ' '}{i:6}: {lines[i - 1]}" for i in range(lo, hi + 1)]


def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("query")
    ap.add_argument("--root", default="", help="devdocs folder (default: offline/devdocs next to this script)")
    ap.add_argument("--package", "-p", default="", help="only this package (distribution name), or 'python'")
    g = ap.add_mutually_exclusive_group()
    g.add_argument("--phrase", action="store_true", help="match the exact phrase")
    g.add_argument("--regex", action="store_true", help="the query is a regular expression")
    ap.add_argument("--max", type=int, default=10, help="files shown (default 10)")
    ap.add_argument("--lines", type=int, default=3, help="lines shown per file (default 3)")
    ap.add_argument("--context", "-C", type=int, default=0, help="lines of context around each line shown")
    ap.add_argument("--files", action="store_true", help="file names only")
    a = ap.parse_args(argv)
    root = Path(a.root) if a.root else default_root()
    if not root.is_dir():
        print(f"No devdocs folder at {root}. The bundle builds it (build_offline.ps1 step 7c); see docs/DEVDOCS.md.",
              file=sys.stderr)
        return 2
    mode = "regex" if a.regex else "phrase" if a.phrase else "words"
    try:
        hits = search(root, a.query, a.package or None, mode, a.max, a.lines)
    except re.error as e:
        print(f"Bad regular expression: {e}", file=sys.stderr)
        return 2
    if not hits:
        print("No matches." + (" Try fewer words, or leave out --package." if a.package or len(a.query.split()) > 1 else ""))
        return 1
    for h in hits:
        print(f"{h['file']}  (score {h['score']})")
        if a.files:
            continue
        for n, s in h["lines"]:
            if a.context:
                print("\n".join(show_context(root, h["file"], n, a.context)))
                print("    ...")
            else:
                print(f"    {n:6}: {s}")
    return 0


if __name__ == "__main__":
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())

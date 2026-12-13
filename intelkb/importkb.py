"""Import knowledge bases Nate already built inside (folders of AI-written files) as UNVERIFIED material.

`intelkb import-kb <folder> --name <label> [--kb X] [--dry-run]` (docs/IMPORT_KB.md):

  1  scan and report   file types, counts, sizes, folder depth, front-matter keys, link styles, and how
                       many references to raw files resolve against sources already in the KB (by
                       original path, file name, title or SHA-256). report.md + report.json under
                       data/<kb>/import_kb/<label>/. The first run of a label is always a dry run.
  2  import            each file becomes a source of class synthesis, origin kind "imported-kb"
                       (key imported-kb:<label>:<relative path>), snapshotted and indexed like other
                       documents, in its own search layer ([import_kb] layer, default "imported"),
                       labelled unverified. It never counts toward verification or the
                       2-independent-originators rule (tradecraft F2): the AI that wrote it is its
                       originator, and it must never corroborate the raw item it was derived from.
                       `based_on` lists the raw sources it references, where resolved.
  3  seeds (optional)  candidate alias table (CSV, trusted = false), suggested topic tree, hints for
                       `intelkb questions-draft --hints`, candidate eval questions (not frozen, not for
                       the held-out set). Files only; nothing is applied.
     facts (optional)  [import_kb] extract_facts: candidates with the imported page as their source,
                       reviewed by a person like every other change.
  5  re-import         idempotent: unchanged files change nothing, changed files get a new version,
                       files gone from the folder are listed (and leave search). Runs on a branch with
                       a merge request, under the KB write lock, within the nightly caps.

Pure scanning helpers (scan_folder, read_page, find_refs) need no KB: bench/adapters.py uses them.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import hashlib
import json
import re
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath, PureWindowsPath

import yaml

from . import mdstore

ORIGIN_KIND = "imported-kb"
DEFAULT_LAYER = "imported"
DEFAULT_INCLUDE = ["*.md", "*.markdown", "*.txt", "*.html", "*.htm", "*.docx", "*.pdf", "*.json", "*.yaml", "*.yml"]
SKIP_DIRS = {".git", ".obsidian", ".trash", ".svn", "node_modules", "__pycache__", ".venv"}
SKIP_FILES = ["~$*", "*.tmp", ".DS_Store", "Thumbs.db"]
TEXT_EXT = {".md", ".markdown", ".txt"}
DATA_EXT = {".json", ".yaml", ".yml"}
# front-matter key mapping: field -> keys tried in order ([import_kb] front_matter adds or replaces)
DEFAULT_FM = {
    "title": ["title", "name", "כותרת"],
    "date": ["date", "updated", "modified", "created", "last_updated", "תאריך"],
    "sources": ["sources", "source", "based_on", "raw", "raw_files", "files", "references", "refs",
                "source_files", "originals", "מקורות"],
    "aliases": ["aliases", "alias", "also_known_as", "aka", "כינויים"],
    "entities": ["entities", "people", "organizations", "ישויות"],
    "tags": ["tags", "keywords", "categories", "topics", "תגיות"],
    "id": ["id", "uid", "slug"],
}
SEEDS = ("aliases", "topics", "questions", "eval")

_MD_LINK = re.compile(r"!?\[([^\]\n]*)\]\(\s*<?([^)\s>]+)>?(?:\s+\"[^\"]*\")?\s*\)")
_WIKI = re.compile(r"!?\[\[([^\]\|#\n]*)(?:#[^\]\|\n]*)?(?:\|([^\]\n]*))?\]\]")
_URL = re.compile(r"\b(?:https?|file)://[^\s<>\"'\)\]]+", re.I)
_WINPATH = re.compile(r"(?<![\w/])(?:[A-Za-z]:\\|\\\\[\w.\-$]+\\)[^\s\"'<>|*?\n]*?\.[A-Za-z0-9]{1,5}\b")
_RELPATH = re.compile(r"(?<![\w/:.\-])(?:\.{1,2}/|/)?(?:[\w.\-\u0590-\u06FF]+/)+[\w.\-\u0590-\u06FF]+\.[A-Za-z0-9]{1,5}\b")
_HEX = re.compile(r"^(?:sha256:)?([0-9a-fA-F]{16}|[0-9a-fA-F]{64})$")
_HEADING = re.compile(r"^(#{1,6})\s+(.+?)\s*#*\s*$")
_FAQ = re.compile(r"(?i)\bfaq\b|frequently asked|questions?\s*(?:and|&)\s*answers?|q\s*&\s*a|"
                  r"שאלות נפוצות|שאלות ותשובות|ש\"ת|الأسئلة الشائعة|أسئلة وأجوبة|پرسش‌های متداول|سوالات متداول")
_QLINE = re.compile(r"^\s*(?:\*\*)?(?:Q|Question|ש|שאלה|س|سؤال|سوال)\s*[:.\-]\s*(?:\*\*)?\s*(.+?)\s*$")
_ALINE = re.compile(r"^\s*(?:\*\*)?(?:A|Answer|ת|תשובה|ج|جواب|پاسخ)\s*[:.\-]\s*(?:\*\*)?\s*(.+?)\s*$")


# ======================================================================== settings
def opts(s=None, folder_entry: dict | None = None) -> dict:
    """[import_kb] settings with defaults; a [[import_kb.folders]] entry may override include/exclude/
    front_matter/link_patterns for one folder."""
    def g(k, d):
        if s is None:
            return d
        v = s.get(f"import_kb.{k}", d)
        return d if v is None else v
    fm = {k: list(v) for k, v in DEFAULT_FM.items()}
    over = dict(g("front_matter", {}) or {})
    for src in (over, (folder_entry or {}).get("front_matter") or {}):
        for k, v in (src or {}).items():
            keys = [str(x) for x in (v if isinstance(v, list) else [v]) if str(x).strip()]
            fm[str(k)] = keys + [x for x in fm.get(str(k), []) if x not in keys]
    fe = folder_entry or {}
    seeds = g("seeds", []) or []
    if isinstance(seeds, str):
        seeds = [seeds]
    seeds = list(SEEDS) if "all" in seeds else [x for x in seeds if x in SEEDS]
    return {
        "include": list(fe.get("include") or g("include", []) or DEFAULT_INCLUDE),
        "exclude": list(fe.get("exclude") or g("exclude", []) or []),
        "link_patterns": list(fe.get("link_patterns") or []) + list(g("link_patterns", []) or []),
        "front_matter": fm,
        "layer": str(g("layer", DEFAULT_LAYER) or DEFAULT_LAYER),
        "max_files_per_run": int(g("max_files_per_run", 2000) or 0),
        "max_file_mb": float(g("max_file_mb", 50) or 0),
        "extract_facts": bool(g("extract_facts", False)),
        "seeds": seeds,
        "report_dir": str(g("report_dir", "") or ""),
        "always_dry_run_first": bool(g("always_dry_run_first", True)),
    }


def folder_entry(s, label: str) -> dict:
    """The [[import_kb.folders]] entry named `label`, or {}."""
    for f in (s.get("import_kb.folders", []) if s is not None else []) or []:
        if isinstance(f, dict) and str(f.get("name") or "") == label:
            return f
    return {}


def valid_label(label: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9_\-]{0,40}", label or ""))


# ======================================================================== reading one page
@dataclass
class Ref:
    style: str               # markdown | wiki | url | path | front_matter | custom
    target: str
    text: str = ""
    internal: str | None = None      # relative path of another imported page (not a raw-file reference)
    source_id: str | None = None     # resolved raw source in the KB
    method: str | None = None        # path | sha256 | url | name | title | item_id
    note: str = ""


@dataclass
class Page:
    rel: str
    path: Path
    ext: str
    size: int
    sha256: str
    front_matter: dict = field(default_factory=dict)
    fields: dict = field(default_factory=dict)          # mapped: title, date, sources, aliases, entities, tags, id
    title: str = ""
    text: str = ""                                       # body text (front matter removed)
    segments: list = field(default_factory=list)         # parsers.Segment list for the snapshot
    parser: str = "text"
    headings: list = field(default_factory=list)         # [(level, text)]
    refs: list = field(default_factory=list)
    qa: list = field(default_factory=list)               # [(question, answer, section)]
    error: str = ""

    @property
    def content_sha(self) -> str:
        return self.sha256[:16]


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as fh:
        for block in iter(lambda: fh.read(1 << 20), b""):
            h.update(block)
    return h.hexdigest()


def split_front_matter(text: str) -> tuple[dict, str]:
    """YAML front matter between --- lines at the very top (also +++ TOML-ish key = value). Bad YAML
    leaves the text as it is."""
    t = text.lstrip("\ufeff")
    m = re.match(r"^---[ \t]*\r?\n(.*?)\r?\n(?:---|\.\.\.)[ \t]*(?:\r?\n|$)", t, re.S)
    if m:
        try:
            data = yaml.safe_load(m.group(1))
        except yaml.YAMLError:
            return {}, t
        if isinstance(data, dict):
            return {str(k): v for k, v in data.items()}, t[m.end():]
        return {}, t
    m = re.match(r"^\+\+\+[ \t]*\r?\n(.*?)\r?\n\+\+\+[ \t]*(?:\r?\n|$)", t, re.S)
    if m:
        out = {}
        for line in m.group(1).splitlines():
            k, sep, v = line.partition("=")
            if sep and k.strip():
                out[k.strip()] = v.strip().strip('"').strip("'")
        return out, t[m.end():]
    return {}, t


def map_fields(fm: dict, mapping: dict) -> dict:
    """front matter -> {title, date, sources, aliases, entities, tags, id} by the key mapping
    (keys compared case-insensitively)."""
    low = {str(k).lower(): v for k, v in (fm or {}).items()}
    out: dict = {}
    for name, keys in mapping.items():
        for k in keys:
            v = low.get(str(k).lower())
            if v not in (None, "", [], {}):
                out[name] = v
                break
    return out


def _as_list(v) -> list:
    if v is None:
        return []
    if isinstance(v, (list, tuple)):
        return list(v)
    if isinstance(v, str) and ("," in v and "/" not in v and "\\" not in v):
        return [x.strip() for x in v.split(",") if x.strip()]
    return [v]


def headings_of(text: str) -> list[tuple[int, str]]:
    out, fence = [], False
    for line in text.splitlines():
        if line.strip().startswith("```"):
            fence = not fence
            continue
        m = None if fence else _HEADING.match(line)
        if m:
            out.append((len(m.group(1)), _plain(m.group(2))))
    return out


def _plain(s: str) -> str:
    s = _WIKI.sub(lambda m: (m.group(2) or m.group(1) or "").strip(), s)
    s = _MD_LINK.sub(lambda m: m.group(1), s)
    return re.sub(r"[*_`]+", "", s).strip()


def find_refs(text: str, fields: dict, patterns: list[str] | None = None) -> list[Ref]:
    """Links in a page: markdown links, [[wiki]] links, URLs, file paths, front-matter source keys and
    custom regexes (named group `target`, else group 1, else the whole match)."""
    refs: list[Ref] = []
    for v in _as_list(fields.get("sources")):
        if isinstance(v, dict):
            tgt = next((str(v[k]) for k in ("path", "file", "url", "sha256", "sha", "title", "name", "id")
                        if v.get(k)), "")
            extra = {k: str(v[k]) for k in ("sha256", "sha", "title", "path", "url") if v.get(k)}
            if tgt:
                refs.append(Ref("front_matter", tgt, json.dumps(extra, ensure_ascii=False) if len(extra) > 1 else ""))
        elif str(v).strip():
            refs.append(Ref("front_matter", str(v).strip()))
    rest = text
    for m in _MD_LINK.finditer(text):
        refs.append(Ref("markdown", m.group(2).strip(), m.group(1).strip()))
    rest = _MD_LINK.sub(" ", rest)
    for m in _WIKI.finditer(rest):
        tgt = (m.group(1) or "").strip()
        if tgt:
            refs.append(Ref("wiki", tgt, (m.group(2) or "").strip()))
    rest = _WIKI.sub(" ", rest)
    for m in _URL.finditer(rest):
        refs.append(Ref("url", m.group(0).rstrip(".,;:")))
    rest = _URL.sub(" ", rest)
    for m in _WINPATH.finditer(rest):
        refs.append(Ref("path", m.group(0).strip()))
    rest = _WINPATH.sub(" ", rest)
    for m in _RELPATH.finditer(rest):
        refs.append(Ref("path", m.group(0).strip()))
    for pat in patterns or []:
        try:
            rx = re.compile(pat, re.M)
        except re.error:
            continue
        for m in rx.finditer(text):
            gd = m.groupdict()
            tgt = gd.get("target") or (m.group(1) if rx.groups else m.group(0))
            if tgt:
                refs.append(Ref("custom", str(tgt).strip()))
    out, seen = [], set()
    for r in refs:
        t = r.target
        if not t or t.startswith(("#", "mailto:", "tel:", "javascript:")):
            continue
        key = (r.style, t)
        if key in seen:
            continue
        seen.add(key)
        out.append(r)
    return out


def qa_pairs(text: str) -> list[tuple[str, str, str]]:
    """Q&A-shaped content: questions under an FAQ heading (sub-headings or bold lines), headings that
    are questions, and Q:/A: (ש:/ת:) line pairs. -> [(question, answer, section)]"""
    lines = text.splitlines()
    out: list[tuple[str, str, str]] = []
    path: list[str] = []
    faq_level = None
    q, qsec, buf = None, "", []

    def flush():
        nonlocal q, buf
        if q:
            ans = " ".join(x.strip() for x in buf if x.strip() and not _HEADING.match(x))
            out.append((q, _plain(ans)[:600], qsec))
        q, buf = None, []

    for i, line in enumerate(lines):
        m = _HEADING.match(line)
        if m:
            level, title = len(m.group(1)), _plain(m.group(2))
            flush()
            path[:] = path[: level - 1] + [title]
            if faq_level is not None and level <= faq_level:
                faq_level = None
            if _FAQ.search(title):
                faq_level = level
                continue
            if title.rstrip().endswith(("?", "؟")) or (faq_level is not None and level > faq_level):
                q, qsec = title, " > ".join(path[:-1])
            continue
        mq = _QLINE.match(line)
        if mq and mq.group(1).strip():
            flush()
            q, qsec = _plain(mq.group(1)), " > ".join(path)
            continue
        mb = re.match(r"^\s*\*\*(.+?[?؟])\*\*\s*$", line)
        if mb and faq_level is not None:
            flush()
            q, qsec = _plain(mb.group(1)), " > ".join(path)
            continue
        if q is not None:
            ma = _ALINE.match(line)
            buf.append(ma.group(1) if ma else line)
    flush()
    seen, uniq = set(), []
    for qq, aa, sec in out:
        k = mdstore.fold(qq)
        if len(qq) >= 6 and k not in seen:
            seen.add(k)
            uniq.append((qq, aa, sec))
    return uniq


def _data_text(data) -> str:
    return yaml.safe_dump(data, allow_unicode=True, sort_keys=False, width=110) if not isinstance(data, str) else data


def read_page(root: Path, path: Path, o: dict, parse=None) -> Page:
    """Read one file of an imported KB. parse(path) -> parsers.Parsed for docx/html/pdf (default:
    parsers.parse in this process)."""
    from .parsers import Parsed, Segment, split_by_headings
    rel = path.relative_to(root).as_posix()
    st = path.stat()
    pg = Page(rel, path, path.suffix.lower(), st.st_size, sha256_file(path))
    try:
        if pg.ext in TEXT_EXT:
            raw = path.read_text(encoding="utf-8", errors="replace").replace("\r\n", "\n")
            fm, body = split_front_matter(raw)
            pg.front_matter, pg.text = fm, body
            segs = split_by_headings(body) if pg.ext != ".txt" or re.search(r"^#{1,6}\s", body, re.M) else \
                [Segment(body.strip(), {})] if body.strip() else []
            pg.segments, pg.parser = segs, "imported-text"
        elif pg.ext in DATA_EXT:
            raw = path.read_text(encoding="utf-8", errors="replace")
            data = json.loads(raw) if pg.ext == ".json" else yaml.safe_load(raw)
            if isinstance(data, dict):
                pg.front_matter = {str(k): v for k, v in data.items()
                                   if isinstance(v, (str, int, float, list)) and not isinstance(v, bool)}
            pg.text = _data_text(data)
            pg.segments, pg.parser = ([Segment(pg.text.strip(), {})] if pg.text.strip() else []), f"imported-{pg.ext[1:]}"
        else:
            if parse is None:
                from . import config, parsers
                parsed = parsers.parse(path, config.load(overrides={"ocr": {"mode": "none"}, "vision": {"mode": "off"}}))
            else:
                parsed = parse(path)
            pg.segments, pg.parser = list(parsed.segments), parsed.parser
            pg.text = "\n\n".join(g.text for g in parsed.segments)
            if pg.ext == ".docx":
                from .sourceinfo import doc_props
                props = doc_props(path)
                pg.front_matter = {k: v for k, v in props.items() if k in ("title", "keywords", "subject", "created",
                                                                           "modified", "author", "description")}
                if props.get("custom"):
                    pg.front_matter.update({str(k): v for k, v in props["custom"].items()})
            elif pg.ext in (".html", ".htm"):
                raw = path.read_text(encoding="utf-8", errors="replace")
                m = re.search(r"<title[^>]*>(.*?)</title>", raw, re.I | re.S)
                if m and m.group(1).strip():
                    pg.front_matter["title"] = re.sub(r"\s+", " ", m.group(1)).strip()
                hrefs = re.findall(r"""href\s*=\s*["']([^"']+)["']""", raw, re.I)
                if hrefs:
                    pg.text += "\n" + "\n".join(f"[link]({h})" for h in hrefs if not h.startswith("#"))
    except Exception as e:                               # noqa: BLE001  one bad file never stops the scan
        pg.error = f"{type(e).__name__}: {str(e)[:200]}"
    pg.fields = map_fields(pg.front_matter, o["front_matter"])
    pg.headings = headings_of(pg.text) if pg.ext not in DATA_EXT else []
    h1 = next((t for lv, t in pg.headings if lv == 1), "")
    pg.title = str(pg.fields.get("title") or h1 or path.stem).strip()[:200]
    pg.refs = find_refs(pg.text, pg.fields, o.get("link_patterns"))
    pg.qa = qa_pairs(pg.text) if pg.ext not in DATA_EXT else []
    return pg


def list_files(root: Path, o: dict) -> tuple[list[Path], list[dict]]:
    """Files to import (sorted) and skipped files with the reason."""
    files, skipped = [], []
    max_b = o.get("max_file_mb", 0) * 2**20
    for p in sorted(root.rglob("*")):
        relparts = p.relative_to(root).parts
        if any(x in SKIP_DIRS for x in relparts[:-1]) or (p.is_dir()):
            continue
        if not p.is_file():
            continue
        rel = p.relative_to(root).as_posix()
        name = p.name
        if any(fnmatch.fnmatch(name, x) for x in SKIP_FILES):
            continue
        if any(fnmatch.fnmatch(rel, x) or fnmatch.fnmatch(name, x) for x in o["exclude"]):
            skipped.append({"file": rel, "why": "excluded"})
            continue
        if not any(fnmatch.fnmatch(name.lower(), x.lower()) or fnmatch.fnmatch(rel, x) for x in o["include"]):
            skipped.append({"file": rel, "why": f"type {p.suffix.lower() or '(none)'} not included"})
            continue
        if max_b and p.stat().st_size > max_b:
            skipped.append({"file": rel, "why": f"larger than {o['max_file_mb']} MB"})
            continue
        files.append(p)
    return files, skipped


def scan_folder(root: Path, o: dict | None = None, parse=None) -> tuple[list[Page], list[dict]]:
    o = o or opts()
    root = Path(root).resolve()
    files, skipped = list_files(root, o)
    pages = [read_page(root, p, o, parse) for p in files]
    mark_internal(pages, root)
    return pages, skipped


def _norm_path(p: str) -> str:
    return str(p).replace("\\", "/").rstrip("/").lower()


def mark_internal(pages: list[Page], root: Path) -> None:
    """Links between imported pages are not raw-file references: mark them."""
    by_rel = {p.rel.lower(): p.rel for p in pages}
    by_stem: dict[str, list[str]] = {}
    for p in pages:
        for k in {mdstore.fold(Path(p.rel).stem), mdstore.fold(p.title), mdstore.fold(p.rel.rsplit(".", 1)[0])}:
            if k:
                by_stem.setdefault(k, []).append(p.rel)
    for p in pages:
        base = PurePosixPath(p.rel).parent
        for r in p.refs:
            t = r.target.split("#", 1)[0].split("?", 1)[0]
            if not t or re.match(r"^(https?|file):", t, re.I):
                continue
            from urllib.parse import unquote
            t = unquote(t)
            if r.style == "wiki" or (r.style == "markdown" and not Path(t).suffix):
                hit = by_stem.get(mdstore.fold(t)) or by_stem.get(mdstore.fold(t.rsplit("/", 1)[-1]))
                if hit:
                    r.internal = hit[0]
                    continue
            if re.match(r"^[A-Za-z]:[\\/]|^\\\\|^/", t):
                try:
                    rel = Path(t).resolve().relative_to(root).as_posix()
                    if rel.lower() in by_rel:
                        r.internal = by_rel[rel.lower()]
                except (ValueError, OSError):
                    pass
                continue
            cand = _collapse((base / t.replace("\\", "/")).as_posix())
            if cand.lower() in by_rel:
                r.internal = by_rel[cand.lower()]


def _collapse(posix: str) -> str:
    parts: list[str] = []
    for x in posix.split("/"):
        if x in ("", "."):
            continue
        if x == "..":
            if parts:
                parts.pop()
            else:
                parts.append("..")
            continue
        parts.append(x)
    return "/".join(parts)


# ======================================================================== resolving against the KB
class SourceIndex:
    """Raw sources already in the KB (imported pages left out), looked up by original path, URL,
    SHA-256 of the original, file name, title or item id."""

    def __init__(self, registry):
        from .sources import is_imported
        self.by_path: dict[str, str] = {}
        self.by_url: dict[str, str] = {}
        self.by_sha: dict[str, str] = {}
        self.by_name: dict[str, set[str]] = {}
        self.by_title: dict[str, set[str]] = {}
        self.by_item: dict[str, str] = {}
        self.count = 0
        for sid in registry.all_ids():
            rec = registry.record(sid) or {}
            if is_imported(rec) or rec.get("status") == "retracted":
                continue
            self.count += 1
            o = rec.get("origin") or {}
            for p in (o.get("path"),):
                if p:
                    self.by_path[_norm_path(p)] = sid
                    name = re.split(r"[\\/]", str(p))[-1].lower()
                    self.by_name.setdefault(name, set()).add(sid)
                    self.by_title.setdefault(mdstore.fold(name.rsplit(".", 1)[0]), set()).add(sid)
            if o.get("url"):
                self.by_url[str(o["url"]).lower()] = sid
            for v in rec.get("versions") or []:
                for k in ("original_sha256", "content_sha"):
                    if v.get(k):
                        self.by_sha[str(v[k]).lower()] = sid
                if v.get("original_sha256"):
                    self.by_sha[str(v["original_sha256"])[:16].lower()] = sid
            if rec.get("title"):
                self.by_title.setdefault(mdstore.fold(str(rec["title"])), set()).add(sid)
            if rec.get("item_id"):
                self.by_item[mdstore.fold(str(rec["item_id"]))] = sid

    @staticmethod
    def _one(ids: set[str] | None) -> tuple[str | None, str]:
        if not ids:
            return None, ""
        if len(ids) == 1:
            return next(iter(ids)), ""
        return None, f"ambiguous: {len(ids)} sources match"

    def resolve(self, ref: Ref, page_path: Path) -> None:
        """Fill ref.source_id / method / note (internal links are left alone)."""
        if ref.internal:
            return
        t = ref.target.strip()
        extra = {}
        if ref.style == "front_matter" and ref.text.startswith("{"):
            try:
                extra = json.loads(ref.text)
            except ValueError:
                extra = {}
        for sha in [extra.get("sha256"), extra.get("sha"), t]:
            m = _HEX.match(str(sha or "").strip())
            if m and m.group(1).lower() in self.by_sha:
                ref.source_id, ref.method = self.by_sha[m.group(1).lower()], "sha256"
                return
        if re.match(r"^https?://", t, re.I):
            sid = self.by_url.get(t.lower())
            if sid:
                ref.source_id, ref.method = sid, "url"
            else:
                ref.note = "URL not ingested"
            return
        path = t
        if t.lower().startswith("file:"):
            from urllib.parse import unquote, urlparse
            path = unquote(urlparse(t).path)
            if len(path) > 2 and path[0] == "/" and path[2] == ":":
                path = path[1:]
            if urlparse(t).netloc:
                path = "//" + urlparse(t).netloc + path
        from urllib.parse import unquote
        path = unquote(path.split("#", 1)[0].split("?", 1)[0])
        candidates = [path]
        if not re.match(r"^[A-Za-z]:[\\/]|^\\\\|^//|^/", path):
            candidates.append(str((page_path.parent / path.replace("\\", "/")).resolve()))
        for c in candidates:
            sid = self.by_path.get(_norm_path(c))
            if sid:
                ref.source_id, ref.method = sid, "path"
                return
        for c in candidates:
            try:
                fp = Path(c)
                if fp.is_file():
                    h = sha256_file(fp)
                    sid = self.by_sha.get(h) or self.by_sha.get(h[:16])
                    if sid:
                        ref.source_id, ref.method = sid, "sha256"
                        return
            except OSError:
                pass
        name = re.split(r"[\\/]", path)[-1]
        sid, note = self._one(self.by_name.get(name.lower())) if "." in name else (None, "")
        if sid:
            ref.source_id, ref.method = sid, "name"
            return
        titles = [x for x in (extra.get("title"), ref.text if ref.style != "front_matter" else "",
                              name.rsplit(".", 1)[0] if "." in name else name) if x]
        for tt in titles:
            sid2, note2 = self._one(self.by_title.get(mdstore.fold(str(tt))))
            if sid2:
                ref.source_id, ref.method = sid2, "title"
                return
            note = note or note2
        sid = self.by_item.get(mdstore.fold(t))
        if sid:
            ref.source_id, ref.method = sid, "item_id"
            return
        ref.note = note or "no matching source in the KB"


# ======================================================================== report
def _depth(rel: str) -> int:
    return rel.count("/")


def build_report(label: str, root: Path, pages: list[Page], skipped: list[dict], kb_sources: int,
                 o: dict) -> dict:
    by_type: dict[str, dict] = {}
    fm_keys: dict[str, int] = {}
    styles: dict[str, int] = {}
    methods: dict[str, int] = {}
    unresolved, errors = [], []
    raw_total = raw_ok = internal = 0
    folders = {str(PurePosixPath(p.rel).parent) for p in pages if "/" in p.rel}
    for p in pages:
        t = by_type.setdefault(p.ext or "(none)", {"count": 0, "bytes": 0})
        t["count"] += 1
        t["bytes"] += p.size
        for k in p.front_matter:
            fm_keys[k] = fm_keys.get(k, 0) + 1
        if p.error:
            errors.append({"file": p.rel, "error": p.error})
        for r in p.refs:
            styles[r.style] = styles.get(r.style, 0) + 1
            if r.internal:
                internal += 1
                continue
            raw_total += 1
            if r.source_id:
                raw_ok += 1
                methods[r.method or "?"] = methods.get(r.method or "?", 0) + 1
            else:
                unresolved.append({"page": p.rel, "style": r.style, "ref": r.target[:300], "why": r.note})
    return {
        "label": label, "folder": str(root), "scanned_at": dt.datetime.now().isoformat(timespec="seconds"),
        "files": len(pages), "total_bytes": sum(p.size for p in pages),
        "by_type": dict(sorted(by_type.items(), key=lambda kv: -kv[1]["count"])),
        "folders": len(folders), "max_depth": max((_depth(p.rel) for p in pages), default=0),
        "front_matter_pages": sum(1 for p in pages if p.front_matter),
        "front_matter_keys": dict(sorted(fm_keys.items(), key=lambda kv: -kv[1])),
        "front_matter_mapping": o["front_matter"],
        "mapped_fields": {f: sum(1 for p in pages if f in p.fields) for f in o["front_matter"]},
        "link_styles": dict(sorted(styles.items(), key=lambda kv: -kv[1])),
        "internal_links": internal,
        "kb_sources": kb_sources,
        "raw_refs": {"total": raw_total, "resolved": raw_ok, "unresolved": raw_total - raw_ok, "by_method": methods},
        "pages_with_resolved_refs": sum(1 for p in pages if any(r.source_id for r in p.refs)),
        "pages_without_refs": sum(1 for p in pages if not any(not r.internal for r in p.refs)),
        "headings": sum(len(p.headings) for p in pages),
        "qa_pages": sum(1 for p in pages if p.qa), "qa_pairs": sum(len(p.qa) for p in pages),
        "unresolved": unresolved[:1000], "unresolved_truncated": max(0, len(unresolved) - 1000),
        "skipped": skipped[:500], "errors": errors[:200],
    }


def report_md(rep: dict) -> str:
    kb = rep.get("kb", "")
    L = [f"# Import report: {rep['label']}" + (f" (KB {kb})" if kb else ""), "",
         f"Folder `{rep['folder']}`, scanned {rep['scanned_at']}."
         + (" **Dry run: nothing was imported.**" if rep.get("dry_run") else ""), "",
         "Everything in it is AI-written, unverified material. It is searchable once imported and merged, "
         "but never counts as approved knowledge or as corroboration.", "",
         "## Files", "",
         f"- {rep['files']} files, {rep['total_bytes'] / 2**20:.1f} MB, {rep['folders']} folders, "
         f"deepest {rep['max_depth']} levels below the top", "",
         "| Type | Files | MB |", "| --- | --- | --- |"]
    L += [f"| {k} | {v['count']} | {v['bytes'] / 2**20:.2f} |" for k, v in rep["by_type"].items()]
    L += ["", "## Front matter", "",
          f"{rep['front_matter_pages']} of {rep['files']} files have front matter. Keys seen (files):", ""]
    L += [f"- `{k}`: {n}" for k, n in list(rep["front_matter_keys"].items())[:60]] or ["- none"]
    L += ["", "Mapped by `[import_kb] front_matter` (field: files that have it):", ""]
    L += [f"- {f}: {n} (keys tried: {', '.join(rep['front_matter_mapping'].get(f, [])[:6])})"
          for f, n in rep["mapped_fields"].items()]
    L += ["", "## Links", "", "| Style | Count |", "| --- | --- |"]
    L += [f"| {k} | {v} |" for k, v in rep["link_styles"].items()] or ["| none | 0 |"]
    rr = rep["raw_refs"]
    L += ["", f"- Links between pages of this KB: {rep['internal_links']}",
          f"- References to raw files: {rr['total']}; resolved against the {rep['kb_sources']} sources already in "
          f"the KB: **{rr['resolved']}**"
          + (f" ({', '.join(f'{k} {v}' for k, v in rr['by_method'].items())})" if rr["by_method"] else ""),
          f"- Pages with at least one resolved reference: {rep['pages_with_resolved_refs']}; pages with no "
          f"reference at all: {rep['pages_without_refs']}",
          f"- Q&A-shaped content: {rep['qa_pairs']} questions on {rep['qa_pages']} pages", ""]
    if rep.get("import"):
        im = rep["import"]
        L += ["## Import", ""]
        L += [f"- {k.replace('_', ' ')}: {v if not isinstance(v, list) else len(v)}" for k, v in im.items()
              if k not in ("missing_files", "deferred_files")]
        if im.get("missing_files"):
            L += ["", "Files gone from the folder since the last import (left search; history kept):", ""]
            L += [f"- `{x}`" for x in im["missing_files"][:200]]
        if im.get("deferred_files"):
            L += ["", f"Not imported this run ([import_kb] max_files_per_run): {len(im['deferred_files'])} files; "
                  "run the import again."]
        L.append("")
    if rep.get("seeds"):
        L += ["## Seeds written (nothing applied)", ""] + [f"- {k}: `{v}`" for k, v in rep["seeds"].items()] + [""]
    if rep["unresolved"]:
        L += ["## Unresolved references", "", "| Page | Style | Reference | Why |", "| --- | --- | --- | --- |"]
        L += [f"| {u['page']} | {u['style']} | `{u['ref'][:120]}` | {u['why']} |" for u in rep["unresolved"][:300]]
        if len(rep["unresolved"]) > 300 or rep.get("unresolved_truncated"):
            L.append(f"\n... and more: report.json lists up to 1000.")
        L.append("")
    if rep["skipped"]:
        L += ["## Skipped files", ""] + [f"- `{x['file']}`: {x['why']}" for x in rep["skipped"][:100]] + [""]
    if rep["errors"]:
        L += ["## Files that could not be read", ""] + [f"- `{x['file']}`: {x['error']}" for x in rep["errors"]] + [""]
    L += ["## Next steps", "",
          "1. Map front-matter keys that hold titles, dates or raw-file paths: `[import_kb] front_matter` "
          "(docs/IMPORT_KB.md).",
          "2. Ingest the raw files the unresolved references point to (the KB is rebuilt from raw data), then "
          "run the import again: more references resolve.",
          f"3. Import: `intelkb import-kb \"{rep['folder']}\" --name {rep['label']}` (a merge request).", ""]
    return "\n".join(L)


def summary_line(rep: dict) -> str:
    rr = rep["raw_refs"]
    s = (f"{rep['label']}: {rep['files']} files ({', '.join(f'{k} {v['count']}' for k, v in list(rep['by_type'].items())[:5])}), "
         f"{rep['front_matter_pages']} with front matter, links {sum(rep['link_styles'].values())}, "
         f"raw references {rr['resolved']}/{rr['total']} resolved, {rep['qa_pairs']} Q&A")
    if rep.get("import"):
        im = rep["import"]
        s += (f"; import: {im.get('new', 0)} new, {im.get('changed', 0)} changed, {im.get('unchanged', 0)} unchanged, "
              f"{len(im.get('missing_files') or [])} gone")
    return s


# ======================================================================== seeds
def seed_aliases(pages: list[Page], label: str) -> str:
    """Candidate alias table (docs/NAMES.md section 5): group,name,lang. One group per page or
    front-matter entity with at least two names."""
    from .names import lang_tag
    rows, seen = [], set()

    def group(names: list[str], gid: str) -> None:
        uniq = list(dict.fromkeys(n.strip() for n in names if isinstance(n, str) and 1 < len(n.strip()) <= 120))
        folds = {mdstore.fold(n) for n in uniq}
        if len(folds) < 2 or frozenset(folds) in seen:
            return
        seen.add(frozenset(folds))
        done = set()
        for n in uniq:
            if mdstore.fold(n) in done:
                continue
            done.add(mdstore.fold(n))
            rows.append((gid, n, lang_tag(n)))

    for i, p in enumerate(pages, 1):
        names = [p.title] + [str(a) for a in _as_list(p.fields.get("aliases"))]
        h1 = next((t for lv, t in p.headings if lv == 1), "")
        if h1:
            names.append(h1)
        group(names, f"{label}-{i:04d}")
        for j, ent in enumerate(_as_list(p.fields.get("entities")), 1):
            if isinstance(ent, dict):
                nm = ent.get("name") or ent.get("title")
                group([str(nm or "")] + [str(a) for a in _as_list(ent.get("aliases"))], f"{label}-{i:04d}-{j}")
    import csv
    import io
    buf = io.StringIO()
    buf.write(f"# Candidate alias table from imported KB '{label}' (AI-written, unverified). Review every row.\n"
              f"# Use it only after review: [names] alias_tables = [{{ path = \"...\", trusted = false, internal = true }}]\n")
    w = csv.writer(buf, lineterminator="\n")
    w.writerow(["group", "name", "lang"])
    w.writerows(rows)
    return buf.getvalue()


def seed_topics(pages: list[Page], label: str, max_depth: int = 3, max_children: int = 7) -> dict:
    """Suggested topic tree (wiki/_tree.yaml format) from the folder structure; flat KBs: from tags."""
    tree: dict = {}
    for p in pages:
        parts = list(PurePosixPath(p.rel).parent.parts)[:max_depth]
        node = tree
        for part in parts:
            node = node.setdefault(part, {"_pages": [], "_kids": {}})
            node["_pages"].append(p)
            node = node["_kids"]

    def build(name: str, node: dict, prefix: str) -> dict:
        tid = mdstore.slug(f"{prefix} {name}".strip(), 60) or mdstore.sha(prefix + name, 6)
        kw = list(dict.fromkeys(p.title for p in node["_pages"]))[:10]
        heads = list(dict.fromkeys(t for p in node["_pages"] for lv, t in p.headings if lv == 2))[:10]
        t = {"id": tid, "title": name, "keywords": kw, "headings": heads, "pages": len(node["_pages"])}
        kids = sorted(node["_kids"].items(), key=lambda kv: -len(kv[1]["_pages"]))
        if kids:
            t["subtopics"] = [build(k, v, tid) for k, v in kids[:max_children]]
            if len(kids) > max_children:
                t["note"] = f"{len(kids) - max_children} smaller sub-folders left out (cap {max_children})"
        return t

    topics = [build(k, v, "") for k, v in sorted(tree.items(), key=lambda kv: -len(kv[1]["_pages"]))]
    if len(topics) < 2:                                 # flat folder: tags shared by 2+ pages
        tags: dict[str, list[Page]] = {}
        for p in pages:
            for t in _as_list(p.fields.get("tags")):
                if isinstance(t, str) and t.strip():
                    tags.setdefault(t.strip(), []).append(p)
        for t, ps in sorted(tags.items(), key=lambda kv: -len(kv[1])):
            if len(ps) >= 2:
                topics.append({"id": mdstore.slug(t, 60) or mdstore.sha(t, 6), "title": t,
                               "keywords": list(dict.fromkeys(p.title for p in ps))[:10], "pages": len(ps)})
    return {"note": f"Suggested from imported KB '{label}' (folder structure and headings; AI-written, "
                    "unverified). Not applied: copy what fits into wiki/_tree.yaml (add types or entities), "
                    "or use it with `intelkb questions-draft --hints`.",
            "topics": topics[:25]}


def seed_question_hints(pages: list[Page], label: str, max_chars: int = 20000) -> str:
    L = [f"# Outline of an existing AI-built KB: {label}", "",
         "Folder structure, page titles and section headings (AI-written, unverified). Hints for drafting "
         "competency questions only; the questions must still be answerable from the raw sources.", ""]
    last = None
    for p in sorted(pages, key=lambda x: x.rel):
        folder = str(PurePosixPath(p.rel).parent)
        if folder != last:
            L += ["", f"## {folder if folder != '.' else '(top folder)'}"]
            last = folder
        heads = [t for lv, t in p.headings if lv in (2, 3)][:8]
        L.append(f"- {p.title}" + (f": {'; '.join(heads)}" if heads else ""))
        for q, _a, _s in p.qa[:5]:
            L.append(f"  - question in the page: {q}")
    text = "\n".join(L) + "\n"
    return text[:max_chars]


def seed_eval(pages: list[Page], label: str) -> list[dict]:
    """Candidate eval questions (eval/questions format), marked not frozen and not for the held-out set."""
    out = []
    for p in pages:
        expect = sorted({r.source_id for r in p.refs if r.source_id})
        for q, a, sec in p.qa:
            item = {"q": q, "type": "single_fact", "status": "candidate", "frozen": False, "heldout": False,
                    "written_from": f"imported-kb:{label} (AI-written; check against the raw sources before use)",
                    "source_page": p.rel + (f" > {sec}" if sec else "")}
            if a:
                item["reference_answer"] = a
            if expect:
                item["expect_any"] = expect
            out.append(item)
    return out


def write_seeds(out_dir: Path, pages: list[Page], label: str, which: list[str]) -> dict:
    d = out_dir / "seeds"
    d.mkdir(parents=True, exist_ok=True)
    made = {}
    if "aliases" in which:
        p = d / "aliases_candidates.csv"
        p.write_text(seed_aliases(pages, label), encoding="utf-8", newline="\n")
        made["aliases"] = str(p)
    if "topics" in which:
        p = d / "suggested_tree.yaml"
        p.write_text(yaml.safe_dump(seed_topics(pages, label), allow_unicode=True, sort_keys=False, width=110),
                     encoding="utf-8", newline="\n")
        made["topics"] = str(p)
    if "questions" in which:
        p = d / "questions_hints.md"
        p.write_text(seed_question_hints(pages, label), encoding="utf-8", newline="\n")
        made["questions"] = str(p)
    if "eval" in which:
        p = d / "eval_candidates.yaml"
        head = (f"# Candidate eval questions from imported KB '{label}' (Q&A-shaped content; AI-written).\n"
                "# NOT frozen and NOT for the held-out set: questions for a fair test come from the raw documents.\n"
                "# Check each answer against the raw sources, fix it, then copy what is good into eval/questions.yaml.\n")
        p.write_text(head + yaml.safe_dump(seed_eval(pages, label), allow_unicode=True, sort_keys=False, width=110),
                     encoding="utf-8", newline="\n")
        made["eval"] = str(p)
    return made


# ======================================================================== the command
def out_dir(kb, label: str) -> Path:
    o = opts(kb.s)
    base = kb.s.resolve(o["report_dir"]) / kb.name if o["report_dir"] else kb.s.kb_index(kb.name).parent / "import_kb"
    return base / label


def _state_path(kb, label: str) -> Path:
    return out_dir(kb, label) / "state.json"


def _state(kb, label: str) -> dict:
    p = _state_path(kb, label)
    try:
        return json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    except ValueError:
        return {}


def _save_state(kb, label: str, st: dict) -> None:
    p = _state_path(kb, label)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text(json.dumps(st, indent=1, ensure_ascii=False, default=str), encoding="utf-8")


def origin_key(label: str, rel: str) -> str:
    return f"{ORIGIN_KIND}:{label}:{rel}"


def imported_sources(registry, label: str | None = None) -> dict[str, dict]:
    """source id -> record of imported pages (of one label)."""
    from .sources import is_imported
    out = {}
    for sid in registry.all_ids():
        rec = registry.record(sid) or {}
        if is_imported(rec) and (label is None or (rec.get("imported_kb") or {}).get("label") == label):
            out[sid] = rec
    return out


def _parse_fn(kb):
    from . import isolate

    def parse(path: Path):
        sha = mdstore.file_sha(path)
        return isolate.parse_file(kb, path, "imported-kb-parse:" + _norm_path(str(path)), sha)
    return parse


def scan(kb, folder: Path, label: str, o: dict) -> tuple[list[Page], list[dict], dict]:
    root = Path(folder).resolve()
    pages, skipped = scan_folder(root, o, _parse_fn(kb))
    idx = SourceIndex(kb.registry)
    for p in pages:
        for r in p.refs:
            idx.resolve(r, p.path)
    rep = build_report(label, root, pages, skipped, idx.count, o)
    rep["kb"] = kb.name
    return pages, skipped, rep


def _write_report(kb, label: str, rep: dict) -> dict:
    d = out_dir(kb, label)
    d.mkdir(parents=True, exist_ok=True)
    (d / "report.json").write_text(json.dumps(rep, indent=1, ensure_ascii=False, default=str), encoding="utf-8")
    (d / "report.md").write_text(report_md(rep), encoding="utf-8", newline="\n")
    return {"report_md": str(d / "report.md"), "report_json": str(d / "report.json")}


def _record_for(page: Page, label: str, o: dict, today: str) -> tuple[dict, list[dict], list[dict]]:
    meta = {"label": label, "rel_path": page.rel, "layer": o["layer"], "originator": f"{ORIGIN_KIND}:{label}",
            "trust": "unverified (AI-written; never counts toward verification)"}
    keep = {k: page.fields[k] for k in ("title", "date", "tags", "aliases", "id") if k in page.fields}
    if keep:
        meta["front_matter"] = json.loads(json.dumps(keep, default=str, ensure_ascii=False))
    based, unresolved = [], []
    seen = set()
    for r in page.refs:
        if r.internal:
            continue
        if r.source_id:
            if r.source_id not in seen:
                seen.add(r.source_id)
                based.append({"source_id": r.source_id, "ref": r.target[:300], "style": r.style, "method": r.method})
        else:
            unresolved.append({"ref": r.target[:300], "style": r.style, "why": r.note})
    return meta, based, unresolved[:100]


def _apply_page(reg, page: Page, label: str, o: dict, today: str, kb_reg) -> str:
    """Save one page in the branch's registry. Returns new | changed | unchanged | updated | empty."""
    from .parsers import Parsed
    from .language import detect
    key = origin_key(label, page.rel)
    origin = {"kind": ORIGIN_KIND, "key": key, "path": str(page.path), "url": page.path.as_uri(),
              "label": label, "rel_path": page.rel}
    if not page.segments:
        return "empty"
    before = reg.record(_sid(key))
    parsed = Parsed(list(page.segments), page.parser)
    original = {"original_sha256": page.sha256, "original_size": page.size, "original_store": "not_kept"}
    snap, is_new = reg.save(origin, parsed, page.content_sha, page.title, {"language": detect(page.text)}, original)
    rec = reg.record(snap.source_id)
    old = json.dumps(rec, sort_keys=True, default=str)
    meta, based, unresolved = _record_for(page, label, o, today)
    prev = rec.get("imported_kb") or {}
    if prev.get("imported_at") and not is_new:
        meta["imported_at"] = prev["imported_at"]
    else:
        meta["imported_at"] = today
    rec["imported_kb"] = meta
    rec["source_class"] = "synthesis"
    rec["source_info_manual"] = True          # classify-sources leaves it alone
    rec["based_on"] = based
    if unresolved:
        rec["based_on_unresolved"] = unresolved
    else:
        rec.pop("based_on_unresolved", None)
    items = []                                  # citation notes ("based on items: ...") for item sources
    for b in based:
        r2 = kb_reg.record(b["source_id"]) or {}
        if r2.get("source_class") == "item" and r2.get("item_id"):
            items.append({"item_type": r2.get("item_type"), "item_id": str(r2["item_id"]), "anchors": []})
    if items:
        rec["mentions"] = items
    else:
        rec.pop("mentions", None)
    for k in ("item_type", "item_id", "item_fields", "item_warning"):
        rec.pop(k, None)
    if json.dumps(rec, sort_keys=True, default=str) != old:
        (reg.dir(snap.source_id) / "source.yaml").write_text(
            yaml.safe_dump(rec, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    if is_new:
        return "new" if before is None else "changed"
    return "unchanged" if json.dumps(rec, sort_keys=True, default=str) == old else "updated"


def _sid(key: str) -> str:
    from .sources import source_id_for
    return source_id_for(key)


def _mark_missing(reg, existing: dict[str, dict], present: set[str], today: str) -> list[str]:
    gone = []
    for sid, rec in existing.items():
        meta = rec.get("imported_kb") or {}
        rel = meta.get("rel_path")
        if rel in present:
            if meta.get("missing_since"):
                meta.pop("missing_since", None)
                _write_rec(reg, sid, rec)
            continue
        gone.append(rel)
        if not meta.get("missing_since"):
            meta["missing_since"] = today
            _write_rec(reg, sid, rec)
    return sorted(x for x in gone if x)


def _write_rec(reg, sid: str, rec: dict) -> None:
    (reg.dir(sid) / "source.yaml").write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True),
                                              encoding="utf-8", newline="\n")


def _extract(kb, repo: Path, sids: list[str], date_of: dict[str, str | None], res: dict) -> None:
    """[import_kb] extract_facts: candidates from imported pages (reviewed by a person like any change)."""
    from . import facts
    from .cite import Citer
    from .llm import BudgetExceeded
    from .sources import Registry
    reg = Registry(repo)
    reg.max_segment_chars = kb.registry.max_segment_chars
    citer = Citer(reg)
    llm = kb.shared.llm
    for sid in sids:
        snap = reg.snapshot(sid)
        prev = facts.unfinished(repo, sid, snap.version)
        p = repo / "candidates" / f"{sid}.yaml"
        if p.exists() and prev is None:
            d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
            if int(d.get("version") or 0) >= snap.version:
                continue
        day = date_of.get(sid)
        try:
            data = facts.extract(llm, snap, kb.ontology, citer, (day, "imported_front_matter") if day else None,
                                 previous=prev)
        except BudgetExceeded:
            res["facts_stopped"] = "LLM call budget reached; the next import continues"
            break
        stopped = data.pop("stopped", None)
        rec = reg.record(sid) or {}
        data["imported_kb"] = (rec.get("imported_kb") or {}).get("label")
        data["based_on"] = [b["source_id"] for b in rec.get("based_on") or []]
        facts.save_candidates(repo, data)
        res["fact_candidates"] = res.get("fact_candidates", 0) + len(data.get("candidates") or [])
        if stopped == "budget":
            res["facts_stopped"] = "LLM call budget reached; the next import continues"
            break


def open_import_branch(kb, label: str) -> dict | None:
    from . import proposals
    for rec in proposals.load_records(kb, "open"):
        if rec.get("kind") == "import_kb" and rec.get("label") == label:
            return rec
    return None


def run(kb, folder: str | Path | None, label: str, dry_run: bool | None = None, seeds: list[str] | None = None,
        merge_local: bool = False, budget: int | None = None, log=None) -> dict:
    """`intelkb import-kb`. dry_run None: dry run on the first run of a label, import afterwards.
    The caller holds the KB write lock for a real import (cli.py)."""
    if not valid_label(label):
        raise ValueError("--name must be 1-41 letters, digits, - or _ (it becomes part of every source key)")
    fe = folder_entry(kb.s, label)
    folder = folder or fe.get("path")
    if not folder:
        raise ValueError(f"no folder given and no [[import_kb.folders]] entry named '{label}'")
    root = Path(str(folder)).expanduser()
    if not root.is_dir():
        raise ValueError(f"not a folder: {root}")
    o = opts(kb.s, fe)
    if seeds is not None:
        o["seeds"] = list(SEEDS) if "all" in seeds else [x for x in seeds if x in SEEDS]
    st = _state(kb, label)
    first = False
    if dry_run is None:
        first = o["always_dry_run_first"] and not st.get("dry_run_done") and not imported_sources(kb.registry, label)
        dry_run = first
    pages, skipped, rep = scan(kb, root, label, o)
    rep["dry_run"] = bool(dry_run)
    out = {"label": label, "kb": kb.name, "dry_run": bool(dry_run), "first_run_dry": first}
    if o["seeds"]:
        rep["seeds"] = write_seeds(out_dir(kb, label), pages, label, o["seeds"])
    if dry_run:
        out.update(_write_report(kb, label, rep))
        st.update(dry_run_done=True, last_dry_run=rep["scanned_at"], folder=str(root.resolve()))
        _save_state(kb, label, st)
        out["summary"] = summary_line(rep)
        out["report"] = rep
        if first:
            out["note"] = ("First run of this label: dry run only. Read the report, map front-matter keys if needed "
                           "([import_kb] front_matter), then run the same command again to import.")
        return out
    waiting = open_import_branch(kb, label)
    if waiting:
        out.update(_write_report(kb, label, rep))
        out.update(summary=summary_line(rep), waiting=waiting["branch"], merge_request=waiting.get("url"),
                   note="An import of this label is still waiting for review; merge or close it first.")
        return out
    res = _import(kb, root, label, pages, o, merge_local, budget, log)
    rep["import"] = res["counts"]
    out.update(_write_report(kb, label, rep))
    out.update(branch=res["branch"], merge_request=res["merge_request"], summary=summary_line(rep),
               merged_locally=res.get("merged_locally", False))
    out["report"] = rep
    st.update(dry_run_done=True, last_import=rep["scanned_at"], folder=str(root.resolve()), counts=res["counts"],
              branch=res["branch"])
    _save_state(kb, label, st)
    return out


def _import(kb, root: Path, label: str, pages: list[Page], o: dict, merge_local: bool, budget: int | None,
            log) -> dict:
    from . import access, kblog, proposals
    from .gitops import open_merge_request
    from .sources import Registry
    g = kb.git
    today = dt.date.today().isoformat()
    counts: dict = {"new": 0, "changed": 0, "unchanged": 0, "updated": 0, "empty": 0, "failed": 0,
                    "missing_files": [], "deferred_files": []}
    existing = imported_sources(kb.registry, label)
    by_rel = {(r.get("imported_kb") or {}).get("rel_path"): (sid, r) for sid, r in existing.items()}
    cap = o["max_files_per_run"]
    todo, work = [], 0
    for p in pages:
        sid_rec = by_rel.get(p.rel)
        changed = not sid_rec or (sid_rec[1].get("versions") or [{}])[-1].get("content_sha") != p.content_sha
        if changed:
            if cap and work >= cap:
                counts["deferred_files"].append(p.rel)
                continue
            work += 1
        todo.append(p)
    stem = f"import-kb/{label}-{today}"
    branch, n = stem, 2
    while g.remote_head(branch) is not None or g.rev(branch) is not None:
        branch, n = f"{stem}-{n}", n + 1
    base_commit = g.rev(g.main)
    url, made = None, False
    new_sids: list[str] = []
    date_of: dict[str, str | None] = {}
    with g.worktree(branch) as wt:
        reg = Registry(wt.path)
        reg.max_segment_chars = kb.registry.max_segment_chars
        reg.labels = lambda origin: access.ingest_labels(kb.s, origin)
        for p in todo:
            try:
                what = _apply_page(reg, p, label, o, today, kb.registry)
            except Exception as e:                         # noqa: BLE001  one bad file never stops the import
                counts["failed"] += 1
                counts.setdefault("errors", []).append(f"{p.rel}: {type(e).__name__}: {str(e)[:160]}")
                continue
            counts[what] += 1
            sid = _sid(origin_key(label, p.rel))
            date_of[sid] = str(p.fields.get("date"))[:10] if p.fields.get("date") else None
            if what in ("new", "changed"):
                new_sids.append(sid)
        counts["missing_files"] = _mark_missing(reg, existing, {p.rel for p in pages}, today)
        if o["extract_facts"]:
            llm = kb.shared.llm
            old_calls, old_budget = llm.calls, llm.budget
            llm.calls, llm.budget = 0, budget if budget is not None else kb.s.get("limits.llm_calls_per_night", 2000)
            kb.activate_schema()
            try:
                want = [sid for sid in date_of if (reg.record(sid) or {}).get("current_version")]
                _extract(kb, wt.path, want, date_of, counts)
            finally:
                llm.calls, llm.budget = old_calls, old_budget
        title = (f"Import of AI-built KB '{label}': {counts['new']} new, {counts['changed']} changed, "
                 f"{len(counts['missing_files'])} gone (unverified)")
        made = wt.commit_all(title)
        if made:
            wt.push(branch)
            body = (f"Pages from the AI-built knowledge base **{label}** (`{root}`), imported as **unverified "
                    f"synthesis material** (search layer `{o['layer']}`). Merging makes them searchable for agents, "
                    "labelled unverified. They never count as approved facts or as corroboration.\n\n"
                    + "\n".join(f"- {k.replace('_', ' ')}: {len(v) if isinstance(v, list) else v}"
                                for k, v in counts.items() if k != "errors")
                    + "\n\nReport (on the KB PC): `" + str(out_dir(kb, label) / "report.md") + "`"
                    + proposals.footer(proposals.describe_base(g, base_commit, branch)))
            try:
                url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                         f"[{kb.name}] import AI-built KB '{label}' (unverified)", body)
            except Exception as e:                         # noqa: BLE001
                if log is not None:
                    log.failed.append({"source": f"merge request {branch}", "error": str(e)})
    res = {"branch": None, "merge_request": None, "counts": counts}
    if not made:
        return res
    proposals.record_branch(kb, branch, "import_kb", base_commit, title, url, {"label": label})
    if merge_local and not g.has_remote:
        g.checkout_main()
        g.git("merge", "--ff-only", branch)
        res["merged_locally"] = True
    kblog.log_event(kb, "import", f"{branch}: AI-built KB '{label}': {counts['new']} new, {counts['changed']} "
                    f"changed, {len(counts['missing_files'])} gone"
                    + (" merged locally" if res.get("merged_locally") else " proposed for review"))
    try:
        if g.current() == g.main and g.dirty() and g.commit_all(f"Log: import of '{label}'"):
            g.push_main()
    except Exception:                                      # noqa: BLE001
        pass
    res.update(branch=branch, merge_request=url)
    return res

"""Search index (rebuildable, not in Git): one LanceDB table 'items' per KB.

Rows come from every layer:  wiki | concept | finding | working | verified | candidate | card | document | imported
Full-text indexes (BM25), all built on match keys from textnorm.py (Hebrew/Arabic/Persian aware):
  text_norm  exact word forms (ICU word segmentation when available, no stemming, positions)
  text_lex   light morphology: Hebrew prefixes (ו ה ב ל מ ש כ) stripped, Arabic article/conjunction
             prefixes, Persian half-space split forms and plural suffix
  names      n-grams of names and aliases (spelling variants, transliterations)
Vectors live in a second table 'vectors': one row per embedding window of a passage
(embed.py windows), mapped back to the passage; a passage scores by its best window.
The displayed 'text' column is never changed. Updates are incremental per group.

Document passages (J4) are cut inside one snapshot segment, so a passage never crosses a page,
slide or sheet (PDF segments are one page each): at paragraph and sentence boundaries, with a
sentence-level overlap; a short tail joins the passage before it; a split table repeats its header
row. The page number is in the hit's extra (page / slide).
Document context (A4, [search] doc_context = "card"): the document card's first sentences and main
names go in front of every passage of that document for the embedding windows and the keyword
columns (the displayed text stays the original passage). No extra model call: the card exists.
Learned-sparse lane (J1, [search] sparse_lane): BGE-M3 token weights per window in a third table
'sparse', scored through an inverted index (numpy), never a Python loop over passages.
"""
from __future__ import annotations

import json
import re
from pathlib import Path

import pyarrow as pa
import yaml

from . import indexgen as gen
from . import mdstore, textnorm
from .cards import load as load_card
from .embed import Embedder
from .entities import EntityStore, fact_sentence
from .sources import Registry

FLUSH_ROWS = 2000      # queued rows written per batch (one delete + one add per table)
TABLE = "items"
VTABLE = "vectors"
STABLE = "sparse"            # learned-sparse weights per window (J1)
INDEX_FORMAT = 3              # bump when columns or chunking change: the index rebuilds itself


class IndexDamaged(RuntimeError):
    """The search index cannot be read (truncated or missing data file). Rebuildable; the KB
    itself (Git) is fine. The message says what to run."""

    def __init__(self, kb: str | None, detail: str):
        self.kb, self.detail = kb, detail
        what = f"--kb {kb}" if kb else "--all"
        super().__init__(f"search index damaged ({detail}); run: intelkb index {what} --rebuild "
                         f"(facts, entities and sources still work)")


_DAMAGE = ("lanceerror(io)", "failed to fill whole buffer", "corrupt", "no such file", "not found: ",
           "object at location", "unexpected end", "invalid data", "checksum", "data file")


def _is_damage(e: BaseException) -> bool:
    """True when an error reading the index means its files are damaged (not: disk full, no
    permission, or a missing full-text index on one column, which are other faults)."""
    if isinstance(e, IndexDamaged):
        return True
    if isinstance(e, OSError):
        return e.errno not in (28, 122, 13, 30)     # ENOSPC, EDQUOT, EACCES, EROFS: not damage
    if isinstance(e, EOFError):
        return True
    m = str(e).lower()
    return any(t in m for t in _DAMAGE) and "inverted index" not in m and "fts index" not in m


def _now() -> str:
    import datetime as _dt
    return _dt.datetime.now().isoformat(timespec="seconds")


def _repo_head(repo: Path) -> str:
    try:
        import subprocess
        r = subprocess.run(["git", "rev-parse", "HEAD"], cwd=str(repo), capture_output=True,
                           encoding="utf-8", errors="replace", timeout=20)
        return r.stdout.strip() if r.returncode == 0 else ""
    except Exception:
        return ""


def _chunks(text: str, size: int, overlap: int) -> list[str]:
    """Fixed-size character windows (chunk_split = "chars": the old behaviour, kept to compare)."""
    if len(text) <= size:
        return [text]
    out, i = [], 0
    while i < len(text):
        out.append(text[i : i + size])
        if i + size >= len(text):
            break
        i += size - overlap
    return out


_SENT = re.compile(r"(?<=[.!?\u061F\u06D4\u05C3;:])\s+|\n")      # . ! ? Arabic ? Urdu/Persian full stop, sof pasuq


def _units(text: str, size: int) -> list[str]:
    """Paragraphs, then sentences, then words, then characters: every unit fits in size."""
    out: list[str] = []
    for para in re.split(r"\n\s*\n", text):
        para = para.strip()
        if not para:
            continue
        if len(para) <= size:
            out.append(para)
            continue
        for sent in (x.strip() for x in _SENT.split(para)):
            if not sent:
                continue
            if len(sent) <= size:
                out.append(sent)
                continue
            cur = ""
            for w in sent.split(" "):
                while len(w) > size:                       # a "word" longer than a passage (tables, codes)
                    if cur:
                        out.append(cur); cur = ""
                    out.append(w[:size]); w = w[size:]
                if cur and len(cur) + 1 + len(w) > size:
                    out.append(cur); cur = w
                else:
                    cur = f"{cur} {w}" if cur else w
            if cur:
                out.append(cur)
    return out


def chunk_text(text: str, size: int = 1800, overlap: int = 200, min_tail: int = 300) -> list[str]:
    """Passages of one segment (J4): packed paragraph/sentence units up to `size` characters; the next
    passage starts with the last units of the one before (up to `overlap` characters); a tail
    shorter than `min_tail` joins the passage before it; a split markdown table repeats its header."""
    text = (text or "").strip()
    if len(text) <= size:
        return [text] if text else []
    lines = text.splitlines()
    header = ""
    if len(lines) >= 2 and lines[0].lstrip().startswith("|") and re.match(r"^\s*\|?\s*:?-{2,}", lines[1]):
        header = lines[0] + "\n" + lines[1]
    units = _units(text, max(50, size - len(header) - 1))
    chunks: list[list[str]] = []
    cur: list[str] = []
    for u in units:
        if cur and len("\n".join(cur)) + 1 + len(u) > size:
            chunks.append(cur)
            keep: list[str] = []
            for prev in reversed(cur):                   # sentence-level overlap
                if len("\n".join([prev, *keep])) > overlap:
                    break
                keep.insert(0, prev)
            if keep and len("\n".join([*keep, u])) > size:
                keep = []
            cur = [*keep, u]
        else:
            cur.append(u)
    if cur:
        chunks.append(cur)
    out = ["\n".join(c) for c in chunks]
    if len(out) >= 2 and len(out[-1]) < min_tail:      # short tail: join the passage before it
        tail_units = [u for u in chunks[-1] if u not in chunks[-2]]
        merged = "\n".join([*chunks[-2], *tail_units])
        if len(merged) <= int(size * 1.25):
            out[-2:] = [merged]
    if header:
        out = [c if i == 0 or c.startswith(header) else (header + "\n" + c if c.lstrip().startswith("|") else c)
               for i, c in enumerate(out)]
    return out


def page_of(anchor: str) -> dict:
    """{'page': 12} / {'slide': 3} from a segment anchor (p12.s4, slide3.s1); {} otherwise."""
    m = re.match(r"^p(\d+)\.", anchor or "")
    if m:
        return {"page": int(m.group(1))}
    m = re.match(r"^slide(\d+)\.", anchor or "")
    return {"slide": int(m.group(1))} if m else {}


def card_context(card: dict | None, max_chars: int = 300, max_names: int = 8) -> tuple[str, str]:
    """(context sentence(s), main names) from a document card, for A4. Empty when no card."""
    if not card:
        return "", ""
    summary = re.sub(r"\s+", " ", str(card.get("summary") or "")).strip()
    sents = re.split(r"(?<=[.!?\u061F\u06D4])\s+", summary)
    ctx = ""
    for s_ in sents[:3]:
        if ctx and len(ctx) + 1 + len(s_) > max_chars:
            break
        ctx = f"{ctx} {s_}".strip()
    ctx = ctx[:max_chars]
    names = []
    for e in card.get("entities") or []:
        n = e.get("name") if isinstance(e, dict) else e
        if n and str(n) not in names:
            names.append(str(n))
    title = str(card.get("title") or "").strip()
    if title and ctx:
        ctx = f"{title}: {ctx}"
    return ctx, ", ".join(names[:max_names])


class Index:
    """One KB's search index. Reads come from the generation named in index/CURRENT; writes go to
    that same generation, or to a new one being built beside it (indexgen.py) when the embedding
    model, its files or the index settings changed, or on `intelkb index --rebuild`. The new
    generation is switched in only when complete; the old one stays as PREVIOUS for rollback."""

    def __init__(self, path: Path, embedder: Embedder, chunk_chars: int = 1800, overlap: int = 200,
                 config_tag: str = "", keep_versions_hours: float = 24.0, chunk_split: str = "sentence",
                 min_tail: int = 300, doc_context: str = "card", context_chars: int = 300):
        import lancedb

        self._lancedb = lancedb
        self.path = Path(path)                                # index root (data/<kb>/index)
        self.path.mkdir(parents=True, exist_ok=True)
        self.emb = embedder
        self.size, self.overlap = chunk_chars, overlap
        self.keep_versions_hours = float(keep_versions_hours)
        self.model = f"{embedder.mode}:{embedder.model_id}:{embedder.dim}:w{embedder.max_tokens}" + \
            (":sparse" if getattr(embedder, "sparse_enabled", False) else "")      # J1: sparse on/off rebuilds
        self._config_tag = config_tag
        self._chunk_split = str(chunk_split or "sentence")   # sentence (J4) | chars (old fixed windows)
        self._min_tail = int(min_tail or 0)                  # J4: shorter last passages join the one before
        self._set_config_id()
        self.doc_context = doc_context                       # A4: card | off (changes re-index per document)
        self.context_chars = context_chars
        self._sparse_cache: tuple | None = None              # (generation, table version, arrays): sparse lane
        self._reader: gen.Reader | None = None
        self._repo_head = ""
        self._dirty = False
        self._pending: dict[str, list[dict]] = {}     # group -> rows queued for finish()
        self.building = False                             # writes go to a generation being built
        self._prepared = False                            # write target checked under the write lock
        self._prepared_mtime = -1                         # ... for this CURRENT (its mtime)
        self.gen_name, self.gen_path, self.db, self.state_file = None, None, None, None
        self.state = {"groups": {}}
        cur = self._current_name()
        gen.process_pending(self.path, keep={c for c in (cur, gen.read_pointer(self.path, gen.PREVIOUS)) if c})
        # Opening never creates or switches anything (the MCP server only reads). The first write
        # decides, under the KB write lock, whether to write into CURRENT, start the first
        # generation, or build a new one beside CURRENT (_prepare_write).
        if cur is not None:
            state = gen.read_json(gen.gen_dir(self.path, cur) / "state.json")
            self._use_write(cur, state, stamp=self._fits(state))
        self._read_name, self._read_mtime = None, -1
        self.rdb = None

    def _set_config_id(self) -> None:
        """Fingerprint of everything that decides the index: model (+ sparse head), chunking (incl.
        J4's split mode and tail merge), format and model files. A change -> a new generation (J2)."""
        self.config_id = gen.sha({"model": self.model, "chunk": self.size, "overlap": self.overlap,
                                  "split": self._chunk_split, "min_tail": self._min_tail,
                                  "format": INDEX_FORMAT, "tag": self._config_tag})[:16]

    @property
    def chunk_split(self) -> str:
        return self._chunk_split

    @chunk_split.setter
    def chunk_split(self, value: str) -> None:            # set after opening (older callers): re-fingerprint
        self._chunk_split = str(value or "sentence")
        self._set_config_id()
        self._prepared = False

    @property
    def min_tail(self) -> int:
        return self._min_tail

    @min_tail.setter
    def min_tail(self, value: int) -> None:
        self._min_tail = int(value or 0)
        self._set_config_id()
        self._prepared = False

    def _fits(self, state: dict) -> bool:
        """Was this generation built with the model, model files and index settings in use now?"""
        if state.get("config_id"):
            return state["config_id"] == self.config_id
        # index from before generations: adopt it if model and format fit
        return state.get("embedding_model") in (None, self.model) and \
            (not state.get("groups") or state.get("index_format") == INDEX_FORMAT)

    @property
    def needs_rebuild(self) -> bool:
        """True when the generation in use was built with other settings or another model."""
        if self.building:
            return True
        cur = self._current_name()
        return cur is not None and not self._fits(gen.read_json(gen.gen_dir(self.path, cur) / "state.json"))

    def _prepare_write(self) -> None:
        """Pick where writes go, under the KB write lock (one writer at a time):
        no index yet -> a first generation, switched in at once; CURRENT fits -> write into it
        (following a switch or rollback made by another process); else -> build beside it."""
        if self.building or (self._prepared and gen.pointer_mtime(self.path) == self._prepared_mtime):
            return                                # CURRENT unchanged since the last check
        from .locks import write_lock

        with write_lock(self.path.parent / ".write.lock", self.lock_timeout_s, "index"):
            cur = self._current_name()
            if cur is None:
                name = gen.new_name(self.config_id)
                (self.path / name).mkdir(parents=True, exist_ok=True)
                self._use_write(name, {})
                self.save_state()
                gen.write_pointer(self.path, name)
                self._write_genfile(final=False)
            else:
                state = gen.read_json(gen.gen_dir(self.path, cur) / "state.json")
                if not self._fits(state):
                    self._begin_build(resume=True)
                else:                                     # state from disk: another process may have written
                    self._use_write(cur, state)
        self._prepared = True
        self._prepared_mtime = gen.pointer_mtime(self.path)

    # ---- generations (indexgen.py)
    def _use_write(self, name: str, state: dict, stamp: bool = True) -> None:
        self.gen_name = name
        self.gen_path = gen.gen_dir(self.path, name)
        self.db = self._lancedb.connect(str(self.gen_path))
        self.state_file = self.gen_path / "state.json"
        self.state = dict(state or {})
        if not stamp:                                     # opened for reading/checks; a write rebuilds
            self.state.setdefault("groups", {})
            return
        self.state["embedding_model"] = self.model
        self.state["index_format"] = INDEX_FORMAT
        self.state["config_id"] = self.config_id
        self.state.setdefault("groups", {})

    def _begin_build(self, resume: bool) -> None:
        """Write into a generation being built (resume one for the same config after a crash)."""
        keep = {self._current_name(), gen.read_pointer(self.path, gen.PREVIOUS)}
        target = None
        for d in reversed(gen.generations(self.path)):
            if not gen.is_building(d) or d.name in keep:
                continue
            if resume and target is None and gen.read_json(d / gen.BUILDFILE).get("config_id") == self.config_id:
                target = d                                # checkpoint: state.json lists groups written
            else:
                gen.delete_generation(self.path, d.name)  # stale build for other settings
        if target is None:
            target = self.path / gen.new_name(self.config_id)
            target.mkdir(parents=True, exist_ok=True)
            (target / gen.BUILDING).write_text("", encoding="utf-8")
            (target / gen.BUILDFILE).write_text(json.dumps(
                {"config_id": self.config_id, "model": self.model, "index_format": INDEX_FORMAT,
                 "started": _now()}, indent=1), encoding="utf-8")
            state = {}
        else:
            state = gen.read_json(target / "state.json")
        self._use_write(target.name, state)
        self.building = True

    def _current_name(self) -> str | None:
        return gen.read_pointer(self.path) or (gen.LEGACY if gen.has_legacy_tables(self.path) else None)

    def _refresh_read(self) -> None:
        """Open the generation named in CURRENT; reopen when a new one was switched in (server)."""
        mt = gen.pointer_mtime(self.path)
        if self.rdb is not None and mt == self._read_mtime:
            return
        name = self._current_name()
        self._read_mtime = mt
        if name == self._read_name and self.rdb is not None:
            return
        self._read_name = name
        if name is None:
            self.rdb = None
        elif not self.building and name == self.gen_name:
            self.rdb = self.db
        else:
            self.rdb = self._lancedb.connect(str(gen.gen_dir(self.path, name)))
        if self._reader is None:
            try:
                self._reader = gen.Reader(self.path)
            except OSError:
                self._reader = None
        if self._reader is not None:
            self._reader.set(name)

    def _rexists(self, name: str = "items") -> bool:
        self._refresh_read()
        return self.rdb is not None and self._exists(name, self.rdb)

    def _rtable(self, name: str = "items"):
        self._refresh_read()
        return self.rdb.open_table(name)

    def _write_genfile(self, final: bool) -> None:
        d = self.gen_path
        info = {"name": self.gen_name, "id": gen.sha([self.config_id, self._repo_head])[:16],
                "config_id": self.config_id, "model": self.model, "index_format": INDEX_FORMAT,
                "settings": {"chunk_chars": self.size, "chunk_overlap": self.overlap,
                             "chunk_split": self._chunk_split, "chunk_min_tail": self._min_tail,
                             "doc_context": self.doc_context},
                "repo_head": self._repo_head, "written": _now(), "complete": final}
        if final:
            info["stats"] = {"rows": self._count(TABLE), "vectors": self._count(VTABLE),
                             **gen.folder_stats(d)}
            info["artifacts"] = gen.artifact_hashes(d)
        (d / gen.GENFILE).write_text(json.dumps(info, indent=1), encoding="utf-8")

    def _count(self, name: str) -> int:
        try:
            return self.db.open_table(name).count_rows() if self._exists(name) else 0
        except Exception:
            return 0

    def _finalize(self) -> dict:
        """The build is complete: record it and switch CURRENT to it in one step."""
        from .locks import write_lock

        self.optimize()
        self._write_genfile(final=True)
        (self.gen_path / gen.BUILDING).unlink(missing_ok=True)
        with write_lock(self.path / ".switch.lock", 60, "index switch"):
            old = self._current_name()
            if old and old != self.gen_name:
                gen.write_pointer(self.path, old, gen.PREVIOUS)
            gen.write_pointer(self.path, self.gen_name)
        self.building = False
        self._read_name, self._read_mtime = None, -1
        self._refresh_read()
        return {"switched_to": self.gen_name, "previous": old, "deleted": self.prune()}

    def prune(self) -> list[str]:
        """Delete generations other than CURRENT and PREVIOUS (later, if a process still reads one)."""
        cur, prev = self._current_name(), gen.read_pointer(self.path, gen.PREVIOUS)
        keep = {c for c in (cur, prev, self.gen_name) if c}
        own = self._reader.path if self._reader else None
        busy = gen.live_reader_gens(self.path, exclude=own)
        deleted = []
        for d in gen.generations(self.path):
            if d.name in keep or gen.is_building(d):
                continue
            if gen.delete_generation(self.path, d.name, protect=busy):
                deleted.append(d.name)
        if gen.LEGACY not in keep and gen.LEGACY not in busy and gen.has_legacy_tables(self.path):
            if gen.delete_legacy_tables(self.path):
                deleted.append("(tables from before generations)")
        deleted += gen.process_pending(self.path, keep=keep, own_reader=own)
        return deleted

    def rollback(self) -> dict:
        """Switch back to PREVIOUS (one step); the generation in use becomes PREVIOUS."""
        from .locks import write_lock

        with write_lock(self.path / ".switch.lock", 60, "index rollback"):
            cur, prev = self._current_name(), gen.read_pointer(self.path, gen.PREVIOUS)
            d = gen.gen_dir(self.path, prev)
            if not prev or d is None or not d.exists() or gen.is_building(d):
                return {"rolled_back": False, "reason": "no complete previous generation"}
            gen.write_pointer(self.path, cur or "", gen.PREVIOUS)
            gen.write_pointer(self.path, prev)
        self._read_name, self._read_mtime = None, -1
        if not self.building:                     # a later write re-checks (prev may need a rebuild)
            st = gen.read_json(gen.gen_dir(self.path, prev) / "state.json")
            self._use_write(prev, st, stamp=self._fits(st))
            self._prepared = False
        self._refresh_read()
        return {"rolled_back": True, "current": prev, "previous": cur}

    def stats(self) -> dict:
        """For doctor and the digest: which generation is in use, its files, sizes and table versions."""
        cur, prev = self._current_name(), gen.read_pointer(self.path, gen.PREVIOUS)
        d = gen.gen_dir(self.path, cur) if cur else None
        out = {"current": cur, "previous": prev, "building": [p.name for p in gen.generations(self.path)
                                                              if gen.is_building(p)],
               "generations": len(gen.generations(self.path)),
               "pending_delete": gen.read_json(self.path / gen.PENDING).get("gens", []),
               "readers": len(gen.live_reader_gens(self.path, exclude=self._reader.path if self._reader else None))}
        if d is not None:
            fs = gen.folder_stats(d) if cur != gen.LEGACY else {}
            out.update({"files": fs.get("files"), "bytes": fs.get("bytes"), "versions": fs.get("versions")})
        return out

    def close(self) -> None:
        if self._reader is not None:
            self._reader.close()
            self._reader = None

    # ---- table
    def _exists(self, name: str = TABLE, db=None) -> bool:
        db = self.db if db is None else db
        try:
            return bool(db.table_exists([name]))
        except Exception:
            try:
                return name in db.table_names()
            except Exception:
                return False

    def _schema(self) -> pa.Schema:
        return pa.schema([pa.field(n, pa.string()) for n in
                          ("id", "group", "layer", "source_id", "entity_id", "title", "text", "text_norm",
                           "text_lex", "names", "cite", "label", "status", "extra")])

    def _vschema(self) -> pa.Schema:
        return pa.schema([pa.field("vid", pa.string()), pa.field("group", pa.string()),
                          pa.field("item_id", pa.string()), pa.field("layer", pa.string()),
                          pa.field("vector", pa.list_(pa.float32(), self.emb.dim))])

    def _sschema(self) -> pa.Schema:
        return pa.schema([pa.field("vid", pa.string()), pa.field("group", pa.string()),
                          pa.field("item_id", pa.string()), pa.field("layer", pa.string()),
                          pa.field("ids", pa.list_(pa.int32())), pa.field("weights", pa.list_(pa.float32()))])

    def stable(self):
        if self._exists(STABLE):
            return self.db.open_table(STABLE)
        return self.db.create_table(STABLE, schema=self._sschema())

    def table(self):
        if self._exists():
            return self.db.open_table(TABLE)
        return self.db.create_table(TABLE, schema=self._schema())

    def vtable(self):
        if self._exists(VTABLE):
            return self.db.open_table(VTABLE)
        return self.db.create_table(VTABLE, schema=self._vschema())

    def health(self, full_read_rows: int = 200_000) -> tuple[bool, str]:
        """Open both tables and read every row back (a truncated or missing data file fails here,
        where a row count alone would not). Larger tables are read in part. (ok, detail)"""
        parts = []
        for name in (TABLE, VTABLE, STABLE):
            if name == STABLE and not self._exists(name):
                continue                                # sparse lane off: no table, nothing to report
            if not self._exists(name):
                parts.append(f"{name}: none yet")
                continue
            try:
                tbl = self.db.open_table(name)
                n = tbl.count_rows()
                if n <= full_read_rows:
                    got = tbl.to_arrow().num_rows
                else:
                    got = tbl.search().limit(1000).to_arrow().num_rows
                parts.append(f"{name}: {n} rows")
                if n <= full_read_rows and got != n:
                    return False, f"{name}: {got} of {n} rows readable"
            except Exception as e:                      # noqa: BLE001
                return False, f"{name} cannot be read ({type(e).__name__}: {str(e)[:120]}); run: intelkb index --all --rebuild"
        return True, ", ".join(parts)

    def reset(self) -> None:
        """Rebuild from scratch into a new generation; searches keep using the current one until
        the rebuild is complete (finish() switches)."""
        from .locks import write_lock

        self._pending = {}
        with write_lock(self.path.parent / ".write.lock", self.lock_timeout_s, "index rebuild"):
            self._begin_build(resume=False)
        self._prepared = True

    def save_state(self) -> None:
        self.state_file.write_text(json.dumps(self.state, indent=1), encoding="utf-8")

    # ---- writing
    def put_group(self, group: str, rows: list[dict], digest: str) -> bool:
        """Queue a group's rows; finish() writes all queued groups in one delete + one add per table.
        (One LanceDB write per group made thousands of table versions and small fragments per sync.)"""
        self._prepare_write()
        if self.state["groups"].get(group) == digest:
            return False
        for r in rows:
            r["group"] = group
            for k in ("source_id", "entity_id", "title", "names", "cite", "label", "status"):
                r[k] = str(r.get(k) or "")
            r["text"] = str(r.get("text") or "")
            ctx = str(r.pop("context", "") or "")             # A4: document context (not displayed)
            searchable = f"{r['title']} {r['text']}" if r["layer"] != "document" else r["text"]
            if ctx:
                searchable = f"{ctx}\n{searchable}"
            r["text_norm"] = textnorm.index_text(searchable)
            r["text_lex"] = textnorm.lex_text(searchable)
            r["names"] = textnorm.name_key(r["names"])
            r["_ctx"] = ctx
            r["extra"] = json.dumps(r.get("extra") or {}, ensure_ascii=False)
        self._pending[group] = rows               # a later put of the same group replaces an earlier one
        self.state["groups"][group] = digest
        self._dirty = True
        if sum(len(v) for v in self._pending.values()) >= FLUSH_ROWS:
            self._flush()                         # bounded memory on a first build of a large KB
        return True

    def _flush(self) -> None:
        """Write every queued group: delete old rows of those groups, then add the new rows, per table."""
        if not self._pending:
            return
        groups, rows = list(self._pending), [r for g in self._pending for r in self._pending[g]]
        self._pending = {}
        tbl = self.table()
        has_v = self.emb.enabled and self._exists(VTABLE)
        has_s = self._exists(STABLE)
        for i in range(0, len(groups), 400):
            names = ", ".join("'" + g.replace(chr(39), "") + "'" for g in groups[i:i + 400])
            tbl.delete(f"`group` IN ({names})")
            if has_v:
                self.vtable().delete(f"`group` IN ({names})")
            if has_s:
                self.stable().delete(f"`group` IN ({names})")
        if rows:
            tbl.add([{k: v for k, v in r.items() if k != "_ctx"} for r in rows])
            if self.emb.enabled:
                self._add_vectors_all(rows)
        self.save_state()                         # checkpoint: a crashed build resumes from here

    def _add_vectors_all(self, rows: list[dict]) -> None:
        texts, owners = [], []
        for r in rows:
            prefix = " | ".join(x for x in (r.get("title"), r.get("label"), r.get("_ctx")) if x)
            for w in self.emb.windows(r["text"], prefix):
                texts.append(w); owners.append(r)
        if not texts:
            return
        sparse = bool(getattr(self.emb, "sparse_enabled", False))
        if sparse:
            vecs, sps = self.emb.embed_with_sparse(texts)          # one forward pass for both (J1)
        else:
            vecs, sps = self.emb.embed(texts), []
        vrows, srows, count = [], [], {}
        for j, (r, v) in enumerate(zip(owners, vecs)):
            n = count[r["id"]] = count.get(r["id"], -1) + 1
            vrows.append({"vid": f"{r['id']}~w{n}", "group": r["group"], "item_id": r["id"], "layer": r["layer"],
                          "vector": v})
            if sparse and j < len(sps) and sps[j]:
                items = sorted(sps[j].items())
                srows.append({"vid": f"{r['id']}~w{n}", "group": r["group"], "item_id": r["id"],
                              "layer": r["layer"], "ids": [int(a) for a, _ in items],
                              "weights": [float(b) for _, b in items]})
        self.vtable().add(vrows)
        if srows:
            self.stable().add(srows)

    def drop_group(self, group: str) -> None:
        self._prepare_write()
        self._pending[group] = []                 # deleted at finish(), like a put with no rows
        self.state["groups"].pop(group, None)
        self._dirty = True

    def finish(self) -> None:
        self._prepare_write()
        self._flush()
        if self._dirty:
            tbl = self.table()
            if tbl.count_rows() > 0:
                for col in ("text_norm", "text_lex"):
                    self._fts_index(tbl, col)
                tbl.create_fts_index("names", replace=True, base_tokenizer="ngram", ngram_min_length=3,
                                     ngram_max_length=3, name="names_idx")
            self._dirty = False
        self.save_state()
        if self.building:
            self._finalize()

    @staticmethod
    def _fts_index(tbl, col: str) -> None:
        """ICU word segmentation (mixed scripts) when this LanceDB has it, else the simple tokenizer.
        Text is already normalised (textnorm): no stemming, no stop words, no further folding."""
        for tok in ("icu", "simple"):
            try:
                tbl.create_fts_index(col, replace=True, base_tokenizer=tok, stem=False, remove_stop_words=False,
                                     lower_case=True, ascii_folding=True, with_position=(col == "text_norm"),
                                     name=f"{col}_idx")
                return
            except Exception:
                continue
        tbl.create_fts_index(col, replace=True, stem=False, remove_stop_words=False, name=f"{col}_idx")

    # ---- single writer (fix F6): every index write runs under the KB write lock (locks.py, the same
    # lock the nightly run, poll and ingest hold, re-entrant in one process). The MCP server only
    # reads. After a write batch the table is compacted and its indexes brought up to date
    # (optimize); cleanup() drops old table versions (nightly). Recovery from a damaged index:
    # `intelkb index --rebuild` rebuilds it from the KB repo, which is the source of truth.
    lock_timeout_s: float = 600.0

    def sync(self, repo: Path, store: EntityStore | None = None) -> dict:
        from .locks import write_lock

        with write_lock(self.path.parent / ".write.lock", self.lock_timeout_s, "index"):
            self._repo_head = _repo_head(repo)
            self._prepared = False                # re-check CURRENT: another process may have switched
            self._prepare_write()
            stats = self._sync(repo, store)
            self.optimize()
            self._housekeeping()
        return stats

    def _housekeeping(self) -> None:
        """Version clean-up at most once an hour (LanceDB keeps every table version until cleaned:
        50-100 version files a busy round), plus deletions left over from earlier switches."""
        import datetime as _dt
        last = self.state.get("last_cleanup")
        try:
            due = not last or (_dt.datetime.now() - _dt.datetime.fromisoformat(last)).total_seconds() > 3600
        except ValueError:
            due = True
        if due and self.keep_versions_hours > 0:
            self.cleanup(hours=self.keep_versions_hours)
            self.state["last_cleanup"] = _now()
            self.save_state()
        self.prune()

    def optimize(self) -> None:
        for name in (TABLE, VTABLE, STABLE):      # passages + per-window vectors + sparse weights
            try:
                if self._exists(name):
                    self.db.open_table(name).optimize()
            except Exception:                     # older lancedb or an empty table: nothing to do
                pass

    def cleanup(self, days: float | None = None, hours: float | None = None) -> dict:
        """Remove table versions older than `hours` (default [index] keep_versions_hours; `days` for
        older callers). While another process reads this generation, versions younger than one hour
        are always kept, so a search in progress never loses the version it opened."""
        import datetime as _dt

        from .locks import write_lock

        if not self._exists():
            return {}
        if hours is None:
            hours = days * 24 if days is not None else self.keep_versions_hours
        own = self._reader.path if self._reader else None
        if hours < 1 and self.gen_name in gen.live_reader_gens(self.path, exclude=own):
            hours = 1.0
        out = {}
        with write_lock(self.path.parent / ".write.lock", self.lock_timeout_s, "index cleanup"):
            for name in (TABLE, VTABLE, STABLE):
                if not self._exists(name):
                    continue
                try:
                    st = self.db.open_table(name).optimize(cleanup_older_than=_dt.timedelta(hours=hours))
                    out[name] = {"cleaned": True, "stats": str(st or "")[:200]}
                except Exception as e:
                    out[name] = {"cleaned": False, "error": f"{type(e).__name__}: {e}"}
        out["cleaned"] = all(v.get("cleaned") for v in out.values() if isinstance(v, dict)) if out else False
        out["kept_hours"] = hours
        return out

    # ---- building from the KB repo
    def _sync(self, repo: Path, store: EntityStore | None = None) -> dict:
        repo = Path(repo)
        reg = Registry(repo)
        store = store or EntityStore(repo)
        stats = {"sources": 0, "cards": 0, "entities": 0, "candidates": 0, "wiki": 0, "removed": 0}
        seen = set()
        for sid in reg.all_ids():
            rec = reg.record(sid)
            if (rec or {}).get("status") == "retracted":     # Tier A retraction: out of search (lifecycle.py)
                continue
            imp = (rec or {}).get("imported_kb") or None          # imported AI-built KB page (importkb.py)
            if imp and imp.get("missing_since"):                  # gone from its folder: out of search
                continue
            snap = reg.snapshot(sid)
            g = f"src:{sid}"
            seen.add(g)
            rows = []
            card = load_card(repo, sid)
            ctx, ctx_names = card_context(card, self.context_chars) if self.doc_context == "card" else ("", "")
            context = "\n".join(x for x in (ctx, f"Names: {ctx_names}" if ctx_names else "") if x)
            for seg in snap.segments:
                if self.chunk_split == "chars":
                    pieces = _chunks(seg.text, self.size, self.overlap)
                else:
                    pieces = chunk_text(seg.text, self.size, self.overlap, self.min_tail) or [seg.text]
                for k, piece in enumerate(pieces):
                    if imp:
                        rows.append({"id": f"{sid}@v{snap.version}#{seg.anchor}~{k}",
                                     "layer": imp.get("layer") or "imported", "source_id": sid,
                                     "title": snap.meta.get("title"), "text": piece,
                                     "names": snap.meta.get("title") or "",
                                     "cite": f"{sid}@v{snap.version}#{seg.anchor}",
                                     "label": f"imported page from AI-built KB '{imp.get('label')}' (unverified)",
                                     "status": "unverified", "context": "",
                                     "extra": {"imported_kb": imp.get("label"), "rel_path": imp.get("rel_path"),
                                               "based_on": [b.get("source_id") for b in rec.get("based_on") or []]}})
                        continue
                    rows.append({"id": f"{sid}@v{snap.version}#{seg.anchor}~{k}", "layer": "document",
                                 "source_id": sid, "title": snap.meta.get("title"), "text": piece,
                                 "names": " ".join(x for x in (snap.meta.get("title"), ctx_names) if x),
                                 "cite": f"{sid}@v{snap.version}#{seg.anchor}", "label": seg.label,
                                 "status": "model_description" if seg.kind == "vision" else seg.kind,
                                 "context": context,
                                 "extra": {"url": (rec.get("origin") or {}).get("url"), **page_of(seg.anchor)}})
            digest = snap.meta["content_sha"] + str(snap.version) + mdstore.sha(
                f"{self.chunk_split}:{self.size}:{self.overlap}:{self.min_tail}|{context}"
                + (json.dumps([imp.get("layer"), rec.get("based_on")], default=str) if imp else ""), 8)
            stats["sources"] += self.put_group(g, rows, digest)
            if card:
                g = f"card:{sid}"
                seen.add(g)
                text = "\n".join(str(x) for x in [card.get("title"), card.get("summary"), card.get("scope"),
                                                   " ".join(map(str, card.get("keywords") or [])),
                                                   " ".join(map(str, card.get("questions_answered") or [])),
                                                   " ".join(map(str, card.get("key_points") or [])),
                                                   *[str(v) if not isinstance(v, list) else " ".join(map(str, v))
                                                     for k, v in card.items()           # [language] both
                                                     if re.match(r"^(summary|key_points|questions_answered)_\w\w$", str(k))]]
                                 if x)
                aliases = " ".join(f"{a.get('name')} {a.get('alias')}" for a in card.get("aliases") or []
                                   if isinstance(a, dict))
                row = {"id": f"card:{sid}", "layer": "card", "source_id": sid, "title": card.get("title"),
                       "text": text, "names": f"{card.get('title')} {aliases}",
                       "cite": f"{sid}@v{snap.version}", "label": "document card (AI summary)",
                       "status": card.get("card_status"), "extra": {"doc_type": card.get("doc_type")}}
                stats["cards"] += self.put_group(g, [row], mdstore.sha(json.dumps(card, default=str), 12))
        for e in store.all():
            g = f"ent:{e.id}"
            seen.add(g)
            names = " ".join([e.name, *e.aliases])
            rows = []
            for f in e.facts:
                if f.get("status") == "retired":
                    continue
                sent = fact_sentence(e, f, store)
                quotes = " ".join(dict.fromkeys(ev.get("quote", "") for ev in f.get("evidence", [])))
                rows.append({"id": f["id"], "layer": "verified", "entity_id": e.id, "title": e.name,
                             "text": f"{sent}. {quotes}", "names": names,
                             "cite": " ".join(ev["cite"] for ev in f.get("evidence", [])),
                             "label": f"{e.type} fact", "status": f.get("status"),
                             "extra": {"property": f["property"], "value": f.get("value")}})
            rows.append({"id": f"entity:{e.id}", "layer": "verified", "entity_id": e.id, "title": e.name,
                         "text": f"{e.name} ({e.type}). Also known as: {', '.join(e.aliases)}", "names": names,
                         "label": f"{e.type} entity", "status": "entity"})
            stats["entities"] += self.put_group(g, rows, mdstore.sha(json.dumps(e.to_meta(), default=str), 12))
        cdir = repo / "candidates"
        for p in sorted(cdir.glob("*.yaml")) if cdir.exists() else []:
            g = f"cand:{p.stem}"
            seen.add(g)
            raw = p.read_text(encoding="utf-8")
            d = yaml.safe_load(raw) or {}
            rows = [{"id": c["id"], "layer": "candidate", "source_id": d.get("source_id"),
                     "title": c["subject"], "text": f"{c['subject']} {c['property'].replace('_', ' ')} {c['object']}. {c['quote']}",
                     "names": f"{c['subject']} {c['object']}", "cite": c["cite"], "label": "candidate fact (unverified)",
                     "status": c.get("status", "candidate")} for c in d.get("candidates", [])]
            stats["candidates"] += self.put_group(g, rows, mdstore.sha(raw, 12))
        wdir = repo / "wiki"
        for p in sorted(wdir.glob("*.md")) if wdir.exists() else []:
            meta, body = mdstore.read(p)
            if not meta.get("topic"):
                continue
            pid = p.stem                         # <topic> or <topic>.<lang> ([language] both)
            g = f"wiki:{pid}"
            seen.add(g)
            rows = []
            from .citations import footnote_map, ids_in        # footnotes or inline ids (citations.py)
            fmap = footnote_map(body)
            for k, para in enumerate(x for x in re.split(r"\n\s*\n", body)
                                     if x.strip() and not x.startswith(("#", "[^"))):
                ids = [i for i in ids_in(para, fmap) if i.startswith("f-")]
                rows.append({"id": f"wiki:{pid}#{k}", "layer": "wiki", "title": meta.get("title"),
                             "text": para, "names": meta.get("title"), "label": "topic wiki",
                             "status": meta.get("page_status"),
                             "extra": {"fact_ids": ids, "topic": meta["topic"], "page": pid, "lang": meta.get("lang")}})
            stats["wiki"] += self.put_group(g, rows, mdstore.sha(body, 12))
        # --- synthesis layers: concept (concept + comparison pages), finding (merged findings)
        from . import synthesis
        stats.setdefault("concept", 0); stats.setdefault("finding", 0)
        for g, rows, digest in synthesis.index_groups(repo, store):
            seen.add(g)
            stats[g.split(":", 1)[0]] += self.put_group(g, rows, digest)
        # --- working wiki (working.py): layer 'working', AI-written, orientation only
        from . import working
        stats.setdefault("working", 0)
        for g, rows, digest in working.index_groups(repo):
            seen.add(g)
            stats["working"] += self.put_group(g, rows, digest)
        for g in list(self.state["groups"]):
            if g not in seen:
                self.drop_group(g); stats["removed"] += 1
        self.finish()
        return stats

    # ---- querying
    def fts(self, q: str, k: int, column: str = "text_norm", where: str | None = None) -> list[dict]:
        """BM25 on one column; the query gets the same normalisation as that column.
        column "text" is accepted as an alias of "text_norm" (older callers)."""
        if column == "text":
            column = "text_norm"
        q = {"text_lex": textnorm.lex_text, "names": textnorm.name_key}.get(column, textnorm.index_text)(q)
        q = re.sub(r"[^\w\s]", " ", q).strip()
        if not q:
            return []
        try:
            if not self._rexists(TABLE):
                return []
            tbl = self._rtable(TABLE)
            if tbl.count_rows() == 0:
                return []
            s = tbl.search(q, query_type="fts", fts_columns=column)
            if where:
                s = s.where(where, prefilter=True)
            return s.limit(k).to_list()
        except Exception as e:
            if _is_damage(e):                  # say so instead of silently finding nothing
                raise self._damaged(e) from e
            return []                          # e.g. no full-text index on this column yet

    def vector(self, q: str, k: int, where: str | None = None) -> list[dict]:
        """Nearest passages: search windows, keep each passage's best window, return passage rows."""
        try:
            return self._vector(q, k, where)
        except IndexDamaged:
            raise
        except Exception as e:
            if _is_damage(e):
                raise self._damaged(e) from e
            raise

    def _damaged(self, e: BaseException) -> IndexDamaged:
        return IndexDamaged(getattr(self, "kb_name", None), f"{type(e).__name__}: {str(e)[:160]}")

    def _vector(self, q: str, k: int, where: str | None = None) -> list[dict]:
        if not self.emb.enabled or not self._rexists(VTABLE):
            return []
        vt = self._rtable(VTABLE)
        if vt.count_rows() == 0:
            return []
        qv = self.emb.embed_query(q)
        try:                                       # while a new model's generation is built, the one in use
            dim = vt.schema.field("vector").type.list_size        # may have other dimensions: no vector
        except Exception:                          # hits from it (keyword search still works)
            dim = -1
        if dim > 0 and dim != len(qv):
            return []
        try:
            s = vt.search(qv, vector_column_name="vector")
            if where:
                s = s.where(where, prefilter=True)
            hits = s.limit(k * 3).to_list()
        except Exception as e:
            if not _is_damage(e) and "dim" in str(e).lower():
                return []                          # dimension mismatch (schema check missed it)
            raise                                  # damage -> IndexDamaged in vector()
            return []
        best: dict[str, float] = {}
        for r in hits:
            best.setdefault(r["item_id"], r.get("_distance", 0.0))
            if len(best) >= k:
                break
        if not best:
            return []
        ids = ",".join("'" + i.replace("'", "") + "'" for i in best)
        rows = {r["id"]: r for r in self._rtable(TABLE).search().where(f"id IN ({ids})").limit(len(best)).to_list()}
        out = []
        for i, dist in best.items():
            if i in rows:
                rows[i]["_distance"] = dist
                out.append(rows[i])
        return out

    def _sparse_arrays(self):
        """Inverted index of the sparse table, cached per table version: token ids sorted, with the
        window row, weight; plus the window -> (item id, layer) map."""
        import numpy as np
        tbl = self._rtable(STABLE)                    # the generation in use (CURRENT), like the other lanes
        ver = getattr(tbl, "version", None)
        n = tbl.count_rows()
        key = (self._read_name, ver, n)
        if self._sparse_cache and self._sparse_cache[0] == key:
            return self._sparse_cache[1]
        data = tbl.to_arrow().select(["item_id", "layer", "ids", "weights"])
        items = data.column("item_id").to_pylist()
        layers = data.column("layer").to_pylist()
        ids_col, w_col = data.column("ids").combine_chunks(), data.column("weights").combine_chunks()
        tok = np.asarray(ids_col.flatten(), dtype=np.int64)
        wt = np.asarray(w_col.flatten(), dtype=np.float32)
        offs = np.asarray(ids_col.offsets, dtype=np.int64)
        row = np.repeat(np.arange(len(items), dtype=np.int64), np.diff(offs))
        order = np.argsort(tok, kind="stable")
        arrays = (tok[order], row[order], wt[order], items, layers)
        self._sparse_cache = (key, arrays)
        return arrays

    def sparse(self, q: str, k: int, where: str | None = None) -> list[dict]:
        """Learned-sparse lane (J1): score = sum of query weight x passage weight over shared tokens,
        best window per passage. Uses the embedder's sparse head; [] when it has none."""
        try:
            return self._sparse(q, k, where)
        except IndexDamaged:
            raise
        except Exception as e:
            if _is_damage(e):
                raise self._damaged(e) from e
            raise

    def _sparse(self, q: str, k: int, where: str | None = None) -> list[dict]:
        import numpy as np
        if not getattr(self.emb, "sparse_enabled", False) or not self._rexists(STABLE):
            return []
        qs = self.emb.query_sparse(q)
        if not qs:
            return []
        tok, row, wt, items, layers = self._sparse_arrays()
        if not len(items):
            return []
        scores = np.zeros(len(items), dtype=np.float32)
        for t_id, qw in qs.items():
            lo, hi = np.searchsorted(tok, t_id, "left"), np.searchsorted(tok, t_id, "right")
            if hi > lo:
                np.add.at(scores, row[lo:hi], wt[lo:hi] * float(qw))
        allowed = set(re.findall(r"'([^']+)'", where)) if where else None
        best: dict[str, float] = {}
        for i in np.argsort(-scores, kind="stable"):
            if scores[i] <= 0:
                break
            if allowed is not None and layers[i] not in allowed:
                continue
            best.setdefault(items[i], float(scores[i]))
            if len(best) >= k:
                break
        if not best:
            return []
        ids = ",".join("'" + i.replace("'", "") + "'" for i in best)
        rows = {r["id"]: r for r in self._rtable(TABLE).search().where(f"id IN ({ids})").limit(len(best)).to_list()}
        out = []
        for i, sc in best.items():
            if i in rows:
                rows[i]["_sparse"] = round(sc, 4)
                out.append(rows[i])
        return out

    def get(self, row_id: str) -> dict | None:
        if not self._rexists(TABLE):
            return None
        try:
            rows = self._rtable(TABLE).search().where(f"id = '{row_id.replace(chr(39), '')}'").limit(1).to_list()
        except Exception as e:
            if _is_damage(e):
                raise self._damaged(e) from e
            raise
        return rows[0] if rows else None

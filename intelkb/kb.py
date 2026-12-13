"""One knowledge base: its repo, registry, entities, ontology, citer, index. Shared model/LLM."""
from __future__ import annotations

from dataclasses import dataclass, field
from functools import cached_property
from pathlib import Path

from . import ontology as onto_mod
from .cite import Citer
from .config import REPO_ROOT, Settings
from .embed import Embedder, get_embedder
from .entities import EntityStore
from .gitops import Repo
from .index import Index
from .llm import LLM, get_llm
from .search import Searcher
from .sources import Registry

TEMPLATE = REPO_ROOT / "kb-template"


@dataclass
class Shared:
    """Objects shared by all KBs in one process (one model in memory)."""
    settings: Settings
    _emb: Embedder | None = None
    _llm: LLM | None = None

    @property
    def embedder(self) -> Embedder:
        if self._emb is None:
            self._emb = get_embedder(self.settings)
        return self._emb

    @property
    def llm(self) -> LLM:
        if self._llm is None:
            self._llm = get_llm(self.settings)
        return self._llm


@dataclass
class KB:
    name: str
    shared: Shared
    _store: EntityStore | None = field(default=None, repr=False)

    @property
    def s(self) -> Settings:
        return self.shared.settings

    @cached_property
    def repo_path(self) -> Path:
        return self.s.kb_repo(self.name)

    @cached_property
    def git(self) -> Repo:
        return Repo(self.repo_path, self.s.kb_git(self.name), self.s.kb(self.name).get("git_remote", ""))

    def ensure(self) -> "KB":
        self.git.ensure(TEMPLATE)
        from . import wiki
        wiki.configure(self.s)            # [synthesis] statuses and wikilinks
        self._configure_writing()
        return self

    def _configure_writing(self) -> None:
        """[language] (language.py) and [citations] (notes.py) for text written for this KB."""
        from . import language, names, notes
        language.configure(self.s)
        names.configure(self.s, self.repo_path)      # [names]: matching across scripts (docs/NAMES.md)
        notes.configure(self.s)
        notes.WEB_URL = self.s.kb(self.name).get("web_file_url", "") or ""

    @property
    def registry(self) -> Registry:
        reg = Registry(self.repo_path)
        from . import access                      # permission labels on new sources (research I4)
        reg.labels = lambda origin: access.ingest_labels(self.s, origin)
        from .longdoc import segment_limit          # oversized segments are cut at sentence ends
        reg.max_segment_chars = segment_limit(self.s)
        return reg

    @property
    def store(self) -> EntityStore:
        if self._store is None:
            self._store = EntityStore(self.repo_path)
        return self._store

    def reload(self) -> None:
        self._store = None
        self.__dict__.pop("ontology", None)
        self.__dict__.pop("citer", None)

    @cached_property
    def ontology(self) -> onto_mod.Ontology:
        return onto_mod.load(self.repo_path / "ontology" / "core.ttl")

    @cached_property
    def citer(self) -> Citer:
        return Citer(self.registry, self.s.kb(self.name).get("web_file_url", ""))

    @cached_property
    def index(self) -> Index:
        idx = Index(self.s.kb_index(self.name), self.shared.embedder,
                    self.s.get("ingest.chunk_chars", 1800), self.s.get("ingest.chunk_overlap", 200),
                    config_tag=self._index_tag(),
                    keep_versions_hours=self._keep_versions_hours(),
                    chunk_split=str(self.s.get("ingest.chunk_split", "sentence") or "sentence"),   # J4 (in
                    min_tail=int(self.s.get("ingest.chunk_min_tail", 300) or 0),                  # the fingerprint)
                    doc_context=str(self.s.get("search.doc_context", "card") or "off"),           # A4
                    context_chars=int(self.s.get("search.doc_context_chars", 300) or 300))
        idx.lock_timeout_s = float(self.s.get("concurrency.lock_timeout_s", 600))   # single writer (index.py)
        idx.kb_name = self.name                    # for the "run: intelkb index --kb ..." hint
        return idx

    def _keep_versions_hours(self) -> float:
        """[index] keep_versions_hours; an older settings.toml may still say cleanup_days."""
        old = self.s.get("index.cleanup_days")
        if old is not None:
            return float(old) * 24
        return float(self.s.get("index.keep_versions_hours", 24))

    def _index_tag(self) -> str:
        """What else decides the index besides model name and chunking: the bundled model files
        (their hashes in offline/models/manifest.json). A changed model file -> new generation."""
        try:
            from . import indexgen, models
            name = self.s.get("embeddings.local_model", "")
            entry = (models.manifest(self.s).get("models") or {}).get(name) or {}
            return indexgen.sha(entry.get("files") or {})[:16] if entry else ""
        except Exception:
            return ""

    # --- schema (schema.py): SCHEMA.md of this KB, injected into its AI prompts
    @property
    def schema_text(self) -> str:
        from . import schema
        return schema.load(self.repo_path)

    def activate_schema(self) -> "KB":
        """Use this KB's SCHEMA.md in AI prompts for the current context (thread / task)."""
        from . import schema
        schema.activate(self.s, self.repo_path)
        from . import agentjobs                    # agent work queue of this KB (agentjobs.py)
        agentjobs.CURRENT.set(self.s.kb_index(self.name).parent / "jobs")
        from . import review                       # kinds the audit switched back to shadow (E3)
        review.activate(self)
        from . import tradecraft            # likelihood terms and time rules in writing prompts
        tradecraft.activate(self)
        self._configure_writing()
        return self

    def searcher(self, log_gaps: bool = False) -> Searcher:
        """log_gaps: record searches without an approved answer in gaps.jsonl (agents and people;
        not evaluation runs)."""
        gap_log = None
        if log_gaps and self.s.get("gaps.enabled", True):
            gap_log = self.s.kb_index(self.name).parent / "gaps.jsonl"
        return Searcher(self.s, self.index, self.store, self.registry, self.shared.llm,
                        self.s.kb(self.name).get("web_file_url", ""), gap_log)


def open_all(settings: Settings) -> tuple[Shared, dict[str, KB]]:
    shared = Shared(settings)
    return shared, {n: KB(n, shared).ensure() for n in settings.kb_names()}

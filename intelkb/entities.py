"""Verified knowledge layer: one markdown file per entity, facts in YAML frontmatter.

entities/<Type>/<slug>.md
---
id: sys/payments-gateway
type: System
name: Payments Gateway
aliases: [PayGW]
facts:
  - id: f-3c9a01d2            # stable: hash of (entity, property, value)
    property: owned_by
    value: org/finance-it     # entity id, or a literal for data properties
    status: verified          # verified | single_source | ai_verified | disputed | superseded | retired | needs_recheck
    evidence: [{cite: doc-…@v3#p3.s2, quote: "...", quote_sha: …, source_title: …}]
    extracted_by: {model: glm-5.3-flash, prompt_version: "1", at: 2026-12-05}
    verified_by: nate
    verified_at: 2026-12-05
---
(generated readable summary)
"""
from __future__ import annotations

import datetime as dt
import re
from dataclasses import dataclass, field
from pathlib import Path

from rapidfuzz import fuzz, process

from . import mdstore

PREFIX = {"Organization": "org", "Person": "person", "System": "sys", "Project": "proj", "Product": "prod",
          "Location": "loc", "Process": "proc", "Risk": "risk", "Event": "event", "Document": "docref",
          "Topic": "topic"}
LIVE = {"verified", "single_source", "ai_verified", "disputed", "needs_recheck"}
APPROVED = {"verified", "single_source", "ai_verified"}     # may be stated as fact (ai_verified: label 'AI-checked')
WIKILINKS = True          # [synthesis] wikilinks: add Obsidian [[links]] to entity pages (set by wiki.configure)


def entity_id(type_: str, name: str) -> str:
    return f"{PREFIX.get(type_, mdstore.slug(type_, 12))}/{mdstore.slug(name)}"


def fact_id(eid: str, prop: str, value: str) -> str:
    return "f-" + mdstore.sha(f"{eid}|{prop}|{mdstore.fold(value)}", 8)


@dataclass
class Entity:
    id: str
    type: str
    name: str
    aliases: list[str] = field(default_factory=list)
    facts: list[dict] = field(default_factory=list)
    meta: dict = field(default_factory=dict)

    def to_meta(self) -> dict:
        m = {"id": self.id, "type": self.type, "name": self.name, "aliases": self.aliases, "facts": self.facts}
        m.update({k: v for k, v in self.meta.items() if k not in m})
        return m

    def fact(self, fid: str) -> dict | None:
        return next((f for f in self.facts if f["id"] == fid), None)

    def live_facts(self) -> list[dict]:
        return [f for f in self.facts if f.get("status") in LIVE]


_ROMAN = {"ii", "iii", "iv", "vi", "vii", "viii", "ix", "xi", "xii", "xiii", "xiv", "xv"}
_DESIG_WORDS = {"mk", "mark", "mod", "model", "v", "ver", "version", "type", "block", "series",
                "gen", "generation", "phase", "batch", "lot", "no", "nr", "num"}
_HE_DIGITS = str.maketrans("٠١٢٣٤٥٦٧٨٩۰۱۲۳۴۵۶۷۸۹", "01234567890123456789")


def designators(name: str) -> frozenset:
    """Tokens that make two otherwise similar names different things: numbers (any script),
    Roman numerals, codes containing a digit, and the token after Mk/Mark/v/version/model/....
    Compared as a set: names whose sets differ are never merged by similarity alone."""
    text = mdstore.fold(name).translate(_HE_DIGITS)
    toks = [t for t in re.split(r"[^\w]+", text) if t]
    out = set()
    for i, t in enumerate(toks):
        if any(ch.isdigit() for ch in t) or t in _ROMAN:
            out.add(t)
        elif t in _DESIG_WORDS and 0 < i < len(toks) - 1 and len(toks[i + 1]) <= 2:
            out.add(f"{t}:{toks[i + 1]}")         # "Type B", "Mk A" (digits/numerals are caught above)
    return frozenset(out)


_HE_PREFIX = "והבלמשכ"


def _tok_same(a: str, b: str) -> bool:
    """Same word up to a plural ending or a Hebrew/Arabic one-letter prefix (ו/ה/ב/ל..., ال, و)."""
    if a == b:
        return True
    s, l = sorted((a, b), key=len)
    if l in (s + "s", s + "es"):
        return True
    if len(l) == len(s) + 1 and l[1:] == s and l[0] in _HE_PREFIX + "و":
        return True
    return l.startswith("ال") and l[2:] == s


def same_words(a: str, b: str) -> bool:
    """True when every word of each name has a counterpart in the other. A spelling change inside a
    word ("Cohen" vs "Cohn") is not enough for an automatic merge: it goes to review instead."""
    ta = [t for t in re.split(r"[^\w]+", a) if t]
    tb = [t for t in re.split(r"[^\w]+", b) if t]
    return bool(ta) and all(any(_tok_same(x, y) for y in tb) for x in ta) \
        and all(any(_tok_same(y, x) for x in ta) for y in tb)


class EntityStore:
    def __init__(self, repo: Path):
        self.repo = Path(repo)
        self.root = self.repo / "entities"
        self._by_id: dict[str, Entity] = {}
        self._path: dict[str, Path] = {}
        self._alias: dict[str, str] = {}
        self._alias_all: dict[str, list[str]] = {}   # folded name -> every entity with it (same-name people)
        self._redirect: dict[str, str] = {}          # merged entity id -> id it was merged into (names.py)
        self._matcher = None
        self.reload()

    def reload(self) -> None:
        self._by_id.clear(); self._path.clear(); self._alias.clear(); self._redirect.clear()
        self._alias_all.clear()
        self._matcher = None
        if not self.root.exists():
            return
        for p in sorted(self.root.rglob("*.md")):
            meta, _ = mdstore.read(p)
            if not meta.get("id"):
                continue
            e = Entity(meta["id"], meta.get("type", "Thing"), meta.get("name", meta["id"]),
                       list(meta.get("aliases") or []), list(meta.get("facts") or []),
                       {k: v for k, v in meta.items() if k not in ("id", "type", "name", "aliases", "facts")})
            self._index(e, p)

    def _index(self, e: Entity, path: Path) -> None:
        self._matcher = None
        if e.meta.get("merged_into"):               # redirect stub left by a merge (names.merge_entities)
            self._redirect[e.id] = str(e.meta["merged_into"])
            self._by_id.pop(e.id, None)
            self._path[e.id] = path
            return
        self._redirect.pop(e.id, None)
        self._by_id[e.id] = e
        self._path[e.id] = path
        for n in [e.name, *e.aliases]:
            self._alias.setdefault(mdstore.fold(n), e.id)
            ids = self._alias_all.setdefault(mdstore.fold(n), [])
            if e.id not in ids:
                ids.append(e.id)

    # ---- access
    def get(self, eid: str) -> Entity | None:
        hops = 0
        while eid in self._redirect and eid not in self._by_id and hops < 10:
            eid, hops = self._redirect[eid], hops + 1
        return self._by_id.get(eid)

    def find(self, name_or_id: str) -> Entity | None:
        """Read lookup: an entity by id (merged ids follow their redirect) or by an exact known name.
        No fuzzy matching and no merge rules: for showing, not for writing facts."""
        e = self.get(name_or_id)
        if e is None:
            eid = self._alias.get(mdstore.fold(name_or_id))
            e = self._by_id.get(eid) if eid else None
        return e

    def same_name(self, name: str, type_: str | None = None) -> list[str]:
        """Ids of live entities that have exactly this name or alias (folded), of this type (or Thing)."""
        key = mdstore.fold(name)
        out = []
        for i in self._alias_all.get(key, []):
            e = self._by_id.get(i)
            if e is None or i in out or key not in {mdstore.fold(n) for n in [e.name, *e.aliases]}:
                continue
            if type_ is None or e.type == type_ or "Thing" in (e.type, type_):
                out.append(i)
        return out

    def find_all(self, name_or_id: str) -> list[Entity]:
        """Read lookup that never picks silently: the entity with this id, else every entity with this
        exact name or alias (two people can share a name; each has a qualifier, see qualifier())."""
        e = self.get(name_or_id)
        if e is not None:
            return [e]
        return [self._by_id[i] for i in self.same_name(name_or_id)]

    def qualifier(self, e: Entity) -> str:
        """What tells an entity apart from others with its name: its stored qualifier, else its role,
        place or organisation facts (docs/NAMES.md "Same name, different people")."""
        if e.meta.get("qualifier"):
            return str(e.meta["qualifier"])
        from . import names
        return names.descriptor_text(names.entity_descriptors(e, self._by_id))

    def free_id(self, eid: str, qualifier: str = "") -> str:
        """eid when no entity (or merge redirect) uses it, else eid + a short slug of the qualifier
        ("person/mohammed-ali-journalist-cairo"), else a numbered suffix (-2, -3, ...)."""
        def taken(i: str) -> bool:
            return i in self._by_id or i in self._redirect or i in self._path
        if not taken(eid):
            return eid
        from . import names
        base = eid
        part = names.descriptor_slug(qualifier) if qualifier else ""
        if part:
            base = f"{eid}-{part}"
            if not taken(base):
                return base
        n = 2
        while taken(f"{base}-{n}"):
            n += 1
        return f"{base}-{n}"

    def redirect(self, eid: str) -> str:
        """The id an entity lives under now (itself, or where it was merged)."""
        e = self.get(eid)
        return e.id if e else eid

    def all(self) -> list[Entity]:
        return list(self._by_id.values())

    def path_of(self, eid: str) -> Path:
        if eid in self._path:
            return self._path[eid]
        e = self._by_id[eid]
        return self.root / e.type / f"{eid.split('/', 1)[-1]}.md"

    def find_fact(self, fid: str) -> tuple[Entity, dict] | None:
        for e in self._by_id.values():
            f = e.fact(fid)
            if f:
                return e, f
        return None

    def neighbours(self, eid: str) -> list[dict]:
        out = []
        e = self.get(eid)
        if e:
            for f in e.live_facts():
                if isinstance(f.get("value"), str) and f["value"] in self._by_id:
                    out.append({"direction": "out", "property": f["property"], "entity": f["value"],
                                "fact_id": f["id"], "status": f["status"]})
        for o in self._by_id.values():
            if o.id == eid:
                continue
            for f in o.live_facts():
                if f.get("value") == eid:
                    out.append({"direction": "in", "property": f["property"], "entity": o.id,
                                "fact_id": f["id"], "status": f["status"]})
        return out

    # ---- resolution
    def matcher(self):
        """names.Matcher over this store (cached until the store changes)."""
        if self._matcher is None:
            from .names import Matcher
            self._matcher = Matcher(self.all(), self.repo)
        return self._matcher

    def resolve(self, name: str, type_: str | None, merge: int = 92, review: int = 80,
                context: dict | None = None) -> dict:
        """-> {'match': id|None, 'score': int, 'ambiguous': [ids], 'new_id': id, 'needs_person': [...]}

        [names] engine = probabilistic (default; names.py): keys across scripts, weighted evidence,
        common names down-weighted, a second signal (context: source, neighbour_ids, ids) needed for a
        merge on a name that is not already known. engine = fuzzy: the old string-similarity rule
        (merge/review thresholds 0-100)."""
        key = mdstore.fold(name)
        new_id = entity_id(type_ or "Thing", name)
        # An existing entity id given as the name (agents copy fact values like "org/finance-it"
        # from get_entity / find_facts): that entity, not a new one named after the id.
        if name in self._redirect and name not in self._by_id and self.get(name) is not None:
            name = self.get(name).id
        if name in self._by_id and (type_ is None or self._by_id[name].type == type_ or "/" in name):
            return {"match": name, "score": 100, "ambiguous": [], "new_id": new_id, "needs_person": []}
        from . import names
        if names.engine() == "probabilistic":
            same = self.same_name(name, type_)
            if same and (type_ == "Person" or (type_ in (None, "Thing")
                                               and any(self._by_id[i].type == "Person" for i in same))):
                # people who share a name (docs/NAMES.md "Same name, different people")
                out = self.matcher().resolve_same_name(name, type_, context, same, new_id)
            else:
                out = self.matcher().resolve(name, type_, context, exact_id=self._alias.get(key), new_id=new_id)
            if not out["match"]:
                # never write a fact onto an existing entity just because its id is the name's id:
                # a name that did not match gets an id of its own (B3)
                fid = self.free_id(new_id, out.get("qualifier") or "")
                if fid != new_id:
                    if new_id in self._by_id and new_id not in out["ambiguous"] and not any(
                            new_id in n for n in out["needs_person"]):
                        out["ambiguous"] = [*out["ambiguous"], new_id]
                    out["new_id"] = fid
            return out
        if key in self._alias:
            return {"match": self._alias[key], "score": 100, "ambiguous": [], "new_id": new_id}
        pool = {a: i for a, i in self._alias.items()
                if type_ is None or self._by_id[i].type == type_}
        if not pool:
            return {"match": None, "score": 0, "ambiguous": [], "new_id": new_id}
        hits = process.extract(key, list(pool), scorer=fuzz.token_sort_ratio, limit=8)
        # Names that differ in a number, version, designator or code token are never the same
        # entity by similarity ("Atlas Ledger" vs "Atlas Ledger 2", "Falcon Mk 2" vs "Mk 3").
        mine = designators(key)
        hits = [h for h in hits if designators(h[0]) == mine]
        if not hits:
            return {"match": None, "score": 0, "ambiguous": [], "new_id": new_id}
        top = hits[0]
        if top[1] >= merge and same_words(key, top[0]):
            return {"match": pool[top[0]], "score": int(top[1]), "ambiguous": [], "new_id": new_id}
        amb = list(dict.fromkeys(pool[h[0]] for h in hits if h[1] >= min(review, merge)))
        return {"match": None, "score": int(top[1]), "ambiguous": amb, "new_id": new_id}

    # ---- writes
    def upsert(self, e: Entity, by: str = "intelkb-bot") -> Path:
        e.meta["updated"] = dt.date.today().isoformat()
        e.meta["updated_by"] = by
        path = self.path_of(e.id) if e.id in self._by_id else self.root / e.type / f"{e.id.split('/', 1)[-1]}.md"
        mdstore.write(path, e.to_meta(), render_summary(e, self))
        self._index(e, path)
        return path


def fact_sentence(e: Entity, f: dict, store: EntityStore | None = None) -> str:
    v = f.get("value")
    if store and isinstance(v, str) and store.get(v):
        v = store.get(v).name
    return f"{e.name} {str(f['property']).replace('_', ' ')} {v}"


def render_summary(e: Entity, store: EntityStore | None = None) -> str:
    lines = [f"# {e.name}", "", f"*{e.type}*" + (f" · also known as: {', '.join(e.aliases)}" if e.aliases else ""), ""]
    groups = {"verified": "Verified", "single_source": "Single source", "ai_verified": "AI-checked (no person yet)",
              "disputed": "Disputed", "needs_recheck": "Needs recheck", "superseded": "History (superseded)"}
    for st, title in groups.items():
        fs = [f for f in e.facts if f.get("status") == st]
        if not fs:
            continue
        lines += [f"## {title}", ""]
        for f in fs:
            cites = ", ".join(ev["cite"] for ev in f.get("evidence", []))
            when = ""
            if f.get("valid_from") or f.get("valid_until"):
                when = f" ({f.get('valid_from') or '?'} to {f.get('valid_until') or 'now'})"
            lines.append(f"- {fact_sentence(e, f, store)}{when} `[{f['id']}]` ({cites})")
        lines.append("")
    if WIKILINKS and store is not None:            # Obsidian graph: link related entities
        rel = []
        for f in e.facts:
            v = f.get("value")
            o = store.get(v) if isinstance(v, str) else None
            if o is not None and f.get("status") != "retired":
                try:
                    rel.append(f"[[{store.path_of(o.id).relative_to(store.repo).with_suffix('').as_posix()}|{o.name}]]")
                except Exception:
                    pass
        if rel:
            lines += ["Links: " + " · ".join(dict.fromkeys(rel)), ""]
    lines.append("_Generated from the facts above; edit the frontmatter, not this text._")
    return "\n".join(lines)

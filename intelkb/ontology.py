"""Read the KB ontology (OWL/Turtle) into simple Python structures for prompts and checks.

Two layers (docs/ONTOLOGY_GUIDE.md):
- ontology/core.ttl: the KB's own classes and properties (approved by a person). Loaded on every use.
- ontology/vocab/*.ttl: standard vocabularies (W3C ORG, PROV-O, SKOS, FOAF/schema.org, Dublin Core,
  OWL-Time, GeoNames, ISO 3166/639/15924/4217, ...) plus vocab/local.ttl for the organisation's own
  terms. Loaded lazily (Ontology.vocab()) for discovery, checks and lint; extraction never needs it.

Versioning (research C5): core.ttl carries owl:versionInfo (semantic version) and owl:versionIRI.
A term is never deleted: owl:deprecated true + dcterms:isReplacedBy <new term>. Deprecated terms are
left out of the extraction prompt and re-mapped to their replacement.
"""
from __future__ import annotations

import re
from dataclasses import dataclass, field
from pathlib import Path

from rdflib import OWL, RDF, RDFS, Graph, Literal, Namespace, URIRef
from rdflib.namespace import DCTERMS, SKOS

KB = Namespace("https://intel-kb.local/ontology#")
SEMVER = re.compile(r"^\d+\.\d+\.\d+$")


@dataclass
class Prop:
    name: str
    kind: str                 # object | data
    functional: bool
    domain: list[str] = field(default_factory=list)
    range: list[str] = field(default_factory=list)
    comment: str = ""
    parents: list[str] = field(default_factory=list)     # rdfs:subPropertyOf (prefixed names for standard terms)
    labels: list[str] = field(default_factory=list)      # rdfs:label, skos:prefLabel / altLabel (any language)
    inverse: list[str] = field(default_factory=list)


@dataclass
class Ontology:
    classes: dict[str, str]                 # name -> definition
    parents: dict[str, list[str]]
    props: dict[str, Prop]
    version: str = "0"
    version_iri: str = ""
    deprecated: dict[str, str | None] = field(default_factory=dict)   # term -> replacement (or None)
    questions: dict[str, list[str]] = field(default_factory=dict)     # term -> competency question ids
    class_labels: dict[str, list[str]] = field(default_factory=dict)
    path: Path | None = None
    _vocab: "Vocab | None" = None

    def is_class(self, name: str) -> bool:
        return name in self.classes

    def is_prop(self, name: str) -> bool:
        return name in self.props

    def functional(self, prop: str) -> bool:
        p = self.props.get(prop)
        return bool(p and p.functional)

    def is_deprecated(self, name: str) -> bool:
        return name in self.deprecated

    def current(self, name: str) -> str | None:
        """The term to use instead of `name`: itself when current, its replacement chain's end when
        deprecated with a replacement, None when deprecated without one."""
        seen = set()
        while name in self.deprecated and name not in seen:
            seen.add(name)
            nxt = self.deprecated[name]
            if not nxt:
                return None
            name = nxt
        return None if name in seen else name

    def prompt_text(self) -> str:
        lines = ["ENTITY TYPES:"]
        for c, d in sorted(self.classes.items()):
            if c in self.deprecated:
                continue
            par = self.parents.get(c)
            lines.append(f"- {c}" + (f" (a kind of {', '.join(par)})" if par else "") + (f": {d}" if d else ""))
        lines.append("PROPERTIES (subject -> object):")
        for p in sorted(self.props.values(), key=lambda x: x.name):
            if p.name in self.deprecated:
                continue
            dom = "/".join(p.domain) or "any"
            rng = "/".join(p.range) or ("value" if p.kind == "data" else "any")
            flag = " [single value]" if p.functional else ""
            lines.append(f"- {p.name}: {dom} -> {rng}{flag}" + (f". {p.comment}" if p.comment else ""))
        return "\n".join(lines)

    # ---- standard + local vocabularies (lazy)
    def vocab(self) -> "Vocab":
        if self._vocab is None:
            self._vocab = load_vocab(self.path.parent / "vocab" if self.path else None)
        return self._vocab

    # ---- relation names (research C3): fixed after approval
    def canonical_property(self, name: str, min_score: float = 90) -> tuple[str | None, str]:
        """Map a relation name an extractor produced to an approved property.
        Returns (property or None, how): exact | deprecated | label | similar | none.
        Only names and labels in the ontology are used; no LLM."""
        if not name:
            return None, "none"
        if name in self.props and name not in self.deprecated:
            return name, "exact"
        if name in self.props:
            cur = self.current(name)
            return (cur, "deprecated") if cur in self.props else (None, "none")
        key = fold_name(name)
        for p in self.props.values():
            if p.name in self.deprecated:
                continue
            if key == fold_name(p.name) or key in {fold_name(x) for x in p.labels}:
                return p.name, "label"
        from rapidfuzz import fuzz
        best, score = None, 0.0
        for p in self.props.values():
            if p.name in self.deprecated:
                continue
            for cand in [p.name, *p.labels]:
                sc = fuzz.ratio(key, fold_name(cand))
                if sc > score:
                    best, score = p.name, sc
        if best and score >= min_score:
            return best, "similar"
        return None, "none"


def fold_name(s: str) -> str:
    """'Owned By', 'owned-by', 'ownedBy' -> 'owned by'."""
    s = re.sub(r"([a-z])([A-Z])", r"\1 \2", str(s or ""))
    return " ".join(re.sub(r"[_\-./:]+", " ", s).lower().split())


def _local(u) -> str:
    s = str(u)
    return s.split("#")[-1] if "#" in s else s.rstrip("/").split("/")[-1]


def _name(g: Graph, u) -> str:
    """KB terms by their local name; standard terms as prefixed names (org:Organization)."""
    s = str(u)
    if s.startswith(str(KB)):
        return s[len(str(KB)):]
    try:
        return g.namespace_manager.normalizeUri(URIRef(s)).strip("<>")
    except Exception:
        return _local(u)


def _labels(g: Graph, s) -> list[str]:
    out = []
    for p in (RDFS.label, SKOS.prefLabel, SKOS.altLabel, SKOS.hiddenLabel):
        out += [str(o) for o in g.objects(s, p) if isinstance(o, Literal)]
    return out


def load(path: Path) -> Ontology:
    g = Graph()
    g.parse(str(path), format="turtle")
    classes, parents, props, deprecated, questions, class_labels = {}, {}, {}, {}, {}, {}
    from_q = KB.fromQuestion
    for c in g.subjects(RDF.type, OWL.Class):
        if not isinstance(c, URIRef):
            continue
        name = _local(c) if str(c).startswith(str(KB)) else _name(g, c)
        classes[name] = str(g.value(c, RDFS.comment) or "")
        parents[name] = [_name(g, p) for p in g.objects(c, RDFS.subClassOf) if isinstance(p, URIRef)]
        class_labels[name] = _labels(g, c)
    for kind, t in (("object", OWL.ObjectProperty), ("data", OWL.DatatypeProperty)):
        for p in g.subjects(RDF.type, t):
            name = _local(p) if str(p).startswith(str(KB)) else _name(g, p)
            props[name] = Prop(name, kind, (p, RDF.type, OWL.FunctionalProperty) in g,
                               [_local(x) for x in g.objects(p, RDFS.domain)],
                               [_local(x) for x in g.objects(p, RDFS.range)],
                               str(g.value(p, RDFS.comment) or ""),
                               [_name(g, x) for x in g.objects(p, RDFS.subPropertyOf) if isinstance(x, URIRef)],
                               _labels(g, p),
                               [_name(g, x) for x in g.objects(p, OWL.inverseOf) if isinstance(x, URIRef)])
    for s in set(g.subjects(OWL.deprecated, None)):
        if str(g.value(s, OWL.deprecated)).lower() in ("true", "1"):
            rep = g.value(s, DCTERMS.isReplacedBy)
            deprecated[_name(g, s)] = _name(g, rep) if rep is not None else None
    for s, o in g.subject_objects(from_q):
        questions.setdefault(_name(g, s), []).append(str(o))
    ver, viri = "", ""
    for o in g.subjects(RDF.type, OWL.Ontology):
        ver = str(g.value(o, OWL.versionInfo) or "")
        viri = str(g.value(o, OWL.versionIRI) or "")
    return Ontology(classes, parents, props, ver or "0", viri, deprecated, questions, class_labels, Path(path))


# ------------------------------------------------------------------ vocabularies
@dataclass
class Term:
    name: str                 # prefixed name, e.g. org:Organization
    iri: str
    kind: str                 # class | object | data | annotation | concept | scheme
    label: str
    comment: str
    file: str
    deprecated: bool = False


@dataclass
class Vocab:
    terms: dict[str, Term] = field(default_factory=dict)
    files: dict[str, dict] = field(default_factory=dict)     # file stem -> {ontology, version, terms, error}
    graph: Graph | None = None

    def has(self, name: str) -> bool:
        return name in self.terms

    def by_kind(self, *kinds: str) -> list[Term]:
        return [t for t in self.terms.values() if t.kind in kinds and not t.deprecated]

    def prompt_text(self, max_terms: int = 400) -> str:
        """Standard classes and properties (not code lists) for discovery prompts."""
        lines = ["STANDARD CLASSES (specialise these with rdfs:subClassOf; do not redefine them):"]
        cls = sorted(self.by_kind("class"), key=lambda t: t.name)
        props = sorted(self.by_kind("object", "data"), key=lambda t: t.name)
        for t in cls[:max_terms // 2]:
            lines.append(f"- {t.name}: {t.comment}")
        lines.append("STANDARD PROPERTIES (reuse or specialise with rdfs:subPropertyOf):")
        for t in props[:max_terms // 2]:
            lines.append(f"- {t.name}: {t.comment}")
        schemes = sorted({t.file for t in self.terms.values() if t.kind == "concept"})
        if schemes:
            lines.append("CODE LISTS (SKOS; use as values or mappings): " + ", ".join(schemes))
        return "\n".join(lines)


_VOCAB_CACHE: dict[str, tuple[tuple, Vocab]] = {}


def load_vocab(folder: Path | None) -> Vocab:
    """All vocab/*.ttl files (standard + local.ttl). A file that does not parse is reported, not fatal."""
    v = Vocab(graph=Graph())
    if folder is None or not Path(folder).is_dir():
        return v
    files = sorted(Path(folder).glob("*.ttl"))
    key = str(Path(folder).resolve())
    stamp = tuple((f.name, f.stat().st_mtime_ns, f.stat().st_size) for f in files)
    hit = _VOCAB_CACHE.get(key)
    if hit and hit[0] == stamp:
        return hit[1]
    kinds = ((OWL.Class, "class"), (RDFS.Class, "class"), (OWL.ObjectProperty, "object"),
             (OWL.DatatypeProperty, "data"), (OWL.AnnotationProperty, "annotation"),
             (SKOS.Concept, "concept"), (SKOS.ConceptScheme, "scheme"))
    for f in files:
        g = Graph()
        try:
            g.parse(str(f), format="turtle")
        except Exception as e:
            v.files[f.stem] = {"error": f"{type(e).__name__}: {e}"[:300]}
            continue
        v.graph += g
        onts = list(g.subjects(RDF.type, OWL.Ontology))
        info = {"ontology": str(onts[0]) if onts else None,
                "version": str(g.value(onts[0], OWL.versionInfo) or "") if onts else "", "terms": 0}
        for t, kind in kinds:
            for s in g.subjects(RDF.type, t):
                if not isinstance(s, URIRef):
                    continue
                if kind == "concept" and any(True for _ in g.objects(s, RDF.type) if _ == OWL.Class):
                    continue
                name = _name(g, s)
                if name in v.terms and v.terms[name].kind != "concept":
                    continue
                lab = next((str(o) for o in g.objects(s, RDFS.label)), "") or \
                    next((str(o) for o in g.objects(s, SKOS.prefLabel) if getattr(o, "language", None) in (None, "en")), "")
                v.terms[name] = Term(name, str(s), kind, lab, str(g.value(s, RDFS.comment) or ""), f.stem,
                                     str(g.value(s, OWL.deprecated) or "").lower() in ("true", "1"))
                info["terms"] += 1
        v.files[f.stem] = info
    _VOCAB_CACHE[key] = (stamp, v)
    return v


# ------------------------------------------------------------------ lint (research C1/C5 review checklist)
def depth(onto: Ontology, name: str, _seen: frozenset = frozenset()) -> int:
    """Levels of KB classes above and including this one (standard parents do not count)."""
    if name in _seen:
        return 99                              # a cycle
    kb_par = [p for p in onto.parents.get(name, []) if p in onto.classes]
    return 1 + max((depth(onto, p, _seen | {name}) for p in kb_par), default=0)


def lint(onto: Ontology, s=None, with_vocab: bool = True) -> list[dict]:
    """Problems in the ontology, as {severity: error|warning, term, issue}. Size caps from [ontology]."""
    get = (lambda k, d: s.get(k, d)) if s is not None else (lambda k, d: d)
    out: list[dict] = []

    def add(sev, term, issue):
        out.append({"severity": sev, "term": term, "issue": issue})

    if not SEMVER.match(onto.version):
        add("warning", "owl:versionInfo", f"'{onto.version}' is not a semantic version (MAJOR.MINOR.PATCH)")
    if onto.version_iri and SEMVER.match(onto.version) and not onto.version_iri.rstrip("/").endswith(onto.version):
        add("error", "owl:versionIRI", f"{onto.version_iri} does not end with the version {onto.version}")
    vocab = onto.vocab() if with_vocab else None
    if vocab is not None:
        for stem, info in vocab.files.items():
            if info.get("error"):
                add("error", f"vocab/{stem}.ttl", f"does not parse: {info['error']}")

    def known(name: str) -> bool:
        if name in onto.classes or name in onto.props:
            return True
        if ":" in name and vocab is not None and vocab.terms:
            return vocab.has(name)
        return ":" in name               # no vocab folder: standard names cannot be checked

    live_classes = [c for c in onto.classes if c not in onto.deprecated]
    live_props = [p for p in onto.props if p not in onto.deprecated]
    for c in onto.classes:
        if not onto.classes[c]:
            add("error", c, "class without rdfs:comment (the model reads the definition)")
        for p in onto.parents.get(c, []):
            if not known(p):
                add("error", c, f"parent {p} is neither a KB class nor a term in ontology/vocab")
        d = depth(onto, c)
        if d >= 99:
            add("error", c, "subclass cycle")
        elif d > int(get("ontology.max_depth", 3)):
            add("warning", c, f"class hierarchy {d} levels deep (cap {get('ontology.max_depth', 3)})")
    for name, p in onto.props.items():
        if not p.comment:
            add("error", name, "property without rdfs:comment")
        if len(p.domain) > 1:
            add("warning", name, f"{len(p.domain)} domains ({', '.join(p.domain)}): use one (or a common parent)")
        if len(p.range) > 1:
            add("warning", name, f"{len(p.range)} ranges ({', '.join(p.range)}): use one")
        for d in p.domain:
            if d not in onto.classes and not d.startswith(("XMLSchema", "Literal")):
                add("error", name, f"domain {d} is not a KB class")
        if p.kind == "object":
            for r in p.range:
                if r not in onto.classes:
                    add("error", name, f"range {r} is not a KB class")
        for par in p.parents:
            if not known(par):
                add("error", name, f"parent property {par} is neither a KB property nor a term in ontology/vocab")
        for inv in p.inverse:
            q = onto.props.get(inv)
            if q is not None and q.domain and p.range and q.domain != p.range:
                add("warning", name, f"inverse {inv} has domain {q.domain}, expected {p.range}")
    for term, rep in onto.deprecated.items():
        if rep is None:
            add("warning", term, "deprecated without dcterms:isReplacedBy (facts using it cannot be re-mapped)")
        elif rep not in onto.classes and rep not in onto.props:
            add("error", term, f"replaced by {rep}, which is not in the ontology")
        elif onto.current(term) is None:
            add("error", term, "replacement chain loops")
    if len(live_classes) > int(get("ontology.max_classes", 25)):
        add("warning", "size", f"{len(live_classes)} classes (cap {get('ontology.max_classes', 25)}); small models "
                               "cope only with small type sets")
    if len(live_props) > int(get("ontology.max_properties", 40)):
        add("warning", "size", f"{len(live_props)} properties (cap {get('ontology.max_properties', 40)})")
    return out

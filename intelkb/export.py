"""Export the verified layer as RDF (Turtle) with provenance, and validate it with SHACL.

The Turtle file loads into GraphDB, Jena, Neo4j (n10s), Cognee or Protégé, so the
graph engine can be swapped without migrating data ([graph] engine)."""
from __future__ import annotations

from pathlib import Path

from rdflib import RDF, RDFS, Graph, Literal, Namespace, URIRef

from .kb import KB

ONT = Namespace("https://intel-kb.local/ontology#")
PROV = Namespace("http://www.w3.org/ns/prov#")


def to_graph(kb: KB, include_statuses=("verified", "single_source", "disputed")) -> Graph:
    E = Namespace(f"https://intel-kb.local/{kb.name}/entity/")
    F = Namespace(f"https://intel-kb.local/{kb.name}/fact/")
    g = Graph()
    g.bind("kb", ONT); g.bind("prov", PROV); g.bind("e", E); g.bind("f", F)
    store = kb.store
    for e in store.all():
        s = E[e.id]
        g.add((s, RDF.type, ONT[e.type]))
        g.add((s, RDFS.label, Literal(e.name)))
        for a in e.aliases:
            g.add((s, ONT.alias, Literal(a)))
        for f in e.facts:
            if f.get("status") not in include_statuses:
                continue
            v = f.get("value")
            o = E[v] if isinstance(v, str) and store.get(v) else Literal(v)
            g.add((s, ONT[f["property"]], o))
            r = F[f["id"]]                                   # reified fact with provenance
            g.add((r, RDF.type, RDF.Statement))
            g.add((r, RDF.subject, s)); g.add((r, RDF.predicate, ONT[f["property"]])); g.add((r, RDF.object, o))
            g.add((r, ONT.status, Literal(f["status"])))
            if f.get("verified_by"):
                g.add((r, PROV.wasAttributedTo, Literal(f["verified_by"])))
            for ev in f.get("evidence", []):
                g.add((r, PROV.wasDerivedFrom, URIRef(f"https://intel-kb.local/{kb.name}/cite/{ev['cite']}")))
                g.add((r, PROV.value, Literal(ev["quote"])))
    return g


def export_ttl(kb: KB, out: Path) -> Path:
    out = Path(out)
    out.parent.mkdir(parents=True, exist_ok=True)
    to_graph(kb).serialize(destination=str(out), format="turtle")
    return out


def shacl(kb: KB) -> dict:
    shapes = kb.repo_path / "ontology" / "shapes.ttl"
    if not shapes.exists():
        return {"conforms": None, "report": "no ontology/shapes.ttl"}
    try:
        from pyshacl import validate
    except ImportError:
        return {"conforms": None, "report": "pyshacl not installed"}
    data = to_graph(kb, include_statuses=("verified", "single_source"))
    data += Graph().parse(str(kb.repo_path / "ontology" / "core.ttl"), format="turtle")
    conforms, _, text = validate(data, shacl_graph=Graph().parse(str(shapes), format="turtle"), inference="rdfs")
    return {"conforms": bool(conforms), "report": text}

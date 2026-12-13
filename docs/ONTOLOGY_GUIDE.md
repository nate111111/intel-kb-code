# Ontology guide

The ontology defines the entity types and properties the LLM may use. The AI drafts it from the real
material; people approve it. It is W3C OWL in Turtle, in each KB repo under `ontology/`.
Research behind the method: `docs/research/06-ontology-er.md` (decisions C1–C5).

## Files

| File | What | Who changes it |
| --- | --- | --- |
| `ontology/competency_questions.yaml` | 15–40 questions the KB must answer | AI drafts, a person approves (merge request) |
| `ontology/core.ttl` | the KB's own classes and properties, each with a definition | discovery proposes, a person approves |
| `ontology/vocab/*.ttl` | standard vocabularies (fixed upper layer) | nobody (regenerate or extend by hand, see `vocab/README.md`) |
| `ontology/vocab/local.ttl` | your organisation's own terms (item types, unit kinds, codes) | AI proposes, a person approves |
| `ontology/shapes.ttl` | SHACL rules for `intelkb check --shacl` | a person |
| `ontology/candidate_properties.yaml` | relation names that fit no approved property (queue) | the nightly run adds; a person decides |
| `ontology/CHANGELOG.md` | one line per version | with every change |

## 1. Questions first (C1)

1. `intelkb questions-draft --kb <name>` reads a sample of the sources and drafts questions. They arrive
   as a merge request. Delete or edit what is wrong, then merge: **merging is the approval**.
   `--seed "your question"` adds questions you want; they are reviewed the same way.
2. `intelkb discover --kb <name>` then models **one approved question at a time**. Each proposed term
   names the questions it serves (`:fromQuestion "CQ3"`) and must appear in at least 3 sample documents.
   Caps: about 25 classes, 40 properties, 3 levels deep, 7 sub-topics per topic. What was cut, and why,
   is in `discovery/ontology_trace.md`.
3. `intelkb ontology-test --kb <name>` turns every question into yes/no tests: the terms it needs
   (`needs:` in the questions file) still exist and are current; optionally the KB has enough facts
   (`data: {property: x, min_facts: 1}`). It also checks the structure (definitions, one domain and
   one range, no cycles, known parent terms, sizes) and the version. Run it after every ontology change.

## 2. Standard vocabularies first (C2)

Discovery may only **specialise** standard terms: a new class is `rdfs:subClassOf` a standard class
(e.g. `org:OrganizationalUnit`, `foaf:Person`, `schema:Place`, `schema:Event`); a new property names
a standard parent when one is close (`org:memberOf`, `schema:location`, `dcterms:isPartOf`).
Bundled: W3C ORG, PROV-O, SKOS and SKOS-XL, FOAF, schema.org, Dublin Core terms and DCMI types, DCAT,
OWL-Time, WGS84 Geo, vCard, GeoNames feature codes, ISO 3166 countries, ISO 639 languages,
ISO 15924 scripts, ISO 4217 currencies, CAMEO event categories, Wikidata property ids (mappings only).
Organisation terms go to `vocab/local.ttl`, also under a standard parent where one fits.
Order of preference: standard, then local, then a new term in `core.ttl`.

## 3. Relation names are fixed (C3)

Extraction uses only approved properties. An extracted relation name is mapped to an approved
property when it is the same name, a label or `skos:altLabel` of it, a deprecated name (to its
replacement), or very similar (`[ontology] canonicalize_min`; a person checks those). Anything else
is not kept as a fact: it goes to `ontology/candidate_properties.yaml` with examples and a count.
At the next ontology version a person adds it, maps it (add the name as `skos:altLabel`), or rejects it.

## 4. "Only one value" comes from the data (C4)

The AI never marks properties `owl:FunctionalProperty`. After a pilot extraction run
`intelkb ontology-stats --kb <name>`: it counts, per property, how many subjects have one value versus
several, and writes `discovery/cardinality.md` with suggested changes. A person edits `core.ttl`.
Single-valued properties make different values a supersession or a dispute (decision 27).

## 5. Versions (C5)

- `owl:versionInfo` is a semantic version (`0.2.0`); `owl:versionIRI` ends with it; `CHANGELOG.md` has a line.
- Every new fact records `ontology_version`.
- A changed meaning gets a **new** term. The old one stays, marked
  `owl:deprecated true ; dcterms:isReplacedBy :new_term`. Never delete a term.
- Deprecated terms leave the extraction prompt; extracted old names map to the replacement.
- `intelkb ontology-migrate --kb <name>` re-maps existing facts and entity types to the replacements on a
  branch with a merge request. Fact ids stay the same, so citations keep working; each fact keeps
  `property_before_migration`. `intelkb check` warns about facts that still use deprecated terms.
- The competency questions are the regression test: `intelkb ontology-test` must pass before merging.

## Rules of thumb

- Every class and property has an `rdfs:comment` in plain language. The LLM reads them.
- Labels in several languages help mapping: `skos:altLabel "בעלים"@he, "owner"@en`.
- Use `rdfs:domain` / `rdfs:range` where they are true; one of each.
- Prefer few, well-defined properties over many near-synonyms. `related_to` is a last resort.
- Ontology, local vocabulary and question changes are always approved by a person (review kinds
  `ontology`, `schema`), whatever the review preset.

## After a change

1. Merge the change (with a CHANGELOG line and a version bump).
2. `intelkb ontology-test`, then `intelkb ontology-migrate` if terms were replaced.
3. Re-extract affected sources: `intelkb reprocess --job facts --source <id>` (or `--since <date>`).

## Portability

Turtle converts to RDF/XML or JSON-LD with rdflib and loads into Protégé, GraphDB, Jena,
Neo4j (n10s) or Cognee. `intelkb export kb.ttl` exports the verified facts with provenance.

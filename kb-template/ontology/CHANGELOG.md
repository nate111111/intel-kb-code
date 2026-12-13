# Ontology changelog

Every change to `core.ttl`, `shapes.ttl`, `vocab/local.ttl` or `competency_questions.yaml` is made
through a merge request reviewed by a person. Each version below matches `owl:versionInfo` in `core.ttl`
(`intelkb ontology-test` checks this).

Versions: MAJOR.MINOR.PATCH. PATCH = wording of comments or labels. MINOR = new terms, or terms
deprecated with a replacement. MAJOR = a change that needs `intelkb ontology-migrate` (facts re-mapped).
A changed meaning always gets a new term name; the old one is deprecated (`owl:deprecated true`,
`dcterms:isReplacedBy`), never deleted.

After merging: `intelkb ontology-migrate --kb <name>` (if terms were replaced), then
`intelkb reprocess --job facts --since <date>` for sources that should be read again.

- 0.1.0: starter ontology mapped to standard vocabularies (W3C ORG, FOAF, schema.org, SKOS, Dublin Core,
  GeoNames); standard layer in `vocab/`, local terms in `vocab/local.ttl`; starter competency questions.
- 0.1-starter: generic starter ontology shipped with intel-kb.

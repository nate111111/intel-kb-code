# Connected KBs brief and open decisions

Dec 14, 2026 · @nate ka

The Intel KB is an offline, Git-based knowledge base that research agents search, cite and extend on a closed network, with people approving what counts as true. Several KBs already run in one service behind one search endpoint, but nothing yet covers KBs that overlap. This brief asks how agents should work across connected KBs, hopping between them for depth, while each KB stays swappable and removable and cross-KB facts are verified with minimal human work.

- [TL;DR](#tldr)
- [Background](#background)
- [What is common outside](#what-is-common-outside)
- [Recommended design (recommendations, not decisions)](#recommended-design-recommendations-not-decisions)
  - [With or without Neo4j](#with-or-without-neo4j)
  - [What goes on the graph, and how search works](#what-goes-on-the-graph-and-how-search-works)
- [Open decisions](#open-decisions)
- [Pilot tests and gaps](#pilot-tests-and-gaps)
- [Sources](#sources)

## TL;DR

**The direction holds up.** Keeping each KB independent and putting the links between KBs in a separate layer is what OpenSanctions, OCCRP Aleph and the master-data "registry" style do. Removing a KB then only orphans links; no other KB changes. Designs that write a merged "golden record" back into each source would break detachability.

**How KBs connect:**

- Each KB keeps its own local, prefixed IDs (`kbA:person/0042`) and is never edited to point at another KB. Duplicates across KBs are allowed and detected, not forbidden.
- A separate links repo holds a lockfile of mounted KBs, the entity links, portable verification records and one shared review ledger. A SQLite index is rebuilt from it and can be thrown away.
- Links are graded: same, close, related and not\_same. Full "same-as" links are wrong 2.8–20% of the time on the open web, and chaining them merges unrelated entities.
- Sources and facts get content hashes, so the same PDF or the same fact in two KBs is found automatically.

**How agents use them:**

- Agents call `list_kbs` first, then search all mounted KBs at once, merged with RRF.
- They hop one link per call. The server caps hops at 3 and entities per hop at 3, refuses revisits and logs a provenance trail built by code, not by the LLM.
- Agents auto-follow only approved "same" (and, if you choose, approved "related") links. "Close" links are shown, never followed or merged.

**Swapping and disconnecting:**

- Removing a KB is a data change, not a tool change. Its links are kept, marked "detached", hidden from agents and restored when it returns.
- Agents see "KB X not mounted", never a silent gap. A new KB version that renames IDs must ship an ID map, or human link decisions are lost.
- A link is classified at least as high as its higher end; link files are split by classification so they cannot leak compartmented data.

**Verification across KBs:**

- A verification becomes a portable record tied to the fact's hash. Each KB's trust policy decides whether to accept a peer's record, treat it as single-source, or use it only as a lead. No outside system does this; it is my proposal.
- Two KBs agreeing never counts as two sources: originators are de-duplicated by source hash. Imported KBs still never corroborate.

**Less human work:** review a fact or link once and apply it everywhere; batch review by entity (60–80% saved in studies); run audits blind; size audits statistically (about 120–135 items for ±5%) instead of a flat 10%; later allow calibrated auto-approval per kind.

**With or without Neo4j:** the design works either way. The Git files and the links repo stay the master copy in both cases, and agents use the same tools. Without Neo4j, a rebuildable SQLite index and the KB's own code follow the links on the KB PC alone. With Neo4j on the server, the same files are loaded into it as a read-only graph view, rebuilt after changes, which makes multi-hop and path queries across KBs easier. The Neo4j edition decides how far it goes: Community holds one database and has no role-based access control; Enterprise allows one database per KB, cross-KB queries and per-role access.

**What is uncertain:** no public source covers intelligence entity management across KBs, no benchmark covers cross-KB hopping, and matching Hebrew, Arabic and Persian names in the recommended tool is untested. The pilot should test these first.

**For you to decide:** 13 open decisions, listed further down with options and a recommendation each.

## Background

The Intel KB is an offline knowledge base for agent-led intelligence research on a closed network. AI builds and maintains it; people decide what counts as true. It runs on one Windows PC (no GPU, no Docker), with GLM, OCR and embeddings behind internal APIs.

**How one KB works today:**

- Each KB is plain markdown and YAML in its own Git repo, with its own search index (Hebrew-first; also Arabic, Persian and English).
- Four layers: source snapshots with cards, candidate facts, verified facts (one file per entity), and a topic wiki written only from verified facts.
- A fact is entity + property + value, with verbatim quotes that the `cite` tool checks. Statuses are verified, single\_source, disputed, retired and needs\_recheck.
- Verified means approved by a person, or backed by at least 2 independent originators. An AI reviewer runs in shadow mode and earns auto-approval per kind of change under the E3 rules.
- Each KB ingests new sources nightly and sends a morning review digest. Imported KBs never count as corroboration.

**What is already in place for several KBs:** all KBs run in one background service and share one MCP endpoint. Agents pick a KB by name. Nothing yet covers what happens when KBs overlap.

**Graph today:** the verified facts form a graph in the files themselves: entity files are nodes, facts that point to other entities are typed edges, and search expands along them in the KB's own code. There is no graph database. `intelkb export` already writes a KB's verified graph with provenance to an RDF (Turtle) file, with the KB's name inside every ID, which Neo4j can load through its n10s plugin. The `graph.engine = neo4j` setting exists only as a label; nothing syncs to Neo4j or queries it yet. A server that can host Neo4j is available inside.

**The question this brief answers:** how agents should work across several connected, overlapping KBs. Agents should hop from facts in one KB to linked facts in another for full knowledge depth. Each KB must stay interchangeable and disconnectable. Facts must be verified across KBs with as little human work as possible. One home KB per entity is a general convention, not a hard rule, and the links between KBs live outside the KBs.

## What is common outside

**Ownership.** Data mesh treats each dataset as an independently deployable product. Only cross-domain rules, mainly how shared entities are identified, are set centrally and enforced by the platform ([Dehghani](https://martinfowler.com/articles/data-mesh-principles.html)). Contracts such as [ODCS](https://bitol-io.github.io/open-data-contract-standard/latest/standard) carry owner, version, status and quality fields. No case was found of contracts on markdown KBs.

**Entity identity.** OpenSanctions keeps dataset-prefixed source IDs, separate cluster IDs and Wikidata IDs ([identifiers](https://www.opensanctions.org/docs/identifiers/)). Merge decisions sit in a simple table of positive and negative judgements, applied only at export, so they can be reversed ([dedup](https://www.opensanctions.org/articles/2021-11-11-deduplication)). Merged-away IDs survive as redirects for 6 months. [Aleph](https://docs.aleph.occrp.org/developers/explanation/cross-referencing) keeps cross-reference matches in a separate index.

**Why strong same-as fails.** One closure of 559M owl:sameAs statements falsely equated more than 177K names of different places and people. Three experts accepted 73, 132 and 181 of the same 250 links ([survey](https://ar5iv.labs.arxiv.org/html/1907.10528)). Fixes: graded predicates, explicit negative links, alerts on oversized clusters.

**Link files.** [SSSOM](https://pmc.ncbi.nlm.nih.gov/articles/PMC9216545) stores mappings as TSV with a YAML header. Each row has subject, predicate, object and justification, plus optional confidence, author, reviewer, source versions and negation. W3C [VoID](https://www.w3.org/TR/void/) treats a linkset as its own dataset.

**Removal and versioning.** The Linked Data [unpublish pattern](https://patterns.dataincubator.org/book/unpublish.html) separates moved, deleted and temporarily unavailable. More than half of once-listed public SPARQL endpoints are permanently offline; direct links to remote IDs lost context worst ([Hogan et al.](https://www.aidanhogan.com/docs/lively-tenacious-web-of-data.pdf)). Dataset versioning: PATCH same data, MINOR additions only, MAJOR changed or removed records ([TFDS](https://www.tensorflow.org/datasets/datasets_versioning)).

**Claims and judgements.** Wikidata keeps references apart from ranks, deprecates with a reason instead of deleting, and dates historical values. Nanopublications split assertion, provenance and publication info, identified by a content hash ([Kuhn et al.](https://ar5iv.labs.arxiv.org/html/1809.06532)).

**Independent sources.** The [Admiralty code](https://en.wikipedia.org/wiki/Admiralty_code) grade "1" means confirmed by independent sources but never defines independence. Truth-discovery research spots copying through shared errors, and fails when sources copy a good source ([survey](https://ar5iv.labs.arxiv.org/html/1505.02463)). No system lets one dataset's verification count automatically in another.

**Agent traversal.** [FedX](https://arxiv.org/pdf/1210.5403) picks sources first; request count drives cost. RRF (k=60) merges ranked lists without comparable scores ([Cormack](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf)). [ToG-2](https://arxiv.org/html/2407.10805) uses width 3 and depth 3; gains plateau past depth 3. [HippoRAG 2](https://arxiv.org/html/2502.14802) beat dense retrieval on multi-hop QA (MuSiQue F1 48.6 vs 45.7). In [FanOutQA](https://ar5iv.labs.arxiv.org/html/2402.14116), retrieved text crowded out the question and a small model looped.

**Review cost.** Checking a fact takes about 25 seconds; grouping by entity cut cost up to about 60% against random sampling ([Gao et al.](https://arxiv.org/pdf/1907.09657.pdf)). About 120–135 audited facts give ±5% with Wilson intervals ([Marchesin & Silvello](https://www.vldb.org/pvldb/vol17/p2392-marchesin.pdf)). Selective evaluation kept over 80% human agreement while auto-deciding about 80% of items ([Trust or Escalate](https://arxiv.org/abs/2407.18370)). Reviewers shown AI suggestions caught only 31% of rule-dependent errors ([Bias in the Loop](https://arxiv.org/html/2509.08514v1)).

## Recommended design (recommendations, not decisions)

**Files per KB.** Each KB repo adds `kb.yaml` (id, version, owner, classification ceiling, ID prefix, schema and policy versions, status), `redirects.yaml` for merges and `tombstones.yaml` for retired IDs. IDs are never reused. A KB version that renames IDs must ship an ID-mapping file, or every human link judgement against the old IDs is lost. That is the main swap risk.

**The links repo, outside every KB:**

- `composition.lock.yaml` lists mounted KBs with repo, tag and commit. The service checks them out as plain clones, not submodules.
- `links/<classification>/kbA__kbB.sssom.tsv` holds pairwise entity links with type, justification, confidence, author, reviewer, date and source KB versions.
- `attestations/<claim-hash>/…yaml` holds portable verification records.
- `judgements.jsonl` is the shared review ledger of positive and negative decisions.

A SQLite link index is built from these files, disposable and rebuilt on every lockfile change.

**IDs.** Entity IDs are local and prefixed (`kbA:person/0042`). Cluster IDs exist only in the derived index; agents cite local IDs plus the link. A source ID is the SHA-256 of the raw bytes plus a hash of normalised text, so two KBs ingesting the same PDF share it. A claim hash covers cluster entity, property, normalised value and validity dates, not quote, status or reviewer.

**Link types.**

| Type | Meaning | Agent behaviour |
| --- | --- | --- |
| same (approved) | Interchangeable | Auto-follow; may be shown merged at query time |
| close | Similar, not proven | Shown as "possible link"; never merged or chained |
| related | Connected entity | Shown; a hop costs one step |
| not\_same | Explicit negative | Blocks merges; conflict check |

Personas, front companies and aliases-as-personas are relation facts inside a KB, not identity links. Matcher output always enters as a candidate link.

**Attestations and trust (inference).** An attestation records claim hash, evidence hashes, verdict, basis, originators counted, issuing KB's policy version, reviewer and date. Each consuming KB has a per-peer policy: accept, accept as single\_source pending spot-check, or lead only. Attestations expire into needs\_recheck. Originator counts de-duplicate by source hash and originator. Imported KBs still never add corroboration. Cross-KB conflicts appear as a "disputed" view; neither KB is overwritten.

**Agent tools and hop rules.** Add or merge three or four tools into the existing 16:

- `list_kbs` returns name, description, trust tier, version and mount status. Agents call it first instead of hard-coding KB names.
- `kb_get_entity` returns facts plus `links[]`, each with target, KB, type, confidence, approval and availability.
- A `trail_id` makes the server keep the visited set, refuse revisits and cap at 3 hops and 3 entities per hop.
- Default search fans out to mounted KBs and merges with RRF; trust tier is a label, not mixed into the score.
- Provenance paths are built by code from the trail log, not by the LLM.
- With no link, the agent widens text search in the target KB instead of hopping deeper.

**Detach and swap.** A link is active (both ends resolve), detached (target unmounted: kept, hidden, restored on return), stale (target had a MAJOR bump: re-checked and queued) or retracted (target tombstoned: citing facts and pages flagged, not deleted). Each rebuild reports OK, redirected, stale and broken links. A true purge from Git history stays a separate step that needs Nate's approval.

**Security of links.** A link's label is at least its higher end's, plus both ends' compartments. Link files are split by classification so less-cleared deployments never receive them. The endpoint filters by caller before ranking or counting, answers "not found" and "not authorized" identically, and never reports hidden hit counts.

**Review minimization**, on top of the E3 rules:

- Review once by claim hash or link; the ledger applies it in every KB.
- Batch by entity, 3–5 facts per entity drawn from all KBs.
- Send to a human whenever independence signals fire: same source hash, near-duplicate text, one evidence citing the other, identical quote or shared rare errors.
- Run audits blind and show the rule next to each item.
- For entity links, spend about 300–900 human labels per entity type, chosen by uncertainty.

### With or without Neo4j

Everything above holds in both cases. The Git files and the links repo are the master copy, and agents call the same tools, so the graph engine can be added or removed without agents noticing.

|  | Without Neo4j | With Neo4j (read-only view) |
| --- | --- | --- |
| Where the graph lives | KB files, plus a SQLite link index rebuilt from the links repo | Neo4j on the server, loaded from the same files |
| Graph expansion and hops | The KB's own code | Fixed Cypher queries run by the search server |
| Runs on | The KB PC alone | KB PC plus the server |
| Strengths | Nothing extra to run or approve | Path queries across KBs, ranking of central entities, speed on large graphs |
| Costs | Slower multi-hop on large graphs | Second system, short freshness lag, one more component to bring inside |
| Detaching a KB | Its links are marked detached in the index | Its data is dropped from Neo4j; its links stay in the links repo |

**Automatic syncing (if Neo4j is used).**

- **Triggers:** after each KB's nightly run, after a merge request is merged, and when the lockfile or links change.
- **Load:** the service exports the changed KB with `intelkb export` and loads it into a fresh copy. It switches over only after the load passes its checks, the same way the search index is rebuilt today, so agents never see a half-loaded graph.
- **Per edition:** with Enterprise, each KB gets its own database and the switch moves an alias. With Community, everything sits in one database and a reload replaces that KB's nodes in one transaction.
- **Loader:** the n10s plugin on the server, or a Neo4j Python driver added to the bundle. The driver needs no server plugin but is one more file through the filter.
- **Rules:** nobody edits Neo4j by hand and agents never write to it. When it disagrees with the files, it is rebuilt. A health check compares node and edge counts with the files. The lag is minutes after each nightly run.

**Neo4j in agent search (if Neo4j is used).**

- **Search flow:** text and vector search and RRF stay the same; only the graph expansion step and the hop tools query Neo4j instead of the files.
- **Gains:** questions like "how is A connected to B within 3 hops, across KBs", ranking of nearby entities by how central they are, and faster traversal as graphs grow.
- **Fixed queries only:** agents never write Cypher. The search server runs tested queries, which keeps the 3-hop cap, trust rules and provenance log in force.
- **Access:** Community has no role-based access control, so the search server keeps filtering by the caller's clearance. The combined graph is more sensitive than any single KB and needs the highest protection it contains.
- **Fallback:** if Neo4j is down or behind, search falls back to the file graph, so agents never depend on it.

### What goes on the graph, and how search works

The graph holds only structured, verified edges; everything else stays in the files and is found by normal search. The split is a fixed rule applied by the export, not a judgement by an AI or a person.

**The rule today (`intelkb export`).**

- Each verified entity file becomes a node, with its type, name and aliases.
- A fact becomes an edge only when its value is another entity in the KB, such as `owned_by: org/finance-it`.
- A fact with a plain value (a date, a number, a phrase) stays a property on the node.
- Only facts with status verified, single\_source or disputed are exported. Each carries its status, verifier and evidence quotes on a separate statement node.
- Not exported: candidate facts, document and chunk text, the topic wiki, and Confluence RAG hits. Nuance such as "probably", "per one source" or "until 2025" lives in the fact file and its quotes.

**Three gaps in the current export** (found by reading the code; to fix only if decision 13 goes for Neo4j).

1. `valid_from` is not exported, so the time of a fact is lost.
2. Facts marked `needs_recheck` or `retired` are dropped silently, so a path can look absent when the link is only under review. Mark them instead of dropping them.
3. A disputed edge looks like any other edge, because its status sits on a separate node that a simple query ignores. Put the status on the edge itself.

**Proposed query rules.** Queries default to verified only. Single-source and disputed edges appear only when asked for, and are labelled. A graph hit is a pointer: the agent opens the fact, reads its status and quote, and cites it through `cite` before using it.

**Variations to decide inside** (the rule above is the default; these are alternatives for Nate or the inside agent).

- Export every entity-valued fact as an edge (today), or only an allowlist of properties, such as ownership, membership and location, and leave the rest as node properties.
- Keep disputed edges in the graph with a visible status (proposed), or leave them out of it entirely.
- Keep under-review and retired facts out of the graph (today), or include them marked, so history and paths stay complete.
- Export valid\_from and a validity window, or keep the graph as a snapshot of what is true now.

**How agent search works today** (read from `intelkb/search.py`).

1. **Rewriting.** The query is rewritten into variants: synonyms from the schema glossary, translations into the other languages, and prefix or morphology forms.
2. **Lanes.** Keyword search (BM25) over verified facts, cards and chunks, a name and alias n-gram index, vector search when embeddings are on, an optional sparse lane, and Confluence RAG through MCP each return a ranked list.
3. **Fusion.** Reciprocal rank fusion (k = 60) merges the lists using rank positions only. The user's own words weigh 2.0, translated and synonym variants 0.8 each, prefix variants 0.6. A layer weight then nudges results: verified 1.2, wiki 1.15, concept and finding 1.1, document and candidate 1.0, external 0.9.
4. **Re-ranking (optional).** A cross-encoder rechecks the top 30 fused candidates when `[search] rerank` allows it: off, only deep searches, or always. If it finds nothing that clearly answers, the result is flagged as low relevance.
5. **Graph expansion.** The top 5 hits each add up to 8 verified neighbours from the files. This is the only step Neo4j would replace.
6. **Result.** Each hit shows its layer, citation key, locator and link. Agents trust answers in this order: wiki, verified facts, candidates, documents, then Confluence (labelled unverified). Quotes go through `cite`, and `verify_answer` checks the claims before delivery.

With Neo4j, steps 1 to 4 and 6 stay as they are. Step 5 would run fixed, tested queries against Neo4j, with the same 3-hop cap, and would fall back to the file graph if Neo4j is down or behind.

**What is strict and what is not.** Search stays wide: verified facts, candidates, cards, raw passages, documents and Confluence are all searched, so agents can discover anything. Raw sources stay reachable: the saved, versioned snapshot of each document is split into passages that search returns, `read_source` opens a passage, and the original file is kept locally and in Git LFS. The strictness applies only to what agents claim.

- Only actual quotes must be exact: they go through `cite`, and `verify_answer` checks that the words appear in the snapshot.
- Citations are per claim, shown as footnotes, not on every sentence (Nate's decision; every-sentence citing was too strict).
- Agents stay free to synthesise, reason and offer realisations. Factual claims presented as sourced carry a citation and are labelled verified, single-source or candidate.
- Facts alone are a poor index: in the one detailed test in the research, facts as triples scored 0.39 against 0.89 for routed retrieval over text, and replacing text with extracted facts lost 16 to 22 points. That is why raw passages stay beside the graph, and why the pilot should score each layer, and graph expansion on and off, before anyone relies on the graph.

The search pattern itself (keyword plus vector, fused by rank, optional re-ranker) is the standard proven one, and the research found it best supported for Hebrew. Graph expansion from top hits is the less common part.

## Open decisions

All 13 are about running several connected KBs. Decisions 7, 10, 12 and 13 also change how a single KB works.

1. **Link file format.** Options: (a) SSSOM TSV, (b) own YAML with SSSOM field names, (c) a nomenklatura SQLite store exported to Git. Recommended: (b), exportable to SSSOM later. It matches the YAML used everywhere else and stays readable in Git.
2. **Cross-KB entity IDs.** Options: (a) pairwise links only, (b) derived cluster IDs in the index only, (c) a central registry KB that mints canonical IDs. Recommended: (b). Claim hashes need a shared key, and keeping it derived means no KB depends on it. (c) makes detaching hard.
3. **Whether a verification in one KB counts in another.** Options: (a) never, peer attestations are leads only, (b) a per-peer trust policy, (c) any "verified" is accepted. Recommended: (b): in-house KBs on the same policy version start at "accept with spot-check"; imported KBs stay "lead only". No outside precedent; this is inference.
4. **Where trust policy lives.** Options: (a) in each consuming KB as `trust.yaml`, (b) in the links repo. Recommended: (b), because policy about peers is part of the link layer. The cost: KB owners do not control their own import rules.
5. **How KBs are composed.** Options: (a) a lockfile read by the service, (b) Git submodules, (c) a monorepo. Recommended: (a). Per-repo access control, one-line swaps, no submodule confusion on Windows.
6. **Which links agents follow on their own.** Options: (a) approved "same" only, (b) "same" plus approved "related", (c) any link, with labels. Recommended: (b), within the 3-hop cap. "Close" stays display-only because chaining spreads errors.
7. **Search default.** Options: (a) the agent names the KB, as now, (b) fan out to all mounted KBs with RRF, names only to narrow. Recommended: (b), because routing by KB descriptions is fragile with weaker models such as GLM. Test it in the pilot.
8. **Detach behaviour.** Options: (a) keep links hidden as "detached", (b) delete them, (c) archive them to a separate folder. Recommended: (a). Re-attaching then needs no re-review.
9. **Link classification.** Options: (a) split link files per classification, (b) one file filtered at runtime. Recommended: (a): what is never delivered cannot leak. Whether "KB X holds material on Y, request access" should be discoverable at all: leave off until the security owner decides.
10. **Entity matcher.** Options: (a) Splink (probabilistic, DuckDB), (b) nomenklatura (MIT, SQLite, review screen), (c) an open-weight LLM matcher. Recommended: (b) as the judgement store, with an LLM or Splink proposing candidates. Hebrew, Arabic and Persian names are untested in it; test first.
11. **Whether link review goes through the E3 rules.** Options: (a) yes, as its own kind, (b) links always need a human. Recommended: (a), with stricter numbers for "same", since one bad "same" link can merge two large clusters.
12. **Audit sizing and the next automation step.** Options: (a) keep the 10% audit, (b) a fixed number per KB and kind using Wilson intervals, (c) (b) plus calibrated auto-approval within a kind. Recommended: (b) now, (c) later. A fixed percentage over-audits large KBs and under-audits small ones. (c) needs a random audit stream and recalibration whenever a KB is attached.
13. **Graph engine.** Options: (a) no Neo4j: files plus a SQLite link index, (b) Neo4j as a read-only view, synced automatically and used by search behind the same tools, (c) Neo4j as the master store. Recommended: run the pilot on (a), with tools written so the engine can be swapped, then add (b) when cross-KB path questions or graph exploration need it. Never (c): it would bypass Git review, history and clean detaching. Before (b), confirm whether Neo4j is installed, which edition, and that the KB PC can reach the server; Enterprise is needed for one database per KB and per-role access.

## Pilot tests and gaps

**Test in the pilot:**

- Two in-house KBs and one imported KB, about 20 real questions that need hops across KBs, rerun with one KB detached. The agent must say "KB X unavailable" and not guess.
- Link precision on Hebrew, Arabic and Persian names, and the oversized-cluster alert.
- Fan-out search against named-KB routing with GLM models.
- Whether T3 Code, Orca and the internal Claude Code cope with a changed KB set without a restart.
- Entity-grouped against mixed batches, and blind against non-blind audits.
- If Neo4j is considered: load two KBs' exports into it, run the same cross-KB questions through the file graph and through Neo4j, and compare answers, speed and the sync lag after a nightly run. Check the n10s plugin version against the server's Neo4j version.

**Gaps in the research:**

- No public source on how intelligence organisations manage entity identity across KBs.
- No benchmark for cross-KB hopping; traversal evidence comes from single-graph studies and non-GLM models.
- The attestation and trust-policy pattern is inference.
- ICD 206 and ICD 501 were read only from secondary summaries or not at all.
- Current SSSOM and ODCS versions, and nomenklatura on Windows, were not verified.
- No measured effect for "review once, apply everywhere" or verification at the point of use.
- One unverified user report says Claude Code ignores MCP tool-list changes mid-session.

## Sources

- [Data Mesh Principles](https://martinfowler.com/articles/data-mesh-principles.html) · [ODCS](https://bitol-io.github.io/open-data-contract-standard/latest/standard)
- OpenSanctions: [identifiers](https://www.opensanctions.org/docs/identifiers/), [statements](https://www.opensanctions.org/docs/statements/), [deduplication](https://www.opensanctions.org/articles/2021-11-11-deduplication) · [nomenklatura](https://pypi.org/project/nomenklatura/4.12.5/)
- [Aleph cross-referencing](https://docs.aleph.occrp.org/developers/explanation/cross-referencing) · [MDM implementation styles](https://www.datamation.com/big-data/master-data-management-implementation-styles/)
- [The sameAs Problem survey](https://ar5iv.labs.arxiv.org/html/1907.10528) · [SSSOM paper](https://pmc.ncbi.nlm.nih.gov/articles/PMC9216545), [justifications](https://mapping-commons.github.io/sssom/mapping_justification/) · [W3C VoID](https://www.w3.org/TR/void/)
- [Unpublish pattern](https://patterns.dataincubator.org/book/unpublish.html) · [Hogan et al., web of data](https://www.aidanhogan.com/docs/lively-tenacious-web-of-data.pdf) · [TFDS versioning](https://www.tensorflow.org/datasets/datasets_versioning) · [Wikibase federated properties](https://doc.wikimedia.org/Wikibase/master/php/docs_components_repo-federated-properties.html)
- [Wikidata ranking](https://webcf.waybackmachine.org/web/20220322134249/https://www.wikidata.org/wiki/Special:MyLanguage/Help:Ranking) · [Nanopublications](https://ar5iv.labs.arxiv.org/html/1809.06532) · [Admiralty code](https://en.wikipedia.org/wiki/Admiralty_code) · [Truth discovery survey](https://ar5iv.labs.arxiv.org/html/1505.02463)
- [FedX](https://arxiv.org/pdf/1210.5403) · [SPARQL 1.1 Federated Query](https://www.w3.org/TR/sparql11-federated-query/) · [RRF](https://cormack.uwaterloo.ca/cormacksigir09-rrf.pdf) · [ToG-2](https://arxiv.org/html/2407.10805) · [HippoRAG 2](https://arxiv.org/html/2502.14802) · [FanOutQA](https://ar5iv.labs.arxiv.org/html/2402.14116)
- [Cursor forum on list\_changed](https://forum.cursor.com/t/mcp-notifications-tools-list-changed-not-acted-on-mid-session/161459) · [Anthropic, Writing tools for agents](https://www.anthropic.com/engineering/writing-tools-for-agents)
- [Gao et al., KG accuracy evaluation](https://arxiv.org/pdf/1907.09657.pdf) · [Marchesin & Silvello](https://www.vldb.org/pvldb/vol17/p2392-marchesin.pdf) · [Trust or Escalate](https://arxiv.org/abs/2407.18370) · [Bias in the Loop](https://arxiv.org/html/2509.08514v1) · [Battleship active learning](https://ar5iv.labs.arxiv.org/html/2311.15685)
- [Splink in production](https://moj-analytical-services.github.io/splink/blog/2026/01/29/running-splink-in-production.html) · [NIST SP 800-162](https://csrc.nist.gov/pubs/sp/800/162/upd2/final)
- [Neo4j editions](https://neo4j.com/docs/operations-manual/current/introduction/) · [Neo4j databases per edition](https://neo4j.com/docs/cypher-manual/current/databases/) · [Cypher and Neo4j editions](https://neo4j.com/docs/cypher-manual/current/introduction/cypher-neo4j)

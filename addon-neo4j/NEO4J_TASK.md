# NEO4J_TASK: check the Neo4j server and test the KB graph in it

For an agent working inside the network (T3, Claude Code or Kimi), or for Nate by hand.
Write the result to `NEO4J_REPORT.md` (template at the end).

## Status: fact-finding and a test only

Using Neo4j is **open decision 13** in the brief "Connected KBs brief and open decisions" (Dec 14, 2026).
Nate has not decided it. So this task only:

1. finds out what the Neo4j server offers, and
2. runs a read-only test: loads one or two KB exports into a **test** database and runs a few queries.

Do not:

- change the intel-kb code, `config\settings.toml`, scheduled tasks or the Git server;
- build automatic syncing or connect search to Neo4j (that waits for Nate's decision);
- load anything into a Neo4j database that other people use, unless its owner agrees first;
- write passwords or tokens into any file, commit, log or chat (use environment variables);
- put document text, internal host names or people's data in `NEO4J_REPORT.md` (it may go outside).

Stop and ask Nate before anything that cannot be undone.

## Background (short)

- The KB's graph lives in its files: each verified entity file is a node; a fact whose value is another
  entity (for example `owned_by: org/finance-it`) is a typed edge. Search expands along these edges in
  `intelkb/search.py` (`_expand`, which calls `store.neighbours`). There is no graph database today.
- `intelkb export <file.ttl> --kb <name>` writes a KB's verified graph, with provenance (status,
  verified_by, evidence quotes and citation keys), to an RDF Turtle file. Every ID contains the KB name
  (`https://intel-kb.local/<kb>/entity/...`), so several KBs can sit in one graph without clashing.
- Neo4j loads Turtle through the **n10s (neosemantics)** plugin.
- `[graph] engine = "neo4j"` in the settings is only a label today; nothing reads from or writes to Neo4j.

## What goes on the graph, and what does not (proposed rule, not yet decided)

Not all knowledge belongs on a graph, and a graph must not make things look more certain than they are.
The split is a fixed rule in the export, not a judgement by an AI or a person:

- Each verified entity file is a node (type, name, aliases).
- A fact is an edge only when its value is another entity in the KB (`owned_by: org/finance-it`).
  A plain value (date, number, phrase) stays a property on the node.
- Exported statuses today: verified, single_source, disputed. Each carries status, verifier and quotes
  on a separate statement node.
- Not on the graph: candidate facts, document and chunk text, the topic wiki, Confluence RAG hits, and
  nuance ("probably", "per one source", "until 2025"). These stay in the files and in normal search.
- Raw sources stay searchable and readable (snapshots, cards, passages, `read_source`, originals).
  Search stays wide; only claims are strict (exact quotes through `cite`, status shown, claim-level citations).

Three gaps found by reading `intelkb/export.py` (to be fixed only if Nate decides for Neo4j). Check each
on the test export in Step 4, read-only, and record what you see:

1. `valid_from` is not exported, so the time of a fact is lost.
2. Facts with status `needs_recheck` or `retired` are dropped, so a path can look absent when the link is
   only under review.
3. A disputed edge looks like any other edge; its status is on a separate statement node that a plain
   query ignores.

Proposed query rules (for later): default to verified only; show single-source and disputed edges only
when asked, labelled; a graph hit is a pointer, and the agent opens the fact and cites it through `cite`
before using it.

Open variations for Nate to decide: export every entity-valued fact or only an allowlist of properties;
keep disputed edges with a visible status or leave them out; include under-review and retired facts marked
or leave them out; export a validity window or keep a snapshot of what is true now.

Graph expansion (top 5 hits, up to 8 neighbours each) is the one search step Neo4j would replace. The
evidence that it helps is mixed, so the pilot should measure it before anyone relies on it (see
`docs/research/` and the brief). Do not change `[search] graph_expand` or any setting for this task.

## Step 1: server facts (read-only)

Ask the server owner, or check yourself with read-only queries in Neo4j Browser or `cypher-shell`.

| Question | How to check |
| --- | --- |
| Is Neo4j installed? Which version and edition? | `CALL dbms.components() YIELD name, versions, edition RETURN *` |
| Is n10s installed? Which version? | `SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'n10s' RETURN count(*)`; plugin folder file name |
| Is APOC installed? | `SHOW PROCEDURES YIELD name WHERE name STARTS WITH 'apoc' RETURN count(*)` |
| How many databases exist, and are they in use? | `SHOW DATABASES` (Community: one user database only) |
| Can we get a separate test database or instance? | ask the owner |
| Login: local users, LDAP or Active Directory? Roles? | ask the owner (roles and LDAP need Enterprise) |
| Can the KB PC reach the server? | on the KB PC: `Test-NetConnection <server> -Port 7687` (Bolt) and `-Port 7474` (HTTP) |
| Classification of the server, and who may read it | ask the owner |
| Backups, and who runs the server | ask the owner |
| Is the Neo4j Python driver on the inside package mirror? | `pip download neo4j --no-deps -d C:\tmp\neo4jcheck` against the inside mirror (download only, do not install into the KB's `.venv`) |

If n10s is missing, write that down. Do not install plugins on a server you do not own.

## Step 2: export a test KB (on the KB PC)

Use a small KB, or the pilot KB, after a nightly run:

    cd C:\intel-kb-offline
    .\.venv\Scripts\intelkb.exe export C:\tmp\neo4j-test\<kb>.ttl --kb <kb>

Note the file size and the number of verified entities (`intelkb stats --kb <kb>`).
The file holds evidence quotes: treat it with the KB's own classification, and delete it after the test.

## Step 3: load into a test database (only with the owner's OK)

Only into an empty test database or a separate test instance. If the server is Community Edition and its
one database is in use, stop here and report.

Copy the `.ttl` file to the server's import folder (or wherever the owner says), then:

    CREATE CONSTRAINT n10s_unique_uri IF NOT EXISTS FOR (r:Resource) REQUIRE r.uri IS UNIQUE;
    CALL n10s.graphconfig.init({handleVocabUris: 'SHORTEN'});
    CALL n10s.rdf.import.fetch('file:///<path on the server>/<kb>.ttl', 'Turtle');

Check the n10s documentation for the server's version: file URLs may need a server setting, and
procedure names can differ between versions. Record the import summary (triples loaded, time taken).

If two KBs are available, load the second the same way and note whether anything clashed.

## Step 4: test queries (read-only)

Property and label names come from the KB's ontology; after `SHORTEN` they carry a prefix such as
`kb__owned_by`. Look at the real names first:

    CALL db.labels();
    CALL db.relationshipTypes();
    MATCH (n:Resource) RETURN count(n);

Then try, with real entity IDs from the KB:

1. **One entity and its neighbours** (what `_expand` does today):

       MATCH (e:Resource {uri: '<entity uri>'})-[r]-(n) RETURN type(r), n.uri LIMIT 25;

2. **Path between two entities, up to 3 hops** (the new kind of question):

       MATCH p = shortestPath((a:Resource {uri: '<uri A>'})-[*..3]-(b:Resource {uri: '<uri B>'}))
       RETURN [x IN nodes(p) | x.uri] AS path;

3. **The same question across two KBs** (only if two KBs are loaded and you know an entity that is in both).
4. **Provenance**: check that a fact's status, `verified_by` and evidence quotes came through.
5. **The three gaps**: (a) does any fact in the graph have a validity date (`valid_from`)? (b) pick one fact
   with status `needs_recheck` or `retired` in the KB files and check whether it is in the graph; (c) pick one
   `disputed` fact and check whether a query for the plain edge shows its status. Write the answers down.

For each query, record the time and whether the answer matches what the KB files say. Compare query 1 with
`search` in the KB (MCP or CLI) for the same entity.

## Step 5: clean up

Drop the test data or database (with the owner's OK), and delete `C:\tmp\neo4j-test\`.

## What would come later, if Nate decides for Neo4j (not part of this task)

From the brief, for orientation only:

- **Automatic syncing:** after each nightly run, merged merge request, or change of connected KBs or links,
  the service exports the changed KB and loads it into a fresh copy, then switches over once checks pass
  (as the search index does today). Enterprise: one database per KB, switch by alias. Community: one
  database, replace that KB's nodes in one transaction. Neo4j is never edited by hand or by agents; the
  Git files win, and a health check compares node and edge counts with the files.
- **Agent search:** text and vector search and RRF stay as they are; only the graph expansion step and the
  hop tools would query Neo4j, through fixed tested queries in the search server. Agents never write Cypher.
  The 3-hop cap, trust rules, provenance log and access filtering stay in the search server. If Neo4j is
  down or behind, search falls back to the file graph.
- **Neo4j as the master store** is not recommended: it would bypass Git review, history and clean detaching.

## NEO4J_REPORT.md template

No document text, internal host names or people's data.

    # NEO4J_REPORT (date)

    ## Server
    Version / edition:
    n10s (version) / APOC:
    Databases (count, in use?):
    Test database or instance available:
    Login (local / LDAP), roles:
    Reachable from the KB PC (7687 / 7474):
    Neo4j Python driver on the inside mirror:
    Owner's conditions:

    ## Test
    KBs loaded (verified entities, file size):
    Import result (triples, time, errors):
    Query 1 neighbours: time, matches the files? (yes/no, differences)
    Query 2 path: time, result sensible?
    Query 3 across KBs: done? result?
    Provenance came through? (status, verified_by, quotes)
    Gap checks: valid_from present? under-review or retired fact present? disputed status visible on the edge?
    Problems:

    ## Recommendation from what was seen
    (one paragraph)

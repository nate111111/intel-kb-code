# Knowledge base

This repository is the master copy of one intel-kb knowledge base. It is written by the
intelkb pipeline and reviewed by people through merge requests. Do not edit `sources/`.

| Folder | Layer | Who writes it | Reviewed? |
| --- | --- | --- | --- |
| `sources/<id>/` | 1. Source snapshots (immutable, anchored) | pipeline | no (never edited) |
| `cards/` | 1. AI retrieval card per source | pipeline | flagged cards + 5% sample |
| `candidates/` | 2. Candidate facts with verified quotes | pipeline | no (unverified) |
| `entities/<Type>/` | 3. Verified facts, one file per entity | proposals | **yes: merge = approval** |
| `wiki/` | 4. Topic wiki from verified facts | pipeline | **yes** |
| `ontology/` | Types and properties (OWL + SHACL) | discovery / people | **yes, always a person** |
| `digests/` | Morning digest per nightly run | pipeline | read it |
| `sources.yaml` | Watchlist: folders and Confluence spaces | people | - |
| `tradecraft/` | Grading criteria, independent-source rules, time words, likelihood terms, owners | people | **yes** |

To approve facts: open the merge request, check the quotes (each has a link to the exact passage),
edit entity files in the branch if needed, merge. To reject: close the merge request.

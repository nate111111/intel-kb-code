# Shared glossary for agents across KBs

Dec 16, 2026 · @nate ka

Every term agents need is written once, in one of three layers: a core glossary for all KBs, domain packs for sub-domains that several KBs share, and local terms inside one KB. KBs point to terms by ID and never copy them. A lint check blocks a second definition of a term that a mounted layer already has.

## Purpose and status

Agents inside need the organisation's working language: abbreviations, internal terms, unit and system names, Hebrew and English forms of the same word. Most of these terms apply across all domains. Some belong to one sub-domain that several KBs share. A few exist in only one KB. The goal is that each term has one definition, one owner and one place, so the same term is never defined twice in slightly different words.

**Status.** This is a design for the agents and owners inside to build and adjust. Nothing in it is built yet. Decided by Nate on 16 Dec 2026: three layers, including domain packs, because KBs will share sub-domains. Everything else here (file formats, check rules, tool names, thresholds) is a proposed default. Section 10 lists what still has to be decided inside.

**How it fits the existing Intel KB.**

- `ontology/core.ttl` and `ontology/vocab/local.ttl` stay as they are. They hold classes, properties and relation terms, which describe the structure of the data. The glossary holds the language people and documents use. Section 10 asks whether to merge the two later.
- The search synonyms file (`[search] synonyms_file`) is generated from the glossary, so nobody keeps a second list by hand.
- Glossary layers are mounted the same way KBs are. If the lockfile from the Connected KBs brief (`composition.lock.yaml`) is adopted, they are listed there. If not, they are listed in the service config.
- Terms are vocabulary, not facts. They do not go through the source, candidate and verified-fact pipeline. They get owner approval through a merge request, plus the usual shadow review when an AI proposes them.

## Three layers: core, domain packs, KB-local

A term lives in the lowest layer that covers every KB using it. Each layer is a separate set of files with its own owner and version.

*Diagram: Each KB reads core, its own packs and its local terms (glossary layers · core, two packs, four KBs)*

| Layer | Holds | Where it lives | Owner | Example terms |
| --- | --- | --- | --- | --- |
| Core | Terms used across sub-domains: org-wide abbreviations, ranks, general internal terms, standard Hebrew/English pairs | Its own Git repo, `glossary-core` | A small central group | Org-wide abbreviations, general report types |
| Domain pack | Terms shared by two or more KBs in one sub-domain | One Git repo per pack, such as `glossary-pack-<domain>` | A person or team for that sub-domain, not one KB owner | Systems, jargon and code names of that sub-domain |
| KB-local | Terms that exist in one KB only | Inside the KB repo, `glossary/local.yaml` | The KB owner | A project name used only in that KB |

Three rules hold the layers together:

1. **A pack depends on core only.** A pack can link to core terms (broader, related). It can never depend on or link to another pack. This stops chains of packs and keeps the overlap check simple.
2. **A KB chooses its layers.** Every KB uses core. It lists the packs it uses, with versions, in its `kb.yaml`. It sees only those packs.
3. **Lower layers can narrow, never redefine.** A pack or KB may add a narrower term under a higher one, or add a scope note. It may not give a higher term a second definition.

## Term record format and layer manifests

Terms are written in YAML, like the rest of the KB, so they read well in Git and in merge requests. A build step turns them into W3C SKOS (Turtle) for ontology tools and into the search synonyms file. Each field below maps to a SKOS property, so nothing is lost in the conversion.

**One term:**

```yaml
- id: core:term/0042            # layer prefix + number; never reused
  pref:                         # skos:prefLabel, one per language
    he: "<Hebrew preferred form>"
    en: "<English preferred form>"
  alt:                          # skos:altLabel: spellings, transliterations
    he: ["<variant>", "<variant>"]
    en: ["<variant>"]
  abbr: ["<abbreviation>"]      # also skos:altLabel, kept apart for search
  definition:                   # skos:definition, one or two sentences
    he: "<definition>"
    en: "<definition>"
  scope_note: "<when to use it, when not>"   # skos:scopeNote
  broader: [core:term/0007]     # skos:broader (same layer or higher)
  related: [core:term/0101]     # skos:related
  homonym_of: []                # same label, different meaning, in another layer
  status: approved              # draft | approved | deprecated
  replaced_by: null             # set when deprecated
  classification: <label>       # optional; see Security
  always_in_context: false      # true = goes into the short AGENTS.md list
  owner: <person or team>
  proposed_by: <person or agent>
  approved_by: <person>
  approved_at: 2026-12-16
  since_version: 1.3.0
```

Required fields: `id`, at least one `pref` label, a `definition` in at least one language, `status` and `owner`. Everything else is optional.

**Layer manifest** (`glossary.yaml` at the root of each core or pack repo):

```yaml
id: pack-<domain>
layer: pack                     # core | pack
prefix: <domain>                # used in term IDs, e.g. <domain>:term/0012
version: 1.4.0                  # SemVer, see section 7
owner: <person or team>
depends_on:
  core: ">=1.2 <2"              # packs only; core depends on nothing
classification_ceiling: <label>
status: active                  # active | frozen | retired
```

**Addition to each KB's `kb.yaml`:**

```yaml
glossary:
  core: ">=1.2 <2"
  packs:
    - id: pack-<domain-a>
      version: "^1.0"
    - id: pack-<domain-b>
      version: "^0.3"
  local: glossary/local.yaml    # local IDs use the KB's own prefix
```

Each layer also keeps `redirects.yaml` (old ID to new ID, used when a term moves up a layer) and `tombstones.yaml` (retired IDs). This is the same pattern the Connected KBs brief uses for entities.

## Rules that keep overlap low

Overlap is prevented by where a term is allowed to live, not by cleanup afterwards.

1. **One home per term.** A term has one ID, one definition per language and one owner. Other layers refer to it by ID.
2. **Where a term goes:**
   - Used in one KB: it stays local.
   - Used by two or more KBs in the same sub-domain: it moves to that sub-domain's pack.
   - Used by KBs in different sub-domains: it moves to core.
3. **No redefining.** A lower layer may not use a label (preferred, alternate or abbreviation, after normalisation) that a higher layer it mounts already uses. There are two exceptions, and each must be declared:
   - `broader:` pointing to the higher term, when the lower term is a narrower meaning. It gets its own label, such as "\<term> (\<domain> use)".
   - `homonym_of:` with a scope note, when the same word really means something different in this layer.
4. **Narrow with a scope note before adding a term.** If a KB only needs to say how a core term is used locally, it adds a scope note on its own side (`local_notes:` keyed by the core ID). It does not add a new term.
5. **Same word, different meaning across packs is allowed.** Two packs never mount each other, so each keeps its own ID. A KB that mounts both gets both answers from `define`, with a warning (section 6).
6. **Deprecate, never delete.** A wrong or outdated term gets `status: deprecated` and `replaced_by:`. IDs are never reused.
7. **Moving a term up leaves a redirect.** When a local term moves to a pack, or a pack term to core, the old ID goes into `redirects.yaml`. Links, wiki pages and old agent answers keep resolving.

## Lint checks

A command such as `intelkb glossary lint` runs on every merge request to a glossary layer or to a KB's `glossary/local.yaml`. It checks the changed layer against every layer it can mount. A blocking result stops the merge. A warning goes into the merge request for the reviewer.

**Normalisation before matching.** Labels are compared after the same Hebrew, Arabic and Persian normalisation the KB search already uses. On top of that, the check removes niqqud, folds final letters to their regular forms, treats the geresh and gershayim variants (`'` `"` `׳` `״`) and their absence as the same, removes dots and spaces in abbreviations, and lowercases English. So three spellings of one Hebrew abbreviation, with gershayim, with a plain quote mark and with none, count as one label.

| Check | Result |
| --- | --- |
| A label in this layer matches a label in a higher mounted layer, with no `broader:` or `homonym_of:` | Block |
| Two terms in the same layer share a label | Block |
| A pack links to another pack's term | Block |
| A term links to a lower layer (core to pack, pack to KB-local) | Block |
| Missing required field, unknown ID in a link, reused or tombstoned ID | Block |
| A term's classification is above the layer's ceiling | Block |
| A definition is very similar to another term's definition in a mounted layer (embedding similarity with the bundled BGE-M3, threshold to be set on real pairs) | Warn |
| A local term's label appears in two or more KBs of the same sub-domain | Warn: suggest moving it to the pack |
| A pack term's label appears in KBs of two or more sub-domains | Warn: suggest moving it to core |
| A deprecated term is still linked from another term or a wiki page | Warn |
| A new `homonym_of:` declaration | Warn: the higher layer's owner must also approve |

The two "suggest moving" checks also run nightly across all KBs. They put suggestions into the review queue rather than waiting for a merge request.

## How agents and search use the glossary

Agents look terms up when they need them. They don't carry the whole glossary in their instructions, which would cost context on every call and drift out of date.

**1. A short must-know list in AGENTS.md.** Only terms marked `always_in_context: true`, about 20 to 30 of them. The build writes this list into AGENTS.md between two marker lines, so it's never edited by hand. Each entry is one line: label, abbreviation, a definition of at most 15 words.

**2. A `define` tool on the MCP server.** This would be the 17th tool, next to the existing 16.

```
define(term, kb=None, response_format="concise")
```

- Searches only the layers mounted for that KB (core, its packs, its local file), using the same normalisation as the lint check plus fuzzy matching.
- Returns, per match: ID, layer, preferred labels, definition, scope note, any local note, and `broader` terms. `detailed` adds alternate labels, related terms, owner and version.
- **Homonyms:** if two mounted layers give different meanings, it returns both with the warning "same word, two meanings" and each one's scope note. It never picks one.
- **Deprecated terms:** it returns the replacement and says the old term is deprecated.
- **Not found:** it says so plainly, suggests close labels ("did you mean") and writes the miss to the existing gap log. Misses that come up often become proposed terms.
- Without `kb`, it searches core only and says so.

**3. Search synonyms generated per KB.** The build writes one synonyms file per KB from that KB's layers. Each term gives one group: preferred labels, alternate labels and abbreviations in both languages. The file is set in `[search] synonyms_file`. Homonyms are never put in one group, so search doesn't mix two meanings. Hand-written synonyms that aren't glossary terms stay in a separate file, which the build merges in.

**4. Extraction prompts.** When the GLM extraction recipe reads a chunk, the pipeline finds glossary labels in that chunk by plain string match and adds only those terms' short definitions to the prompt. This adds a few hundred tokens at most and helps a small model read internal terms correctly.

**5. Wiki and answers.** Topic pages and agent answers can link a term by its ID, so a reader can open the definition. AGENTS.md tells agents to call `define` before guessing what an internal term or abbreviation means, and to say when a term isn't in the glossary.

## Review, promotion and versioning

Every change goes in by merge request and is approved by the owner of the layer it lands in.

**Who approves what.**

| Change | Approved by |
| --- | --- |
| New or changed local term | KB owner |
| New or changed pack term | Pack owner |
| New or changed core term | Core group |
| Moving a term up a layer | Owner of the target layer; the owners it moves from are notified |
| `homonym_of:` declaration | Owner of the lower layer and owner of the higher layer |
| `always_in_context: true` | Core group, because it adds to every agent's context |

**Where terms come from.**

- An analyst writes one in a merge request.
- An agent proposes one with `propose_change` (kind `term`). This happens when `define` misses more than once on the same label, or when extraction meets an unknown abbreviation.
- The nightly "suggest moving" check (section 5).

AI-proposed terms go through the same shadow review as other kinds, as a new review kind `term`. They leave shadow under the same rule as the rest, set in `[eval] leave_shadow_*`.

**Moving a term up, step by step.**

1. Lint or the nightly check suggests the move, or an owner asks for it.
2. A merge request adds the term to the target layer with a new ID, merging the best definition and all alternate labels from the copies.
3. The same merge request removes the lower copies and adds their IDs to `redirects.yaml`.
4. KBs pick up the change at their next version bump of that layer.

**Versioning (SemVer per layer).**

| Bump | When |
| --- | --- |
| Patch | Typo fix, added alternate label, clearer wording with the same meaning |
| Minor | New term, deprecated term, term moved in with a redirect |
| Major | A tombstoned ID with no redirect, or a change to the ID prefix |

A change in what a term means is never an edit. It's a new term, and the old one is deprecated with `replaced_by:`. That keeps major bumps rare and old answers readable. KBs pin a version range in `kb.yaml`, so a pack update never changes a KB without a version bump on the KB side.

## Security

Some terms are sensitive in themselves, such as code names. The glossary follows the same rules the Connected KBs brief sets for links.

- **Every term can carry a classification.** A term without one takes its layer's ceiling.
- **Files are split by classification** inside a layer, such as `terms/<classification>.yaml`. A less-cleared deployment simply doesn't receive the higher files.
- **A pack's ceiling is at least the highest term in it.** Lint blocks a term above the ceiling.
- **`define` and search filter by the caller before matching.** A term the caller may not see gives the same "not found" answer as a term that doesn't exist. Counts never include hidden terms.
- **Generated files inherit the highest classification they contain:** the AGENTS.md list, the synonyms files and the SKOS export. Keep `always_in_context` terms at the lowest level any agent runs at.

## Build steps for agents inside

Build in this order. Each step is usable alone, and each ends with a check a person can run. Ship it as an add-on to the install that's already inside, not as changes to the four repos already there.

1. **Create `glossary-core`.** Add the manifest, an empty `terms/` folder, `redirects.yaml` and `tombstones.yaml`. Seed it from what already exists: the glossary section of `SCHEMA.md` and the entries in the current synonyms file. Each seeded term starts as `draft` with `proposed_by: seed`, so a person approves it before it counts. *Check:* the core group approves the first 30 to 50 terms.
2. **Write the loader and `intelkb glossary lint`.** It reads the layers a KB lists in `kb.yaml`, normalises labels and runs the checks in section 5. Add it to the merge-request checks on the Git server. *Check:* plant a duplicate label in a test branch and confirm the merge is blocked.
3. **Write `intelkb glossary build`.** It writes the SKOS Turtle export, one synonyms file per KB and the AGENTS.md block between markers. Run it in the nightly job after the index rebuild. *Check:* search for an abbreviation and confirm the results include the full form.
4. **Add the `define` tool to the MCP server** with the behaviour in section 6, including the caller filter, the homonym warning and the gap-log write. *Check:* run `intelkb agent-eval` with and without the tool on questions that contain internal terms.
5. **Add `term` as a review kind** for `propose_change`, in shadow from the start.
6. **Add extraction-time hints** (section 6, item 4), behind a setting that starts off. *Check:* compare extraction quality with the setting on and off on the pilot documents.
7. **Create the first domain pack** when the second KB of a sub-domain arrives. Run the nightly "suggest moving" check to fill it from both KBs' local terms.

**What to measure in the pilot:** how often `define` finds a match, the most common misses in the gap log, how many duplicates lint blocks per month, and whether agent answers on questions with internal terms improve with the tool.

## Open decisions for inside

| # | Decision | Options | Proposed default |
| --- | --- | --- | --- |
| 1 | Writing format for terms | YAML with a SKOS export, or SKOS Turtle written directly | YAML: easier for analysts to read and edit, especially in Hebrew |
| 2 | Glossary versus `vocab/local.ttl` | Keep them apart, or merge the KB-local glossary into `local.ttl` | Keep them apart for now; review after the pilot |
| 3 | Where layers are listed | `composition.lock.yaml` (if adopted) or the service config | Follow whatever is decided for KBs |
| 4 | Who is the core group | Named people | To name inside |
| 5 | Size of the must-know list | 0 to about 30 terms | Start at 20 and measure |
| 6 | Definition-similarity threshold for the lint warning | A cosine value | Set on 100 to 200 real term pairs reviewed by people |
| 7 | When AI-proposed terms may skip shadow | The general `leave_shadow_*` rule, or never | The general rule |
| 8 | Moving terms up | Only when suggested and approved, or automatically after N KBs | Only after approval |

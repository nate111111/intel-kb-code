# Reading the KB in Obsidian

The KB repo is plain markdown with YAML front matter, so Obsidian can open it as a vault with no
changes. Generated pages (topic, concept, comparison, finding and entity pages) end with a
`Links:` line of `[[wikilinks]]`, which Obsidian uses for backlinks and the graph view. The usual
markdown links in the same pages keep working on the Git server.

## Set up (read-only)

1. Clone the KB repo to your PC (or open `data\<kb>\repo` on the KB PC, read only).
2. Obsidian: *Open folder as vault*, choose the repo folder.
3. Settings, Files and links: *Use [[Wikilinks]]* on; *Detect all file extensions* off.
4. Settings, Files and links, *Excluded files*: `sources/`, `candidates/`, `cards/`, `digests/`,
   `worktrees/` to keep the graph readable (open them through search when needed).
5. Graph view: filter `path:entities OR path:wiki OR path:findings`. Colour groups, e.g.
   `path:wiki/concepts`, `path:findings`, `path:entities/System`.

## Do not edit here

Changes go through merge requests on the Git server; the nightly job regenerates page bodies, so
edits made in Obsidian would be overwritten or rejected. To correct knowledge, use
`propose_change` (agents) or a merge request (people). To turn the links off:
`[synthesis] wikilinks = false`.

Useful plugin: Dataview, to list pages by front matter, e.g.

    TABLE kind, sources_count, page_status FROM "wiki/concepts"

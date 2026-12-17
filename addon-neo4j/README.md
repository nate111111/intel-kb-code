# intel-kb add-on: Neo4j check + Connected KBs brief (16 Dec 2026)

Two files for an intel-kb install that is already inside. This changes no code, settings
or scheduled tasks. It lives on this branch (`addon/neo4j-and-connected-kbs`), not on `main`,
so it will not arrive through `git pull` on an install folder cloned from `main`.

## What is in it

Each document comes in two formats with the same content: `.md` (plain text, easiest to open
or paste from inside) and `.docx` (Word, for anyone who finds `.md` awkward to open or send).

- `NEO4J_TASK.md` / `.docx`: a read-only check of the Neo4j server and a test of the KB graph
  in a test database. Using Neo4j is not decided yet; this task only collects facts.
- `Connected KBs brief and open decisions.md` / `.docx`: background reading for whoever runs
  the task or decides on Neo4j (decision 13 in this brief). Not required to run the task itself.
- `SHA256SUMS.txt`: checksums of all five files above.
- `README.md`: this file.

## How to bring it in

1. Clone just this branch, separately from the install folder:

       git clone -b addon/neo4j-and-connected-kbs --single-branch <this repo's inside URL> C:\intel-kb-addon

2. Check the files (PowerShell, in `C:\intel-kb-addon\addon-neo4j`):

       Get-FileHash 'NEO4J_TASK.md' -Algorithm SHA256
       Get-FileHash 'Connected KBs brief and open decisions.md' -Algorithm SHA256

   Each hash must match the matching line in `SHA256SUMS.txt`.

3. Copy `NEO4J_TASK.md` into the root of the install folder, next to `DISCOVERY_TASK.md`
   (for example `C:\intel-kb-offline\NEO4J_TASK.md`). Do not commit it there: a later
   `git pull` of `main` in the install folder should not stop on an untracked file it does
   not expect, but keeping it out of that repo's history avoids any chance of it.

4. Give the task file to the inside agent (T3, Claude Code or Kimi), or follow it by hand.
   The result goes in `NEO4J_REPORT.md`; the template is at the end of the task file.

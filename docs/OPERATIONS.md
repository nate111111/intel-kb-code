# Operations

How the KB stays consistent when several things write to it, and what it records for you.
Settings are in `config/settings.toml` (sections `[concurrency]`, `[log]`, `[gaps]`, `[checks]`,
`[sources]`); alternatives are in [OPTIONS.md](OPTIONS.md).

## Several writers, no clashes

Three things write to a KB: the nightly task, the poll task (every 5 minutes) and the MCP server
(agent proposals). They never overwrite each other's work:

- **Write lock.** Writers take `data/<kb>/.write.lock` (an operating-system file lock, so a crashed
  process releases it). The nightly run holds it for the whole run. Poll skips its turn while the
  lock is busy. An agent proposal waits up to `proposal_lock_wait_s` (20 s), then is **queued** in
  `data/<kb>/index/queue/` and routed by the review policy when the run ends (AI-approved to
  main, or a merge request). The agent is told so. A finding proposal waits the same 20 s, then
  the agent is asked to try again later.
- **Pushes to main.** Direct writes (snapshots, cards, changes the review policy approved without a
  person, approved pages and findings, approval stamps, the digest) are pushed with a retry: if someone merged meanwhile, the bot fetches, puts its
  commits on top (rebase) and pushes again; if that conflicts, it redoes the change on the
  server's main. `main` is never force-pushed.
- **Proposal branches stay mergeable.** One file per entity means two open merge requests often
  touch the same file. Each proposal records what it read: `base_commit` and the blob hash of
  every file it changes (`base_blobs`), shown at the bottom of the merge request and kept in
  `data/<kb>/index/pending/<branch>.json`. After every write to main, the bot checks each open
  bot branch (`facts/*`, `proposal/*`, `wiki/*`, `findings/*`):

  | Situation | What happens |
  | --- | --- |
  | merged | logged as `merge | <branch> by <person>`, record closed |
  | closed on the server without merge | logged as `close`, record closed |
  | main changed a file it touches | branch regenerated on the new main by re-applying its candidates (not a text rebase), force-pushed, merge request description updated. A candidate whose kind changed (e.g. a new fact that is now only an extra source) goes through the review policy again: it may go to main, be rejected, or stay for a person (`rebuild | … re-planned` in `log.md`) |
  | everything in it is already on main | branch deleted, merge request closed ("redundant") |
  | the value it proposes now conflicts with an approved fact | marked **stale-base** at the top of the merge request and re-routed as a dispute; nothing is overwritten |
  | a person pushed to the branch | left alone, listed in the digest |
  | wiki branch whose facts changed | closed; the pages are regenerated the next night |
  | findings branch | rebased if clean, otherwise marked stale-base for a person |

  Only bot-owned branches are force-pushed. Merge request updates work for GitLab, Gitea, GitHub,
  Bitbucket Server and Azure DevOps; with `provider = "none"` only the branches are handled.
  Turn it off with `rebuild_open_branches = false`.

Squash merges look like "closed without merge" in the log; the facts still arrive on main and
are stamped normally.

## log.md

An append-only history at the root of each KB repo, one line per event, committed with the run:

```
## [2026-12-05 01:14] ingest | Architecture review 2026 | doc-5d991d2f10 v2
## [2026-12-05 01:20] review | opened facts/2026-12-05-a1b2c3: 12 changes for review
## [2026-12-05 08:30] merge | facts/2026-12-05-a1b2c3 by Nate
## [2026-12-05 08:30] rebuild | proposal/t3-lead/2026-12-05-9f8e7d6c rebuilt on new main (1 changes)
```

Kinds: `ingest`, `review`, `merge`, `rebuild`, `close`, `wiki`, `check`, `gap` (plus `supersede`,
`finding` from other modules). Search it with `grep "] merge |" log.md`. Other code writes to it
with `intelkb.kblog.log_event(kb, kind, text)`.

## Gaps: what agents looked for and did not find

Every agent or CLI search whose top results contain no approved knowledge (verified or
AI-verified facts, wiki, concept or finding pages) is appended to `data/<kb>/gaps.jsonl`
(time, query, agent if known, layers seen, document hits). Evaluation runs are not logged.

The morning digest has a **Gaps** section: similar queries grouped, how often asked, when last,
and a suggestion:
- *facts missing*: ingested documents mention it, but no approved fact covers it; review the
  open merge requests or check the extraction.
- *not covered*: no source seems to cover it; ingest one.

`intelkb gaps --days 7` prints the same list. Gap queries stay on the KB PC (not in Git).

## Wider checks

`intelkb check` validates the verified layer (errors) and now also prints warnings:
orphan pages, pages citing unknown fact ids, broken links and wikilinks, topics with no facts,
entities no topic covers, quotes missing from the latest version of their source,
near-duplicate entity names without an alias, sources without a card. The nightly run counts
them in the digest and in `log.md`. `--core-only` skips the warnings.

## Original files

With `[sources] keep_originals = "both"` (default) every ingested file is copied, at ingest, to
`data/<kb>/originals/<sha256>.<ext>` on the KB PC **and**, when possible, into the KB repo under
`originals/` with Git LFS, so the Git server holds and backs up a second copy. The name is the file's SHA-256, so identical files are kept
once and a kept file is never overwritten. Confluence pages are kept as their storage-format
body (`.html`) per page version; attachments like files. `source.yaml` records, per version,
`original_sha256`, `original_size`, `original_store` and `original_file`, so a passage can be
traced to the exact bytes that were read, even after the file on the share is edited, moved or
deleted. `explain_fact` and `read_source` return `original_path`.

- `both` (default): the LFS copy is made only when `git lfs` is installed on the PC **and** the
  Git server accepts LFS. That is checked once per KB: a tiny file is pushed to a scratch branch
  `intelkb/lfs-probe`, which is deleted at once. The result is kept in `data/<kb>/lfs_state.json`
  and shown by `intelkb doctor` ("originals in Git LFS"). If it fails, originals are kept locally
  only and doctor and the morning digest say why. After fixing LFS, delete `lfs_state.json` to
  check again. `source.yaml` records `original_store: both` or `local` per version.
- `local`: only the copy on the KB PC.
- `git_lfs`: only the copy in the KB repo via Git LFS. Needs `git lfs` on the PC and LFS on the
  server; otherwise it falls back to `local` with a warning in the digest.
- `none`: keep only the text snapshot (the previous behaviour).

Originals are **not rebuildable**: `scripts\backup.ps1` copies new ones to
`backups\originals-<kb>\` each time. `intelkb doctor` shows the store size. Disk use is about the
size of the sources themselves.

## Langfuse tracing

Every LLM call (cards, facts, wiki and concept pages, AI review, vision, eval answers and judge,
query rewrites) is sent to Langfuse as a *generation*: model, prompt version, prompt and
response, time taken, token counts and any error. Calls are grouped under one *trace* per job:
a nightly run per KB, with spans for each document ingest, the review batch and the wiki
refresh; each MCP tool call from an agent; each eval run.

- **On by itself:** set `[langfuse] host` and the env vars `LANGFUSE_PUBLIC_KEY` /
  `LANGFUSE_SECRET_KEY`. Nothing else. `enabled = "off"` turns it off even then.
- **No SDK:** events go to Langfuse's public ingestion API (`/api/public/ingestion`) with
  httpx, so the offline bundle does not grow.
- **Never in the way:** events are queued and sent by a background thread every 2 s (or every
  `flush_every` events) and at exit. If Langfuse is down, the KB keeps working; the first
  failure is logged once.
- **Confidential text:** `include_text = false` sends only a hash and the length of prompts
  and responses.
- `intelkb doctor` checks that Langfuse answers.

## Reprocess after a prompt or model change

Every product records what made it: cards (`generated_by`), candidate files and facts
(`extracted_by`), wiki and concept pages (`generated_by`) and AI reviews (`review`) carry the
model, the global `[llm] prompt_version` and the job's own prompt version from
`intelkb/prompts.py` (`PROMPT_VERSIONS`, e.g. `facts-1`). When you improve a prompt, bump its
number there; then:

```powershell
intelkb reprocess --job facts --dry-run                      # what is outdated (prompt differs from current)
intelkb reprocess --job facts --budget 300                   # re-extract, at most 300 LLM calls
intelkb reprocess --job cards --model glm-4-old              # everything an old model made
intelkb reprocess --job review --prompt-version-below 2      # re-review AI-approved facts
intelkb reprocess --job all --source doc-5d991d2f10          # one source, every job
```

What each job does:

| Job | Re-run | Result |
| --- | --- | --- |
| `cards` | regenerate the card | unchanged cards only get a new stamp |
| `facts` | re-extract facts from the snapshot | new candidates go through the review policy like any night's; identical ones change nothing; facts no longer extracted are listed, never removed |
| `wiki` | mark topic and concept pages stale | regenerated and routed like any wiki refresh |
| `working` | mark working-wiki pages `reprocess: true` | regenerated by the working-wiki generator |
| `review` | re-run the AI reviewer on `ai_verified` facts | confirmed: new review stamp. Not confirmed: the fact keeps its status, gets a `rereview` note and goes to a person in a `facts/rereview-...` merge request (merge = confirm; retire it to reject) |

Selectors combine: `--prompt-version-below N`, `--model M`, `--source doc-...`, `--since
YYYY-MM-DD` (made on or after). Without a version or model selector, items whose job prompt
differs from the current one are picked. Every run writes a `reprocess` line to `log.md`.

`[reprocess] auto = true` makes the nightly run redo up to `per_night` outdated items per job
(`jobs`), inside the night's LLM budget, so a prompt change rolls out over a few nights.

## Undo a period of approvals

`intelkb revert --by ai --since <date> [--until <date>] [--kind ...] [--dry-run]` turns
everything one reviewer approved in a period back, as a branch `revert/...` and a merge request
(never directly on `main`). Facts are retired with the reason, not deleted. See
[AI_REVIEW.md](AI_REVIEW.md#undo-intelkb-revert). The revert is logged in `log.md` (`revert`).

## Safety flags

Passages that look like instructions to an AI are flagged at ingest (`suspicious` in the
snapshot's front matter), listed in the digest and logged (`safety` in `log.md`). Changes that
cite them always go to a person. See [AI_REVIEW.md](AI_REVIEW.md#instructions-hidden-in-documents).

## Parsing in a separate process, quarantine

Each file is parsed in its own child process (`intelkb/isolate.py`, "spawn" on Windows and Linux).
The parent watches the child's memory and stops it after `[ingest] parse_timeout_s` (300 s) or
above `parse_max_mb` (2048 MB): a crafted or broken PDF can no longer hang or crash the nightly
run. A file that fails is quarantined in `data\<kb>\quarantine.json`, listed in the morning
digest ("Quarantined files"), retried on the next nights and skipped after `parse_max_attempts`
(3) failures until the file changes. To retry at once, delete its entry from `quarantine.json`.
`parse_isolation = false` parses in the main process (debugging only).

## Long documents

A text with no blank lines (a 10 MB log or plain-text dump) used to become one segment and one
giant prompt that a real API rejects every night. Now (`intelkb/longdoc.py`):

- **Split.** A segment with a paragraph longer than `[ingest] max_segment_chars` (6000) is cut at
  sentence ends (`.` `!` `?` and the Arabic/Persian `؟` `۔`, Hebrew `׃`), else into fixed windows
  with a 200-character overlap. Each part is its own segment with its own anchor (`body.s1`,
  `body.s2`, ...; label "body, part 3 of 1745"), so passages, `cite` and quote checks work as for
  any other document. Word files with ordinary paragraphs are not changed. Fact extraction also
  cuts any segment much longer than one extraction part (older snapshots, long Word sections);
  each piece keeps the segment's anchor.
- **Card.** A document longer than `[cards] sample_over_chars` (200,000) gets its card from one
  call on a bounded sample (start, evenly spaced middles, end) plus its outline. The card says
  `sampled:` in its front matter.
- **Facts, part by part.** At most `[ingest] max_fact_calls_per_doc_per_night` (200) parts of one
  document per night. Progress is kept in `candidates/<source>.yaml` (`parts_done`,
  `parts_total`); the next night continues where it stopped, without a new card. If the night's
  call budget runs out inside a document, the parts done are kept too. A 10 MB file is about
  2,000 parts: about 10 nights at the default cap.
- **Digest.** "long document in progress: N of M parts" for each such document, until it is done.

To finish a long document sooner, raise the cap for a night (`intelkb nightly` with a larger
`max_fact_calls_per_doc_per_night` in `config\settings.toml`); the call budget still applies.

## Hidden text in documents

Text a reader cannot see is removed before the AI reads the document and the passage is
flagged (`intelkb/hidden.py`): hidden Word runs, white or near-white text, text of 2 pt or less,
and invisible (rendering mode 3), white or tiny PDF text. The passage gets the line
`[hidden text removed: N characters]`; the safety rule `hidden_text_removed` flags it, so a
change citing it goes to a person and the digest lists it. White text on a dark background is
flagged too (a false alarm costs a look). `[safety] strip_hidden_text = false` turns it off.

## Search index: one writer, compaction, clean-up

Only one process writes the LanceDB index at a time: `index.sync` takes the KB write lock (the
same lock as the nightly run, poll and ingest; the MCP server only reads). After every write
batch the table is compacted and its indexes updated (`optimize`); table versions older than
`[index] keep_versions_hours` (24) are dropped after a sync (at most hourly) and nightly, as they
otherwise pile up on disk. The index is always rebuildable from the KB repo:
`intelkb index --rebuild` (or delete `data\<kb>\index`).

## Index generations

The index lives in generations: `data\<kb>\index\gen-<settings hash>-<time>\`. The small file
`index\CURRENT` names the one searches read; `index\PREVIOUS` names the one before it.

- **When a new one is built**: on `intelkb index --rebuild`, or when the embedding model, its
  files (hashes in the model manifest) or the index settings (chunk size, overlap, index format)
  changed. Everyday syncs write into the current generation, under the KB write lock.
- **Built beside, switched in one step**: the new generation is built next to the one in use
  (marked `.building`). Searches keep using the old one. When it is complete, its
  `generation.json` (settings, repo commit, row counts, file hashes) is written and `CURRENT`
  is switched in one atomic file replace. The MCP server notices and reopens on its next search.
- **Crash during a build**: nothing switches; the next run resumes the build where its last
  checkpoint left off.
- **Rollback**: `intelkb index --rollback` switches back to `PREVIOUS` (one step; run it again to
  go forward). If the settings still name the new model, the next sync builds again: change the
  settings back first.
- **Old generations** (older than `PREVIOUS`) are deleted after a switch. One still read by a
  running process (`index\readers\`), or with a file still open (Windows), is listed in
  `index\pending_delete.json` and deleted later.
- **Status**: `intelkb index --status`, `intelkb doctor` and the morning digest show the
  generation in use, its size, table versions and anything waiting.
- **Cost**: twice the index disk space while a rebuild runs.
- An index from before generations (tables directly in `index\`) is used as it is; the first
  rebuild replaces it, and its tables are deleted once it is no longer `PREVIOUS`.

## Bundled models

`offline\models\manifest.json` lists every model file with its size and SHA-256. Before
`serve`, `nightly`, `ingest`, `index` and `reprocess` start, intelkb checks the files against it
(content is re-hashed only for files whose size or time changed, so a normal start is quick) and
refuses to start with a clear message if one is missing or changed, for example after a Temp or
disk clean-up or a half-copied bundle. `intelkb doctor` re-hashes every file. All model caches
(Hugging Face, fastembed, Docling) point at the bundle folder, never at `%TEMP%`.
`[models] verify = "doctor"` checks only in doctor; `"off"` never.
Without the bundle (INSTALL.md 1b, way B) `install.ps1 -HfEndpoint` or `-ModelMirror` runs
`scripts\fetch_models.py --from-pins bundle-pins`, which fetches every file in
`bundle-pins\models-manifest.json`, checks its SHA-256 and copies that manifest to `offline\models\`.

| Folder | Model | Licence | Source |
| --- | --- | --- | --- |
| `bge-m3\` | BGE-M3, dense, int8 ONNX (`onnx/model_int8.onnx` + tokenizer) | MIT | huggingface.co/Xenova/bge-m3 |
| `docling\` | Docling layout + TableFormer models | MIT / Apache-2.0 / CDLA | `docling-tools models download layout tableformer` |
| `hhem\model\`, `hhem\flan-t5-base\` | HHEM-2.1-Open claim checker, and the flan-t5-base config and tokenizer it loads | Apache-2.0 | vectara/hallucination_evaluation_model, google/flan-t5-base |
| (top level) | paraphrase-multilingual-MiniLM-L12-v2 (fastembed, fallback) | Apache-2.0 | fastembed |

The loaders find these folders by name (`intelkb/models.py` `folder()`): `[embeddings] local_path`,
`[parsers] docling_artifacts` and `[meaning] model_path` are empty by default and only needed for a
model kept somewhere else. The hidden-text check runs on the parsed result of every parser,
Docling included, inside the same isolated child process.

## Log files

Scheduled tasks write `logs\<command>.log` (`scripts/run_hidden.py`); Python log messages go to
`logs\intelkb.log` (`[log] file_dir`). Both rotate at 5 MB with 3 old files and stay correct
when several processes write at once (concurrent-log-handler takes a file lock around each write
and rotation; without it each process writes its own `<name>.<pid>.log`).

## Nightly exit codes

`intelkb nightly` exits with one code; Task Scheduler shows it as "Last Run Result"
(`logs\nightly.log` ends with `=== exit N`). With several KBs the highest code wins.

| Code | Meaning | What to do |
|---|---|---|
| 0 | Finished, or stopped at the time window, call budget or memory limit | nothing; single failed documents, and AI steps whose model call failed or gave an unusable reply (source grading, working wiki, ...), are in the digest and retried next run |
| 1 | Finished, but a run step failed: git pull or push, index, checks, or a step crashed | read the digest's "Failed" list and `logs\nightly.log` |
| 2 | Not started: another run held the KB lock, or a model file check failed | usually nothing; if it repeats, look for a stuck process |
| 3 | Not started: KB data is newer than this program | update intelkb, or run `intelkb migrate` |
| 4 | Stopped by a system fault: disk full, no permission, or a damaged search index | free space / fix permissions; for the index: `intelkb index --all --rebuild` |

`[schedule] fail_on_document_errors = true` makes a failed document (or failed AI step) give code 1 too.
A step that fails does not stop the night: the next steps still run.

## Damaged search index

The index (`data\<kb>\index`) is rebuilt from the KB repo, so damage loses nothing. A search
on a damaged index stops with one line, not a traceback:
`intelkb: search index damaged (...); run: intelkb index --kb <kb> --rebuild`
(exit code 4). MCP tools return the same message. `intelkb doctor --all` reports it as
`[FAIL] ... search index`. Facts, entities and sources still work meanwhile.

## Confluence retries

API ingest tries a request again after 429, 500, 502, 503, 504, a timeout or a dropped connection:
up to `[confluence] retries` (4) more times, waiting 2, 4, 8, 16 s (with jitter, at most
`retry_max_s`), or what the server's `Retry-After` header says. 401, 403 and 404 fail at once.
A page that still fails is listed in `confluence_state.json` and fetched again by id on the next
run; the space's "changed since" mark does not move past it.

## Traces without a Langfuse server

Self-hosting Langfuse needs Docker (Postgres, ClickHouse, Redis, S3), so it only makes sense if a
Langfuse server already runs inside. Without one, `[langfuse] local_jsonl = true` (on in the
pilot profile) writes the same events, one JSON line each, to
`data\traces\traces-<date>-<pid>.jsonl`; files older than `local_keep_days` (30) are deleted.
Setting `host` and the key environment variables switches to the server automatically.

## Security audit of the bundle

- The build runs `pip-audit` on the hash-locked packages and prints a table (also in
  `offline\security\pip-audit.txt`): package, version, advisory id, fixed version, and **accepted** or **OPEN**.
- Accepted advisories, each with a reason and a review date, go in `config\security_exceptions.toml`.
  Today the list is empty: `transformers` moved from 4.57.6 (9 advisories) to 5.24.1 (none known) on
  2026-12-05. 5.24.1 is the newest 5.x that fastembed accepts (5.25+ needs `huggingface_hub` 2.x,
  fastembed allows only below 2).
- `osv-scanner` checks the same pinned packages against an offline database copied into the bundle, at build
  time and again at install time. It reads the pins without re-resolving them (or the SBOM), has a time limit,
  and only warns. Full output: `offline\security\osv-report.txt` (build) and `osv-report-install.txt` (install).
- HHEM on transformers 5: HHEM's own model code (shipped in its folder) fails on 5.x
  (`all_tied_weights_keys`), so intel-kb loads HHEM with transformers' own `T5ForTokenClassification` and
  HHEM's weights (`[meaning] hhem_impl = "native"`, the default); no code from the model folder runs. The
  build's offline model check loads HHEM and scores a supported pair against its negation; if HHEM does not
  load, the build warns and the KB uses the LLM meaning check (`intelkb doctor` shows which).
- Upgrading `transformers` further: change the pin in `requirements.txt` and `pyproject.toml` (watch the
  `huggingface_hub` ceiling from fastembed), rebuild, and check the build's HHEM line and `intelkb doctor`.

## Report for outside help: `intelkb report-out`

`intelkb report-out [--kb <kb>] [--since 7d|48h|YYYY-MM-DD] [--out <folder>] [--no-doctor] [--results <folder>]`
writes `report-out-<date>.md` and `.json` (default: the current folder) that Nate can photograph or
retype to get help from outside. It holds versions (code commit, data format, Python, key packages,
models manifest), settings that differ from the defaults (values masked unless they are numbers,
booleans or documented values; secrets, hosts, paths and names never shown), doctor rows, recent
errors and tracebacks (exception type, scrubbed message, intelkb file and line, counts), exit codes,
counts (documents, facts, review queue, quarantine, open branches), nightly timings, quarantined AI
replies by job, eval and review-audit numbers, failing checks, watchdog rows, stress and self-test results.

It never includes document text, quotes, entity names, host names or people's data: only known
fields are read (allow-list), every message is scrubbed (e-mails, URLs, hosts, IPs, paths, file names,
quoted text, non-Latin script and words outside intelkb's own vocabulary are masked), known values
(secrets, settings values, KB names, user and computer name) are replaced, and the whole report ends
up ASCII. KBs are named `kb1`, `kb2`. Read it before it leaves. Details: [MAINTAINING.md](MAINTAINING.md#8-when-to-stop-and-report-out).

## Versions and updates

`intelkb version` prints the code commit, code hash, data format and key packages.
`intelkb version --check-update <folder of the new code>` lists what a new version changes (data
format and migrations, settings keys and defaults, index rebuild, packages, prompts, commands,
scripts) and the steps, without changing anything. Procedure: [UPDATING.md](UPDATING.md).

## Governance and incidents

Agent tokens, the audit log, permission labels, retract and purge, legal holds, retention, side-by-side
releases with rollback, the Windows service, the watchdog and secrets in Credential Manager:
[GOVERNANCE.md](GOVERNANCE.md). What to do when something goes wrong: [INCIDENTS.md](INCIDENTS.md).
Last successful runs are in `data\<kb>\last_success.json` (nightly, poll, backup); `intelkb watchdog` reads them.

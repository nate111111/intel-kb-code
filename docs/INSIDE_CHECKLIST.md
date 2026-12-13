# Inside-network checklist

For Nate and the AI assistant helping him inside the closed network. Work top to bottom.
Each step says what to run, what a pass looks like, and what to do if it fails.

**For the AI assistant:** read `docs/SESSION_HANDOVER.md` and `docs/BRIEF.md` first. Keep a
results file `checklist-results.md` in the repo root with one line per step:
`step | PASS/FAIL/SKIP | what you saw | what you changed`. Never put secrets (tokens, keys)
in that file, in settings files or in commits. Ask Nate before anything that cannot be
undone (deleting data, force-pushing, changing the Git server's settings).

Commands run in PowerShell from the repo folder (e.g. `C:\intel-kb-offline`). `intelkb`
below means `.\.venv\Scripts\intelkb.exe`.

---

## A. Before carrying the package in (outside, on the build PC)

| # | Check | Pass |
| --- | --- | --- |
| A1 | `scripts\windows_selftest.ps1` with internet | summary: all PASS (doctor shows INFO) |
| A2 | Same with `-SkipBuild`, network unplugged or Wi-Fi off | all PASS: proves nothing needs the internet |
| A3 | `offline\versions.txt` and `offline\manifest.json` exist | list Python 3.12.x, MinGit, VC++ runtime, wheel count and the models: bge-m3, docling, hhem, fastembed |
| A4 | `offline\checksums.txt`, `offline\requirements.lock`, `offline\models\manifest.json` exist | one checksum line per file; one `name==version --hash=sha256:` line per wheel |
| A4b | Read `offline\security\pip-audit.json` (and the osv-scanner output in the build log) | no known vulnerability in a package the KB uses, or one you accept and note in `checklist-results.md` |
| A4c | Optional: sign the bundle (`build_offline.ps1 -MinisignKey ...`) | `offline\checksums.txt.minisig` exists; the public key goes inside separately |
| A4d | The build's step 10 (completeness) | `offline\completeness.txt` starts with `RESULT: PASS`; it lists the re-ranker, sparse head, alias lists and osv database with their sizes |
| A4e | Commit the code, including `bundle-pins\` | `git status` clean; `bundle-pins\requirements.lock` and `models-manifest.json` committed |
| A5 | Choose a way in (INSTALL.md 1b). **Way A:** `scripts\bundle_to_git.ps1 -SelftestSummary selftest-logs\<time>\summary.md`. **Way B:** push the code only | A: ends with "Done", GitHub shows `bundle-manifest.json` and `files\`; no file over 100 MB. B: code repo on GitHub with `bundle-pins\` |

Do not copy or commit: `.venv\`, `data\`, `selftest-logs\`, `logs\`, `config\settings.toml` (these are
made on the PC; the venv is not portable).

## B. Install on the KB PC

| # | Run | Pass | If it fails |
| --- | --- | --- | --- |
| B1 | **Way A:** `git clone -b main -c core.longpaths=true -c core.autocrlf=false <inside bundle repo URL> C:\kb-bundle`, then `powershell -ExecutionPolicy Bypass -File C:\kb-bundle\bundle_from_git.ps1 -Target C:\intel-kb-offline`. **Way B:** clone the code repo to `C:\intel-kb-offline`. Short path, no OneDrive folder | A: "all parts OK", "all files OK", then "Done"; B: `bundle-pins\` is in the clone | A: a SHA-256 mismatch names the parts: `git pull` or clone again; if it stays, tell Nate which parts. No Git on the KB PC: clone on another inside PC and copy the folder |
| B1b | **Way B only:** know the mirror URLs: PyPI mirror (`.../simple`), Hugging Face mirror or a file server with the models, a file server for the installers | URLs written in `checklist-results.md` (no tokens) | ask IT |
| B2 | `powershell -ExecutionPolicy Bypass -File scripts\install.ps1 -CheckOnly` (way B: add `-PipIndexUrl <url> -HfEndpoint <url>` or `-ModelMirror <url>`, and `-ToolsMirror <url>`) | report of what is on the PC and the plan; nothing changed; no STOP line | save the output in `checklist-results.md` |
| B3 | Check the plan: Python 3.12 64-bit (found or will install), Git (found or MinGit), VC++ runtime (found or will install) | the plan matches what you expect | if the PC has Python 3.11/3.13 only: fine, 3.12 is installed next to it without changing it |
| B4 | `powershell -ExecutionPolicy Bypass -File scripts\install.ps1` (way B: the same options as in B2) | way B: no "bring these instead" lines at the end (else bring those files from a bundle, way A); checksums OK (way A), signature OK if signed, osv-scanner shows no new findings (if bundled), `.venv` created, "packages installed from offline\requirements.lock (hash-checked)" | checksum mismatch: copy `offline\` again. VC++ needs admin: approve the prompt or ask IT to run `offline\vc_redist.x64.exe` |
| B5 | `.\.venv\Scripts\python.exe -m pytest -q` | all passed | send the output out for a fix |
| B5b | `.\.venv\Scripts\intelkb.exe doctor` | "bundled model files (SHA-256)" OK with bge-m3, docling, hhem, fastembed; "file parsing isolation" OK | a model FAIL names the file: copy `offline\models` again |
| B6 | `.\.venv\Scripts\python.exe tests\windows_selftest.py --out selftest-inside --phase all` | all PASS (fake LLM + real local model, no network) | look at `selftest-inside\selftest_summary.md` |
| B7 | Change gate: `powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1` | `check-results\<time>\summary.md` says PASS; `eval_regression` SKIP (no baseline before the pilot), one known stress failure named. From now on every code change passes this before merge (docs/CI_INSIDE.md) | the summary names the failed step, its log and a hint |
| B8 | Optional, ask Nate: CI on the Git server: a runner on this PC and the matching file from `ci\` (docs/CI_INSIDE.md, part 3) | a test merge request shows the check running and its `check-results` artifact | the job log; runner tags/labels must match the file |

Antivirus: if files in `offline\` or `.venv\` are quarantined, ask IT to allow the folder.

## C. Collect these values

These are the open questions from the brief. Fill them into `config\settings.toml`. Put
secrets only in environment variables (`setx NAME "value"`, then open a new PowerShell).

| Setting | What you need | Where to find it |
| --- | --- | --- |
| `[[kb]] name`, `git_remote` | one empty repo per KB on the Git server, HTTPS clone URL | Git server web UI |
| `[[kb]] web_file_url` | link to a file in that repo, with `{path}` and `{anchor}` | open any file in the web UI, copy the URL pattern |
| `[git] provider` | gitlab, gitea, github, bitbucket_server or azure_devops | Git server's About page |
| `[git] api_url`, `project` | API base URL and project id/path | provider docs, e.g. GitLab `https://<host>/api/v4`, project `group/repo` |
| `INTELKB_GIT_TOKEN` (env) | bot (service-account) token: push to `main`, push branches, open merge requests | Git admin |
| Bot push rights on `main` | the bot may push to `main`; people may not (they merge merge requests). See INSTALL.md "Git server rights" | Git admin: protected branch settings |
| Git LFS on the server | yes / no (originals get a second copy in the repo when yes) | Git admin; test D10 below |
| `[git] author_name/email` | the bot's identity in commits | your choice |
| `[llm] base_url`, `model` | GLM, OpenAI-compatible, ends in `/v1` | GLM admin or docs |
| `INTELKB_LLM_KEY` (env) | GLM key, if needed | GLM admin |
| `[embeddings] mode` | `local` (bundled) unless an embedding API exists | ask: is there BGE-M3 or similar? then `api_base_url`, `api_model` |
| `[ocr] url`, `file_field`, `text_path`, `pages_path`, `page_text_key` | OCR request field and JSON response shape | test D4 below |
| `[vision] base_url`, `model` | OpenAI-compatible chat endpoint that accepts images | vision admin; or `mode = "off"` for now |
| `[confluence] base_url`, `api_flavor`, `INTELKB_CONFLUENCE_TOKEN` | Confluence URL, server or cloud, service account token | Confluence admin |
| `[confluence] rag_mcp_url`, `rag_tool`, `rag_query_arg`, `rag_limit_arg`, `rag_result_fields` | the RAG service's MCP endpoint, tool and field names | test D7 below |
| `INTELKB_RAG_TOKEN` (env), `[confluence] rag_auth_header`, `rag_auth_scheme` | the RAG service's login token and how it is sent (default `Authorization: Bearer <token>`) | RAG service owner; test D7 below |
| `[langfuse] host`, `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` (env) | Langfuse address and a project's key pair; tracing switches on by itself once all three are set | Langfuse project settings -> API keys |
| `[server] port` | 8765 unless taken | `netstat -ano \| findstr 8765` shows nothing |
| `INTELKB_MCP_TOKEN` (env) | a random token agents send to the KB server | generate one, see G0 below |
| `[kb_profile] name` | `pilot` (core only) for the first weeks; `full` later | `docs/PROFILES.md` |
| Number of T3 agents running at once | for sizing; > 5 at once: tell Nate | T3 team |
| Citation format | item types (how each item shows its type and id), note format for items, for synthesis documents and for repeats; footnotes or endnotes | Nate's citation skill inside; set `[citations]` and `[[citations.item_types]]` as in docs/CITATIONS.md section 4 |
| Writing language | keep `both` (pilot) for a few weeks, then choose `he`, `en` or `mixed` | compare cards and pages in both languages with Nate |

## D. Test each service

Run these before `doctor` so you see the real responses. Replace the URLs with yours.

```powershell
$h = @{ Authorization = "Bearer $env:INTELKB_LLM_KEY" }
```

| # | Service | Run | Pass |
| --- | --- | --- | --- |
| D1 | GLM models | `Invoke-RestMethod "http://glm.internal/v1/models" -Headers $h` | lists the model name you put in `[llm] model` |
| D2 | GLM chat | see snippet below | a short reply in `choices[0].message.content`; time < 30 s |
| D3 | Embedding API (only if `mode = "api"`) | `Invoke-RestMethod "<api_base_url>/models" -Headers $h` | lists the model |
| D4 | OCR | see snippet below, with a scanned 2-page PDF | JSON with the page text; note where the text sits (field names) and whether pages come separately |
| D5 | Vision (only if `mode = "api"`) | send one diagram image, see snippet below | a description of the image |
| D6 | Confluence REST | `Invoke-RestMethod "https://confluence.internal/rest/api/space?limit=3" -Headers @{Authorization="Bearer $env:INTELKB_CONFLUENCE_TOKEN"}` | 3 spaces; for cloud the path is `/wiki/rest/api/...` |
| D7 | Confluence RAG (MCP) | `setx INTELKB_RAG_TOKEN "<token>"` (new window), then `.\.venv\Scripts\python.exe scripts\probe_mcp.py http://confluence-rag.internal/mcp --header "Authorization=Bearer $env:INTELKB_RAG_TOKEN"` then the same with `--call <tool> --args "{\"query\": \"<topic>\", \"limit\": 3}"` | tool list, then results; copy the tool name, argument names and the result field names for text, title, url and page id into `[confluence]`. If the service wants another header (e.g. `X-Api-Key: <token>`), set `rag_auth_header = "X-Api-Key"` and `rag_auth_scheme = ""` |
| D10 | Langfuse (optional) | `Invoke-RestMethod "http://langfuse.internal/api/public/health"` | `status: OK`; then set `[langfuse] host` and the two key env vars; `intelkb doctor` shows "Langfuse tracing OK" and traces appear after the next run |
| D8 | Git server | `git ls-remote <git_remote>` | no error (empty output is fine for an empty repo) |
| D9 | Git API token | GitLab: `Invoke-RestMethod "<api_url>/user" -Headers @{"PRIVATE-TOKEN"=$env:INTELKB_GIT_TOKEN}`; others: the provider's "current user" call | the service account's name |
| D10 | Git LFS | `git lfs env` (PC side: shows a version), then in a scratch clone of the KB repo: `git checkout -b lfs-test; git lfs track "*.bin"; Set-Content t.bin "x"; git add .; git commit -m t; git push origin lfs-test; git push origin --delete lfs-test` | the push succeeds ("Uploading LFS objects"). If it fails: originals stay on the KB PC only; note it. (`intelkb doctor` repeats this check by itself) |
| D11 | Bot can push to `main`, people cannot | with the bot token: push an empty commit to a scratch clone's `main` and revert it; with your own account: a push to `main` is refused | as described; if the bot is refused, fix the protected-branch settings |

D2, GLM chat:
```powershell
$body = @{ model = "glm-5.3-flash"; messages = @(@{ role = "user"; content = "Reply with the word OK." }) } | ConvertTo-Json -Depth 5
Invoke-RestMethod "http://glm.internal/v1/chat/completions" -Method Post -Headers $h -ContentType "application/json" -Body $body
```
If the reply has a separate `reasoning_content` and an empty `content`, tell Nate: the model is
in thinking mode and `intelkb/llm.py` may need a setting to turn it off.

D4, OCR (PowerShell 5.1 has no `-Form`, so use curl, which ships with Windows 10/11):
```powershell
curl.exe -s -F "file=@C:\path\scan.pdf" http://ocr.internal/ocr > ocr-response.json
notepad ocr-response.json
```
Set `file_field` to the form field name the API expects, `text_path` to the dotted path of the
full text (e.g. `result.text`), `pages_path` to the list of pages (or `""`), and `page_text_key`
to the text field inside each page.

D5, vision (one PNG):
```powershell
$b64 = [Convert]::ToBase64String([IO.File]::ReadAllBytes("C:\path\diagram.png"))
$body = @{ model = "glm-vision"; messages = @(@{ role = "user"; content = @(
  @{ type = "text"; text = "Describe this image." },
  @{ type = "image_url"; image_url = @{ url = "data:image/png;base64,$b64" } }) }) } | ConvertTo-Json -Depth 8
Invoke-RestMethod "http://vision.internal/v1/chat/completions" -Method Post -Headers $h -ContentType "application/json" -Body $body
```

Common failures:
- **Certificate errors** (`CERTIFICATE_VERIFY_FAILED`, `SSL`): intelkb and Git use the Windows
  certificate store. Make sure the internal root CA is installed in Windows (ask IT).
- **Proxy:** if the PC has `HTTP_PROXY`/`HTTPS_PROXY` set, add the internal hosts to `NO_PROXY`
  (e.g. `setx NO_PROXY ".internal,localhost,127.0.0.1"`).
- **RAG service needs a token:** set `INTELKB_RAG_TOKEN` (and `rag_auth_header` /
  `rag_auth_scheme` if it is not `Authorization: Bearer`); `intelkb doctor` shows whether the
  token variable is set. For an SSE-only service set `rag_transport = "sse"`.

## D2. Citations and language

| # | Step | Pass |
| --- | --- | --- |
| D2.1 | Read Nate's citation skill; write the item types and note templates into `config\settings.toml` (docs/CITATIONS.md section 4) | settings parse (`intelkb doctor`) |
| D2.2 | After the first ingest: `intelkb classify-sources`, then `intelkb doctor` | real items show their type and id in `source.yaml`; "sources matched no item type" lists only synthesis documents |
| D2.3 | `intelkb export-docx <a topic page> -o test.docx` and `export-docx` of one verified answer; open both in Word | real footnotes (or endnotes); notes match the skill's examples; Hebrew paragraphs right-to-left |
| D2.4 | With `language.output = both` (pilot): read 5 cards and 2 pages in Hebrew and English | Nate chooses he / en / mixed; set it and run `intelkb reprocess --job wiki` |

## E. Doctor

| # | Run | Pass |
| --- | --- | --- |
| E1 | `intelkb init --all` | each KB's repo cloned into `data\<kb>\repo` |
| E2 | `intelkb doctor --all` | every line OK or skip; no FAIL; first lines show profile `pilot` and which features are on |

## F. First small run (3-5 documents, one KB)

| # | Step | Pass |
| --- | --- | --- |
| F1 | Edit `data\<kb>\repo\sources.yaml`: one folder with 3-5 Word/PowerPoint files; commit and push it (`git -C data\<kb>\repo commit -am "watchlist"; git -C data\<kb>\repo push`) | pushed |
| F2 | `scripts\run_nightly_now.ps1` | ends without errors; `data\<kb>\repo\digests\<today>.md` exists |
| F3 | Git server | a merge request with new facts; snapshots and cards on `main` (or in a merge request if `raw_layers = "mr"`). Review starts in **shadow** mode: each item in the merge request shows "AI says: approve/reject 0.xx - reason" |
| F3b | `intelkb doctor` | "originals in Git LFS" OK, or a clear reason why originals are kept on the PC only |
| F4 | Open one card and two facts | summary reads right; each fact's quote really is in the document |
| F5 | Merge the merge request in the web UI as yourself | merged |
| F6 | `intelkb poll --all` | `"changed": true`, `stamped` > 0 |
| F6b | `intelkb review-audit --md` | a table per kind of change: your decisions next to the AI's (too few yet for a recommendation) |
| F7 | `intelkb search "<a name from the documents>"` | that entity near the top, layer `verified` |
| F8 | `intelkb cite "<a sentence copied from a document>"` | a key like `doc-...@v1#...` |
| F9 | `intelkb check` | 0 issues |

## G. Server and agents

| # | Step | Pass |
| --- | --- | --- |
| G0 | Make a server token: `$t = -join ((48..57) + (65..90) + (97..122) \| Get-Random -Count 40 \| ForEach-Object {[char]$_}); setx INTELKB_MCP_TOKEN $t`, then open a new PowerShell | `intelkb doctor` shows "MCP server token: required" |
| G1 | `intelkb serve` (leave running), in a second window `.\.venv\Scripts\python.exe scripts\probe_mcp.py http://localhost:8765/mcp --kb-token --call list_kbs` | the tool list (16 tools; 19 with `[agent_jobs] enabled`), your KBs listed; the same probe without `--kb-token` fails with 401 |
| G2 | Windows Firewall: allow inbound TCP 8765 from the agent hosts only | rule added (needs admin/IT) |
| G3 | From a T3 agent host: same probe with `http://<kb-pc>:8765/mcp --header "Authorization=Bearer <token>"` | same result |
| G4 | Give a T3 agent `docs/AGENTS.md` and one question about the 3-5 documents | answer with `[f-...]`/`[doc-...]` markers and an Evidence table; `verify_answer` OK |
| G5 | Optional, ask Nate: `intelkb agent-token add test-agent --scopes read --days 1`; probe with that token; call `propose_change` with it | read tools work; propose answers "denied: ... scope"; `intelkb audit report` shows `test-agent`; then `intelkb agent-token revoke test-agent` (once a token is active, callers without one get 401 until it is revoked) |
| G6 | `intelkb audit verify` | `"ok": true` |
| G7 | `Invoke-WebRequest http://localhost:8765/health -UseBasicParsing` | `{"ok": true, ...}` |
| G8 | Optional (I7): `intelkb secret set TEST_SECRET`, `intelkb secret check TEST_SECRET` with `[secrets] store = "keyring_then_env"`; repeat `check` as the account the server runs as | found in `keyring` for your account; the result for the server account tells whether Credential Manager works there; `intelkb secret delete TEST_SECRET` |

## H. Discovery and pilot

Follow `DISCOVERY_TASK.md`. Pass: Nate approved the ontology and topic tree; pilot on 50-100
documents with ~10 real questions in `eval/questions.yaml`; `intelkb eval eval/questions.yaml`
gives hit@10 of 8/10 or better, all citations resolve, no duplicate entities.

### H2. Pick the embedding model on your own questions (Hebrew first)

The bundle ships BGE-M3 (default). Before the pilot, compare it on real questions:

| # | Step | Pass |
| --- | --- | --- |
| H2.1 | Write 50-100 Hebrew questions with the expected document or fact ids in `eval/questions.yaml`, plus about 20 whose answer is in Arabic, Persian or English documents, plus a few name questions in several scripts (see `docs/PILOT_MEASUREMENT.md`) | file ready |
| H2.2 | `intelkb eval eval/questions.yaml --label bge-m3` | report in `eval/results/` |
| H2.3 | Switch model in `config\settings.toml` (`[embeddings] local_model = "Qwen/Qwen3-Embedding-0.6B-Q"` with the `query_prefix` from `docs/OPTIONS.md`, or `"sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"`; fastembed models need their files in `local_cache`), then `intelkb index --all --rebuild` (the index also rebuilds itself when the model changes) | rebuilt |
| H2.4 | `intelkb eval eval/questions.yaml --label qwen3 --compare eval/results/<bge-m3 run>` | compare recall@10 and speed; keep the better model |
| H2.5 | Keyword variants: run once with `[search] lex_weight = 0` and compare | keep the prefix column if it helps (expected for Hebrew) |

Record indexing speed (passages per minute) and RAM for each model on the KB PC.

Search extras (docs/OPTIONS.md#search-extras):

| # | Step | Pass |
| --- | --- | --- |
| H2.6 | `intelkb doctor`: lines for re-ranker (off), query translation, document context, passage splitting, learned-sparse lane (off), synonyms per KB | no FAIL among them |
| H2.7 | Re-ranker: `intelkb eval eval/questions.yaml --label rerank --configs fused,fused+rerank`; time a few `intelkb search "..." --deep` | turn `[search] rerank = "deep"` on only if `fused+rerank` wins and a search stays under ~5 s |
| H2.8 | Sparse lane: set `[search] sparse_lane = true`, run `intelkb doctor` (must say "sparse head loaded"), `intelkb index --all --rebuild`, then eval with `--configs fused,fused-no-sparse` | keep it on only if it helps; else set it back to false (rebuilds again) |
| H2.9 | Query translation: eval `--configs fused,fused-no-translate` on the Arabic/Persian/English questions | keep on if it helps; it costs one LLM call per new query |
| H2.10 | `intelkb search "<a glossary acronym>" --explain` | `synonyms_used` lists the expansion |

### H3. Pick the extraction model and calibrate the claim checker

Do this on real material before the pilot, with whichever models the internal API offers.

1. **Gold set:** 60-100 chunks across Word, PowerPoint, PDF, Excel and Confluence, at least a third in
   Hebrew and some in the other languages; hand-label about 300 facts (subject, property, value,
   exact quote) and 20 cards.
2. **Shortlist:** Qwen3-8B and 14B (thinking off), Gemma-3-12B and 27B, Mistral-Small 3.x; plus
   anything else inside. The research (docs/research/08) found 8B models far weaker at this than 12-27B.
3. **Measure per model:** share of replies valid JSON (with and without `structured_output`), quote
   exact-match and snapped rates, fabricated quotes, fact precision and recall against the gold set,
   property accuracy, seconds per chunk and hours for the whole corpus, agreement across 3 runs.
   `<workspace>/_quarantine/` shows replies that failed the schema twice.
4. **Pick** the best model that fits the nightly window; set `[llm] model` and the matching
   `[llm] tier` (likely `medium`; see docs/MODELS.md). Extra models go in `[[llm.endpoints]]`, and
   `[llm.jobs]` says which does what; check with `intelkb models` and `intelkb doctor`. If GLM 5.3 Flash
   is available only to agents, turn on `[agent_jobs]` and route e.g. `judge` to `agents`
   (docs/AGENT_JOBS.md).
5. **Claim checker:** label 300-500 (quote, fact) and (quotes, sentence) pairs including flipped
   negations, numbers and dates, in Hebrew too; `intelkb calibrate-meaning pairs.csv`; set
   `[meaning] threshold`. Check `intelkb doctor` shows the claim checker and the Docling PDF parser.

### H4. Existing AI-built KBs (optional; docs/IMPORT_KB.md)

Do this after the raw data of that KB is ingested (the KB is rebuilt from raw; the old KB is unverified extra
material). One KB folder at a time.

| # | Step | Pass |
| --- | --- | --- |
| H4.1 | `intelkb import-kb "<folder>" --name <label> --kb <kb> --seeds all` | says "dry run"; `data\<kb>\import_kb\<label>\report.md` written; nothing in the KB repo changed |
| H4.2 | Read `report.md`: file types, front-matter keys, link styles, "References to raw files ... resolved" | most raw references resolve; if not, map keys in `[import_kb] front_matter` / `link_patterns` and repeat H4.1 |
| H4.3 | `intelkb import-kb "<folder>" --name <label> --kb <kb>` | a merge request `import-kb/<label>-<date>`; merge it; after `intelkb poll` a search shows hits with layer `imported`, "unverified" |
| H4.4 | Same command again, nothing changed in the folder | "unchanged" for every file, no new merge request |
| H4.5 | `intelkb check` and a fact citing only an imported page | imported pages never make a fact `verified`; candidates from them go to a person |
| H4.6 | Look at `seeds\`: `aliases_candidates.csv`, `suggested_tree.yaml`, `questions_hints.md`, `eval_candidates.yaml` | review by hand; nothing was applied |
| H4.7 | Time and RAM of H4.1 on the largest folder (Task Manager) | note them in `checklist-results.md` |
### H4. Freeze the eval baseline (after the pilot)

When `eval/questions.yaml` is final and the eval numbers are accepted:
`scripts\check_change.ps1 -SaveBaseline -Reason "pilot questions final"`. Pass: summary PASS,
`eval\baseline.json` written, a line in `eval\baseline-log.md`; the next standard check shows
`eval_regression` PASS with a table against the baseline (docs/CI_INSIDE.md, part 4).

## I. Scheduling

| # | Step | Pass |
| --- | --- | --- |
| I1 | `scripts\register_tasks.ps1` | 3 tasks listed: server, nightly, poll |
| I2 | Next morning: `logs\nightly.log`, `data\<kb>\repo\digests\<date>.md` | nightly ran in the window, no errors |
| I3 | `logs\poll.log` | runs every 5 minutes, no errors |
| I4 | Task Manager during the day | intelkb uses < 1.5 GB RAM, little CPU |
| I5 | Little new material? `scripts\register_tasks.ps1 -NightlyEveryDays 2` | nightly task shows "every 2 days" |
| I6 | `scripts\backup.ps1` | a zip per KB in `backups\`, originals copied |
| I7 | Monthly restore drill: `scripts\restore_test.ps1` | every line PASS, ends "Restore drill PASSED"; nothing in `data\` changed |
| I8 | Give reviewers `docs\REVIEWER_ROUTINE.md` | they know the 15-minute morning routine |
| I9 | `intelkb watchdog --canary` (add one `[[watchdog.canary]]` question first) | rows PASS/WARN, no FAIL; `logs\watchdog.json` written |
| I10 | Optional, ask Nate: `scripts\register_tasks.ps1 -Watchdog` | 4 tasks listed (watchdog every 60 minutes) |

## J. What to send back out

Use `intelkb report-out --since 7d --out reports` first: it collects versions, settings changes,
doctor, errors, counts and test results with document text, names, hosts and paths masked
([MAINTAINING.md](MAINTAINING.md#8-when-to-stop-and-report-out)). Read it before it leaves.
Updating later: [UPDATING.md](UPDATING.md) (`intelkb version --check-update <new code>` first).

Only things without confidential content:
- `checklist-results.md` (no secrets, no document text)
- `selftest-inside\selftest_summary.md`, the doctor output
- Answers to section C that are not secret (provider type, response field names, Python version)
- Error messages and stack traces, with internal hostnames and document text removed

## Known gaps (not built yet)

- A full index rebuild while `intelkb serve` is running may fail on Windows (files in use):
  run `scripts\stop.ps1` first, rebuild, then `scripts\start.ps1`.

# Options

Every setting lives in `config/settings.toml`; `config/settings.example.toml` shows all of them
with their defaults. The design is the default; these are the alternatives and when to use them.

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `embeddings.mode` | `local` (bundled BGE-M3, CPU) | `api`, `none` | `api`: an internal BGE-M3 or similar endpoint exists (no CPU load). `none`: no model allowed; search uses BM25 + rewrites + graph |
| `embeddings.local_model` | `bge-m3` (ONNX int8, 1024 dims, files in `local_path`) | any fastembed model: `Qwen/Qwen3-Embedding-0.6B-Q`, `sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2` (files in `local_cache`) | BGE-M3 has the best Hebrew/Arabic/Persian retrieval evidence (docs/research/05). Qwen3: test it against BGE-M3 on your questions. MiniLM: much faster, weak Hebrew, 128-token limit |
| `embeddings.max_tokens` | `0` (model default: bge-m3 512, MiniLM 128) | any | passages longer than this are embedded in several windows (title and section in front of each); a passage scores by its best window |
| `embeddings.query_prefix` | `""` | an instruction | models that expect one before queries (Qwen3-Embedding: `Instruct: Given a question, retrieve passages that answer it\nQuery: `) |
| `embeddings.pooling` | `""` (model default) | `cls`, `mean` | only for another ONNX export that needs it |
| `ocr.mode` | `http` | `none` | no OCR API; scanned pages are reported in the digest instead |
| `vision.mode` | `api` | `ocr_only`, `off` | `ocr_only`: no vision model, still read text in images |
| `confluence.mode` | `both` | `api_ingest`, `rag_mcp`, `off` | `rag_mcp`: start researching before ingesting Confluence |
| `facts.verification` | `human` | `human_or_two_sources` | after the pilot, if two independent sources agreeing is trusted enough |
| `cards.review` | `flagged_plus_sample` | `all`, `flagged`, `none` | `all` for the first weeks if you want to see every card |
| `wiki.review` | `human` | `flagged_plus_sample` | wiki changes become routine |
| `writes.mode` | `curator` | `branch_per_agent`, `append_only` | reserved; agent proposals already get one branch each |
| `graph.engine` | `facts` | `cognee`, `neo4j` | needs graph algorithms or many concurrent writers: export with `intelkb export kb.ttl` and load the Turtle into Neo4j (n10s) or Cognee |
| `git.provider` | `gitlab` | `gitea`, `github`, `bitbucket_server`, `azure_devops`, `none` | match your Git server; `none` pushes branches without opening merge requests |
| `git.raw_layers` | `direct` | `mr` | `main` is protected against the bot too |
| `search.sources` | `kb`, `confluence_rag` | `kb` | RAG service unavailable |
| `search.multi_query` | 3 | 0-5 | 0 saves LLM calls per search |
| `search.fusion` | `rrf` | `none` | debugging only |
| `search.original_query_weight` | `2.0` | `1.0`-`3.0` | weight of the user's own words against LLM rewrites in RRF (1.0 = equal) |
| `search.lex_weight` | `0.6` | `0`-`1` | weight of the morphology column (Hebrew prefixes ו ה ב ל מ ש כ, Arabic article, Persian half-space); 0 turns it off |
| `search.hebrew_lemmatizer` | `none` (prefix stripping) | `dictabert-lex` (planned, not built yet) | when prefix variants give too many false matches; Dicta's lemmatiser runs offline as ONNX |
| `curator.auto_merge` | `add_source`, `new_draft`, `typo` | `[]` | `[]` = every change goes to a person (recommended for the first weeks) |
| `schedule.window` | `01:00-06:00` | any | other quiet hours |
| `schedule.fail_on_document_errors` | `false` | `true` | `true`: `intelkb nightly` exits 1 also when one document failed (default: only when a run step failed); see exit codes in `docs/OPERATIONS.md` |
| `limits.*` | 2 threads, 3 GB, 2,000 LLM calls per KB per night | any | the PC is busier or quieter |
| `access.enforce` | `false` (labels stored, nothing filtered) | `true` | content must be filtered by the caller's clearance and compartments (see below) |
| `server.transport` | `streamable-http` | `sse`, `stdio` | an agent framework only supports SSE or stdio |

## Search extras

Decided December 2026 (research group A and J; docs/research/05-multilingual.md and
CORPUSSERVICE_REVIEW.md). `intelkb doctor` and the server start-up print one line per lane:
what is on, off, or switched on but not working. `intelkb search "..." --explain` shows what each
lane found for one query.

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `search.rerank` | `off` | `deep` (agents pass `deep=true` for hard questions), `always` | the pilot shows a gain: compare `fused` and `fused+rerank` in `intelkb eval`. Cost: about 2-5 s per search on CPU. Model: bge-reranker-v2-m3 int8 ONNX (Apache-2.0, ~0.6 GB, in the bundle) |
| `search.rerank_top` | `30` | `20`-`50` | more candidates find more, but each costs time |
| `search.rerank_min_score` | `0.2` | `0`-`1` | set from labelled questions: a best score below it marks the search `low_relevance` (agents say nothing was found). Scores are raw (0-1), not rescaled per query |
| `search.rerank_model` / `rerank_path` | bundled `reranker` folder | another ONNX cross-encoder folder (`onnx/model_int8.onnx` + `tokenizer.json`), `fake` (tests) | testing another re-ranker, e.g. Qwen3-Reranker |
| `search.rerank_max_tokens` | `512` | `256`-`1024` | the re-ranker reads the whole passage in windows of this size and keeps the best window |
| `search.doc_context` | `card` | `off` | `card`: the card's first sentences and main names go before every passage for embeddings and keyword search (Anthropic: -35% to -49% retrieval failures). No extra model call: the card is written anyway. A change re-indexes the documents |
| `search.doc_context_chars` | `300` | `150`-`500` | longer context leaves less room for the passage in each embedding window |
| `search.translate_query` | `true` | `false` | `true`: one short LLM call per new query translates it into `translate_to`; the translations are used only for keyword and name search (finds Arabic/Persian/English documents with the exact name or term). `false`: no LLM call per search |
| `search.translate_to` | `he`, `ar`, `fa`, `en` | any subset | languages of your documents; the query's own language is skipped |
| `search.translate_weight` | `0.8` | `0`-`2` | translated queries should count more or less than the original; 0 turns them off |
| `search.sparse_lane` | `false` | `true` | BGE-M3's learned word-piece weights as a third ranking (handles word forms without rules). Needs `bge-m3\sparse_linear.pt` from BAAI/bge-m3 in the bundle (fetched by `fetch_models.py`; read without PyTorch). Turn on after `intelkb doctor` shows the sparse head loads; switching rebuilds the index. Measure with `fused-no-sparse` |
| `search.sparse_head` | `""` (next to the BGE-M3 model) | a path to `sparse_linear.pt` or `.npz` (W, b) | the file lives elsewhere |
| `search.sparse_weight` | `1.0` | `0`-`2` | RRF weight of the sparse lane |
| `search.synonyms` | `true` | `false` | glossary terms and aliases of `SCHEMA.md` (`- **TERM**: meaning (aliases: a, b)`) expand keyword search. Entry count at start-up and in doctor |
| `search.synonyms_file` | `""` | a file in the KB repo, e.g. `synonyms.txt`: one group per line, `term = synonym = synonym` | local terms that do not belong in the glossary. A missing file is an error (doctor FAIL, search warning), never silently ignored |
| `search.synonyms_meaning_words` | `4` | `0`-`8` | a glossary meaning this short (an acronym's expansion) also counts as a synonym; 0 = terms and aliases only |
| `search.synonyms_max` / `synonym_weight` | `4` / `0.8` | any | more or fewer synonym queries; weight 0 turns them off |
| `ingest.chunk_split` | `sentence` | `chars` | `sentence`: passages end at paragraph or sentence boundaries, never cross a page, slide or sheet; a split table repeats its header; hits carry `page`. `chars`: the old fixed cut, only to compare. A change re-indexes |
| `ingest.chunk_min_tail` | `300` | `0`-`600` | a last passage shorter than this joins the one before it (same page); 0 = keep short tails |

Eval configurations for these: `fused+rerank`, `fused-no-translate`, `fused-no-synonyms`,
`fused-no-sparse` (see `[eval] configs`).

## Pilot measurement (`[eval]`)

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `eval.k` | 10 | any | agents read fewer or more results per search |
| `eval.configs` | all nine configurations | any subset | a quick check needs only e.g. `["document", "fused"]` |
| `eval.answers` | `false` | `true` | you want answer correctness, not only retrieval (costs 2 LLM calls per question per configuration) |
| `eval.results_dir` | `../eval/results` | any folder | results should live elsewhere (they hold question text: keep them inside) |
| `eval.target_hit_at_10` | 0.8 | any | the pilot target changes |
| `eval.ai_keep_min_agreement` | 0.95 | 0.9-0.99 | stricter or looser trust in the AI reviewer |
| `eval.ai_keep_max_false_approve` | 0.02 | 0-0.05 | how many wrong AI approvals per 100 you accept |
| `eval.ai_min_audits` | 50 | 20-200 | fewer audits for a quick first read, more for a firm decision |
| `eval.plan` | about 60: single_fact 10, multi_hop 10, synthesis 8, numbers 8, change 8, contradiction 6, unanswerable 10 | any counts per type | a smaller first set; the report shows have vs planned and warns when a type is short |

## Change gate (`[check]`, see CI_INSIDE.md)

Read only by `scripts/check_change.py`. The summary flags any value that differs from the shipped one; loosening the gate needs Nate's OK.

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `check.max_drop_points` | 2 | 0 (any drop fails), 5 (looser) | the eval is noisy on your questions (with about 60 questions one question is about 1.7 points of hit@10) |
| `check.eval_baseline` | `../eval/baseline.json` | any path | the baseline lives elsewhere (keep it inside: it holds question text) |
| `check.eval_questions` | `../eval/questions.yaml` | any path | the pilot questions live elsewhere |
| `check.eval_configs` | `["fused", "document"]` | any `[eval]` configs, e.g. add `"wiki+facts"`; `"fused-no-rewrite"` | you want to gate more layers, or a steadier result without LLM query rewrites |
| `check.eval_kb` | `""` (first KB) | a KB name | several KBs; gate the pilot one |
| `check.min_shared_questions` | 0.8 | 0.5-1.0 | you edit the question set often (lower) or never (1.0) |
| `check.stress_n` | 20 | 10-40 | a faster or a deeper quick stress run |
| `check.stress_known_failures` | `[]` (the same-name bug it once listed is fixed) | a check name, only for a known open bug | a stress check fails because of a known, open bug; each is named in the summary. Never add one to make a change pass |

## Comparison with friends' systems (`bench.yaml`, see bench/README.md)

These live in the bench folder's `bench.yaml` (template `bench/bench.example.yaml`), not in settings.toml.

| Setting | Default | Alternatives | When to change |
| --- | --- | --- | --- |
| `plan` | `comparison` (150-250 questions, at least 25 per type) | `pilot` (about 60, same mix as `eval.plan`), a `{type: count}` table, `none` | a quick first round (`pilot`); warnings only, nothing is blocked |
| `min_per_type` | 25 | any | the per-type minimum for `comparison` |
| `heldout_share` | 0.3 | 0-0.5 | share of each type `bench freeze` holds out (questions marked `heldout: true` win) |
| `repeats` | 1 | 3-5 | measure run-to-run variation (`bench variation`); costs N times the answering |
| `full_context_baseline` | `auto` (runs when the whole data fits `full_context_chars`) | `on`, `off` | `on` to force it (data is cut at the budget, the run notes it); `off` to save time |
| `full_context_chars` | `llm.max_context_chars`, else 100000 | any | the answer model's real context size |
| `blind` | `true` | `false` | never in a real comparison; system names and citation styles are hidden from the judge |
| `judge` | `rules` in the template (no model) | `llm:<endpoint>`, a long form `{mode: llm, base_url, model, api_key_env}`, `agent` | `llm`: any model tier, e.g. one tier below GLM 5.3 Flash; `agent`: a Claude-led agent (or GLM 5.3 Flash) grades job files, see bench/AGENT_JUDGE.md |

## Synthesis (`[synthesis]`, see SYNTHESIS.md)

| Setting | Default | Alternatives | When to change |
| --- | --- | --- | --- |
| `synthesis.use_statuses` | `verified`, `single_source`, `ai_verified` | `["verified"]` | pages should rest only on person-approved facts |
| `synthesis.show_disputed` | `true` | `false` | readers find disputed points confusing |
| `synthesis.concepts` | `true` | `false` | concept pages are not useful or cost too many LLM calls |
| `synthesis.concept_min_sources` | 2 | 3 or more | concepts look like coincidences |
| `synthesis.max_new_concepts_per_run` | 10 | any | nightly LLM budget is tight or generous |
| `synthesis.comparisons` | `true` | `false` | tables are not useful for this KB |
| `synthesis.wikilinks` | `true` | `false` | nobody uses Obsidian and the `Links:` lines are noise |

## Review policy and changing facts

See [AI_REVIEW.md](AI_REVIEW.md).

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `review.preset` | `shadow` (the AI reviews everything, a person decides everything; agreement is measured) | `balanced`, `strict`, `ai_first` | `balanced`: `review-audit` shows the AI agrees with people for most kinds. `strict`: no AI advice at all. `ai_first`: the audit numbers are good for every kind |
| `review.kinds.<kind>` | from the preset | `auto`, `ai`, `shadow`, `human` | switch one kind from shadow to ai once `review-audit` recommends it, e.g. `new_fact = "ai"` |
| `review.ai_min_confidence` | 0.8 | 0-1 | higher: more items go to a person |
| `review.audit_rate` | 0.1 | 0-1 | higher while building trust; 0 once audits look good |
| `review.max_ai_reviews_per_night` | 500 | any | caps LLM calls for reviews per KB per day |
| `review.on_ai_reject` | `drop` | `human` | you want to see what the AI rejected in merge requests too |
| `review.meaning_check_rate` | 0.2 | 0-1 | higher while building trust in AI-written pages; 0 turns the meaning check off |
| `review.meaning_on_flag` | `remove` | `person` | you prefer a person to see AI-approved pages with a flagged sentence rather than the sentence being cut |
| `safety.force_human_on_suspicious` | `true` | `false` | never recommended; only if the pattern check flags too much ordinary text in your documents (tell us which text) |
| `safety.self_subject_terms` | built-in list (knowledge base, AI reviewer, curator, ontology, ...) | a regex | your domain has entities with these names and too many changes go to a person |
| `facts.change_handling` | `supersede_if_newer` | `dispute` | every changed value should go to a person as a dispute |
| `facts.supersede_min_days` | 1 | any | documents are often re-saved; demand a bigger gap |
| `facts.supersede_trust` | `document`, `confluence_version`, `file_mtime` | add `ingested`, drop `file_mtime` | file dates are unreliable (copies reset them): drop `file_mtime` |

With `review.preset = "strict"`, `curator.auto_merge` and `wiki.review` work as before; with
the other presets `[review.kinds]` decides instead.

## Names across scripts (`[names]`, see NAMES.md)

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `names.engine` | `probabilistic` | `fuzzy` | `fuzzy`: the old string-similarity rule; only for a KB with Latin-script names and no common-name problem |
| `names.match_bits` | `10.0` | 8-16 | higher: fewer automatic merges (tune with `intelkb names eval`) |
| `names.review_bits` | `3.0` | 0-6 | lower: more pairs go to a person; higher: fewer |
| `names.require_corroborator` | `true` | `false` | never recommended: merges on a new spelling with nothing else in common |
| `names.common_min_entities` | `2` | 2-5 | a big KB where many names repeat: raise it so fewer names count as common |
| `names.common_names` | `[]` | name words, any script | names common in your material that the built-in list misses |
| `names.llm_check` | `suggest` | `merge`, `off` | the older one-call check, only for pairs the AI did not already decide under `ai_merge`. `off`: save model calls. `merge`: the old rule, the model may merge on its own (not recommended, B3; use `ai_merge = "earned"`) |
| `names.ai_merge` | `shadow` (the AI decides every name pair that goes to a person; logged next to the person's call, nothing changes) | `earned`, `never`; or per kind `{ default = "shadow", alias = "earned" }` | `earned`: let the AI merge kinds whose audit passed (NAMES.md section 7; hard blocks still win, common person names need a second signal, merges undoable, in the digest; needs `[review.kinds] alias = "ai"` or the balanced/ai_first preset: under shadow it stays shadow, under strict there is no AI). `never`: no AI on name pairs (also stops `llm_check`) |
| `names.wrong_merge_weight` | `5.0` | 1-10 | how many missed merges one wrong merge counts in the weighted error (`review-audit`, `names eval`) |
| `names.earn_max_weighted_error` | `0.05` | 0-0.2 | lower: a name kind needs fewer wrong merges before the AI may merge it |
| `names.ai_duplicates_per_night` | `20` | 0-200 | possible duplicate entities the AI decides each night; 0: none (or run `intelkb names shadow`) |
| `names.max_candidates` | `10` | 5-30 | many similar names: score more candidates per name |
| `names.alias_tables` | `[]` (off) | paths (your own tables) and `{ path, trusted, internal }` tables (imported lists from `offline/alias_lists/`, made by `scripts/fetch_alias_lists.py`) | you have known spellings to use. Imported lists only suggest a match unless `trusted = true`; your own tables win over imported ones (NAMES.md section 5) |
| `names.never_merge_on_undo` | `true` | `false` | you undo merges to redo them differently and do not want the pair blocked |

## Operations (added with docs/OPERATIONS.md)

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `concurrency.rebuild_open_branches` | `true` | `false` | you prefer reviewers to resolve merge conflicts themselves |
| `concurrency.lock_timeout_s` | 600 | any | writers should give up sooner or wait longer for each other |
| `concurrency.proposal_lock_wait_s` | 20 | any | agents should wait longer before their proposal is queued |
| `log.enabled` | `true` | `false` | you do not want `log.md` in the KB repo |
| `gaps.enabled` | `true` | `false` | search queries must not be stored on the KB PC |
| `gaps.group_threshold` | 85 | 0-100 | gap groups are too broad (raise) or too split (lower) |
| `checks.nightly` | `true` | `false` | the nightly window is too short for the checks |
| `checks.near_duplicate_threshold` | 90 | 0-100 | too many (raise) or too few (lower) near-duplicate warnings |
| `sources.keep_originals` | `both` (local copy, plus Git LFS when the PC and the Git server support it; checked once) | `local`, `git_lfs`, `none` | `local`: originals must not leave the KB PC. `git_lfs`: only the Git server should hold them. `none`: no disk space, or originals must not be copied |

## Importing AI-built KBs (`[import_kb]`, see IMPORT_KB.md)

Nothing happens unless you run `intelkb import-kb`. Imported pages are unverified material: their own search
layer, never approved facts, never corroboration.

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `import_kb.folders` | `[]` | `[[import_kb.folders]]` entries with `name`, `path`, optional `include`, `exclude`, `front_matter`, `link_patterns` | you import the same folder again and again: `intelkb import-kb --name <name>` needs no path |
| `import_kb.include` | `[]` (= md, markdown, txt, html, htm, docx, pdf, json, yaml, yml) | file globs | the folder holds other files you do not want, or only some types are pages |
| `import_kb.exclude` | `[]` | globs on the file name or the path inside the folder | drafts, backups or tool folders should stay out (.git, .obsidian, .trash are always skipped) |
| `import_kb.link_patterns` | `[]` | regexes with a named group `target` | the pages name raw files in their own way (e.g. `Source: X`); the dry-run report shows how many references resolved |
| `import_kb.front_matter` | `{}` (built-in key names) | `{ title = [...], date = [...], sources = [...], aliases = [...], entities = [...], tags = [...], id = [...] }` | the report shows front-matter keys the built-in names miss, e.g. raw-file paths under `derived_from` |
| `import_kb.layer` | `imported` | another name | never needed; the MCP `layers=` filter knows only `imported` |
| `import_kb.max_files_per_run` | `2000` | 0 (no limit), any | a huge folder: import it over several runs (each a merge request) |
| `import_kb.max_file_mb` | `50` | 0 (no limit), any | very large exports should be imported anyway, or skipped earlier |
| `import_kb.extract_facts` | `false` | `true` | you want candidate facts from the imported pages too (LLM calls within `limits.llm_calls_per_night`; a person reviews every one) |
| `import_kb.seeds` | `[]` (none) | `aliases`, `topics`, `questions`, `eval`, or `["all"]` | you want seed files (candidate alias table, topic tree, question hints, candidate eval questions); never applied. Also `--seeds` on the command |
| `import_kb.report_dir` | `""` (= `data/<kb>/import_kb/<label>/`) | a folder | reports and seeds should go elsewhere on the KB PC |
| `import_kb.always_dry_run_first` | `true` | `false` | scripted imports where you already read a report |

## Tracing, RAG login, reprocessing (docs/OPERATIONS.md)

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `langfuse.enabled` | `auto` (on when `host` and both key env vars are set) | `on`, `off` | `off`: never trace, even if keys are set. `on`: warn when keys are missing |
| `langfuse.host` | `""` (off) | your Langfuse URL | you run Langfuse inside the network |
| `langfuse.public_key_env`, `langfuse.secret_key_env` | `LANGFUSE_PUBLIC_KEY`, `LANGFUSE_SECRET_KEY` | other env var names | several Langfuse projects on one PC |
| `langfuse.sample_rate` | 1.0 | 0-1 | very busy servers: trace only a share of jobs |
| `langfuse.include_text` | `true` | `false` | prompts and documents must not leave the KB PC: only hashes and lengths are sent |
| `langfuse.flush_every` | 20 | any | events are also sent every 2 s; raise for fewer, larger requests |
| `langfuse.trace_mcp_tools` | `true` | `false` | trace only pipeline jobs, not agents' tool calls |
| `confluence.rag_token_env` | `INTELKB_RAG_TOKEN` | other env var name | the RAG service needs a login token |
| `confluence.rag_auth_header` | `Authorization` | e.g. `X-Api-Key` | the service reads the token from another header |
| `confluence.rag_auth_scheme` | `Bearer` | `""` (raw token), `Token`, ... | the header value is not `Bearer <token>` |
| `confluence.rag_headers` | `{}` | a table of static headers | the service needs extra fixed headers |
| `confluence.retries` | `4` | `0` (off), any | API ingest tries again after 429, 500, 502, 503, 504, timeouts or dropped connections; raise it for a flaky server |
| `confluence.retry_backoff_s`, `retry_max_s` | `2.0`, `60.0` | any | first wait (doubles each try, with jitter) and longest wait; a `Retry-After` header from the server wins |
| `confluence.timeout_s` | `120` | any | per request; a slow server needs more (attachments get at least 300) |
| `confluence.rag_transport` | `streamable-http` | `sse` | the RAG service only speaks SSE |
| `reprocess.auto` | `false` | `true` | after a prompt or model change, let the nightly run redo old items a few at a time |
| `reprocess.jobs` | `["cards", "facts"]` | add `wiki`, `working`, `review` | those jobs' prompts changed too |
| `reprocess.per_night` | 20 | any | faster or slower catch-up (shares the night's LLM budget) |


## Profiles, server access, schedule interval

| Setting | Default | Alternatives | Notes |
| --- | --- | --- | --- |
| `kb_profile.name` | `pilot` | `full`, `custom` | One switch for groups of features (docs/PROFILES.md). pilot: concepts, comparisons, findings and the working wiki off, 1 query rewrite. Values set in settings.toml win. `$INTELKB_PROFILE` applies when settings.toml names none |
| `synthesis.findings` | `true` | `false` | `propose_finding` refuses with "disabled" when off (off in pilot) |
| `server.token_env` | `INTELKB_MCP_TOKEN` | any env var name | Agents send `Authorization: Bearer <token>` (or `X-API-Key`) |
| `server.require_token` | `auto` (required when the shared token is set or any agent token was ever issued, active or not; checked per request, so the first `agent-token add` closes a running server; pointer tokens alone do not make it required) | `true`, `off` (or `false`) | `true`: the server refuses to start without a token. `off`: tokens identify agents but none is required; the only way to reopen after tokens were issued |
| `server.allowed_hosts` | `[]` | e.g. `["10.20.", "127.0.0.1"]` | Client IP allowlist (prefixes); `[]` = any |
| `register_tasks.ps1 -NightlyEveryDays` | `1` | `2`, `7`, ... | Run the nightly cycle every N days |

Backups: `intelkb backup --all [--dest] [--no-originals] [--repo auto|yes|no]`,
`intelkb restore <zip> --target <dir>`, `intelkb restore-test --all [--keep]` (see INSTALL.md section 7).

## Schema, working wiki and citations (see ARCHITECTURE.md, "Schema and the two wikis")

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `schema.enabled` | `true` | `false` | you do not want `SCHEMA.md` in the AI prompts (not recommended) |
| `schema.max_chars` | 6000 | any | the model has a small context (lower) or the schema grew (raise); the start is kept |
| `wiki.citation_level` | `claim` | `sentence`, `paragraph` | `sentence`: every sentence of approved pages must cite fact ids (stricter, choppier). `paragraph`: each section needs one id (looser) |
| `wiki.claim_detection` | `heuristic` | `llm` | the heuristic keeps sentences that do state facts (or drops harmless ones); `llm` lets the page writer mark them |
| `wiki.render` | `footnotes` | `inline` | readers prefer the raw `[f-…]` ids in the text |
| `answers.citation_level` | `claim` | `sentence`, `paragraph` | `sentence`: `verify_answer` flags every uncited sentence of an agent's answer |
| `working_wiki.enabled` | `true` | `false` | you want only reviewed pages in the KB |
| `working_wiki.max_pages` | 40 | any | the KB is large (raise) or the pages get thin (lower) |
| `working_wiki.max_new_pages_per_run` | 5 | any | a first build should go faster (raise) or the LLM budget is tight (lower) |
| `working_wiki.max_cards_per_page`, `max_passages`, `passage_chars`, `max_facts`, `max_page_chars` | 12, 24, 600, 60, 12000 | any | fit the model's context window |

Review kind `schema` (changes to `SCHEMA.md`) is `human` in every preset; overriding it logs a warning.

## LLM output, extraction, parsers and the claim checker

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `llm.thinking_control` | `chat_template_kwargs` | `no_think_tag`, `none` | the server ignores `chat_template_kwargs` (`no_think_tag` appends `/no_think`), or the model has no thinking mode (`none`) |
| `llm.structured_output` | `json_schema` | `json_object`, `none` | the server has no constrained decoding (it is detected and downgraded automatically on HTTP 400 anyway) |
| `llm.temperature.<job>` | 0.1 (facts 0.1, fact_verify 0.0, card 0.2, wiki 0.2, working 0.3) | any | a job is too repetitive (raise) or too inventive (lower) |
| `facts.chunk_tokens` | 1500 | 1000–2000 | small models lose facts in long chunks (lower) or run too many calls (raise) |
| `facts.verify_pass` | `true` | `false` | the LLM budget is tight; facts are then checked only by the claim checker and reviewers |
| `facts.quote_snap_min` | 95 | 90–100 | the model copies quotes with small slips that are dropped (lower) or snaps wrong spans (raise) |
| `facts.example` | `ontology/extraction_example.md` | any path in the KB repo | write one worked example for your own ontology; missing file → a built-in generic one |
| `parsers.pdf` | `docling` | `pypdf` | Docling is too slow on the PC (about 1–3 s per page) or not in the bundle |
| `parsers.docling_artifacts` | `""` (the bundle's `models\docling`) | any folder | the models live elsewhere |
| `parsers.excel` | `walker` | `markitdown` | a workbook parses badly with the walker |
| `parsers.rtl_fix` | `auto` | `force`, `off` | Hebrew/Arabic/Persian text from a PDF or OCR still reads backwards (`force`), or a correct line gets reordered (`off`) |
| `meaning.engine` | `hhem` | `llm`, `off` | no model in the bundle (`hhem` already falls back to `llm` then) or you want no meaning check |
| `meaning.model_path` | `""` (the bundle's `models\hhem`) | any folder | the model lives elsewhere; layout `model\` (weights + code) and `flan-t5-base\` (tokenizer) |
| `meaning.hhem_impl` | `native` | `remote_code` | only with transformers 4.x and a reason to run HHEM's own model code; `native` rebuilds HHEM from transformers' T5 classes and runs no code from the model folder |
| `meaning.threshold` | 0.5 | 0–1 | always after `intelkb calibrate-meaning` on 300–500 of your own labelled pairs |

Replies that do not fit their job's JSON schema get one repair attempt, then they are quarantined in
`<workspace root>/_quarantine/llm-<date>.jsonl` and counted in the morning digest.

## Robustness and supply chain (docs/OPERATIONS.md)

| Setting | Default | Alternatives | Effect |
| --- | --- | --- | --- |
| `ingest.parse_isolation` | `true` | `false` | parse each file in its own process with a time limit and memory cap |
| `ingest.parse_reuse_worker` | `true` | `false` | reuse a small pool of parser processes (pool size = `limits.cpu_threads`); time limit, memory cap and crash handling stay per file, and a worker that breaks one is replaced. `false`: a new process per file (about 0.7 s slower per file) |
| `ingest.parse_timeout_s` | `300` | seconds | stop and quarantine a file whose parsing takes longer |
| `ingest.parse_max_mb` | `2048` | MB | stop and quarantine a file whose parser uses more memory |
| `ingest.parse_max_attempts` | `3` | number | nights a failing file is retried before it is skipped until it changes |
| `ingest.max_segment_chars` | `6000` | `3000`-`12000`; `0` = from the model (a quarter of `llm.context_tokens` x 3.5, 2000-24000) | a segment with a paragraph longer than this (a text dump without blank lines) is cut at sentence ends (Hebrew, Arabic, Persian, English; fixed windows with a small overlap when there are none) into parts with their own anchors (`body.s1`, `body.s2`, label "body, part 1 of n"). Segments made of ordinary paragraphs (Word sections) are not changed. Applies to new snapshots (see OPERATIONS.md, "Long documents") |
| `ingest.max_fact_calls_per_doc_per_night` | `200` | `50`-`500`; `0` = no cap | fact-extraction parts (calls) of one document per night; a longer document continues on the next nights where it stopped, nothing skipped. The digest shows "long document in progress: N of M parts". The night's call budget (`limits.llm_calls_per_night`) still wins |
| `cards.sample_over_chars` | `200000` | any; `0` = never sample | a longer document's card is written in one call from a bounded sample (start, evenly spaced middles, end; about `ingest.section_card_threshold_chars`) plus its outline, never from the whole text |
| `safety.strip_hidden_text` | `true` | `false` | remove and flag text a reader cannot see in Word/PDF |
| `models.dir` | `"../offline/models"` | path | bundled models and their manifest |
| `models.verify` | `"startup"` | `"doctor"`, `"off"` | when model files are checked against the manifest |
| `index.keep_versions_hours` | `24` | hours, `0` = keep all | drop older search-index table versions (after syncs, at most hourly, and nightly); versions under 1 h are kept while another process reads. The old `cleanup_days` is still read (days x 24). Index generations: docs/OPERATIONS.md#index-generations |
| `langfuse.local_jsonl` | `false` (`true` in pilot) | `true` | traces to local JSONL files when no Langfuse server is configured |
| `langfuse.local_keep_days` | `30` | days | delete local trace files older than this |
| `log.file_dir` | `"../logs"` | path, `""` = off | Python log messages to `intelkb.log`, rotated safely across processes |
## Writing language and citations (docs/CITATIONS.md)

| Setting | Default | Alternatives | Notes |
| --- | --- | --- | --- |
| `language.output` | `he` (`both` in the pilot profile) | `en`, `mixed`, `both` | Language of cards, pages and the working wiki. mixed: cards in each document's language, pages in `language.wiki`. both: Hebrew + English (`<page>.md`, `<page>.en.md`). Quotes never translated. `$INTELKB_LANGUAGE` overrides for one run |
| `language.wiki` | `he` | `en` | Page language when output = mixed |
| `citations.style` | `footnote` | `endnote` | Markdown: notes at the end (endnote: under a "Notes" heading). Word: real footnotes / endnotes |
| `citations.placement` | `claim` | `paragraph` | claim: note right after the claim, also mid-sentence. paragraph: a paragraph's notes together at its end |
| `citations.note_template` | full details + quote + "based on items" + link | any | Notes for synthesis sources (reports, summaries) |
| `citations.item_template` | item type + id + date + quote + link | any | Notes for raw intel items (unless the item type has its own `note_template`) |
| `citations.page_template` | title, kind, date, approver, facts, items, link | any | Notes for `[page:…]` citations of our own pages |
| `citations.short_template` | `{ref}, n. {first_n}` | any | Later Word notes to an already-cited source |
| `citations.fields_required` | `[]` | e.g. `["item_id", "quote"]` | Notes lacking these are listed as warnings |
| `citations.item_types` | `[]` | `[[citations.item_types]]` blocks | name, detect_text / detect_filename / detect_property / detect_label, id_pattern (named groups), id_from, id_template, mention_pattern, note_template. `intelkb classify-sources` after a change |
| `citations.default_class` | `synthesis` | `item` | Class of a source that matches no item type |
| `citations.head_chars` | 3000 | any | How much of a document's start item-type detection reads |
| `server.allowed_origins` | `[]` | e.g. `["http://kb-ui"]`, `["*"]` | `[]` refuses requests that carry a browser Origin header (agents send none) |
| `server.allowed_host_headers` | `[]` | e.g. `["kb-pc:8765"]` | Host header allowlist; `[]` = any |
| `server.max_result_chars` | 30000 | any | Cap per MCP tool result, measured as sent (indented JSON), after proofs, explain and translations; search shortens texts and proofs, then drops later hits (`truncated`, `next_cursor`) (Claude Code saves results over 50,000 characters to a file) |


## Data format (docs/DATA_FORMAT.md)

| Setting | Default | Alternatives | Effect |
| --- | --- | --- | --- |
| `format.allow_read_older` | `true` | `false` | search and other reads still work on a KB whose data format is older than the code; writes are always refused until `intelkb migrate` is merged. Data newer than the code is always refused |

## Tools for research agents (research G1–G5, J3, J5, J7; docs/AGENTS.md, docs/AGENT_EVAL.md)

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `server.response_format` | `detailed` | `concise` | Agents waste context on full results. Agents can always pass `response_format` per call; this is only the default when they leave it out |
| `server.tool_names` | `classic` (list_kbs, topic_tree, list_pages, get_topic, read_source, cite) | `new` (browse, read_page, read_passage, cite_quote instead), `both` | `new`: after `intelkb agent-eval` shows agents do at least as well with them (fewer overlapping list tools). `both`: only during a switch-over; more overlap confuses agents |
| `server.pointer_tokens_env` | `""` (off) | name of an env var, e.g. `INTELKB_POINTER_TOKENS`, holding comma-separated tokens | Some agents or tools may see where things are (ids, citation keys, locations, hashes, scores) but not the text. Those tokens also cannot write: in the audit and scope checks (I1) the caller is `pointer` with the read scope only. Never put the tokens in the file |
| `server.default_scope` | `full` | `pointers` | Everyone without the main token should get pointers only (also stdio) |
| `search.proofs` | `true` | `false` | Hashing slows search noticeably on a very large KB. Off: hits carry no `proof` (passage and snapshot hashes, original file SHA-256, provenance file) |
| `agent_eval.results_dir` | `../eval/agent-results` | any folder | results elsewhere |
| `agent_eval.refusal_phrases` | `[]` (English and Hebrew phrases built in) | extra phrases | your agents say "not in the KB" in other words or another language |
| `agent_eval.judge` | `none` (code graders only) | `llm`, `external` | `llm`: grade answers against `reference_answer` with a model. `external`: an outside judge (e.g. a Claude-led agent with GLM 5.3 Flash) reads `judge_tasks.jsonl` and writes `judge_grades.jsonl` |
| `agent_eval.judge_model` | `""` (= `[llm] model`) | any model name, any tier | a judge from another model family than the agents is less lenient with them |
| `agent_eval.judge_base_url` | `""` (= `[llm] base_url`) | another endpoint | the judge model is served elsewhere |
| `agent_eval.judge_api_key_env` | `""` (= `[llm] api_key_env`) | env var name | the judge endpoint has its own key |
| `agent_eval.judge_grades` | `""` (= `judge_grades.jsonl`) | file name | the external judge writes another file name (next to the runs file) |

Not a setting: `intelkb search "<query>" --explain` and `search(explain=true)` show what a search really
ran (lanes, weights, hits per lane, counts per stage, timings, query rewrites). `intelkb doctor` warns
about keys in `settings.toml` that no option has (usually a typo), with a did-you-mean.
## Ontology method, fact decisions and cards (docs/ONTOLOGY_GUIDE.md; research C1-C5, D4, D5)

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `ontology.questions` | `ontology/competency_questions.yaml` | any path in the KB repo | you keep the questions elsewhere |
| `ontology.max_questions` | 40 | 15–60 | the KB covers a very narrow (lower) or very wide (raise) area |
| `ontology.discovery` | `questions` | `whole` | you want the old one-shot proposal from the samples (`questions` falls back to it while no question is approved) |
| `ontology.min_docs` | 3 | 1–5 | the sample is small (lower) or the AI proposes one-off terms (raise) |
| `ontology.max_classes` / `max_properties` | 25 / 40 | any | a bigger extraction model copes with more (raise); a small model mixes types up (lower) |
| `ontology.max_depth` / `max_children` | 3 / 7 | any | rarely; deep trees and wide topics confuse readers and models |
| `ontology.vocab_prompt_terms` | 200 | 50–400 | discovery prompts are too long for the model (lower) |
| `ontology.unknown_relations` | `queue` | `flag` | you want unknown relations kept as flagged candidates (shown in the digest, never promoted) instead of the queue file |
| `ontology.canonicalize_min` | 90 | 80–100 | relation names that clearly mean an approved property are queued (lower) or wrong ones are mapped (raise). Every similarity mapping goes to a person |
| `ontology.canonicalize_llm` | `false` | `true` | many relations end up in the queue that an approved property covers; costs one short call per such fact |
| `ontology.functional_min_share` / `functional_min_entities` | 0.95 / 5 | any | `intelkb ontology-stats` is too eager (raise) or never decides (lower) |
| `facts.decision` | `llm` | `rules` | the LLM budget is tight; then only `change_handling` (dates) decides between new fact, update and dispute |
| `cards.verify_questions` | `quote` | `llm`, `none` | `llm`: check each kept question with one extra call per card (strictest). `none`: keep unverified questions (old behaviour) |
| `cards.max_questions` / `outline_max` | 10 / 40 | any | longer or shorter cards |
| `cards.link_entities` | `true` | `false` | entity matching on cards is slow on a very large KB |

Model tiers: every new job (`cq_draft`, `discover_cq`, `relation_map`, `fact_decision`, `card_questions`) is a
short, single-purpose prompt with a JSON schema, written for a model one tier below GLM 5.3 Flash. Discovery
and question drafting run rarely and benefit most from the strongest model you have; `fact_decision` runs
nightly and works with the extraction model.

## Model tiers and routing (docs/MODELS.md, docs/AGENT_JOBS.md)

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `llm.tier` | `""` (off: one endpoint does every job) | `tiny`, `small`, `medium`, `glm-flash` | the API model is smaller than GLM 5.3 Flash (likely `medium`); sets prompt and chunk sizes, review samples and which jobs leave the model |
| `llm.context_tokens` / `llm.max_output` / `llm.vision` | 32768 / 4096 / false | the main endpoint's real limits | routing is on: prompts that do not fit an endpoint skip it |
| `llm.endpoints` | none | `[[llm.endpoints]]` blocks (name, base_url, model, api_key_env, json_schema, thinking, context_tokens, max_output, vision, timeout_s, max_calls_per_second, max_concurrent) | several models exist (small and big, another family for a second reviewer, a second key with a higher rate limit) |
| `llm.jobs` | every job on `api:main` | per job a chain of `api:<name>`, `agents`, `off` | send cheap jobs (`query_translate`, `card_question_check`, `grade_source`, `fact_decision`, `review_sample`, `name_decision`) to a small model, the judge to agents, switch a job off |
| `llm.max_calls_per_second` | 15 (GLM's limit) | 0 (no limit), the API's real limit | the API owner gives another limit; each `[[llm.endpoints]]` block has its own. One token bucket per endpoint and key, shared by every worker thread |
| `llm.max_concurrent` | 0 (no limit) | e.g. 4-16 | the API also limits requests in flight; also per endpoint block |
| `llm.rate_limit_retries` | 5 | 0-10 | HTTP 429: how often to wait and retry (Retry-After, else 1, 2, 4 ... s); these retries do not use up the 3 error retries |
| `llm.max_retry_after_s` | 60 | 5-600 | the longest single wait for a 429 |
| `agent_jobs.enabled` | `false` | `true` | T3 agents (e.g. Claude-led with GLM 5.3 Flash) should do jobs routed to `agents`; adds MCP tools `next_job`, `submit_job`, `job_status` |
| `agent_jobs.lease_minutes` / `max_attempts` / `max_wait_hours` / `keep_done_days` | 30 / 3 / 48 / 14 | any | agents are slower or faster; old jobs kept longer |

## Trusting the AI reviewer (E2, E3, E5, E6, E7; docs/AI_REVIEW.md)

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `review.self_consistency_k` | 3 | 1-5 | 1: fewer review calls (k times fewer), weaker signal; a strong model (`glm-flash` tier sets 1) |
| `review.sample_temperature` | 0.7 | 0.3-1.0 | samples agree too easily (raise) or are noisy (lower) |
| `review.min_score` | `auto` (per kind from shadow data; until then `ai_min_confidence`) | a number 0-1 | you want one fixed threshold for every kind |
| `review.calibrate_min_items` | 100 | any | fewer items make a threshold sooner but less certain |
| `review.audit_borderline_margin` | 0.1 | 0 (off) - 0.3 | scores just above the threshold should (not) go to a person |
| `review.audit_new_sources` | `true` | `false` | the first fact from each new source need not go to a person |
| `review.audit_min_per_week` | 10 | 0 (only `audit_rate`) - any | small kinds need more (or fewer) audits |
| `review.auto_fallback` / `fallback_min_audits` | `true` / 20 | `false` | you do not want a kind switched back to shadow when its audits fail |
| `review.ai_scope` | `additive` (AI approves only new, cited facts) | `any` | after a long safe record, let the AI also approve aliases, supersessions, disputes, retirements |
| `review.second_reviewer` | `false` | `true` | a model of another family is available (`[llm.jobs] review_second`); approve only when both agree |
| `review.show_ai_verdict` | `after_first_call` (hidden in merge requests) | `always` | you prefer seeing the AI's verdict in the merge request (more automation bias) |
| `review_screen.batch_size` / `minutes` | 12 / 15 | 10-15 / any | longer or shorter sessions |
| `review_screen.risky_share` | 0.7 | 0-1 | the rest is a random audit of routine items; no planted test items |
| `review_screen.counter_evidence_rate` | 0.3 | 0-1 | show what else the KB holds more (or less) often |
| `review_screen.double_review_rate` | 0.05 | 0-0.1 | measure how often two people agree |
| `review_screen.reason_codes` | 8 codes | your own list | your reviewers use other reject reasons |
| `eval.leave_shadow_metric` | `ac1` | `pi` | Scott's pi instead of Gwet's AC1 |
| `eval.leave_shadow_min_agreement` / `eval.leave_shadow_periods` / `eval.leave_shadow_period_days` | 0.8 / 2 / 14 | any | a stricter or looser rule to leave shadow mode |
| `eval.leave_shadow_min_rejected` | 300 | any | fewer rejected items prove less (0 of 100 still allows 3% false approvals; 0 of 300, 1%) |

## Governance, security and operations

Research group I; how-to in [GOVERNANCE.md](GOVERNANCE.md), incidents in [INCIDENTS.md](INCIDENTS.md).
Open by default: nothing is closed to agents or people until you issue tokens, set labels or switch on.

| Setting | Default | Alternatives | Choose the alternative when |
| --- | --- | --- | --- |
| `agents.tokens_file` | `agent_tokens.json` (next to settings.toml; hashes only) | any path | tokens should live elsewhere |
| `agents.default_scopes` | `["read", "propose"]` | `["read"]` | new agents should start read-only |
| `agents.anonymous_scopes` | `["read", "propose"]` | `["read"]`, `[]` | callers without a token should only read, or nothing |
| `agents.shared_token_scopes` | `["read", "propose"]` | `["read"]` | the shared token should only read |
| `agents.default_days` | 90 | any, 0 = never | other rotation period |
| `agents.default_rate_per_minute` | 0 (no limit) | e.g. 120 | an agent loops or floods the server |
| `agents.anonymous_rate_per_minute` | 0 | e.g. 60 | limit callers without an agent token |
| `agents.bind_agent_name` | `false` | `true` | agents must not propose under another agent's name |
| `audit.enabled` | `true` | `false` | no audit file wanted (not recommended) |
| `audit.dir` | `../logs/audit` | any | audit files on another disk |
| `audit.include_args` | `false` (hashes only) | `true` | you need the query text in the audit (it stays on the KB PC) |
| `audit.anchor_in_git` | `false` | `true` | the chain's last hash should go into each KB repo after nightly runs |
| `audit.keep_days` | 0 (keep all) | e.g. 365 | audit files take too much space |
| `access.default` | `open` (unlabelled = visible to all) | `closed` | unlabelled items should count as the highest level |
| `access.levels` | `unclassified, restricted, confidential, secret` | your names, lowest first | your organisation's levels |
| `access.default_classification` | `""` | a level | every new source should get a label |
| `access.label_rules` | `[]` | `[[access.label_rules]]` path_glob, classification, compartments, owner | label sources by folder at ingest |
| `access.anonymous_clearance`, `access.shared_token_clearance` | `""` (lowest) | a level | used only with `enforce = true` |
| `access.anonymous_compartments`, `access.shared_token_compartments` | `[]` | tags | same |
| `secrets.store` | `env` | `keyring`, `keyring_then_env` | secrets in Windows Credential Manager instead of environment variables (needed under a service account) |
| `secrets.keyring_service` | `intel-kb` | any | several installs on one PC |
| `reports.enabled` | `true` | `false` | the `report_wrong_fact` tool should refuse |
| `reports.mark_needs_recheck` | `false` | `true` | a report should mark the fact `needs_recheck` at once |
| `retention.enabled` | `false` | `true` | sources past their retention period should get a retraction merge request each night |
| `retention.default_class` | `""` (forever) | a class | most sources expire |
| `retention.classes` | none | `name = days` | define retention periods |
| `retention.rules` | `[]` | `[[retention.rules]]` path_glob, class | class by folder |
| `watchdog.nightly_max_age_h` / `poll_max_age_h` / `backup_max_age_h` | 30 / 1 / 0 | hours, 0 = not checked | other schedules (nightly every 2 days: 54) |
| `watchdog.disk_warn_pct` / `disk_fail_pct` | 70 / 85 | any | other thresholds |
| `watchdog.check_server` / `health_url` | `true` / `""` (local /health) | `false` / a URL | no server on this PC, or another port |
| `watchdog.canary`, `canary_every_h` | none, 24 | `[[watchdog.canary]]` kb, query, expect | add test questions |
| `watchdog.max_auth_failures` | 20 | any | more or fewer failed logins before a warning |
| `watchdog.event_log` | `false` | `true` | failures should appear in the Windows Application log |
| `watchdog.status_file` | `../logs/watchdog.json` | any | |
| `service.mode` | `task` | `winsw` | the server runs as a Windows service (`scripts\service.ps1`) |
| `service.name` | `intelkb-server` | any | several services on one PC |

Script switches: `install.ps1 -RequireSignature` (also automatic once `config\bundle-signing.pub`
exists), `install.ps1 -PipIndexUrl -PipTrustedHost -HfEndpoint -ModelMirror -ToolsMirror` (way B, INSTALL.md 1b),
`bundle_to_git.ps1 -RepoUrl -WorkDir -PartMB 90 -BatchMB 1500 -SelftestSummary -NoPush`,
`bundle_from_git.ps1 -Target -BundleDir -VerifyOnly` (way A), `register_tasks.ps1 -Watchdog [-WatchdogMinutes 60] -NoServerTask`,
`service.ps1 -Action Install|Uninstall|Start|Stop|Restart|Status [-Account]`,
`release.ps1 -Action Init|Install|Rollback|List|Prune -Base <folder>`.

## Tradecraft

`[tradecraft]` switches; the rules themselves are YAML files in the KB repo's `tradecraft/` folder
(see [TRADECRAFT.md](TRADECRAFT.md)). Standard practice is on by default; the two optional tools are off.

| Setting | Default | Alternatives | Choose an alternative when |
| --- | --- | --- | --- |
| `tradecraft.enabled` | `true` | `false` | you want none of it (every switch below is then off) |
| `tradecraft.grading` | `true` | `false` | sources and facts should carry no grades |
| `tradecraft.ai_grading` | `true` | `false` | you grade sources by hand only (saves up to 20 LLM calls a night; `grading.yaml` `ai.max_per_night`) |
| `tradecraft.corroboration` | `true` | `false` | "verified" should mean any two distinct sources again (the old rule) |
| `tradecraft.downgrade_on_circular` | `true` | `false` | circular reporting should only be flagged, not lower the count |
| `tradecraft.time_qualifiers` | `true` | `false` | time words in quotes should not be recorded or hold back automatic supersession |
| `tradecraft.prompt_rules` | `true` | `false` | writing prompts are too long for a small model; the checker still runs |
| `tradecraft.vocabulary` | `""` (`probability.yaml` `active`, PHIA) | `phia`, `icd203`, your own scale's name | your organisation uses the US ICD 203 terms or its own |
| `tradecraft.lint_findings` | `true` | `false` | the probability-language warnings are noise for this KB |
| `tradecraft.lapse_review_by` | `true` | `false` | facts past review-by should only be listed, not lapse to `needs_recheck` (nothing lapses until `time.yaml` `review_after_days` is set) |
| `tradecraft.ach_ai` | `false` | `true` | you want the AI to draft empty ACH cells with `intelkb ach --ai` (marked `*`, check them) |
| `tradecraft.ach_mcp_tool` | `false` | `true` | research agents should build ACH tables over MCP (adds the MCP tool `ach`) |

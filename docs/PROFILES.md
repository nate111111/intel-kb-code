# Profiles

One setting switches groups of features on or off:

```toml
[kb_profile]
name = "pilot"     # pilot | full | custom
```

| Feature | pilot (default) | full | Setting |
| --- | --- | --- | --- |
| Facts, quotes checked, review policy | on | on | `[review]` (shadow by default) |
| Topic wiki pages with summaries | on | on | `[wiki]` |
| Gap log, `log.md`, nightly checks | on | on | `[gaps]`, `[log]`, `[checks]` |
| Eval, review-audit, stats | on | on | `[eval]` |
| Original files kept | on | on | `[sources] keep_originals` |
| Concept pages | off | on | `[synthesis] concepts` |
| Comparison pages | off | on | `[synthesis] comparisons` |
| Findings (`propose_finding`) | off | on | `[synthesis] findings` |
| Working wiki (AI-written pages) | off | on | `[working_wiki] enabled` |
| Query rewrites per search | 1 | 3 | `[search] multi_query` |
| Re-ranker ("deep search") | off | off (default) | `[search] rerank` |
| Query translation for keyword search | on | on | `[search] translate_query` |
| Card context before passages, glossary synonyms, page-safe passages | on | on | `[search] doc_context`, `synonyms`; `[ingest] chunk_split` |
| Learned-sparse lane | off | off (default) | `[search] sparse_lane` |
| Automatic reprocessing | off | off (default) | `[reprocess] auto` |
| Writing language | both (Hebrew + English, to compare) | default (`he`) | `[language] output` |
| Langfuse tracing | on when configured | on when configured | `[langfuse]` |
| Trace files on disk when no Langfuse server is set | on | off (default) | `[langfuse] local_jsonl` |

- **pilot:** the core only, for the first weeks inside. Fewer moving parts and fewer model calls;
  when something fails there are fewer places to look.
- **full:** everything on.
- **custom:** the profile changes nothing; only `settings.example.toml` defaults and your
  `settings.toml` count.

Rules:
- A value you set yourself in `config\settings.toml` always wins over the profile. Example: pilot
  with concept pages on is `name = "pilot"` plus `[synthesis] concepts = true`.
- `intelkb doctor` prints the active profile and which features are on.
- The environment variable `INTELKB_PROFILE` sets the profile when `settings.toml` does not
  (the tests use it).
- With findings off, `propose_finding` answers "disabled" and agents keep the answer in their report.

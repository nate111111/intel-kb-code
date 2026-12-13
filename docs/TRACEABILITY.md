# Traceability

Every statement an agent makes can be followed back in one click:

**answer → fact → evidence quote → snapshot passage → source record → original file**

| Link | Where it lives | What guarantees it |
| --- | --- | --- |
| Answer → fact / passage | `[f-…]` and `[doc-…@vN#anchor]` markers in the answer | `verify_answer` resolves every marker and flags uncited sentences |
| Fact → quote | `evidence[]` in the entity file: `cite`, `quote`, `quote_sha` | quotes are checked verbatim at extraction, at proposal and by `intelkb check` |
| Quote → passage | citation key `doc-…@v3#p12.s4` | the anchor exists in the immutable snapshot `sources/doc-…/v3.md` |
| Passage → source record | `sources/<id>/source.yaml`: origin path or Confluence page id + URL, content hash, version history, parser, OCR | snapshots are never edited; a changed source gets a new version |
| Source record → original file | per version in `source.yaml`: `original_sha256`, `original_size`, `original_store`, `original_file`; the bytes in `data/<kb>/originals/<sha256>.<ext>` (or `originals/` in the repo via Git LFS) | content-addressed copy taken at ingest, never overwritten; the SHA-256 proves it is the exact file that was read, even if the share copy is later edited, moved or deleted (`[sources] keep_originals`) |
| Who approved | `verified_by`, `verified_at` on each fact; Git history | stamped from the merge commit's author |
| How it was produced | `extracted_by` (model, prompt version, date) on facts, cards and wiki pages | set by the pipeline |

## Quote rules

- Whitespace, curly quotes and dashes are normalised before matching; words are not. Hebrew
  niqqud, Arabic diacritics, final letters and Arabic/Persian letter variants are matched on
  normalised keys too; the stored quote is always the original passage text.
- OCR text is quotable and labelled `(OCR)`. A vision model's description of an image is
  stored and searchable but can never be quoted.
- A failed quote returns up to three near matches with their keys ("did you mean").

## Links

`web_file_url` in settings turns a key into a link to the snapshot passage on your Git server,
e.g. `https://git.internal/intel/kb-main/-/blob/main/sources/doc-…/v3.md#p12.s4`. Snapshots
contain `<a id="p12.s4"></a>` targets, so the link lands on the passage. `source.yaml` also
holds the original location (file path or Confluence URL). `explain_fact` and `read_source`
return `original_path`: the kept copy of the exact file version that was read (for Confluence,
the page's storage-format body; attachments are kept like files).

## When sources change

New version → facts citing the old version become `needs_recheck` → the nightly recheck moves
evidence whose quote still exists to the new version and marks vanished evidence `stale` → a
fact keeps its status while at least one valid source remains. Old citation keys keep
resolving, and `describe` marks them `outdated`.

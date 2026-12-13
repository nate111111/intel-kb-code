# Citations, source types and writing language

Everything the KB writes cites its sources with numbered notes, like footnotes or endnotes
inserted in Word (Ctrl+Alt+F / Ctrl+Alt+D). This applies to topic, concept, comparison and
finding pages, agents' answers (`verify_answer` returns `answer_with_notes`) and Word exports.
The note format, the source types and the writing language are settings, so they can follow the
organisation's own citation rules.

## 1. How a note is made

1. The AI writes a marker after the sentence or clause it supports: `[f-1a2b3c4d]` (a fact),
   `[doc-…@v3#p12.s4]` (a passage), `[page:wiki/payments]` (one of our own pages).
2. `notes.py` turns each marker into `[^n]` and writes the note from a template. The same source
   keeps the same number in a page; in Word, a later reference gets the short form.
3. Each note ends with a hidden comment `<!-- id:… -->` so tools still know the fact id or key.
   The Git server and Obsidian render `[^n]` as footnotes; the comment is not shown.

`[citations] placement = "claim"` puts the note right after the claim (also mid-sentence);
`"paragraph"` collects a paragraph's notes at its end. `style = "endnote"` puts notes under a
"Notes" heading in markdown and makes real endnotes in Word.

## 2. Two kinds of source

| Class | What it is | Cited as |
| --- | --- | --- |
| `item` | a raw intel item. Its type and id are **inside the item**: a header line, its file name, a Word/PowerPoint/Excel property or a Confluence label | item type + item id (+ quote + link): `[citations] item_template`, or the item type's own `note_template` |
| `synthesis` | anything written from items: reports, summaries, briefings, and our own pages when cited | full details (title, originator, date, version, location, link, quote) **plus the item ids it mentions**: "based on items: …" |

Item types are configured in `settings.toml`, one block each, first match wins:

```toml
[[citations.item_types]]
name = "report"                                   # shown in the note
detect_text = '^\s*REPORT\s+NO\.?'                 # regex on the start of the text (or detect_filename,
                                                  # detect_property = "Name=regex", detect_label)
id_pattern = '(?P<id>R-(?P<year>\d{4})-(?P<number>\d+))'   # named groups become item_<name> fields
id_from = "text"                                  # text | filename | title | property:<Name>
note_template = '{item_type} {item_id}[?, {item_year}?][?: "{quote}"?][? <{link}>?]'
```

At ingest each source gets in `source.yaml`: `source_class`, `item_type`, `item_id`,
`item_fields`, `doc_props` (author, created, identifier, custom properties) and `mentions`: the
item ids of any type found in its text, with the passages they appear in. Mentions are the links
synthesis → items: notes show them ("based on items: …"), `explain_fact` and `read_source` return
them under `source`/`sources`, and they are kept for circular-reporting checks later.

- Detection wrong for one source? Edit its `source.yaml` and add `source_info_manual: true`.
- Changed the item types? Run `intelkb classify-sources` (re-detects every source, commits).
- `intelkb doctor` and the morning digest list sources that matched no item type.

## 3. Templates

`{field}` is replaced by its value. A part in `[? … ?]` disappears when any field inside it is
empty, so one template works for sources with and without dates, versions or links.

| Field | Meaning |
| --- | --- |
| `n`, `first_n` | note number; number of the first note to the same source |
| `quote` | the verbatim quote (fact evidence, or the quote before the marker) |
| `item_type`, `item_id`, `item_<group>` | item class only: type, id, named groups of `id_pattern` |
| `ref` | short reference: "type id" for items, the title (or `source_ref`) for synthesis |
| `source_ref` | the organisation's own reference for a synthesis source (set in `source.yaml`) |
| `title`, `originator`, `date`, `version`, `location` | source details (originator: `originator` in source.yaml, else the document author, owner or Confluence space; date: `date` in source.yaml, else Confluence update or document creation date) |
| `link`, `original_link` | the passage in the KB repo on the Git server; the original file or page |
| `based_on_items`, `based_on_facts` | item ids a synthesis source mentions; facts and items under one of our pages |
| `fact_id`, `cite_key`, `status`, `source_id`, `source_class`, `kind`, `approved_by` | ids and status |
| `reliability`, `credibility` | when set on the source / fact (source grading, if adopted) |

`note_template` (synthesis), `item_template` (items), `page_template` (our pages) and
`short_template` (repeats in Word) are set in `[citations]`. `fields_required = ["item_id"]`
lists notes that lack a field as warnings (page front matter, `verify_answer` `note_warnings`).

### Examples

Hebrew intel-item style (item notes in Hebrew wording, synthesis with full details):

```toml
[citations]
style = "footnote"
item_template = 'פריט {item_type} מס׳ {item_id}[?, {date}?][?: "{quote}"?][? <{link}>?]'
note_template = '{title}[?, {originator}?][?, {date}?][?, גרסה {version}?][?, {location}?][?: "{quote}"?][? (מבוסס על פריטים: {based_on_items})?][? <{link}>?]'
short_template = '{ref}, הערה {first_n}'
```

Full, academic-like style:

```toml
note_template = '[?{originator}, ?]"{title}"[?, version {version}?][?, {date}?][?, {location}?]. [?Quote: "{quote}". ?][?Based on: {based_on_items}. ?][?Available at <{link}>.?]'
```

## 4. Setting it up inside (for the AI assistant)

Nate has a skill inside the network that defines the organisation's citation format.

1. Read that skill. Write down: the item types and how each shows its type and id (header line,
   file name, document property, Confluence label), the id formats, and how a note must look for an
   item, for a synthesis document, and for a repeated citation.
2. Turn each item type into a `[[citations.item_types]]` block; test `id_pattern` on 3 real items.
3. Set `item_template`, `note_template`, `short_template`, `style`, `placement`, `fields_required`.
4. Run `intelkb classify-sources`, then `intelkb doctor` (sources that matched no type).
5. Export one page and one answer with `intelkb export-docx` and compare with the skill's examples.
   If the organisation has a Word template, pass it with `--reference-docx`.

## 5. Writing language

`[language] output`:

| Value | Cards | Pages (topic, concept, working wiki) |
| --- | --- | --- |
| `he` (default) | Hebrew | Hebrew |
| `en` | English | English |
| `mixed` | the document's own language (Hebrew, Arabic, Persian or English, from its script) | `[language] wiki` |
| `both` (pilot profile) | Hebrew, plus `summary_en`, `key_points_en`, `questions_answered_en` | `<page>.md` Hebrew and `<page>.en.md` English |

- Quotes always stay in the original language; names, codes and ids are never translated.
- Why two files in `both`: each has its own notes, its own right-to-left setting (`dir: rtl` in
  the front matter) and its own search rows, and reviewers see each language's changes separately.
  Search returns the version in the language of the question; `get_topic(..., lang='en')` reads the
  English one. The working wiki is written once, in the main page language.
- Hebrew in Obsidian: Settings → Editor → "Right-to-left (RTL)" for Hebrew-first vaults, or the
  RTL Support plugin per file. Git servers render Hebrew right-to-left by itself.
- Word export marks Hebrew, Arabic and Persian paragraphs right-to-left.
- Quick switch for one run: set the environment variable `INTELKB_LANGUAGE=en` (or he / mixed / both).

Pilot: keep `both` for a few weeks, read pages and cards in both languages, then set `he`, `en` or
`mixed` and run `intelkb reprocess --job wiki` to rewrite pages in the chosen language.

## 6. Word export

```powershell
.\.venv\Scripts\intelkb.exe export-docx wiki/payments -o payments.docx
.\.venv\Scripts\intelkb.exe export-docx findings/2026-12-05-owner -o finding.docx --style endnote
.\.venv\Scripts\intelkb.exe export-docx answer.md -o answer.docx --reference-docx org-template.docx
```

Agents use the MCP tool `export_docx(page_id=…)` or `export_docx(answer=…)`; the file is written
to `data\<kb>\exports\`. The export writes true Word footnotes or endnotes (with separator notes and
the FootnoteText / FootnoteReference styles), clickable links inside notes, and checks the file
before returning (`ok`, `problems`).

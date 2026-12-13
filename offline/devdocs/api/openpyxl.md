# openpyxl 3.1.5: API reference for intelkb

- Package: `openpyxl` version **3.1.5** (installed in the build venv; the bundle locks the same version)
- Import as: `openpyxl`
- Licence: MIT
- Summary: A Python library to read/write Excel 2010 xlsx/xlsm files
- Documentation: https://openpyxl.readthedocs.io/en/stable/
- Homepage: https://openpyxl.readthedocs.io
- Source: https://foss.heptapod.net/openpyxl/openpyxl
- Tracker: https://foss.heptapod.net/openpyxl/openpyxl/-/issues

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/openpyxl/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `openpyxl.load_workbook` | intelkb/parsers.py:535 |

## Names intelkb uses

### `openpyxl.load_workbook` (function)

Defined as `openpyxl.reader.excel.load_workbook` in `openpyxl/reader/excel.py:316`.

Signature: `load_workbook(filename, read_only=False, keep_vba=False, data_only=False, keep_links=True, rich_text=False)`

```text
Open the given filename and return the workbook

:param filename: the path to open or a file-like object
:type filename: string or a file-like object open in binary mode c.f., :class:`zipfile.ZipFile`

:param read_only: optimised for reading, content cannot be edited
:type read_only: bool

:param keep_vba: preserve vba content (this does NOT mean you can use it)
:type keep_vba: bool

:param data_only: controls whether cells with formulae have either the formula (default) or the value stored the last time Excel read the sheet
:type data_only: bool

:param keep_links: whether links to external workbooks should be preserved. The default is True
:type keep_links: bool

:param rich_text: if set to True openpyxl will preserve any rich text formatting in cells. The default is False
:type rich_text: bool

:rtype: :class:`openpyxl.workbook.Workbook`

.. note::

    When using lazy load, all worksheets will be :class:`openpyxl.worksheet.iter_worksheet.IterableWorksheet`
    and the returned workbook will be read-only.
```


## Modules intelkb imports from: public names

### `openpyxl`

- `DEBUG` (bool)
- `DEFUSEDXML` (bool)
- `LXML` (bool)
- `NUMPY` (bool)
- `Workbook` (class): Workbook is the container for all other parts of the document.
- `cell` (module)
- `chart` (module)
- `chartsheet` (module)
- `comments` (module)
- `compat` (module)
- `constants` (module)
- `descriptors` (module)
- `drawing` (module)
- `formatting` (module)
- `formula` (module)
- `load_workbook(filename, read_only=False, keep_vba=False, data_only=False, keep_links=True, rich_text=False)` (function): Open the given filename and return the workbook
- `open(filename, read_only=False, keep_vba=False, data_only=False, keep_links=True, rich_text=False)` (function): Open the given filename and return the workbook
- `packaging` (module)
- `pivot` (module)
- `reader` (module)
- `styles` (module)
- `utils` (module)
- `workbook` (module)
- `worksheet` (module)
- `writer` (module)
- `xml` (module)

# pypdf 7.3.0: API reference for intelkb

- Package: `pypdf` version **7.3.0** (installed in the build venv; the bundle locks the same version)
- Import as: `pypdf`
- Licence: BSD-3-Clause
- Summary: A pure-python PDF library capable of splitting, merging, cropping, and transforming PDF files
- Bug Reports: https://github.com/py-pdf/pypdf/issues
- Changelog: https://pypdf.readthedocs.io/en/latest/meta/CHANGELOG.html
- Documentation: https://pypdf.readthedocs.io/en/latest/
- Source: https://github.com/py-pdf/pypdf

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/pypdf/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `pypdf.PdfReader` | intelkb/hidden.py:87, intelkb/ocr.py:51, intelkb/parsers.py:356, intelkb/parsers.py:370, intelkb/parsers.py:433 |
| `pypdf.PdfWriter` | intelkb/ocr.py:51 |
| `pypdf._text_extraction` | intelkb/rtlfix.py:139 |
| `pypdf._text_extraction.RTL_CHARACTER_PATTERN` | intelkb/rtlfix.py:147, intelkb/rtlfix.py:148 |
| `pypdf._text_extraction.is_char_rtl` | intelkb/rtlfix.py:150, intelkb/rtlfix.py:151 |

## Names intelkb uses

### `pypdf.PdfReader` (class)

Defined as `pypdf._reader.PdfReader` in `pypdf/_reader.py:96`.

Signature: `PdfReader(stream: Union[str, IO[Any], pathlib.Path], strict: bool = False, password: str | bytes | None = None, *, root_object_recovery_limit: int | None = 10000, xref_stream_maximum_entries: int = 2000000, xref_rebuild_maximum_entries: int = 2000000) -> None`

```text
Initialize a PdfReader object.

This operation can take some time, as the PDF stream's cross-reference
tables are read into memory.

Args:
    stream: A File object or an object that supports the standard read
        and seek methods similar to a File object. Could also be a
        string representing a path to a PDF file.
    strict: Determines whether user should be warned of all
        problems and also causes some correctable problems to be fatal.
        Defaults to ``False``.
    password: Decrypt PDF file at initialization. If the
        password is None, the file will not be decrypted.
        Defaults to ``None``.
    root_object_recovery_limit: The maximum number of objects to query
        for recovering the Root object in non-strict mode. To disable
        this security measure, pass ``None``.
    xref_stream_maximum_entries: The maximum number of entries which are
        allowed inside a stream-based cross-reference stream.
    xref_rebuild_maximum_entries: The maximum number of objects discovered
        while rebuilding a broken cross-reference table, including object
        stream members.
```

Public members:


#### `PdfReader.__init__(self, stream: Union[str, IO[Any], pathlib.Path], strict: bool = False, password: str | bytes | None = None, *, root_object_recovery_limit: int | None = 10000, xref_stream_maximum_entries: int = 2000000, xref_rebuild_maximum_entries: int = 2000000) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PdfReader.add_form_topname(self, name: str) -> pypdf.generic._data_structures.DictionaryObject | None`

```text
Add a top level form that groups all form fields below it.

Args:
    name: text string of the "/T" Attribute of the created object

Returns:
    The created object. ``None`` means no object was created.
```
- `are_permissions_valid` property: Whether the ``/Perms`` integrity check passed for this document.
- `attachment_list` property: Iterable of attachment objects.
- `attachments` property (name used in intelkb): Mapping of attachment filenames to their content.

#### `PdfReader.cache_get_indirect_object(self, generation: int, idnum: int) -> pypdf.generic._base.PdfObject | None`


#### `PdfReader.cache_indirect_object(self, generation: int, idnum: int, obj: pypdf.generic._base.PdfObject | None) -> pypdf.generic._base.PdfObject | None`


#### `PdfReader.close(self) -> None` (name used in intelkb)

```text
Close the stream if opened in __init__ and clear memory.
```

#### `PdfReader.decrypt(self, password: str | bytes) -> pypdf._encryption.PasswordType`

```text
When using an encrypted / secured PDF file with the PDF Standard
encryption handler, this function will allow the file to be decrypted.
It checks the given password against the document's user password and
owner password, and then stores the resulting decryption key if either
password is correct.

It does not matter which password was matched. Both passwords provide
the correct decryption key that will allow the document to be used with
this library.

Args:
    password: The password to match.

Returns:
    An indicator if the document was decrypted and whether it was the
    owner password or the user password.
```
- `flattened_pages` = NoneType

#### `PdfReader.get_destination_page_number(self, destination: pypdf.generic._data_structures.Destination) -> int | None`

```text
Retrieve page number of a given Destination object.

Args:
    destination: The destination to get page number.

Returns:
    The page number or None if page is not found
```

#### `PdfReader.get_fields(self, tree: pypdf.generic._data_structures.DictionaryObject | None = None, retval: dict[typing.Any, typing.Any] | None = None, fileobj: typing.Any | None = None, stack: Any = <object object at 0x0000023F4BC39360>, *, _visited: set[int] | None = None, _depth: int = 0, _traversal_state: pypdf._utils._TraversalState | None = None) -> dict[str, typing.Any] | None`

```text
Extract field data if this PDF contains interactive form fields.

The *tree*, *retval*, *visited*, *depth* parameters are for internal use.

Args:
    tree: Current object to parse.
    retval: In-progress list of fields.
    fileobj: A file object (usually a text file) to write
        a report to on all interactive form fields found.
    stack: The stack to use. Deprecated.
    _visited: Set of already visited IDs. Callers should usually omit this.
    _depth: The current field depth.
    _traversal_state: The current traversal state.

Returns:
    A dictionary where each key is a field name, and each
    value is a :class:`Field<pypdf.generic.Field>` object. By
    default, the mapping name is used for keys.
    ``None`` if form data could not be located.
```

#### `PdfReader.get_form_text_fields(self, full_qualified_name: bool = False) -> dict[str, typing.Any]`

```text
Retrieve form fields from the document with textual data.

Args:
    full_qualified_name: to get full name

Returns:
    A dictionary. The key is the name of the form field,
    the value is the content of the field.

    If the document contains multiple form fields with the same name, the
    second and following will get the suffix .2, .3, ...
```

#### `PdfReader.get_named_dest_root(self) -> pypdf.generic._data_structures.ArrayObject`


#### `PdfReader.get_num_pages(self) -> int`

```text
Calculate the number of pages in this PDF file.

Returns:
    The number of pages of the parsed PDF file.

Raises:
    PdfReadError: If restrictions prevent this action.
```

#### `PdfReader.get_object(self, indirect_reference: int | pypdf.generic._base.IndirectObject) -> pypdf.generic._base.PdfObject | None`


#### `PdfReader.get_page(self, page_number: int) -> pypdf._page.PageObject`

```text
Retrieve a page by number from this PDF file.
Most of the time ``.pages[page_number]`` is preferred.

Args:
    page_number: The page number to retrieve
        (pages begin at zero)

Returns:
    A :class:`PageObject<pypdf._page.PageObject>` instance.
```

#### `PdfReader.get_page_number(self, page: pypdf._page.PageObject) -> int | None`

```text
Retrieve page number of a given PageObject.

Args:
    page: The page to get page number. Should be
        an instance of :class:`PageObject<pypdf._page.PageObject>`

Returns:
    The page number or None if page is not found
```

#### `PdfReader.get_pages_showing_field(self, field: pypdf.generic._data_structures.Field | pypdf.generic._base.PdfObject | pypdf.generic._base.IndirectObject) -> list[pypdf._page.PageObject]`

```text
Provides list of pages where the field is called.

Args:
    field: Field Object, PdfObject or IndirectObject referencing a Field

Returns:
    List of pages:
        - Empty list:
            The field has no widgets attached
            (either hidden field or ancestor field).
        - Single page list:
            Page where the widget is present
            (most common).
        - Multi-page list:
            Field with multiple kids widgets
            (example: radio buttons, field repeated on multiple pages).
```
- `is_encrypted` property: Read-only boolean property showing whether this PDF file is encrypted.
- `metadata` property: Retrieve the PDF file's document information dictionary, if it exists.
- `named_destinations` property: A read-only dictionary which maps names to destinations.
- `open_destination` property: Property to access the opening destination (``/OpenAction`` entry in the PDF catalog). It returns ``None`` if the entry does not exist or is not set.
- `outline` property: Read-only property for the outline present in the document (i.e., a collection of 'outline items' which are also known as 'bookmarks').
- `page_labels` property: A list of labels for the pages in this document.
- `page_layout` property: Get the page layout currently being used.
- `page_mode` property: Get the page mode currently being used.
- `pages` property (name used in intelkb): Property that emulates a list of :class:`PageObject<pypdf._page.PageObject>`. This property allows to get a page or a range of pages.
- `pdf_header` property: The first 8 bytes of the file.

#### `PdfReader.read(self, stream: IO[Any]) -> None` (name used in intelkb)

```text
Read and process the PDF stream, extracting necessary data.

Args:
    stream: The PDF file stream.
```

#### `PdfReader.read_object_header(self, stream: IO[Any]) -> tuple[int, int]`


#### `PdfReader.remove_page(self, page: int | pypdf._page.PageObject | pypdf.generic._base.IndirectObject, clean: bool = False) -> None`

```text
Remove page from pages list.

Args:
    page:
        * :class:`int`: Page number to be removed.
        * :class:`~pypdf._page.PageObject`: page to be removed. If the page appears many times
          only the first one will be removed.
        * :class:`~pypdf.generic.IndirectObject`: Reference to page to be removed.

    clean: replace PageObject with NullObject to prevent annotations
        or destinations to reference a detached page.
```

#### `PdfReader.rename_form_topname(self, name: str) -> pypdf.generic._data_structures.DictionaryObject | None`

```text
Rename top level form field that all form fields below it.

Args:
    name: text string of the "/T" field of the created object

Returns:
    The modified object. ``None`` means no object was modified.
```
- `root_object` property: Provide access to "/Root". Standardized with PdfWriter.
- `strict` = bool
- `threads` property: Read-only property for the list of threads.
- `user_access_permissions` property: Get the user access permissions for encrypted documents. Returns None if not encrypted.
- `viewer_preferences` property: Returns the existing ViewerPreferences as an overloaded dictionary.
- `xfa` property
- `xmp_metadata` property: XMP (Extensible Metadata Platform) data.

### `pypdf.PdfWriter` (class)

Defined as `pypdf._writer.PdfWriter` in `pypdf/_writer.py:287`.

Signature: `PdfWriter(fileobj: Union[pypdf._reader.PdfReader, str, IO[Any], pathlib.Path, NoneType] = '', clone_from: Union[pypdf._reader.PdfReader, str, IO[Any], pathlib.Path, NoneType] = None, incremental: bool = False, full: bool = False, strict: bool = False, *, keep_initial_header: bool = False, incremental_clone_object_count_limit: int | None = 500000, incremental_clone_object_id_limit: int | None = 1000000) -> None`

```text
Write a PDF file out, given pages produced by another class or through
cloning a PDF file during initialization.

Typically data is added from a :class:`PdfReader<pypdf.PdfReader>`.

Args:
    clone_from: identical to fileobj (for compatibility)

    incremental: If true, loads the document and set the PdfWriter in incremental mode.

        When writing incrementally, the original document is written first and new/modified
        content is appended. To be used for signed document/forms to keep signature valid.
        Encryption is not supported in this mode: calling ``encrypt`` or writing changes to an
        encrypted document raises a ``NotImplementedError``.

    full: If true, loads all the objects (always full if incremental = True).
        This parameter may allow loading large PDFs.

    strict: If true, pypdf will raise an exception if a PDF does not follow the specification.
        If false, pypdf will try to be forgiving and do something reasonable, but it will log
        a warning message. It is a best-effort approach.

    keep_initial_header: If true, the PDF header of the cloned document is kept
        when using ``clone_from`` in non-incremental mode.
```

Public members:

- `FFBITS_NUL` = FfBits

#### `PdfWriter.__init__(self, fileobj: Union[pypdf._reader.PdfReader, str, IO[Any], pathlib.Path, NoneType] = '', clone_from: Union[pypdf._reader.PdfReader, str, IO[Any], pathlib.Path, NoneType] = None, incremental: bool = False, full: bool = False, strict: bool = False, *, keep_initial_header: bool = False, incremental_clone_object_count_limit: int | None = 500000, incremental_clone_object_id_limit: int | None = 1000000) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PdfWriter.add_annotation(self, page_number: int | pypdf._page.PageObject, annotation: dict[str, typing.Any]) -> pypdf.generic._data_structures.DictionaryObject`

```text
Add a single annotation to the page.
The added annotation must be a new annotation.
It cannot be recycled.

Args:
    page_number: PageObject or page index.
    annotation: Annotation to be added (created with annotation).

Returns:
    The inserted object.
    This can be used for popup creation, for example.
```

#### `PdfWriter.add_attachment(self, filename: str, data: str | bytes) -> 'EmbeddedFile'`

```text
Embed a file inside the PDF.

Reference:
https://opensource.adobe.com/dc-acrobat-sdk-docs/pdfstandards/PDF32000_2008.pdf
Section 7.11.3

Args:
    filename: The filename to display.
    data: The data in the file.

Returns:
    EmbeddedFile instance for the newly created embedded file.
```

#### `PdfWriter.add_blank_page(self, width: float | None = None, height: float | None = None) -> pypdf._page.PageObject`

```text
Append a blank page to this PDF file and return it.

If no page size is specified, use the size of the last page.

Args:
    width: The width of the new page expressed in default user
        space units.
    height: The height of the new page expressed in default
        user space units.

Returns:
    The newly appended page.

Raises:
    PageSizeNotDefinedError: if width and height are not defined
        and previous page does not exist.
```

#### `PdfWriter.add_filtered_articles(self, fltr: re.Pattern[typing.Any] | str, pages: dict[tuple[int, int], pypdf._page.PageObject], reader: pypdf._reader.PdfReader) -> None`

```text
Add articles matching the defined criteria.

Args:
    fltr:
    pages:
    reader:
```

#### `PdfWriter.add_js(self, javascript: str) -> NoReturn`

```text
Add JavaScript which will launch upon opening this PDF.

Args:
    javascript: Your JavaScript.
```

#### `PdfWriter.add_metadata(self, infos: dict[str, typing.Any]) -> None`

```text
Add custom metadata to the output.

Args:
    infos: a Python dictionary where each key is a field
        and each value is your new metadata.
```

#### `PdfWriter.add_named_destination(self, title: str, page_number: int, fit: pypdf.generic._fit.Fit | None = None) -> pypdf.generic._base.IndirectObject`

```text
Add a named destination to a page in this PDF.

Args:
    title: Name of the destination.
    page_number: Index of the destination page, starting at zero.
    fit: How the destination is displayed.
        Defaults to fitting the page horizontally with its
        top edge at the top of the window.

Returns:
    A reference to the destination's GoTo action.
```

#### `PdfWriter.add_named_destination_array(self, title: pypdf.generic._base.TextStringObject, destination: pypdf.generic._base.IndirectObject | pypdf.generic._data_structures.ArrayObject) -> None`


#### `PdfWriter.add_named_destination_object(self, page_destination: pypdf.generic._base.PdfObject) -> pypdf.generic._base.IndirectObject`


#### `PdfWriter.add_open_action(self, action: pypdf.actions._actions.Action) -> None`

```text
Add an action to the document-level JavaScript name tree.

Args:
    action: The action to add.

Example:
    This will launch the print window when the PDF is opened.

    >>> from pypdf import PdfWriter
    >>> from pypdf.actions import JavaScript
    >>> output = PdfWriter()
    >>> output.add_open_action(JavaScript("this.print({bUI:true,bSilent:false,bShrinkToFit:true});"))
```

#### `PdfWriter.add_outline(self) -> None`


#### `PdfWriter.add_outline_item(self, *, title: str, page_number: pypdf._page.PageObject | pypdf.generic._base.IndirectObject | int | None, parent: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, before: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, color: tuple[float, float, float] | str | None = None, bold: bool = False, italic: bool = False, fit: pypdf.generic._fit.Fit = <pypdf.generic._fit.Fit object at 0x0000023F4EC7EA50>, is_open: bool = True) -> pypdf.generic._base.IndirectObject`

```text
Add an outline item (commonly referred to as a "Bookmark") to the PDF file.

Args:
    title: Title to use for this outline item.
    page_number: Page number this outline item will point to.
    parent: A reference to a parent outline item to create nested
        outline items.
    before: The outline item in front of which the new outline item
        is inserted. If None, the new outline item is appended.
    color: Color of the outline item's font as a red, green, blue tuple
        from 0.0 to 1.0 or as a Hex String (#RRGGBB)
    bold: Outline item font is bold
    italic: Outline item font is italic
    fit: The fit of the destination page.
    is_open: Whether the children of the outline item are shown.

Returns:
    The added outline item as an indirect object.

.. deprecated:: 7.1.0
    Passing positional arguments is deprecated and will be removed
    in pypdf 8.0.0. Use keyword arguments instead.
```

#### `PdfWriter.add_outline_item_destination(self, page_destination: pypdf.generic._base.IndirectObject | pypdf._page.PageObject | pypdf.generic._data_structures.TreeObject, parent: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, before: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, is_open: bool = True) -> pypdf.generic._base.IndirectObject`


#### `PdfWriter.add_outline_item_dict(self, outline_item: pypdf.generic._outline.OutlineItem | pypdf.generic._data_structures.Destination, parent: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, before: pypdf.generic._data_structures.TreeObject | pypdf.generic._base.IndirectObject | None = None, is_open: bool = True) -> pypdf.generic._base.IndirectObject`


#### `PdfWriter.add_page(self, page: pypdf._page.PageObject, excluded_keys: collections.abc.Iterable[str] = ()) -> pypdf._page.PageObject` (name used in intelkb)

```text
Add a page to this PDF file.

Recommended for advanced usage including the adequate excluded_keys.

The page is usually acquired from a :class:`PdfReader<pypdf.PdfReader>`
instance.

Args:
    page: The page to add to the document. Should be
        an instance of :class:`PageObject<pypdf._page.PageObject>`
    excluded_keys:

Returns:
    The added PageObject.
```

#### `PdfWriter.add_uri(self, page_number: int, uri: str, rect: pypdf.generic._rectangle.RectangleObject, border: collections.abc.Sequence[typing.Any] | None = None) -> None`

```text
Add an URI from a rectangular area to the specified page.

Args:
    page_number: index of the page on which to place the URI action.
    uri: URI of resource to link to.
    rect: :class:`RectangleObject<pypdf.generic.RectangleObject>` or
        array of four integers specifying the clickable rectangular area
        ``[xLL, yLL, xUR, yUR]``, or string in the form
        ``"[ xLL yLL xUR yUR ]"``.
    border: if provided, an array describing border-drawing
        properties. See the PDF spec for details. No border will be
        drawn if this argument is omitted.
```

#### `PdfWriter.append(self, fileobj: Union[pypdf._reader.PdfReader, str, IO[Any], pathlib.Path], outline_item: str | pypdf.pagerange.PageRange | tuple[int, int] | tuple[int, int, int] | list[int] | None = None, pages: pypdf.pagerange.PageRange | tuple[int, int] | tuple[int, int, int] | list[int] | list[pypdf._page.PageObject] | None = None, import_outline: bool = True, excluded_fields: list[str] | tuple[str, ...] | None = None) -> None` (name used in intelkb)

```text
Identical to the :meth:`merge()<merge>` method, but assumes you want to
concatenate all pages onto the end of the file instead of specifying a
position.

Args:
    fileobj: A File Object or an object that supports the standard
        read and seek methods similar to a File Object. Could also be a
        string representing a path to a PDF file.
    outline_item: Optionally, you may specify a string to build an
        outline (aka 'bookmark') to identify the beginning of the
        included file.
    pages: Can be a :class:`PageRange<pypdf.pagerange.PageRange>`
        or a ``(start, stop[, step])`` tuple
        or a list of pages to be processed
        to merge only the specified range of pages from the source
        document into the output document.
    import_outline: You may prevent the source document's
        outline (collection of outline items, previously referred to as
        'bookmarks') from being imported by specifying this as ``False``.
    excluded_fields: Provide the list of fields/keys to be ignored
        if ``/Annots`` is part of the list, the annotation will be ignored
        if ``/B`` is part of the list, the articles will be ignored
```

#### `PdfWriter.append_pages_from_reader(self, reader: pypdf._reader.PdfReader, after_page_append: collections.abc.Callable[[pypdf._page.PageObject], None] | None = None) -> None`

```text
Copy pages from reader to writer. Includes an optional callback
parameter which is invoked after pages are appended to the writer.

``append`` should be preferred.

Args:
    reader: a PdfReader object from which to copy page
        annotations to this writer object. The writer's annots
        will then be updated.
    after_page_append:
        Callback function that is invoked after each page is appended to
        the writer. Signature includes a reference to the appended page
        (delegates to append_pages_from_reader). The single parameter of
        the callback is a reference to the page just appended to the
        document.
```
- `are_permissions_valid` property: Whether the ``/Perms`` integrity check passed for this document.
- `attachment_list` property: Iterable of attachment objects.
- `attachments` property (name used in intelkb): Mapping of attachment filenames to their content.

#### `PdfWriter.clean_page(self, page: pypdf._page.PageObject | pypdf.generic._base.IndirectObject) -> pypdf._page.PageObject`

```text
Perform some clean up in the page.
Currently: convert NameObject named destination to TextStringObject
(required for names/dests list)

Args:
    page:

Returns:
    The cleaned PageObject
```

#### `PdfWriter.clone_document_from_reader(self, reader: pypdf._reader.PdfReader, after_page_append: collections.abc.Callable[[pypdf._page.PageObject], None] | None = None) -> None`

```text
Create a copy (clone) of a document from a PDF file reader cloning
section '/Root' and '/Info' and '/ID' of the pdf.

Args:
    reader: PDF file reader instance from which the clone
        should be created.
    after_page_append:
        Callback function that is invoked after each page is appended to
        the writer. Signature includes a reference to the appended page
        (delegates to append_pages_from_reader). The single parameter of
        the callback is a reference to the page just appended to the
        document.
```

#### `PdfWriter.clone_reader_document_root(self, reader: pypdf._reader.PdfReader) -> None`

```text
Copy the reader document root to the writer and all sub-elements,
including pages, threads, outlines,... For partial insertion, ``append``
should be considered.

Args:
    reader: PdfReader from which the document root should be copied.
```

#### `PdfWriter.close(self) -> None` (name used in intelkb)

```text
Implemented for API harmonization.
```

#### `PdfWriter.compress_identical_objects(self, remove_identicals: Any = <object object at 0x0000023F4BC39370>, remove_orphans: Any = <object object at 0x0000023F4BC39370>, *, remove_duplicates: bool = True, remove_unreferenced: bool = True) -> None`

```text
Parse the PDF file and merge objects that have the same hash.
This will make objects common to multiple pages.
Recommended to be used just before writing output.

Args:
    remove_identicals: Deprecated.
    remove_orphans: Deprecated.
    remove_duplicates: Remove duplicate objects.
    remove_unreferenced: Remove unreferenced objects.
```

#### `PdfWriter.create_viewer_preferences(self) -> pypdf.generic._viewerpref.ViewerPreferences`


#### `PdfWriter.encrypt(self, user_password: str, owner_password: str | None = None, use_128bit: bool = True, permissions_flag: pypdf.constants.UserAccessPermissions = <UserAccessPermissions.PRINT|MODIFY|EXTRACT|ADD_OR_MODIFY|R7|R8|FILL_FORM_FIELDS|EXTRACT_TEXT_AND_GRAPHICS|ASSEMBLE_DOC|PRINT_TO_REPRESENTATION|R13|R14|R15|R16|R17|R18|R19|R20|R21|R22|R23|R24|R25|R26|R27|R28|R29|R30|R31|R32: 4294967292>, *, algorithm: str | None = None) -> None`

```text
Encrypt this PDF file with the PDF Standard encryption handler.

Args:
    user_password: The password which allows for opening
        and reading the PDF file with the restrictions provided.
    owner_password: The password which allows for
        opening the PDF files without any restrictions. By default,
        the owner password is the same as the user password.
    use_128bit: flag as to whether to use 128bit
        encryption. When false, 40bit encryption will be used.
        By default, this flag is on.
    permissions_flag: permissions as described in
        Table 3.20 of the PDF 1.7 specification. A bit value of 1 means
        the permission is granted.
        Hence an integer value of -1 will set all flags.
        Bit position 3 is for printing, 4 is for modifying content,
        5 and 6 control annotations, 9 for form fields,
        10 for extraction of text and graphics.
    algorithm: encrypt algorithm. Values may be one of "RC4-40", "RC4-128",
        "AES-128", "AES-256-R5", "AES-256". If it is valid,
        `use_128bit` will be ignored.
```

#### `PdfWriter.find_outline_item(self, outline_item: pypdf.generic._base.IndirectObject | str, root: list[pypdf.generic._data_structures.Destination | list[pypdf.generic._data_structures.Destination | list[pypdf.generic._data_structures.Destination]]] | None = None, *, visited: set[int] | None = None) -> list[int] | None`

- `flattened_pages` = NoneType

#### `PdfWriter.generate_file_identifiers(self) -> None`

```text
Generate an identifier for the PDF that will be written.

The only point of this is ensuring uniqueness. Reproducibility is not
required.
When a file is first written, both identifiers shall be set to the same value.
If both identifiers match when a file reference is resolved, it is very
likely that the correct and unchanged file has been found. If only the first
identifier matches, a different version of the correct file has been found.
see §14.4 "File Identifiers".
```

#### `PdfWriter.get_destination_page_number(self, destination: pypdf.generic._data_structures.Destination) -> int | None`

```text
Retrieve page number of a given Destination object.

Args:
    destination: The destination to get page number.

Returns:
    The page number or None if page is not found
```

#### `PdfWriter.get_fields(self, tree: pypdf.generic._data_structures.DictionaryObject | None = None, retval: dict[typing.Any, typing.Any] | None = None, fileobj: typing.Any | None = None, stack: Any = <object object at 0x0000023F4BC39360>, *, _visited: set[int] | None = None, _depth: int = 0, _traversal_state: pypdf._utils._TraversalState | None = None) -> dict[str, typing.Any] | None`

```text
Extract field data if this PDF contains interactive form fields.

The *tree*, *retval*, *visited*, *depth* parameters are for internal use.

Args:
    tree: Current object to parse.
    retval: In-progress list of fields.
    fileobj: A file object (usually a text file) to write
        a report to on all interactive form fields found.
    stack: The stack to use. Deprecated.
    _visited: Set of already visited IDs. Callers should usually omit this.
    _depth: The current field depth.
    _traversal_state: The current traversal state.

Returns:
    A dictionary where each key is a field name, and each
    value is a :class:`Field<pypdf.generic.Field>` object. By
    default, the mapping name is used for keys.
    ``None`` if form data could not be located.
```

#### `PdfWriter.get_form_text_fields(self, full_qualified_name: bool = False) -> dict[str, typing.Any]`

```text
Retrieve form fields from the document with textual data.

Args:
    full_qualified_name: to get full name

Returns:
    A dictionary. The key is the name of the form field,
    the value is the content of the field.

    If the document contains multiple form fields with the same name, the
    second and following will get the suffix .2, .3, ...
```

#### `PdfWriter.get_named_dest_root(self) -> pypdf.generic._data_structures.ArrayObject`


#### `PdfWriter.get_num_pages(self) -> int`

```text
Calculate the number of pages in this PDF file.

Returns:
    The number of pages of the parsed PDF file.

Raises:
    PdfReadError: If restrictions prevent this action.
```

#### `PdfWriter.get_object(self, indirect_reference: int | pypdf.generic._base.IndirectObject) -> pypdf.generic._base.PdfObject`


#### `PdfWriter.get_outline_root(self) -> pypdf.generic._data_structures.TreeObject`


#### `PdfWriter.get_page(self, page_number: int) -> pypdf._page.PageObject`

```text
Retrieve a page by number from this PDF file.
Most of the time ``.pages[page_number]`` is preferred.

Args:
    page_number: The page number to retrieve
        (pages begin at zero)

Returns:
    A :class:`PageObject<pypdf._page.PageObject>` instance.
```

#### `PdfWriter.get_page_number(self, page: pypdf._page.PageObject) -> int | None`

```text
Retrieve page number of a given PageObject.

Args:
    page: The page to get page number. Should be
        an instance of :class:`PageObject<pypdf._page.PageObject>`

Returns:
    The page number or None if page is not found
```

#### `PdfWriter.get_pages_showing_field(self, field: pypdf.generic._data_structures.Field | pypdf.generic._base.PdfObject | pypdf.generic._base.IndirectObject) -> list[pypdf._page.PageObject]`

```text
Provides list of pages where the field is called.

Args:
    field: Field Object, PdfObject or IndirectObject referencing a Field

Returns:
    List of pages:
        - Empty list:
            The field has no widgets attached
            (either hidden field or ancestor field).
        - Single page list:
            Page where the widget is present
            (most common).
        - Multi-page list:
            Field with multiple kids widgets
            (example: radio buttons, field repeated on multiple pages).
```

#### `PdfWriter.get_reference(self, obj: pypdf.generic._base.PdfObject) -> pypdf.generic._base.IndirectObject`


#### `PdfWriter.get_threads_root(self) -> pypdf.generic._data_structures.ArrayObject`

```text
The list of threads.

See §12.4.3 of the PDF 1.7 or PDF 2.0 specification.

Returns:
    An array (possibly empty) of Dictionaries with an ``/F`` key,
    and optionally information about the thread in ``/I`` or ``/Metadata`` keys.
```

#### `PdfWriter.insert_blank_page(self, width: float | decimal.Decimal | None = None, height: float | decimal.Decimal | None = None, index: int = 0) -> pypdf._page.PageObject`

```text
Insert a blank page to this PDF file and return it.

If no page size is specified for a dimension, use the size of the last page.

Args:
    width: The width of the new page in default user space units.
    height: The height of the new page in default user space units.
    index: Position to add the page.

Returns:
    The newly inserted page.

Raises:
    PageSizeNotDefinedError: if width and height are not defined
        and previous page does not exist.
    IndexError: Index is outside of [-self.get_num_pages(), self.get_num_pages()]
```

#### `PdfWriter.insert_page(self, page: pypdf._page.PageObject, index: int = 0, excluded_keys: collections.abc.Iterable[str] = ()) -> pypdf._page.PageObject`

```text
Insert a page in this PDF file. The page is usually acquired from a
:class:`PdfReader<pypdf.PdfReader>` instance.

Args:
    page: The page to add to the document.
    index: Position at which the page will be inserted.
    excluded_keys:

Returns:
    The added PageObject.
```
- `is_encrypted` property: Read-only boolean property showing whether this PDF file is encrypted.

#### `PdfWriter.list_objects_in_increment(self) -> list[pypdf.generic._base.IndirectObject]`

```text
For analysis or debugging.
Provides the list of new or modified objects that will be written
in the increment.
Deleted objects will not be freed but will become orphans.

Returns:
    List of new or modified IndirectObjects
```

#### `PdfWriter.merge(self, position: int | None, fileobj: Union[pathlib.Path, str, IO[Any], pypdf._reader.PdfReader], outline_item: str | None = None, pages: str | pypdf.pagerange.PageRange | tuple[int, int] | tuple[int, int, int] | list[int] | list[pypdf._page.PageObject] | None = None, import_outline: bool = True, excluded_fields: list[str] | tuple[str, ...] | None = ()) -> None`

```text
Merge the pages from the given file into the output file at the
specified page number.

Args:
    position: The *page number* to insert this file. File will
        be inserted after the given number.
    fileobj: A File Object or an object that supports the standard
        read and seek methods similar to a File Object. Could also be a
        string representing a path to a PDF file.
    outline_item: Optionally, you may specify a string to build an outline
        (aka 'bookmark') to identify the
        beginning of the included file.
    pages: can be a :class:`PageRange<pypdf.pagerange.PageRange>`
        or a ``(start, stop[, step])`` tuple
        or a list of pages to be processed
        to merge only the specified range of pages from the source
        document into the output document.
    import_outline: You may prevent the source document's
        outline (collection of outline items, previously referred to as
        'bookmarks') from being imported by specifying this as ``False``.
    excluded_fields: provide the list of fields/keys to be ignored
        if ``/Annots`` is part of the list, the annotation will be ignored
        if ``/B`` is part of the list, the articles will be ignored

Raises:
    TypeError: The pages attribute is not configured properly
```
- `metadata` property: Retrieve/set the PDF file's document information dictionary, if it exists.
- `named_destinations` property: A read-only dictionary which maps names to destinations.
- `open_destination` property: Property to access the opening destination (``/OpenAction`` entry in the PDF catalog). It returns ``None`` if the entry does not exist or is not set.
- `outline` property: Read-only property for the outline present in the document (i.e., a collection of 'outline items' which are also known as 'bookmarks').
- `page_labels` property: A list of labels for the pages in this document.
- `page_layout` property: Page layout property.
- `page_mode` property: Page mode property.
- `pages` property (name used in intelkb): Property that emulates a list of :class:`PageObject<pypdf._page.PageObject>`. This property allows to get a page or a range of pages.
- `pdf_header` property: Read/Write property of the PDF header that is written.

#### `PdfWriter.reattach_fields(self, page: pypdf._page.PageObject | None = None) -> list[pypdf.generic._data_structures.DictionaryObject]`

```text
Parse annotations within the page looking for orphan fields and
reattach then into the Fields Structure.

Args:
    page: page to analyze.
          If none is provided, all pages will be analyzed.

Returns:
    list of reattached fields.
```

#### `PdfWriter.remove_annotations(self, subtypes: Union[Literal['/Text', '/Link', '/FreeText', '/Line', '/Square', '/Circle', '/Polygon', '/PolyLine', '/Highlight', '/Underline', '/Squiggly', '/StrikeOut', '/Caret', '/Stamp', '/Ink', '/Popup', '/FileAttachment', '/Sound', '/Movie', '/Screen', '/Widget', '/PrinterMark', '/TrapNet', '/Watermark', '/3D', '/Redact', '/Projection', '/RichMedia'], collections.abc.Iterable[Literal['/Text', '/Link', '/FreeText', '/Line', '/Square', '/Circle', '/Polygon', '/PolyLine', '/Highlight', '/Underline', '/Squiggly', '/StrikeOut', '/Caret', '/Stamp', '/Ink', '/Popup', '/FileAttachment', '/Sound', '/Movie', '/Screen', '/Widget', '/PrinterMark', '/TrapNet', '/Watermark', '/3D', '/Redact', '/Projection', '/RichMedia']], NoneType]) -> None`

```text
Remove annotations by annotation subtype.

Args:
    subtypes: subtype or list of subtypes to be removed.
        Examples are: "/Link", "/FileAttachment", "/Sound",
        "/Movie", "/Screen", ...
        If you want to remove all annotations, use subtypes=None.
```

#### `PdfWriter.remove_images(self, to_delete: pypdf.constants.ImageType = <ImageType.ALL: 7>) -> None`

```text
Remove images from this output.

Args:
    to_delete: The type of images to be deleted
        (default = all images types)

.. deprecated:: 7.1.0
    Passing a boolean as ``to_delete`` is deprecated and will be
    removed in pypdf 8.0.0. Use ``ImageType.ALL`` instead.
```

#### `PdfWriter.remove_links(self) -> None`

```text
Remove links and annotations from this output.
```

#### `PdfWriter.remove_objects_from_page(self, page: pypdf._page.PageObject | pypdf.generic._data_structures.DictionaryObject, to_delete: pypdf._writer.ObjectDeletionFlag | collections.abc.Iterable[pypdf._writer.ObjectDeletionFlag], text_filters: dict[str, typing.Any] | None = None) -> None`

```text
Remove objects specified by ``to_delete`` from the given page.

Args:
    page: Page object to clean up.
    to_delete: Objects to be deleted; can be a ``ObjectDeletionFlag``
        or a list of ObjectDeletionFlag
    text_filters: Properties of text to be deleted, if applicable. Optional.
        This is a Python dictionary with the following properties:

        * font_ids: List of font resource IDs (such as /F1 or /T1_0) to be deleted.
```

#### `PdfWriter.remove_page(self, page: int | pypdf._page.PageObject | pypdf.generic._base.IndirectObject, clean: bool = False) -> None`

```text
Remove page from pages list.

Args:
    page:
        * :class:`int`: Page number to be removed.
        * :class:`~pypdf._page.PageObject`: page to be removed. If the page appears many times
          only the first one will be removed.
        * :class:`~pypdf.generic.IndirectObject`: Reference to page to be removed.

    clean: replace PageObject with NullObject to prevent annotations
        or destinations to reference a detached page.
```

#### `PdfWriter.remove_text(self, font_names: list[str] | None = None) -> None`

```text
Remove text from the PDF.

Args:
    font_names: List of font names to remove, such as "Helvetica-Bold".
        Optional. If not specified, all text will be removed.
```

#### `PdfWriter.reset_translation(self, reader: pypdf._reader.PdfReader | pypdf.generic._base.IndirectObject | None = None) -> None`

```text
Reset the translation table between reader and the writer object.

Late cloning will create new independent objects.

Args:
    reader: PdfReader or IndirectObject referencing a PdfReader object.
        if set to None or omitted, all tables will be reset.
```
- `root_object` property: Provide direct access to PDF Structure.

#### `PdfWriter.set_need_appearances_writer(self, state: bool = True) -> None`

```text
Sets the "NeedAppearances" flag in the PDF writer.

The "NeedAppearances" flag indicates whether the appearance dictionary
for form fields should be automatically generated by the PDF viewer or
if the embedded appearance should be used.

Args:
    state: The actual value of the NeedAppearances flag.

Returns:
    None
```

#### `PdfWriter.set_page_label(self, page_index_from: int, page_index_to: int, style: pypdf.constants.PageLabelStyle | None = None, prefix: str | None = None, start: int | None = 0) -> None`

```text
Set a page label to a range of pages.

Page indexes must be given starting from 0.
Labels must have a style, a prefix or both.
If a range is not assigned any page label, a decimal label starting from 1 is applied.

Args:
    page_index_from: page index of the beginning of the range starting from 0
    page_index_to: page index of the beginning of the range starting from 0
    style: The numbering style to be used for the numeric portion of each page label:

               * ``/D`` Decimal Arabic numerals
               * ``/R`` Uppercase Roman numerals
               * ``/r`` Lowercase Roman numerals
               * ``/A`` Uppercase letters (A to Z for the first 26 pages,
                 AA to ZZ for the next 26, and so on)
               * ``/a`` Lowercase letters (a to z for the first 26 pages,
                 aa to zz for the next 26, and so on)

    prefix: The label prefix for page labels in this range.
    start:  The value of the numeric portion for the first page label
            in the range.
            Subsequent pages are numbered sequentially from this value,
            which must be greater than or equal to 1.
            Default value: 1.
```

#### `PdfWriter.set_page_layout(self, layout: Literal['/NoLayout', '/SinglePage', '/OneColumn', '/TwoColumnLeft', '/TwoColumnRight', '/TwoPageLeft', '/TwoPageRight']) -> None`

```text
Set the page layout.

Args:
    layout: The page layout to be used

.. list-table:: Valid ``layout`` arguments
   :widths: 50 200

   * - /NoLayout
     - Layout explicitly not specified
   * - /SinglePage
     - Show one page at a time
   * - /OneColumn
     - Show one column at a time
   * - /TwoColumnLeft
     - Show pages in two columns, odd-numbered pages on the left
   * - /TwoColumnRight
     - Show pages in two columns, odd-numbered pages on the right
   * - /TwoPageLeft
     - Show two pages at a time, odd-numbered pages on the left
   * - /TwoPageRight
     - Show two pages at a time, odd-numbered pages on the right
```
- `strict` = bool
- `threads` property: Read-only property for the list of threads.

#### `PdfWriter.update_page_form_field_values(self, page: pypdf._page.PageObject | list[pypdf._page.PageObject] | None, fields: collections.abc.Mapping[str, str | list[str] | tuple[str, str, float]], flags: pypdf.constants.FieldDictionaryAttributes.FfBits = <FfBits: 0>, auto_regenerate: bool | None = True, flatten: bool = False) -> None`

```text
Update the form field values for a given page from a fields dictionary.

Copy field texts and values from fields to page.
If the field links to a parent object, add the information to the parent.

Args:
    page: `PageObject` - references **PDF writer's page** where the
        annotations and field data will be updated.
        `List[Pageobject]` - provides list of pages to be processed.
        `None` - all pages.
    fields: a Python dictionary of:

        * field names (/T) as keys and text values (/V) as value
        * field names (/T) as keys and list of text values (/V) for multiple choice list
        * field names (/T) as keys and tuple of:
            * text values (/V)
            * font id (e.g. /F1, the font id must exist)
            * font size (0 for autosize)

    flags: A set of flags from :class:`~pypdf.constants.FieldDictionaryAttributes.FfBits`.

    auto_regenerate: Set/unset the need_appearances flag;
        the flag is unchanged if auto_regenerate is None.

    flatten: Whether or not to flatten the annotation. If True, this adds the annotation's
        appearance stream to the page contents. Note that this option does not remove the
        annotation itself.
```
- `user_access_permissions` property: Get the user access permissions for encrypted documents. Returns None if not encrypted.
- `viewer_preferences` property: Returns the existing ViewerPreferences as an overloaded dictionary.

#### `PdfWriter.write(self, stream: Union[pathlib.Path, str, IO[Any]]) -> tuple[bool, typing.IO[typing.Any]]` (name used in intelkb)

```text
Write the collection of pages added to this object out as a PDF file.

Args:
    stream: An object to write the file to. The object can support
        the write method and the tell method, similar to a file object, or
        be a file path, just like the fileobj, just named it stream to keep
        existing workflow.

Returns:
    A tuple (bool, IO).
```

#### `PdfWriter.write_stream(self, stream: IO[Any]) -> None`

- `xfa` property
- `xmp_metadata` property: XMP (Extensible Metadata Platform) data.

### `pypdf._text_extraction.RTL_CHARACTER_PATTERN` (Pattern)


```text
Compiled regular expression object.
```

### `pypdf._text_extraction.is_char_rtl` (function)

Defined as `pypdf._utils.is_char_rtl` in `pypdf/_utils.py:269`.

Signature: `is_char_rtl(char: str, custom_rtl_min: str = '', custom_rtl_max: str = '') -> bool`

```text
Check if a character is part of RTL character ranges
```


## Related classes (returned by the names above)

### `pypdf.generic._base.PdfObject` (class)

Source: `pypdf/generic/_base.py:57`.

Signature: `PdfObject()`

Public members:


#### `PdfObject.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PdfObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'PdfObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter).

By default, this method will call ``_reference_clone`` (see ``_reference``).


Args:
  pdf_dest: Target to clone to.
  force_duplicate: By default, if the object has already been cloned and referenced,
    the copy will be returned; when ``True``, a new copy will be created.
    (Default value = ``False``)
  ignore_fields: List/tuple of field names (for dictionaries) that will be ignored
    during cloning (applies to children duplication as well). If fields are to be
    considered for a limited number of levels, you have to add it as integer, for
    example ``[1,"/B","/TOTO"]`` means that ``"/B"`` will be ignored at the first
    level only but ``"/TOTO"`` on all levels.

Returns:
  The cloned PdfObject
```

#### `PdfObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `PdfObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `PdfObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `PdfObject.hash_value(self) -> bytes`


#### `PdfObject.hash_value_data(self) -> bytes`


#### `PdfObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'PdfObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `PdfObject.write_to_stream(self, stream: IO[Any]) -> None`


### `pypdf._encryption.PasswordType` (class)

Source: `pypdf/_encryption.py:795`.

Signature: `PasswordType(*values)`

```text
Enum where members are also (and must be) ints
```

Public members:

- `NOT_DECRYPTED` = PasswordType
- `OWNER_PASSWORD` = PasswordType
- `USER_PASSWORD` = PasswordType

#### `PasswordType.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PasswordType.as_integer_ratio(self, /)`

```text
Return a pair of integers, whose ratio is equal to the original int.

The ratio is in lowest terms and has a positive denominator.

>>> (10).as_integer_ratio()
(10, 1)
>>> (-10).as_integer_ratio()
(-10, 1)
>>> (0).as_integer_ratio()
(0, 1)
```

#### `PasswordType.bit_count(self, /)`

```text
Number of ones in the binary representation of the absolute value of self.

Also known as the population count.

>>> bin(13)
'0b1101'
>>> (13).bit_count()
3
```

#### `PasswordType.bit_length(self, /)`

```text
Number of bits necessary to represent self in binary.

>>> bin(37)
'0b100101'
>>> (37).bit_length()
6
```

#### `PasswordType.conjugate(...)`

```text
Returns self, the complex conjugate of any int.
```
- `denominator` = getset_descriptor

#### `PasswordType.from_bytes(bytes, byteorder='big', *, signed=False)`

```text
Return the integer represented by the given array of bytes.

bytes
  Holds the array of bytes to convert.  The argument must either
  support the buffer protocol or be an iterable object producing bytes.
  Bytes and bytearray are examples of built-in objects that support the
  buffer protocol.
byteorder
  The byte order used to represent the integer.  If byteorder is 'big',
  the most significant byte is at the beginning of the byte array.  If
  byteorder is 'little', the most significant byte is at the end of the
  byte array.  To request the native byte order of the host system, use
  `sys.byteorder' as the byte order value.  Default is to use 'big'.
signed
  Indicates whether two's complement is used to represent the integer.
```
- `imag` = getset_descriptor

#### `PasswordType.is_integer(self, /)` (name used in intelkb)

```text
Returns True. Exists for duck type compatibility with float.is_integer.
```
- `numerator` = getset_descriptor
- `real` = getset_descriptor

#### `PasswordType.to_bytes(self, /, length=1, byteorder='big', *, signed=False)`

```text
Return an array of bytes representing an integer.

length
  Length of bytes object to use.  An OverflowError is raised if the
  integer is not representable with the given number of bytes.  Default
  is length 1.
byteorder
  The byte order used to represent the integer.  If byteorder is 'big',
  the most significant byte is at the beginning of the byte array.  If
  byteorder is 'little', the most significant byte is at the end of the
  byte array.  To request the native byte order of the host system, use
  `sys.byteorder' as the byte order value.  Default is to use 'big'.
signed
  Determines whether two's complement is used to represent the integer.
  If signed is False and a negative integer is given, an OverflowError
  is raised.
```

### `pypdf.generic._data_structures.DictionaryObject` (class)

Source: `pypdf/generic/_data_structures.py:379`.

Signature: `DictionaryObject(...)`

```text
dict() -> new empty dictionary
dict(mapping) -> new dictionary initialized from a mapping object's
    (key, value) pairs
dict(iterable) -> new dictionary initialized as if via:
    d = {}
    for k, v in iterable:
        d[k] = v
dict(**kwargs) -> new dictionary initialized with the name=value pairs
    in the keyword argument list.  For example:  dict(one=1, two=2)
```

Public members:


#### `DictionaryObject.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `DictionaryObject.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `DictionaryObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'DictionaryObject'`

```text
Clone object into pdf_dest.
```

#### `DictionaryObject.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `DictionaryObject.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `DictionaryObject.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `DictionaryObject.get_inherited(self, key: str, default: Any = None) -> Any`

```text
Returns the value of a key or from the parent if not found.
If not found returns default.

Args:
    key: string identifying the field to return

    default: default value to return

Returns:
    Current key or inherited one, otherwise default value.
```

#### `DictionaryObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `DictionaryObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `DictionaryObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `DictionaryObject.hash_value(self) -> bytes`


#### `DictionaryObject.hash_value_data(self) -> bytes`


#### `DictionaryObject.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `DictionaryObject.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```

#### `DictionaryObject.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `DictionaryObject.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `DictionaryObject.raw_get(self, key: Any) -> Any`


#### `DictionaryObject.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'DictionaryObject'`


#### `DictionaryObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'DictionaryObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `DictionaryObject.setdefault(self, key: Any, value: typing.Any | None = None) -> Any` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `DictionaryObject.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `DictionaryObject.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

#### `DictionaryObject.write_to_stream(self, stream: IO[Any]) -> None`

- `xmp_metadata` property: Retrieve XMP (Extensible Metadata Platform) data relevant to this object, if available.

### `pypdf.generic._viewerpref.ViewerPreferences` (class)

Source: `pypdf/generic/_viewerpref.py:53`.

Signature: `ViewerPreferences(value: Any = None) -> 'ViewerPreferences'`

```text
dict() -> new empty dictionary
dict(mapping) -> new dictionary initialized from a mapping object's
    (key, value) pairs
dict(iterable) -> new dictionary initialized as if via:
    d = {}
    for k, v in iterable:
        d[k] = v
dict(**kwargs) -> new dictionary initialized with the name=value pairs
    in the keyword argument list.  For example:  dict(one=1, two=2)
```

Public members:

- `PRINT_SCALING` property: The ``/PrintScaling`` name.

#### `ViewerPreferences.__init__(self, obj: pypdf.generic._data_structures.DictionaryObject | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ViewerPreferences.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `ViewerPreferences.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'DictionaryObject'`

```text
Clone object into pdf_dest.
```

#### `ViewerPreferences.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `ViewerPreferences.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `ViewerPreferences.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `ViewerPreferences.get_inherited(self, key: str, default: Any = None) -> Any`

```text
Returns the value of a key or from the parent if not found.
If not found returns default.

Args:
    key: string identifying the field to return

    default: default value to return

Returns:
    Current key or inherited one, otherwise default value.
```

#### `ViewerPreferences.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `ViewerPreferences.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `ViewerPreferences.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `ViewerPreferences.hash_value(self) -> bytes`


#### `ViewerPreferences.hash_value_data(self) -> bytes`


#### `ViewerPreferences.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `ViewerPreferences.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```

#### `ViewerPreferences.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `ViewerPreferences.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `ViewerPreferences.raw_get(self, key: Any) -> Any`


#### `ViewerPreferences.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'DictionaryObject'`


#### `ViewerPreferences.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'DictionaryObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `ViewerPreferences.setdefault(self, key: Any, value: typing.Any | None = None) -> Any` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `ViewerPreferences.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `ViewerPreferences.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

#### `ViewerPreferences.write_to_stream(self, stream: IO[Any]) -> None`

- `xmp_metadata` property: Retrieve XMP (Extensible Metadata Platform) data relevant to this object, if available.

### `pypdf._page.PageObject` (class)

Source: `pypdf/_page.py:562`.

Signature: `PageObject(pdf: pypdf._protocols.PdfCommonDocProtocol | None = None, indirect_reference: pypdf.generic._base.IndirectObject | None = None) -> None`

```text
PageObject represents a single page within a PDF file.

Typically these objects will be created by accessing the
:attr:`pages<pypdf.PdfReader.pages>` property of the
:class:`PdfReader<pypdf.PdfReader>` class, but it is
also possible to create an empty page with the
:meth:`create_blank_page()<pypdf._page.PageObject.create_blank_page>` static method.

Args:
    pdf: PDF file the page belongs to.
    indirect_reference: Stores the original indirect reference to
        this object in its source PDF
```

Public members:


#### `PageObject.__init__(self, pdf: pypdf._protocols.PdfCommonDocProtocol | None = None, indirect_reference: pypdf.generic._base.IndirectObject | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `PageObject.add_action(self, trigger: pypdf.actions._actions.PageTrigger, action: pypdf.actions._actions.Action) -> None`

```text
Add an action which will launch on the given trigger event of this page.

Args:
    trigger: The action trigger to use.
    action: The action to be done.

Example:
    >>> from pypdf import PdfWriter
    >>> from pypdf.actions import JavaScript, PageTrigger
    >>> writer = PdfWriter()
    >>> page = writer.add_blank_page(595, 842)
    >>> # Display the page number when the page is opened
    >>> page.add_action(PageTrigger("open"), JavaScript("app.alert('This is page ' + this.pageNum);"))
    >>> # Display the page number when the page is closed
    >>> page.add_action(PageTrigger("close"), JavaScript("app.alert('This is page ' + this.pageNum);"))
```

#### `PageObject.add_transformation(self, ctm: pypdf._page.Transformation | tuple[float, float, float, float, float, float], expand: bool = False) -> None`

```text
Apply a transformation matrix to the page.

Args:
    ctm: A 6-element tuple containing the operands of the
        transformation matrix. Alternatively, a
        :py:class:`Transformation<pypdf.Transformation>`
        object can be passed.

See :doc:`/user/cropping-and-transforming`.
```
- `annotations` property
- `artbox` property
- `bleedbox` property

#### `PageObject.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `PageObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'DictionaryObject'`

```text
Clone object into pdf_dest.
```

#### `PageObject.compress_content_streams(self, level: int = -1) -> None`

```text
Compress the size of this page by joining all content streams and
applying a FlateDecode filter.

However, it is possible that this function will perform no action if
content stream compression becomes "automatic".
```

#### `PageObject.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `PageObject.create_blank_page(pdf: pypdf._protocols.PdfCommonDocProtocol | None = None, width: float | decimal.Decimal | None = None, height: float | decimal.Decimal | None = None) -> 'PageObject'`

```text
Return a new blank page.

If ``width`` or ``height`` is ``None``, try to get the page size
from the last page of *pdf*.

Args:
    pdf: PDF file the page is within.
    width: The width of the new page expressed in default user
        space units.
    height: The height of the new page expressed in default user
        space units.

Returns:
    The new blank page

Raises:
    PageSizeNotDefinedError: if ``pdf`` is ``None`` or contains
        no page
```
- `cropbox` property

#### `PageObject.delete_action(self, trigger: pypdf.actions._actions.PageTrigger) -> None`

```text
Delete all actions associated with an open or close trigger event of this page.

Args:
    trigger: An open or close trigger.

Example:
    >>> from pypdf import PdfWriter
    >>> from pypdf.actions import JavaScript, PageTrigger
    >>> writer = PdfWriter()
    >>> page = writer.add_blank_page(595, 842)
    >>> page.add_action(PageTrigger("open"), JavaScript("app.alert('This is page ' + this.pageNum);"))
    >>> page.add_action(PageTrigger("close"), JavaScript("app.alert('This is page ' + this.pageNum);"))
    >>> # Delete all actions triggered by a page open
    >>> page.delete_action(PageTrigger("open"))
    >>> # Delete all actions triggered by a page close
    >>> page.delete_action(PageTrigger("close"))
```

#### `PageObject.extract_text(self, *args: Any, orientations: int | tuple[int, ...] = (0, 90, 180, 270), space_width: float | None = None, visitor_operand_before: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, visitor_operand_after: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, visitor_text: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, extraction_mode: Literal['plain', 'layout'] = 'plain', **kwargs: Any) -> str` (name used in intelkb)

```text
Locate all text drawing commands, in the order they are provided in the
content stream, and extract the text.

This works well for some PDF files, but poorly for others, depending on
the generator used. This will be refined in the future.

Do not rely on the order of text coming out of this function, as it
will change if this function is made more sophisticated.

Arabic and Hebrew are extracted in the correct order.
If required a custom RTL range of characters can be defined;
see function set_custom_rtl.

Additionally you can provide visitor methods to get informed on all
operations and all text objects.
For example in some PDF files this can be useful to parse tables.

Args:
    orientations: list of orientations extract_text will look for
        default = (0, 90, 180, 270)
        note: currently only 0 (up),90 (turned left), 180 (upside down),
        270 (turned right)
        Silently ignored in "layout" mode.
    space_width: override default space width
        Silently ignored in "layout" mode.
    visitor_operand_before: function to be called before processing an operation.
        It has four arguments: operator, operand-arguments,
        current transformation matrix and text matrix.
        Ignored with a warning in "layout" mode.
    visitor_operand_after: function to be called after processing an operation.
        It has four arguments: operator, operand-arguments,
        current transformation matrix and text matrix.
        Ignored with a warning in "layou
... (docstring cut; full text in the package source or upstream/)
```

#### `PageObject.extract_xform_text(self, xform: pypdf.generic._data_structures.EncodedStreamObject, orientations: tuple[int, ...] = (0, 90, 270, 360), space_width: float | None = None, visitor_operand_before: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, visitor_operand_after: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, visitor_text: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any, typing.Any], None] | None = None, *, known_ids: set[int] | None = None, traversal_state: typing.Any | None = None) -> str`

```text
Extract text from an XObject.

Args:
    xform:
    orientations:
    space_width: override default space width
    visitor_operand_before:
    visitor_operand_after:
    visitor_text:
    known_ids:
    traversal_state:

Returns:
    The extracted text
```

#### `PageObject.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `PageObject.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `PageObject.get_contents(self) -> pypdf.generic._data_structures.ContentStream | None`

```text
Access the page contents.

Returns:
    The ``/Contents`` object, or ``None`` if it does not exist.
    ``/Contents`` is optional, as described in §7.7.3.3 of the PDF Reference.
```

#### `PageObject.get_inherited(self, key: str, default: Any = None) -> Any`

```text
Returns the value of a key or from the parent if not found.
If not found returns default.

Args:
    key: string identifying the field to return

    default: default value to return

Returns:
    Current key or inherited one, otherwise default value.
```

#### `PageObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `PageObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Note: this function is overloaded to return the same results
as a DictionaryObject.

Returns:
    Hash considering type and value.
```

#### `PageObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `PageObject.hash_value(self) -> bytes`


#### `PageObject.hash_value_data(self) -> bytes`

- `images` property (name used in intelkb): Read-only property emulating a list of images on a page.
- `inline_images` property: Return only inline images from the page.

#### `PageObject.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `PageObject.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```
- `mediabox` property

#### `PageObject.merge_page(self, page2: 'PageObject', expand: bool = False, over: bool = True) -> None`

```text
Merge the content streams of two pages into one.

Resource references (e.g. fonts) are maintained from both pages.
The mediabox, cropbox, etc of this page are not altered.
The parameter page's content stream will
be added to the end of this page's content stream,
meaning that it will be drawn after, or "on top" of this page.

Args:
    page2: The page to be merged into this one. Should be
        an instance of :class:`PageObject<PageObject>`.
    over: set the page2 content over page1 if True (default) else under
    expand: If True, the current page dimensions will be
        expanded to accommodate the dimensions of the page to be merged.
```

#### `PageObject.merge_rotated_page(self, page2: 'PageObject', rotation: float, over: bool = True, expand: bool = False) -> None`

```text
Similar to :meth:`~pypdf._page.PageObject.merge_page`, but the stream to be merged
is rotated by applying a transformation matrix.

Args:
  page2: The page to be merged into this one.
  rotation: The angle of the rotation, in degrees
  over: set the page2 content over page1 if True (default) else under
  expand: Whether the page should be expanded to fit the
    dimensions of the page to be merged.
```

#### `PageObject.merge_scaled_page(self, page2: 'PageObject', scale: float, over: bool = True, expand: bool = False) -> None`

```text
Similar to :meth:`~pypdf._page.PageObject.merge_page`, but the stream to be merged
is scaled by applying a transformation matrix.

Args:
  page2: The page to be merged into this one.
  scale: The scaling factor
  over: set the page2 content over page1 if True (default) else under
  expand: Whether the page should be expanded to fit the
    dimensions of the page to be merged.
```

#### `PageObject.merge_transformed_page(self, page2: 'PageObject', ctm: tuple[float, float, float, float, float, float] | pypdf._page.Transformation, over: bool = True, expand: bool = False) -> None`

```text
Similar to :meth:`~pypdf._page.PageObject.merge_page`, but a transformation
matrix is applied to the merged stream.

Args:
  page2: The page to be merged into this one.
  ctm: a 6-element tuple containing the operands of the
         transformation matrix
  over: set the page2 content over page1 if True (default) else under
  expand: Whether the page should be expanded to fit the dimensions
    of the page to be merged.
```

#### `PageObject.merge_translated_page(self, page2: 'PageObject', tx: float, ty: float, over: bool = True, expand: bool = False) -> None`

```text
Similar to :meth:`~pypdf._page.PageObject.merge_page`, but the stream to be
merged is translated by applying a transformation matrix.

Args:
  page2: the page to be merged into this one.
  tx: The translation on X axis
  ty: The translation on Y axis
  over: set the page2 content over page1 if True (default) else under
  expand: Whether the page should be expanded to fit the
    dimensions of the page to be merged.
```
- `page_number` property: Read-only property which returns the page number within the PDF file.

#### `PageObject.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `PageObject.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `PageObject.raw_get(self, key: Any) -> Any`


#### `PageObject.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'DictionaryObject'`


#### `PageObject.replace_contents(self, content: pypdf.generic._data_structures.ContentStream | pypdf.generic._data_structures.EncodedStreamObject | pypdf.generic._data_structures.ArrayObject | None) -> None`

```text
Replace the page contents with the new content and nullify old objects
Args:
    content: new content; if None delete the content field.
```

#### `PageObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'DictionaryObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `PageObject.rotate(self, angle: int) -> 'PageObject'`

```text
Rotate a page clockwise by increments of 90 degrees.

Args:
    angle: Angle to rotate the page. Must be an increment of 90 deg.

Returns:
    The rotated PageObject
```
- `rotation` property: The visual rotation of the page.

#### `PageObject.scale(self, sx: float, sy: float) -> None`

```text
Scale a page by the given factors by applying a transformation matrix
to its content and updating the page size.

This updates the various page boundaries (bleedbox, trimbox, etc.)
and the contents of the page.

Args:
    sx: The scaling factor on horizontal axis.
    sy: The scaling factor on vertical axis.
```

#### `PageObject.scale_by(self, factor: float) -> None`

```text
Scale a page by the given factor by applying a transformation matrix to
its content and updating the page size.

Args:
    factor: The scaling factor (for both X and Y axis).
```

#### `PageObject.scale_to(self, width: float, height: float) -> None`

```text
Scale a page to the specified dimensions by applying a transformation
matrix to its content and updating the page size.

Args:
    width: The new width.
    height: The new height.
```

#### `PageObject.setdefault(self, key: Any, value: typing.Any | None = None) -> Any` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `PageObject.transfer_rotation_to_content(self) -> None`

```text
Apply the rotation of the page to the content and the media/crop/...
boxes.

It is recommended to apply this function before page merging.
```
- `trimbox` property

#### `PageObject.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```
- `user_unit` property: A read-only positive number giving the size of user space units.

#### `PageObject.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

#### `PageObject.write_to_stream(self, stream: IO[Any]) -> None`

- `xmp_metadata` property: Retrieve XMP (Extensible Metadata Platform) data relevant to this object, if available.

### `pypdf.generic._files.EmbeddedFile` (class)

Source: `pypdf/generic/_files.py:33`.

Signature: `EmbeddedFile(name: 'str', pdf_object: 'DictionaryObject', parent: 'ArrayObject | None' = None) -> 'None'`

```text
Container holding the information on an embedded file.

Attributes are evaluated lazily if possible.

Further information on embedded files can be found in section 7.11 of the PDF 2.0 specification.
```

Public members:


#### `EmbeddedFile.__init__(self, name: 'str', pdf_object: 'DictionaryObject', parent: 'ArrayObject | None' = None) -> 'None'` (name used in intelkb)

```text
Args:
    name: The (primary) name as provided in the name tree.
    pdf_object: The corresponding PDF object to allow retrieving further data.
    parent: The parent list.
```
- `alternative_name` property: Retrieve the alternative name (as per the file specification dictionary).
- `associated_file_relationship` property: Retrieve the relationship of the referring document to this embedded file.
- `checksum` property: Retrieve the MD5 checksum of the (uncompressed) file.
- `content` property (name used in intelkb): Retrieve the actual file content.
- `creation_date` property: Retrieve the file creation datetime.

#### `EmbeddedFile.delete(self) -> 'None'` (name used in intelkb)

```text
Delete the file from the document.
```
- `description` property: Retrieve the description.
- `modification_date` property: Retrieve the datetime of the last file modification.
- `name` property (name used in intelkb): The (primary) name of the embedded file as provided in the name tree.
- `size` property (name used in intelkb): Retrieve the size of the uncompressed file in bytes.
- `subtype` property: Retrieve the subtype. This is a MIME media type, prefixed by a slash.

### `pypdf.generic._base.IndirectObject` (class)

Source: `pypdf/generic/_base.py:310`.

Signature: `IndirectObject(idnum: int, generation: int, pdf: Any) -> None`

Public members:


#### `IndirectObject.__init__(self, idnum: int, generation: int, pdf: Any) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `IndirectObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'IndirectObject'`

```text
Clone object into pdf_dest.
```

#### `IndirectObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `IndirectObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `IndirectObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `IndirectObject.hash_value(self) -> bytes`


#### `IndirectObject.hash_value_data(self) -> bytes`

- `indirect_reference` property

#### `IndirectObject.read_from_stream(stream: IO[Any], pdf: Any) -> 'IndirectObject'`


#### `IndirectObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'PdfObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `IndirectObject.write_to_stream(self, stream: IO[Any]) -> None`


### `pypdf.generic._data_structures.TreeObject` (class)

Source: `pypdf/generic/_data_structures.py:881`.

Signature: `TreeObject(dct: pypdf.generic._data_structures.DictionaryObject | None = None) -> None`

```text
dict() -> new empty dictionary
dict(mapping) -> new dictionary initialized from a mapping object's
    (key, value) pairs
dict(iterable) -> new dictionary initialized as if via:
    d = {}
    for k, v in iterable:
        d[k] = v
dict(**kwargs) -> new dictionary initialized with the name=value pairs
    in the keyword argument list.  For example:  dict(one=1, two=2)
```

Public members:


#### `TreeObject.__init__(self, dct: pypdf.generic._data_structures.DictionaryObject | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `TreeObject.add_child(self, child: Any, pdf: pypdf._protocols.PdfWriterProtocol) -> None`


#### `TreeObject.children(self) -> collections.abc.Iterable[typing.Any]` (name used in intelkb)


#### `TreeObject.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `TreeObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'DictionaryObject'`

```text
Clone object into pdf_dest.
```

#### `TreeObject.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `TreeObject.empty_tree(self) -> None`


#### `TreeObject.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `TreeObject.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `TreeObject.get_inherited(self, key: str, default: Any = None) -> Any`

```text
Returns the value of a key or from the parent if not found.
If not found returns default.

Args:
    key: string identifying the field to return

    default: default value to return

Returns:
    Current key or inherited one, otherwise default value.
```

#### `TreeObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `TreeObject.has_children(self) -> bool`


#### `TreeObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `TreeObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `TreeObject.hash_value(self) -> bytes`


#### `TreeObject.hash_value_data(self) -> bytes`


#### `TreeObject.inc_parent_counter_default(self, parent: Union[pypdf.generic._base.IndirectObject, ForwardRef('TreeObject'), NoneType], n: int) -> None`


#### `TreeObject.inc_parent_counter_outline(self, parent: Union[pypdf.generic._base.IndirectObject, ForwardRef('TreeObject'), NoneType], n: int) -> None`


#### `TreeObject.insert_child(self, child: Any, before: pypdf.generic._base.IndirectObject | None, pdf: pypdf._protocols.PdfWriterProtocol, inc_parent_counter: collections.abc.Callable[..., typing.Any] | None = None) -> pypdf.generic._base.IndirectObject`


#### `TreeObject.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `TreeObject.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```

#### `TreeObject.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `TreeObject.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `TreeObject.raw_get(self, key: Any) -> Any`


#### `TreeObject.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'DictionaryObject'`


#### `TreeObject.remove_child(self, child: Any) -> None`


#### `TreeObject.remove_from_tree(self) -> None`

```text
Remove the object from the tree it is in.
```

#### `TreeObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'DictionaryObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `TreeObject.setdefault(self, key: Any, value: typing.Any | None = None) -> Any` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `TreeObject.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `TreeObject.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

#### `TreeObject.write_to_stream(self, stream: IO[Any]) -> None`

- `xmp_metadata` property: Retrieve XMP (Extensible Metadata Platform) data relevant to this object, if available.

### `pypdf.generic._data_structures.ArrayObject` (class)

Source: `pypdf/generic/_data_structures.py:160`.

Signature: `ArrayObject(iterable=(), /)`

```text
Built-in mutable sequence.

If no argument is given, the constructor creates a new empty list.
The argument must be an iterable if specified.
```

Public members:


#### `ArrayObject.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ArrayObject.append(self, object, /)` (name used in intelkb)

```text
Append object to the end of the list.
```

#### `ArrayObject.clear(self, /)` (name used in intelkb)

```text
Remove all items from list.
```

#### `ArrayObject.clone(self, pdf_dest: pypdf._protocols.PdfWriterProtocol, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'ArrayObject'`

```text
Clone object into pdf_dest.
```

#### `ArrayObject.copy(self, /)`

```text
Return a shallow copy of the list.
```

#### `ArrayObject.count(self, value, /)` (name used in intelkb)

```text
Return number of occurrences of value.
```

#### `ArrayObject.extend(self, iterable, /)` (name used in intelkb)

```text
Extend list by appending elements from the iterable.
```

#### `ArrayObject.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `ArrayObject.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `ArrayObject.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `ArrayObject.hash_value(self) -> bytes`


#### `ArrayObject.hash_value_data(self) -> bytes`


#### `ArrayObject.index(self, value, start=0, stop=9223372036854775807, /)` (name used in intelkb)

```text
Return first index of value.

Raises ValueError if the value is not present.
```

#### `ArrayObject.insert(self, index, object, /)` (name used in intelkb)

```text
Insert object before index.
```

#### `ArrayObject.items(self) -> collections.abc.Iterable[typing.Any]` (name used in intelkb)

```text
Emulate DictionaryObject.items for a list (index, object).
```

#### `ArrayObject.pop(self, index=-1, /)` (name used in intelkb)

```text
Remove and return item at index (default last).

Raises IndexError if list is empty or index is out of range.
```

#### `ArrayObject.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'ArrayObject'`


#### `ArrayObject.remove(self, value, /)` (name used in intelkb)

```text
Remove first occurrence of value.

Raises ValueError if the value is not present.
```

#### `ArrayObject.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'ArrayObject'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `ArrayObject.reverse(self, /)`

```text
Reverse *IN PLACE*.
```

#### `ArrayObject.sort(self, /, *, key=None, reverse=False)` (name used in intelkb)

```text
Sort the list in ascending order and return None.

The sort is in-place (i.e. the list itself is modified) and stable (i.e. the
order of two equal elements is maintained).

If a key function is given, apply it once to each list item and sort them,
ascending or descending, according to their function values.

The reverse flag can be set to sort in descending order.
```

#### `ArrayObject.write_to_stream(self, stream: IO[Any]) -> None`


### `pypdf.generic._data_structures.ContentStream` (class)

Source: `pypdf/generic/_data_structures.py:1484`.

Signature: `ContentStream(stream: Any, pdf: Any, forced_encoding: str | list[str] | dict[int, str] | None = None) -> None`

```text
In order to be fast, this data structure can contain either:

* raw data in ._data
* parsed stream operations in ._operations.

At any time, ContentStream object can either have both of those fields defined,
or one field defined and the other set to None.

These fields are "rebuilt" lazily, when accessed:

* when .get_data() is called, if ._data is None, it is rebuilt from ._operations.
* when .operations is called, if ._operations is None, it is rebuilt from ._data.

Conversely, these fields can be invalidated:

* when .set_data() is called, ._operations is set to None.
* when .operations is set, ._data is set to None.
```

Public members:


#### `ContentStream.__init__(self, stream: Any, pdf: Any, forced_encoding: str | list[str] | dict[int, str] | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ContentStream.clear(...)` (name used in intelkb)

```text
D.clear() -> None.  Remove all items from D.
```

#### `ContentStream.clone(self, pdf_dest: Any, force_duplicate: bool = False, ignore_fields: collections.abc.Sequence[str | int] | None = ()) -> 'ContentStream'`

```text
Clone object into pdf_dest.

Args:
    pdf_dest:
    force_duplicate:
    ignore_fields:

Returns:
    The cloned ContentStream
```

#### `ContentStream.copy(...)`

```text
D.copy() -> a shallow copy of D
```

#### `ContentStream.decode_as_image(self, pillow_parameters: dict[str, typing.Any] | None = None) -> Any`

```text
Try to decode the stream object as an image

Args:
    pillow_parameters: parameters provided to Pillow Image.save() method,
        cf. <https://pillow.readthedocs.io/en/stable/reference/Image.html#PIL.Image.Image.save>

Returns:
    a PIL image if proper decoding has been found
Raises:
    Exception: Errors during decoding will be reported.
        It is recommended to catch exceptions to prevent
        stops in your program.
```

#### `ContentStream.flate_encode(self, level: int = -1) -> 'EncodedStreamObject'`


#### `ContentStream.fromkeys(iterable, value=None, /)` (name used in intelkb)

```text
Create a new dictionary with keys from iterable and values set to value.
```

#### `ContentStream.get(self, key, default=None, /)` (name used in intelkb)

```text
Return the value for key if key is in the dictionary, else default.
```

#### `ContentStream.get_data(self) -> bytes`


#### `ContentStream.get_inherited(self, key: str, default: Any = None) -> Any`

```text
Returns the value of a key or from the parent if not found.
If not found returns default.

Args:
    key: string identifying the field to return

    default: default value to return

Returns:
    Current key or inherited one, otherwise default value.
```

#### `ContentStream.get_object(self) -> Optional[ForwardRef('PdfObject')]`

```text
Resolve indirect references.
```

#### `ContentStream.hash_bin(self) -> int`

```text
Used to detect modified object.

Returns:
    Hash considering type and value.
```

#### `ContentStream.hash_func(string=b'', *, usedforsecurity=True)`

```text
Returns a sha1 hash object; optionally initialized with a string
```

#### `ContentStream.hash_value(self) -> bytes`


#### `ContentStream.hash_value_data(self) -> bytes`


#### `ContentStream.initialize_from_dictionary(data: dict[str, typing.Any]) -> Union[ForwardRef('EncodedStreamObject'), ForwardRef('DecodedStreamObject')]`


#### `ContentStream.isolate_graphics_state(self) -> None`


#### `ContentStream.items(...)` (name used in intelkb)

```text
D.items() -> a set-like object providing a view on D's items
```

#### `ContentStream.keys(...)` (name used in intelkb)

```text
D.keys() -> a set-like object providing a view on D's keys
```
- `operations` property

#### `ContentStream.pop(key, default=<unrepresentable>, /)` (name used in intelkb)

```text
D.pop(k[,d]) -> v, remove specified key and return the corresponding value.

If the key is not found, return the default if given; otherwise,
raise a KeyError.
```

#### `ContentStream.popitem(self, /)`

```text
Remove and return a (key, value) pair as a 2-tuple.

Pairs are returned in LIFO (last-in, first-out) order.
Raises KeyError if the dict is empty.
```

#### `ContentStream.raw_get(self, key: Any) -> Any`


#### `ContentStream.read_from_stream(stream: IO[Any], pdf: pypdf._protocols.PdfReaderProtocol | None, forced_encoding: str | list[str] | dict[int, str] | None = None, *, parsing_budget: pypdf.generic._utils.StreamParsingBudget | None = None) -> 'DictionaryObject'`


#### `ContentStream.replicate(self, pdf_dest: pypdf._protocols.PdfWriterProtocol) -> 'ContentStream'`

```text
Clone object into pdf_dest (PdfWriterProtocol which is an interface for PdfWriter)
without ensuring links. This is used in clone_document_from_root with incremental = True.

Args:
  pdf_dest: Target to clone to.

Returns:
  The cloned PdfObject
```

#### `ContentStream.set_data(self, data: bytes) -> None`


#### `ContentStream.setdefault(self, key: Any, value: typing.Any | None = None) -> Any` (name used in intelkb)

```text
Insert key with a value of default if key is not in the dictionary.

Return the value for key if key is in the dictionary, else default.
```

#### `ContentStream.update(...)` (name used in intelkb)

```text
D.update([E, ]**F) -> None.  Update D from mapping/iterable E and F.
If E is present and has a .keys() method, then does:  for k in E.keys(): D[k] = E[k]
If E is present and lacks a .keys() method, then does:  for k, v in E: D[k] = v
In either case, this is followed by: for k in F:  D[k] = F[k]
```

#### `ContentStream.values(...)` (name used in intelkb)

```text
D.values() -> an object providing a view on D's values
```

#### `ContentStream.write_to_stream(self, stream: IO[Any], encryption_key: str | bytes | None = None) -> None`

```text
Write the content stream to the stream.

Args:
    stream: The stream to write to.
    encryption_key: Ignored. The writer encrypts the objects before it
        writes them.

.. deprecated:: 7.2.0
    The ``encryption_key`` parameter is deprecated and will be removed
    in pypdf 8.0.0. It has no effect.
```
- `xmp_metadata` property: Retrieve XMP (Extensible Metadata Platform) data relevant to this object, if available.


## Modules intelkb imports from: public names

### `pypdf`

```text
pypdf is a free and open-source pure-python PDF library capable of splitting,
merging, cropping, and transforming the pages of PDF files. It can also add
custom data, viewing options, and passwords to PDF files. pypdf can retrieve
text and metadata from PDFs as well.

You can read the full docs at https://pypdf.readthedocs.io/.
```

- `Configuration` (class): Configuration used while processing PDF files.
- `DocumentInformation` (class): A class representing the basic document metadata provided in a PDF File. This class is accessible through :py:class:`PdfReader.metadata<pypdf.PdfReader.metadata>`.
- `ImageType` (class): Support for integer-based Flags
- `ObjectDeletionFlag` (class): Support for integer-based Flags
- `PageObject` (class): PageObject represents a single page within a PDF file.
- `PageRange` (class): A slice-like representation of a range of page indices.
- `PaperSize` (class): (width, height) of the paper in portrait mode in pixels at 72 ppi.
- `PasswordType` (class): Enum where members are also (and must be) ints
- `PdfReader` (class): Initialize a PdfReader object.
- `PdfWriter` (class): Write a PDF file out, given pages produced by another class or through cloning a PDF file during initialization.
- `Transformation` (class): Represent a 2D transformation.
- `apply_configuration(configuration: pypdf._configuration.Configuration | None = None, **overwrites: Any) -> collections.abc.Iterator[pypdf._configuration.Configuration]` (function): Temporarily overwrite the configuration.
- `get_configuration() -> pypdf._configuration.Configuration` (function): Get the current configuration.
- `mult(m: list[float], n: list[float] | collections.abc.Mapping[typing.Union[int, typing.Literal['is_text', 'is_render']], float | bool]) -> list[float]` (function)
- `overwrite_configuration(configuration: pypdf._configuration.Configuration | None = None, **overwrites: Any) -> pypdf._configuration.Configuration` (function): Overwrite the configuration for the current execution context.
- `parse_filename_page_ranges(args: list[str | pypdf.pagerange.PageRange | None]) -> list[tuple[str, pypdf.pagerange.PageRange]]` (function): Given a list of filenames and page ranges, return a list of (filename, page_range) pairs.

### `pypdf._text_extraction`

```text
Code related to text extraction.

Some parts are still in _page.py. In doubt, they will stay there.
```

- `CUSTOM_RTL_MAX` (str)
- `CUSTOM_RTL_MIN` (str)
- `CUSTOM_RTL_SPECIAL_CHARS` (str)
- `ContentStream` (class): In order to be fast, this data structure can contain either:
- `DictionaryObject` (class): dict() -> new empty dictionary dict(mapping) -> new dictionary initialized from a mapping object's     (key, value) pairs dict(iterable) -> new dictionary initialized as if via:     d = {}     for k, 
- `Font` (class): A font object for use during text extraction and for producing text appearance streams.
- `LAYOUT_NEW_BT_GROUP_SPACE_WIDTHS` (int)
- `Literal(*args, **kwds)` (function): Special typing form to define literal types (a.k.a. value types).
- `OrientationNotFoundError` (class): Common base class for all non-exit exceptions.
- `RTL_CHARACTER_PATTERN` (Pattern)
- `RTL_CHARACTER_RANGES` (tuple)
- `TextStringObject` (class): A string object that has been decoded into a real unicode string.
- `UNICODE_LOWER_LIMIT` (int)
- `UNICODE_UPPER_LIMIT` (int)
- `crlf_space_check(text: str, cmtm_prev: tuple[list[float], list[float]], cmtm_matrix: tuple[list[float], list[float]], memo_cmtm: tuple[list[float], list[float]], font_resource: pypdf.generic._data_structures.DictionaryObject | None, orientations: tuple[int, ...], output: str, font_size: float, visitor_text: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any, typing.Any], None] | None, str_widths: float, spacewidth: float, str_height: float, line_span: tuple[int, float, float] | None) -> tuple[str, str, list[float], list[float], tuple[int, float, float] | None]` (function)
- `get_display_str(text: str, cm_matrix: list[float], tm_matrix: list[float], font_resource: pypdf.generic._data_structures.DictionaryObject | None, font: pypdf.generic._font.Font, text_operands: str, font_size: float, rtl_dir: bool, visitor_text: collections.abc.Callable[[typing.Any, typing.Any, typing.Any, typing.Any, typing.Any], None] | None) -> tuple[str, bool, str]` (function): Add the characters of ``text_operands`` to ``text`` in display order.
- `get_text_operands(operands: list[str | pypdf.generic._base.TextStringObject], cm_matrix: list[float], tm_matrix: list[float], font: pypdf.generic._font.Font, orientations: tuple[int, ...]) -> tuple[str, bool, float, int, int]` (function)
- `is_char_neutral(char: str, custom_special_characters: str = '') -> bool` (function): Check if a character is part of neutral character ranges
- `is_char_rtl(char: str, custom_rtl_min: str = '', custom_rtl_max: str = '') -> bool` (function): Check if a character is part of RTL character ranges
- `mult(m: list[float], n: list[float] | collections.abc.Mapping[typing.Union[int, typing.Literal['is_text', 'is_render']], float | bool]) -> list[float]` (function)
- `orient(m: list[float]) -> int` (function)
- `set_custom_rtl(_min: str | int | None = '', _max: str | int | None = '', specials: str | list[int] | None = None) -> tuple[str, str, str]` (function): Change the Right-To-Left and special characters custom parameters.

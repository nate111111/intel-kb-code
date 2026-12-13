# python-docx 1.2.0: API reference for intelkb

- Package: `python-docx` version **1.2.0** (installed in the build venv; the bundle locks the same version)
- Import as: `docx`
- Licence: MIT
- Summary: Create, read, and update Microsoft Word .docx files.
- Changelog: https://github.com/python-openxml/python-docx/blob/master/HISTORY.rst
- Documentation: https://python-docx.readthedocs.org/en/latest/
- Homepage: https://github.com/python-openxml/python-docx
- Repository: https://github.com/python-openxml/python-docx

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/python-docx/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `docx` | intelkb/docx_export.py:307, intelkb/docx_export.py:363 |
| `docx.Document` | intelkb/docx_export.py:312, intelkb/docx_export.py:399, intelkb/hidden.py:37, intelkb/parsers.py:139 |
| `docx.enum.style.WD_STYLE_TYPE` | intelkb/docx_export.py:177 |
| `docx.enum.style.WD_STYLE_TYPE.CHARACTER` | intelkb/docx_export.py:188 |
| `docx.enum.style.WD_STYLE_TYPE.PARAGRAPH` | intelkb/docx_export.py:183 |
| `docx.opc.constants.CONTENT_TYPE` | intelkb/docx_export.py:143 |
| `docx.opc.constants.CONTENT_TYPE.WML_ENDNOTES` | intelkb/docx_export.py:160 |
| `docx.opc.constants.CONTENT_TYPE.WML_FOOTNOTES` | intelkb/docx_export.py:160 |
| `docx.opc.constants.RELATIONSHIP_TYPE` | intelkb/docx_export.py:130, intelkb/docx_export.py:225 |
| `docx.opc.constants.RELATIONSHIP_TYPE.ENDNOTES` | intelkb/docx_export.py:135 |
| `docx.opc.constants.RELATIONSHIP_TYPE.FOOTNOTES` | intelkb/docx_export.py:135 |
| `docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK` | intelkb/docx_export.py:226 |
| `docx.opc.packuri.PackURI` | intelkb/docx_export.py:144 |
| `docx.opc.part.Part` | intelkb/docx_export.py:145 |
| `docx.oxml.ns.qn` | intelkb/hidden.py:38 |
| `docx.shared.Pt` | intelkb/docx_export.py:178 |

## Names intelkb uses

### `docx.Document` (function)

Defined as `docx.api.Document` in `docx/api.py:19`.

Signature: `Document(docx: 'str | IO[bytes] | None' = None) -> 'DocumentObject'`

```text
Return a |Document| object loaded from `docx`, where `docx` can be either a path
to a ``.docx`` file (a string) or a file-like object.

If `docx` is missing or ``None``, the built-in default document "template" is
loaded.
```

### `docx.enum.style.WD_STYLE_TYPE` (class)

Source: `docx/enum/style.py:426`.

Signature: `WD_STYLE_TYPE(*values)`

```text
Specifies one of the four style types: paragraph, character, list, or table.

Example::

    from docx import Document
    from docx.enum.style import WD_STYLE_TYPE

    styles = Document().styles
    assert styles[0].type == WD_STYLE_TYPE.PARAGRAPH

MS API name: `WdStyleType`

http://msdn.microsoft.com/en-us/library/office/ff196870.aspx
```

Public members:

- `CHARACTER` = WD_STYLE_TYPE (used by intelkb)
- `LIST` = WD_STYLE_TYPE
- `PARAGRAPH` = WD_STYLE_TYPE (used by intelkb)
- `TABLE` = WD_STYLE_TYPE

#### `WD_STYLE_TYPE.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `WD_STYLE_TYPE.as_integer_ratio(self, /)`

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

#### `WD_STYLE_TYPE.bit_count(self, /)`

```text
Number of ones in the binary representation of the absolute value of self.

Also known as the population count.

>>> bin(13)
'0b1101'
>>> (13).bit_count()
3
```

#### `WD_STYLE_TYPE.bit_length(self, /)`

```text
Number of bits necessary to represent self in binary.

>>> bin(37)
'0b100101'
>>> (37).bit_length()
6
```

#### `WD_STYLE_TYPE.conjugate(...)`

```text
Returns self, the complex conjugate of any int.
```
- `denominator` = getset_descriptor

#### `WD_STYLE_TYPE.from_bytes(bytes, byteorder='big', *, signed=False)`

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

#### `WD_STYLE_TYPE.is_integer(self, /)` (name used in intelkb)

```text
Returns True. Exists for duck type compatibility with float.is_integer.
```
- `numerator` = getset_descriptor
- `real` = getset_descriptor

#### `WD_STYLE_TYPE.to_bytes(self, /, length=1, byteorder='big', *, signed=False)`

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

### `docx.enum.style.WD_STYLE_TYPE.CHARACTER` (WD_STYLE_TYPE)


```text
Character style.
```

### `docx.enum.style.WD_STYLE_TYPE.PARAGRAPH` (WD_STYLE_TYPE)


```text
Paragraph style.
```

### `docx.opc.constants.CONTENT_TYPE` (class)

Source: `docx/opc/constants.py:7`.

Signature: `CONTENT_TYPE()`

```text
Content type URIs (like MIME-types) that specify a part's format.
```

Public members:

- `BMP` = str
- `DML_CHART` = str
- `DML_CHARTSHAPES` = str
- `DML_DIAGRAM_COLORS` = str
- `DML_DIAGRAM_DATA` = str
- `DML_DIAGRAM_LAYOUT` = str
- `DML_DIAGRAM_STYLE` = str
- `GIF` = str
- `JPEG` = str
- `MS_PHOTO` = str
- `OFC_CUSTOM_PROPERTIES` = str
- `OFC_CUSTOM_XML_PROPERTIES` = str
- `OFC_DRAWING` = str
- `OFC_EXTENDED_PROPERTIES` = str
- `OFC_OLE_OBJECT` = str
- `OFC_PACKAGE` = str
- `OFC_THEME` = str
- `OFC_THEME_OVERRIDE` = str
- `OFC_VML_DRAWING` = str
- `OPC_CORE_PROPERTIES` = str
- `OPC_DIGITAL_SIGNATURE_CERTIFICATE` = str
- `OPC_DIGITAL_SIGNATURE_ORIGIN` = str
- `OPC_DIGITAL_SIGNATURE_XMLSIGNATURE` = str
- `OPC_RELATIONSHIPS` = str
- `PML_COMMENTS` = str
- `PML_COMMENT_AUTHORS` = str
- `PML_HANDOUT_MASTER` = str
- `PML_NOTES_MASTER` = str
- `PML_NOTES_SLIDE` = str
- `PML_PRESENTATION_MAIN` = str
- `PML_PRES_PROPS` = str
- `PML_PRINTER_SETTINGS` = str
- `PML_SLIDE` = str
- `PML_SLIDESHOW_MAIN` = str
- `PML_SLIDE_LAYOUT` = str
- `PML_SLIDE_MASTER` = str
- `PML_SLIDE_UPDATE_INFO` = str
- `PML_TABLE_STYLES` = str
- `PML_TAGS` = str
- `PML_TEMPLATE_MAIN` = str
- `PML_VIEW_PROPS` = str
- `PNG` = str
- `SML_CALC_CHAIN` = str
- `SML_CHARTSHEET` = str
- `SML_COMMENTS` = str
- `SML_CONNECTIONS` = str
- `SML_CUSTOM_PROPERTY` = str
- `SML_DIALOGSHEET` = str
- `SML_EXTERNAL_LINK` = str
- `SML_PIVOT_CACHE_DEFINITION` = str
- `SML_PIVOT_CACHE_RECORDS` = str
- `SML_PIVOT_TABLE` = str
- `SML_PRINTER_SETTINGS` = str
- `SML_QUERY_TABLE` = str
- `SML_REVISION_HEADERS` = str
- `SML_REVISION_LOG` = str
- `SML_SHARED_STRINGS` = str
- `SML_SHEET` = str
- `SML_SHEET_MAIN` = str
- `SML_SHEET_METADATA` = str
- `SML_STYLES` = str
- `SML_TABLE` = str
- `SML_TABLE_SINGLE_CELLS` = str
- `SML_TEMPLATE_MAIN` = str
- `SML_USER_NAMES` = str
- `SML_VOLATILE_DEPENDENCIES` = str
- `SML_WORKSHEET` = str
- `TIFF` = str
- `WML_COMMENTS` = str
- `WML_DOCUMENT` = str
- `WML_DOCUMENT_GLOSSARY` = str
- `WML_DOCUMENT_MAIN` = str
- `WML_ENDNOTES` = str (used by intelkb)
- `WML_FONT_TABLE` = str
- `WML_FOOTER` = str
- `WML_FOOTNOTES` = str (used by intelkb)
- `WML_HEADER` = str
- `WML_NUMBERING` = str
- `WML_PRINTER_SETTINGS` = str
- `WML_SETTINGS` = str
- ... 8 more public members (see the source)

### `docx.opc.constants.CONTENT_TYPE.WML_ENDNOTES` (str)


```text
str(object='') -> str
str(bytes_or_buffer[, encoding[, errors]]) -> str

Create a new string object from the given object. If encoding or
errors is specified, then the object must expose a data buffer
that will be decoded using the given encoding and error handler.
Otherwise, returns the result of object.__str__() (if defined)
or repr(object).
encoding defaults to sys.getdefaultencoding().
errors defaults to 'strict'.
```

### `docx.opc.constants.CONTENT_TYPE.WML_FOOTNOTES` (str)


```text
str(object='') -> str
str(bytes_or_buffer[, encoding[, errors]]) -> str

Create a new string object from the given object. If encoding or
errors is specified, then the object must expose a data buffer
that will be decoded using the given encoding and error handler.
Otherwise, returns the result of object.__str__() (if defined)
or repr(object).
encoding defaults to sys.getdefaultencoding().
errors defaults to 'strict'.
```

### `docx.opc.constants.RELATIONSHIP_TYPE` (class)

Source: `docx/opc/constants.py:178`.

Signature: `RELATIONSHIP_TYPE()`

Public members:

- `AUDIO` = str
- `A_F_CHUNK` = str
- `CALC_CHAIN` = str
- `CERTIFICATE` = str
- `CHART` = str
- `CHARTSHEET` = str
- `CHART_USER_SHAPES` = str
- `COMMENTS` = str
- `COMMENT_AUTHORS` = str
- `CONNECTIONS` = str
- `CONTROL` = str
- `CORE_PROPERTIES` = str
- `CUSTOM_PROPERTIES` = str
- `CUSTOM_PROPERTY` = str
- `CUSTOM_XML` = str
- `CUSTOM_XML_PROPS` = str
- `DIAGRAM_COLORS` = str
- `DIAGRAM_DATA` = str
- `DIAGRAM_LAYOUT` = str
- `DIAGRAM_QUICK_STYLE` = str
- `DIALOGSHEET` = str
- `DRAWING` = str
- `ENDNOTES` = str (used by intelkb)
- `EXTENDED_PROPERTIES` = str
- `EXTERNAL_LINK` = str
- `FONT` = str
- `FONT_TABLE` = str
- `FOOTER` = str
- `FOOTNOTES` = str (used by intelkb)
- `GLOSSARY_DOCUMENT` = str
- `HANDOUT_MASTER` = str
- `HEADER` = str
- `HYPERLINK` = str (used by intelkb)
- `IMAGE` = str
- `NOTES_MASTER` = str
- `NOTES_SLIDE` = str
- `NUMBERING` = str
- `OFFICE_DOCUMENT` = str
- `OLE_OBJECT` = str
- `ORIGIN` = str
- `PACKAGE` = str
- `PIVOT_CACHE_DEFINITION` = str
- `PIVOT_CACHE_RECORDS` = str
- `PIVOT_TABLE` = str
- `PRES_PROPS` = str
- `PRINTER_SETTINGS` = str
- `QUERY_TABLE` = str
- `REVISION_HEADERS` = str
- `REVISION_LOG` = str
- `SETTINGS` = str
- `SHARED_STRINGS` = str
- `SHEET_METADATA` = str
- `SIGNATURE` = str
- `SLIDE` = str
- `SLIDE_LAYOUT` = str
- `SLIDE_MASTER` = str
- `SLIDE_UPDATE_INFO` = str
- `STYLES` = str
- `TABLE` = str
- `TABLE_SINGLE_CELLS` = str
- `TABLE_STYLES` = str
- `TAGS` = str
- `THEME` = str
- `THEME_OVERRIDE` = str
- `THUMBNAIL` = str
- `USERNAMES` = str
- `VIDEO` = str
- `VIEW_PROPS` = str
- `VML_DRAWING` = str
- `VOLATILE_DEPENDENCIES` = str
- `WEB_SETTINGS` = str
- `WORKSHEET_SOURCE` = str
- `XML_MAPS` = str

#### `RELATIONSHIP_TYPE.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

### `docx.opc.constants.RELATIONSHIP_TYPE.ENDNOTES` (str)


```text
str(object='') -> str
str(bytes_or_buffer[, encoding[, errors]]) -> str

Create a new string object from the given object. If encoding or
errors is specified, then the object must expose a data buffer
that will be decoded using the given encoding and error handler.
Otherwise, returns the result of object.__str__() (if defined)
or repr(object).
encoding defaults to sys.getdefaultencoding().
errors defaults to 'strict'.
```

### `docx.opc.constants.RELATIONSHIP_TYPE.FOOTNOTES` (str)


```text
str(object='') -> str
str(bytes_or_buffer[, encoding[, errors]]) -> str

Create a new string object from the given object. If encoding or
errors is specified, then the object must expose a data buffer
that will be decoded using the given encoding and error handler.
Otherwise, returns the result of object.__str__() (if defined)
or repr(object).
encoding defaults to sys.getdefaultencoding().
errors defaults to 'strict'.
```

### `docx.opc.constants.RELATIONSHIP_TYPE.HYPERLINK` (str)


```text
str(object='') -> str
str(bytes_or_buffer[, encoding[, errors]]) -> str

Create a new string object from the given object. If encoding or
errors is specified, then the object must expose a data buffer
that will be decoded using the given encoding and error handler.
Otherwise, returns the result of object.__str__() (if defined)
or repr(object).
encoding defaults to sys.getdefaultencoding().
errors defaults to 'strict'.
```

### `docx.opc.packuri.PackURI` (class)

Source: `docx/opc/packuri.py:12`.

Signature: `PackURI(pack_uri_str: 'str')`

```text
Provides access to pack URI components such as the baseURI and the filename slice.

Behaves as |str| otherwise.
```

Public members:


#### `PackURI.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `baseURI` property: The base URI of this pack URI, the directory portion, roughly speaking.

#### `PackURI.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `PackURI.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `PackURI.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `PackURI.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `PackURI.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

```text
Encode the string using the codec registered for encoding.

encoding
  The encoding in which to encode the string.
errors
  The error handling scheme to use for encoding errors.
  The default is 'strict' meaning that encoding errors raise a
  UnicodeEncodeError.  Other possible values are 'ignore', 'replace' and
  'xmlcharrefreplace' as well as any other name registered with
  codecs.register_error that can handle UnicodeEncodeErrors.
```

#### `PackURI.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `PackURI.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```
- `ext` property (name used in intelkb): The extension portion of this pack URI, e.g. ``'xml'`` for ``'/word/document.xml'``.
- `filename` property (name used in intelkb): The "filename" portion of this pack URI, e.g. ``'slide1.xml'`` for ``'/ppt/slides/slide1.xml'``.

#### `PackURI.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `PackURI.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `PackURI.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `PackURI.from_rel_ref(baseURI: 'str', relative_ref: 'str') -> 'PackURI'`

```text
The absolute PackURI formed by translating `relative_ref` onto `baseURI`.
```
- `idx` property: Return partname index as integer for tuple partname or None for singleton partname, e.g. ``21`` for ``'/ppt/slides/slide21.xml'`` and |None| for ``'/ppt/presentation.xml'``.

#### `PackURI.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `PackURI.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `PackURI.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `PackURI.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `PackURI.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `PackURI.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `PackURI.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `PackURI.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `PackURI.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `PackURI.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `PackURI.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `PackURI.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `PackURI.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `PackURI.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `PackURI.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `PackURI.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `PackURI.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `PackURI.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

```text
Return a translation table usable for str.translate().

If there is only one argument, it must be a dictionary mapping Unicode
ordinals (integers) or characters to Unicode ordinals, strings or None.
Character keys will be then converted to ordinals.
If there are two arguments, they must be strings of equal length, and
in the resulting dictionary, each character in x will be mapped to the
character at the same position in y. If there is a third argument, it
must be a string, whose characters will be mapped to None in the result.
```
- `membername` property: The pack URI with the leading slash stripped off, the form used as the Zip file membername for the package item.

#### `PackURI.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `PackURI.relative_ref(self, baseURI: 'str')`

```text
Return string containing relative reference to package item from `baseURI`.

E.g. PackURI('/ppt/slideLayouts/slideLayout1.xml') would return
'../slideLayouts/slideLayout1.xml' for baseURI '/ppt/slides'.
```
- `rels_uri` property: The pack URI of the .rels part corresponding to the current pack URI.

#### `PackURI.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `PackURI.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `PackURI.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `PackURI.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `PackURI.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `PackURI.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `PackURI.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `PackURI.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the end of the string and works to the front.
```

#### `PackURI.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `PackURI.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the front of the string and works to the end.

Note, str.split() is mainly useful for data that has been intentionally
delimited.  With natural text that includes punctuation, consider using
the regular expression module.
```

#### `PackURI.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `PackURI.startswith(...)` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `PackURI.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `PackURI.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `PackURI.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `PackURI.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `PackURI.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `PackURI.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `docx.opc.part.Part` (class)

Source: `docx/opc/part.py:21`.

Signature: `Part(partname: 'PackURI', content_type: 'str', blob: 'bytes | None' = None, package: 'Package | None' = None)`

```text
Base class for package parts.

Provides common properties and methods, but intended to be subclassed in client code
to implement specific part behaviors.
```

Public members:


#### `Part.__init__(self, partname: 'PackURI', content_type: 'str', blob: 'bytes | None' = None, package: 'Package | None' = None)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Part.after_unmarshal(self)`

```text
Entry point for post-unmarshaling processing, for example to parse the part
XML.

May be overridden by subclasses without forwarding call to super.
```

#### `Part.before_marshal(self)`

```text
Entry point for pre-serialization processing, for example to finalize part
naming if necessary.

May be overridden by subclasses without forwarding call to super.
```
- `blob` property (name used in intelkb): Contents of this package part as a sequence of bytes.
- `content_type` property (name used in intelkb): Content type of this part.

#### `Part.drop_rel(self, rId: 'str')`

```text
Remove the relationship identified by `rId` if its reference count is less
than 2.

Relationships with a reference count of 0 are implicit relationships.
```

#### `Part.load(partname: 'PackURI', content_type: 'str', blob: 'bytes', package: 'Package')` (name used in intelkb)


#### `Part.load_rel(self, reltype: 'str', target: 'Part | str', rId: 'str', is_external: 'bool' = False)`

```text
Return newly added |_Relationship| instance of `reltype`.

The new relationship relates the `target` part to this part with key `rId`.

Target mode is set to ``RTM.EXTERNAL`` if `is_external` is |True|. Intended for
use during load from a serialized package, where the rId is well-known. Other
methods exist for adding a new relationship to a part when manipulating a part.
```
- `package` property (name used in intelkb): |OpcPackage| instance this part belongs to.

#### `Part.part_related_by(self, reltype: 'str') -> 'Part'`

```text
Return part to which this part has a relationship of `reltype`.

Raises |KeyError| if no such relationship is found and |ValueError| if more than
one such relationship is found. Provides ability to resolve implicitly related
part, such as Slide -> SlideLayout.
```
- `partname` property: |PackURI| instance holding partname of this part, e.g. '/ppt/slides/slide1.xml'.

#### `Part.relate_to(self, target: 'Part | str', reltype: 'str', is_external: 'bool' = False) -> 'str'` (name used in intelkb)

```text
Return rId key of relationship of `reltype` to `target`.

The returned `rId` is from an existing relationship if there is one, otherwise a
new relationship is created.
```
- `related_parts` property: Dictionary mapping related parts by rId, so child objects can resolve explicit relationships present in the part XML, e.g. sldIdLst to a specific |Slide| instance.
- `rels` = lazyproperty (name used in intelkb)

#### `Part.target_ref(self, rId: 'str') -> 'str'`

```text
Return URL contained in target ref of relationship identified by `rId`.
```

### `docx.oxml.ns.qn` (function)

Source: `docx/oxml/ns.py:100`.

Signature: `qn(tag: 'str') -> 'str'`

```text
Stands for "qualified name".

This utility function converts a familiar namespace-prefixed tag name like "w:p"
into a Clark-notation qualified tag name for lxml. For example, `qn("w:p")` returns
"{http://schemas.openxmlformats.org/wordprocessingml/2006/main}p".
```

### `docx.shared.Pt` (class)

Source: `docx/shared.py:105`.

Signature: `Pt(points: 'float')`

```text
Convenience value class for specifying a length in points.
```

Public members:


#### `Pt.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Pt.as_integer_ratio(self, /)`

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

#### `Pt.bit_count(self, /)`

```text
Number of ones in the binary representation of the absolute value of self.

Also known as the population count.

>>> bin(13)
'0b1101'
>>> (13).bit_count()
3
```

#### `Pt.bit_length(self, /)`

```text
Number of bits necessary to represent self in binary.

>>> bin(37)
'0b100101'
>>> (37).bit_length()
6
```
- `cm` property: The equivalent length expressed in centimeters (float).

#### `Pt.conjugate(...)`

```text
Returns self, the complex conjugate of any int.
```
- `denominator` = getset_descriptor
- `emu` property: The equivalent length expressed in English Metric Units (int).

#### `Pt.from_bytes(bytes, byteorder='big', *, signed=False)`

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
- `inches` property: The equivalent length expressed in inches (float).

#### `Pt.is_integer(self, /)` (name used in intelkb)

```text
Returns True. Exists for duck type compatibility with float.is_integer.
```
- `mm` property: The equivalent length expressed in millimeters (float).
- `numerator` = getset_descriptor
- `pt` property (name used in intelkb): Floating point length in points.
- `real` = getset_descriptor

#### `Pt.to_bytes(self, /, length=1, byteorder='big', *, signed=False)`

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
- `twips` property: The equivalent length expressed in twips (int).


## Modules intelkb imports from: public names

### `docx`

```text
Initialize `docx` package.

Export the `Document` constructor function and establish the mapping of part-type to
the part-classe that implements that type.
```

- `Document(docx: 'str | IO[bytes] | None' = None) -> 'DocumentObject'` (function): Return a |Document| object loaded from `docx`, where `docx` can be either a path to a ``.docx`` file (a string) or a file-like object.

### `docx.enum.style`

```text
Enumerations related to styles.
```

- `BaseEnum` (class): Base class for Enums that do not map XML attr values.
- `BaseXmlEnum` (class): Base class for Enums that also map XML attr values.
- `WD_BUILTIN_STYLE` (class): Alias: **WD_STYLE**
- `WD_STYLE` (class): Alias: **WD_STYLE**
- `WD_STYLE_TYPE` (class): Specifies one of the four style types: paragraph, character, list, or table.

### `docx.opc.constants`

```text
Constant values related to the Open Packaging Convention.

In particular it includes content types and relationship types.
```

- `CONTENT_TYPE` (class): Content type URIs (like MIME-types) that specify a part's format.
- `NAMESPACE` (class): Constant values for OPC XML namespaces.
- `RELATIONSHIP_TARGET_MODE` (class): Open XML relationship target modes.
- `RELATIONSHIP_TYPE` (class)

### `docx.opc.packuri`

```text
Provides the PackURI value type.

Also some useful known pack URI strings such as PACKAGE_URI.
```

- `CONTENT_TYPES_URI` (PackURI)
- `PACKAGE_URI` (PackURI)
- `PackURI` (class): Provides access to pack URI components such as the baseURI and the filename slice.
- `annotations` (_Feature)

### `docx.opc.part`

```text
Open Packaging Convention (OPC) objects related to package parts.
```

- `Callable(*args, **kwargs)` (function): Deprecated alias to collections.abc.Callable.
- `PackURI` (class): Provides access to pack URI components such as the baseURI and the filename slice.
- `Part` (class): Base class for package parts.
- `PartFactory` (class): Provides a way for client code to specify a subclass of |Part| to be constructed by |Unmarshaller| based on its content type and/or a custom callable.
- `Relationships` (class): Collection object for |_Relationship| instances, having list semantics.
- `TYPE_CHECKING` (bool)
- `Type(*args, **kwargs)` (function): Deprecated alias to builtins.type.
- `XmlPart` (class): Base class for package parts containing an XML payload, which is most of them.
- `annotations` (_Feature)
- `cls_method_fn(cls: 'type', method_name: 'str')` (function): Return method of `cls` having `method_name`.
- `lazyproperty` (class): Decorator like @property, but evaluated only on first access.
- `parse_xml(xml: 'str | bytes') -> "'BaseOxmlElement'"` (function): Root lxml element obtained by parsing XML character string `xml`.
- `serialize_part_xml(part_elm: 'etree._Element') -> 'bytes'` (function): Serialize `part_elm` etree element to XML suitable for storage as an XML part.

### `docx.oxml.ns`

```text
Namespace-related objects.
```

- `Dict(*args, **kwargs)` (function): A generic version of dict.
- `NamespacePrefixedTag` (class): Value object that knows the semantics of an XML tag having a namespace prefix.
- `annotations` (_Feature)
- `nsdecls(*prefixes: 'str') -> 'str'` (function): Namespace declaration including each namespace-prefix in `prefixes`.
- `nsmap` (dict)
- `nspfxmap(*nspfxs: 'str') -> 'Dict[str, str]'` (function): Subset namespace-prefix mappings specified by *nspfxs*.
- `pfxmap` (dict)
- `qn(tag: 'str') -> 'str'` (function): Stands for "qualified name".

### `docx.shared`

```text
Objects shared by docx modules.
```

- `Callable(*args, **kwargs)` (function): Deprecated alias to collections.abc.Callable.
- `Cm` (class): Convenience constructor for length in centimeters, e.g. ``height = Cm(12)``.
- `ElementProxy` (class): Base class for lxml element proxy classes.
- `Emu` (class): Convenience constructor for length in English Metric Units, e.g. ``width = Emu(457200)``.
- `Inches` (class): Convenience constructor for length in inches, e.g. ``width = Inches(0.5)``.
- `Iterator(*args, **kwargs)` (function): A generic version of collections.abc.Iterator.
- `Length` (class): Base class for length constructor classes Inches, Cm, Mm, Px, and Emu.
- `List(*args, **kwargs)` (function): A generic version of list.
- `Mm` (class): Convenience constructor for length in millimeters, e.g. ``width = Mm(240.5)``.
- `Parented` (class): Provides common services for document elements that occur below a part but may occasionally require an ancestor object to provide a service, such as add or drop a relationship.
- `Pt` (class): Convenience value class for specifying a length in points.
- `RGBColor` (class): Immutable value object defining a particular RGB color.
- `StoryChild` (class): A document element within a story part.
- `T` (TypeVar)
- `TYPE_CHECKING` (bool)
- `TextAccumulator` (class): Accepts `str` fragments and joins them together, in order, on `.pop().
- `Tuple(*args, **kwargs)` (function): Deprecated alias to builtins.tuple.
- `Twips` (class): Convenience constructor for length in twips, e.g. ``width = Twips(42)``.
- `annotations` (_Feature)
- `lazyproperty` (class): Decorator like @property, but evaluated only on first access.
- `write_only_property(f: 'Callable[[Any, Any], None]')` (function): @write_only_property decorator.

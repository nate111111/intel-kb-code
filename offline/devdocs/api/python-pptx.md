# python-pptx 1.0.2: API reference for intelkb

- Package: `python-pptx` version **1.0.2** (installed in the build venv; the bundle locks the same version)
- Import as: `pptx`
- Licence: MIT
- Summary: Create, read, and update PowerPoint 2007+ (.pptx) files.
- Changelog: https://github.com/scanny/python-pptx/blob/master/HISTORY.rst
- Documentation: https://python-pptx.readthedocs.io/en/latest/
- Homepage: https://github.com/scanny/python-pptx
- Repository: https://github.com/scanny/python-pptx

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/python-pptx/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `pptx.Presentation` | intelkb/parsers.py:169 |
| `pptx.enum.shapes.MSO_SHAPE_TYPE` | intelkb/parsers.py:170 |
| `pptx.enum.shapes.MSO_SHAPE_TYPE.PICTURE` | intelkb/parsers.py:177 |

## Names intelkb uses

### `pptx.Presentation` (function)

Defined as `pptx.api.Presentation` in `pptx/api.py:21`.

Signature: `Presentation(pptx: 'str | IO[bytes] | None' = None) -> 'presentation.Presentation'`

```text
Return a |Presentation| object loaded from *pptx*, where *pptx* can be
either a path to a ``.pptx`` file (a string) or a file-like object. If
*pptx* is missing or ``None``, the built-in default presentation
"template" is loaded.
```

### `pptx.enum.shapes.MSO_SHAPE_TYPE` (class)

Source: `pptx/enum/shapes.py:758`.

Signature: `MSO_SHAPE_TYPE(*values)`

```text
Specifies the type of a shape, more specifically than the five base types.

Alias: ``MSO``

Example::

    from pptx.enum.shapes import MSO_SHAPE_TYPE

    assert shape.type == MSO_SHAPE_TYPE.PICTURE

MS API Name: `MsoShapeType`

http://msdn.microsoft.com/en-us/library/office/ff860759(v=office.15).aspx
```

Public members:

- `AUTO_SHAPE` = MSO_SHAPE_TYPE
- `CALLOUT` = MSO_SHAPE_TYPE
- `CANVAS` = MSO_SHAPE_TYPE
- `CHART` = MSO_SHAPE_TYPE
- `COMMENT` = MSO_SHAPE_TYPE
- `DIAGRAM` = MSO_SHAPE_TYPE
- `EMBEDDED_OLE_OBJECT` = MSO_SHAPE_TYPE
- `FORM_CONTROL` = MSO_SHAPE_TYPE
- `FREEFORM` = MSO_SHAPE_TYPE
- `GROUP` = MSO_SHAPE_TYPE
- `IGX_GRAPHIC` = MSO_SHAPE_TYPE
- `INK` = MSO_SHAPE_TYPE
- `INK_COMMENT` = MSO_SHAPE_TYPE
- `LINE` = MSO_SHAPE_TYPE
- `LINKED_OLE_OBJECT` = MSO_SHAPE_TYPE
- `LINKED_PICTURE` = MSO_SHAPE_TYPE
- `MEDIA` = MSO_SHAPE_TYPE
- `MIXED` = MSO_SHAPE_TYPE
- `OLE_CONTROL_OBJECT` = MSO_SHAPE_TYPE
- `PICTURE` = MSO_SHAPE_TYPE (used by intelkb)
- `PLACEHOLDER` = MSO_SHAPE_TYPE
- `SCRIPT_ANCHOR` = MSO_SHAPE_TYPE
- `TABLE` = MSO_SHAPE_TYPE
- `TEXT_BOX` = MSO_SHAPE_TYPE
- `TEXT_EFFECT` = MSO_SHAPE_TYPE
- `WEB_VIDEO` = MSO_SHAPE_TYPE

#### `MSO_SHAPE_TYPE.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `MSO_SHAPE_TYPE.as_integer_ratio(self, /)`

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

#### `MSO_SHAPE_TYPE.bit_count(self, /)`

```text
Number of ones in the binary representation of the absolute value of self.

Also known as the population count.

>>> bin(13)
'0b1101'
>>> (13).bit_count()
3
```

#### `MSO_SHAPE_TYPE.bit_length(self, /)`

```text
Number of bits necessary to represent self in binary.

>>> bin(37)
'0b100101'
>>> (37).bit_length()
6
```

#### `MSO_SHAPE_TYPE.conjugate(...)`

```text
Returns self, the complex conjugate of any int.
```
- `denominator` = getset_descriptor

#### `MSO_SHAPE_TYPE.from_bytes(bytes, byteorder='big', *, signed=False)`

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

#### `MSO_SHAPE_TYPE.is_integer(self, /)` (name used in intelkb)

```text
Returns True. Exists for duck type compatibility with float.is_integer.
```
- `numerator` = getset_descriptor
- `real` = getset_descriptor

#### `MSO_SHAPE_TYPE.to_bytes(self, /, length=1, byteorder='big', *, signed=False)`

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

### `pptx.enum.shapes.MSO_SHAPE_TYPE.PICTURE` (MSO_SHAPE_TYPE)


```text
Picture
```


## Modules intelkb imports from: public names

### `pptx`

```text
Initialization module for python-pptx package.
```

- `Presentation(pptx: 'str | IO[bytes] | None' = None) -> 'presentation.Presentation'` (function): Return a |Presentation| object loaded from *pptx*, where *pptx* can be either a path to a ``.pptx`` file (a string) or a file-like object. If *pptx* is missing or ``None``, the built-in default presen

### `pptx.enum.shapes`

```text
Enumerations used by shapes and related objects.
```

- `BaseEnum` (class): Base class for Enums that do not map XML attr values.
- `BaseXmlEnum` (class): Base class for Enums that also map XML attr values.
- `MSO` (class): Specifies the type of a shape, more specifically than the five base types.
- `MSO_AUTO_SHAPE_TYPE` (class): Specifies a type of AutoShape, e.g. DOWN_ARROW.
- `MSO_CONNECTOR` (class): Specifies a type of connector.
- `MSO_CONNECTOR_TYPE` (class): Specifies a type of connector.
- `MSO_SHAPE` (class): Specifies a type of AutoShape, e.g. DOWN_ARROW.
- `MSO_SHAPE_TYPE` (class): Specifies the type of a shape, more specifically than the five base types.
- `PP_MEDIA_TYPE` (class): Indicates the OLE media type.
- `PP_PLACEHOLDER` (class): Specifies one of the 18 distinct types of placeholder.
- `PP_PLACEHOLDER_TYPE` (class): Specifies one of the 18 distinct types of placeholder.
- `PROG_ID` (class): One-off Enum-like object for progId values.
- `annotations` (_Feature)

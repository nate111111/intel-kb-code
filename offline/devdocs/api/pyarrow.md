# pyarrow 26.0.1: API reference for intelkb

- Package: `pyarrow` version **26.0.1** (installed in the build venv; the bundle locks the same version)
- Import as: `pyarrow`
- Licence: Apache-2.0
- Summary: Python library for Apache Arrow
- Documentation: https://arrow.apache.org/docs/python
- Homepage: https://arrow.apache.org/
- Issues: https://github.com/apache/arrow/issues
- Repository: https://github.com/apache/arrow

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/pyarrow/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `pyarrow` | intelkb/index.py:29 |
| `pyarrow.Schema` | intelkb/index.py:502, intelkb/index.py:507, intelkb/index.py:512 |
| `pyarrow.field` | intelkb/index.py:503, intelkb/index.py:508, intelkb/index.py:509, intelkb/index.py:510, intelkb/index.py:513, intelkb/index.py:514, intelkb/index.py:515 |
| `pyarrow.float32` | intelkb/index.py:510, intelkb/index.py:515 |
| `pyarrow.int32` | intelkb/index.py:515 |
| `pyarrow.list_` | intelkb/index.py:510, intelkb/index.py:515 |
| `pyarrow.schema` | intelkb/index.py:503, intelkb/index.py:508, intelkb/index.py:513 |
| `pyarrow.string` | intelkb/index.py:503, intelkb/index.py:508, intelkb/index.py:509, intelkb/index.py:513, intelkb/index.py:514 |

## Names intelkb uses

### `pyarrow.Schema` (class)

Defined as `pyarrow.lib.Schema`.

Signature: `Schema(...)`

```text
Schema()

A named collection of types a.k.a schema. A schema defines the
column names and types in a record batch or table data structure.
They also contain metadata about the columns. For example, schemas
converted from Pandas contain metadata about their original Pandas
types so they can be converted back to the same types.

Warnings
--------
Do not call this class's constructor directly. Instead use
:func:`pyarrow.schema` factory function which makes a new Arrow
Schema object.

Examples
--------
Create a new Arrow Schema object:

>>> import pyarrow as pa
>>> pa.schema([
...     ('some_int', pa.int32()),
...     ('some_string', pa.string())
... ])
some_int: int32
some_string: string

Create Arrow Schema with metadata:

>>> pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())],
...     metadata={"n_legs": "Number of legs per animal"})
n_legs: int64
animals: string
-- schema metadata --
n_legs: 'Number of legs per animal'
```

Public members:


#### `Schema.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Schema.add_metadata(self, metadata)`

```text
Schema.add_metadata(self, metadata)

DEPRECATED

Parameters
----------
metadata : dict
    Keys and values must be string-like / coercible to bytes
```

#### `Schema.append(self, field)` (name used in intelkb)

```text
Schema.append(self, Field field)

Append a field at the end of the schema.

In contrast to Python's ``list.append()`` it does return a new
object, leaving the original Schema unmodified.

Parameters
----------
field : Field

Returns
-------
schema: Schema
    New object with appended field.

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Append a field 'extra' at the end of the schema:

>>> schema_new = schema.append(pa.field('extra', pa.bool_()))
>>> schema_new
n_legs: int64
animals: string
extra: bool

Original schema is unmodified:

>>> schema
n_legs: int64
animals: string
```

#### `Schema.empty_table(self)`

```text
Schema.empty_table(self)

Provide an empty table according to the schema.

Returns
-------
table: pyarrow.Table

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Create an empty table with schema's fields:

>>> schema.empty_table()
pyarrow.Table
n_legs: int64
animals: string
----
n_legs: [[]]
animals: [[]]
```

#### `Schema.equals(self, other, check_metadata=False)`

```text
Schema.equals(self, Schema other, bool check_metadata=False)

Test if this schema is equal to the other

Parameters
----------
other :  pyarrow.Schema
check_metadata : bool, default False
    Key/value metadata must be equal too

Returns
-------
is_equal : bool

Examples
--------
>>> import pyarrow as pa
>>> schema1 = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())],
...     metadata={"n_legs": "Number of legs per animal"})
>>> schema2 = pa.schema([
...     ('some_int', pa.int32()),
...     ('some_string', pa.string())
... ])

Test two equal schemas:

>>> schema1.equals(schema1)
True

Test two unequal schemas:

>>> schema1.equals(schema2)
False
```

#### `Schema.field(self, i)` (name used in intelkb)

```text
Schema.field(self, i)

Select a field by its column name or numeric index.

Parameters
----------
i : int or string

Returns
-------
pyarrow.Field

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Select the second field:

>>> schema.field(1)
pyarrow.Field<animals: string>

Select the field of the column named 'n_legs':

>>> schema.field('n_legs')
pyarrow.Field<n_legs: int64>
```

#### `Schema.field_by_name(self, name)`

```text
Schema.field_by_name(self, name)

DEPRECATED

Parameters
----------
name : str

Returns
-------
field: pyarrow.Field
```

#### `Schema.from_pandas(df, preserve_index=None)`

```text
Schema.from_pandas(cls, df, preserve_index=None)

Returns implied schema from DataFrame

Parameters
----------
df : pandas.DataFrame

preserve_index : bool, optional
    Whether to store the index as an additional field in the resulting
    ``Schema``. The default of None will store the index as a field,
    except for RangeIndex which is stored as metadata only. Use
    ``preserve_index=True`` to force it to be stored as a field.

Returns
-------
pyarrow.Schema

Examples
--------
>>> import pandas as pd
>>> import pyarrow as pa
>>> df = pd.DataFrame({
...     'int': [1, 2],
...     'str': ['a', 'b']
... })

Create an Arrow Schema from the schema of a pandas DataFrame:

>>> pa.Schema.from_pandas(df)
int: int64
str: large_string
-- schema metadata --
pandas: '{"index_columns": [{"kind": "range", "name": null, ...
```

#### `Schema.get_all_field_indices(self, name)`

```text
Schema.get_all_field_indices(self, name)

Return sorted list of indices for the fields with the given name.

Parameters
----------
name : str
    The name of the field to look up.

Returns
-------
indices : List[int]

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string()),
...     pa.field('animals', pa.bool_())])

Get the indexes of the fields named 'animals':

>>> schema.get_all_field_indices("animals")
[1, 2]
```

#### `Schema.get_field_index(self, name)`

```text
Schema.get_field_index(self, name)

Return index of the unique field with the given name.

Parameters
----------
name : str
    The name of the field to look up.

Returns
-------
index : int
    The index of the field with the given name; -1 if the
    name isn't found or there are several fields with the given
    name.

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Get the index of the field named 'animals':

>>> schema.get_field_index("animals")
1

Index in case of several fields with the given name:

>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string()),
...     pa.field('animals', pa.bool_())],
...     metadata={"n_legs": "Number of legs per animal"})
>>> schema.get_field_index("animals")
-1
```

#### `Schema.insert(self, i, field)` (name used in intelkb)

```text
Schema.insert(self, int i, Field field)

Add a field at position i to the schema.

Parameters
----------
i : int
field : Field

Returns
-------
schema: Schema

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Insert a new field on the second position:

>>> schema.insert(1, pa.field('extra', pa.bool_()))
n_legs: int64
extra: bool
animals: string
```
- `metadata` = getset_descriptor
- `names` = getset_descriptor (name used in intelkb)
- `pandas_metadata` = getset_descriptor

#### `Schema.remove(self, i)` (name used in intelkb)

```text
Schema.remove(self, int i)

Remove the field at index i from the schema.

Parameters
----------
i : int

Returns
-------
schema: Schema

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Remove the second field of the schema:

>>> schema.remove(1)
n_legs: int64
```

#### `Schema.remove_metadata(self)`

```text
Schema.remove_metadata(self)

Create new schema without metadata, if any

Returns
-------
schema : pyarrow.Schema

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())],
...     metadata={"n_legs": "Number of legs per animal"})
>>> schema
n_legs: int64
animals: string
-- schema metadata --
n_legs: 'Number of legs per animal'

Create a new schema with removing the metadata from the original:

>>> schema.remove_metadata()
n_legs: int64
animals: string
```

#### `Schema.serialize(self, memory_pool=None)` (name used in intelkb)

```text
Schema.serialize(self, memory_pool=None)

Write Schema to Buffer as encapsulated IPC message

Parameters
----------
memory_pool : MemoryPool, default None
    Uses default memory pool if not specified

Returns
-------
serialized : Buffer

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Write schema to Buffer:

>>> schema.serialize()
<pyarrow.Buffer address=0x... size=... is_cpu=True is_mutable=True>
```

#### `Schema.set(self, i, field)` (name used in intelkb)

```text
Schema.set(self, int i, Field field)

Replace a field at position i in the schema.

Parameters
----------
i : int
field : Field

Returns
-------
schema: Schema

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Replace the second field of the schema with a new field 'extra':

>>> schema.set(1, pa.field('replaced', pa.bool_()))
n_legs: int64
replaced: bool
```

#### `Schema.to_string(self, truncate_metadata=True, show_field_metadata=True, show_schema_metadata=True, element_size_limit=100)`

```text
Schema.to_string(self, truncate_metadata=True, show_field_metadata=True, show_schema_metadata=True, element_size_limit=100)

Return human-readable representation of Schema

Parameters
----------
truncate_metadata : boolean, default True
    Limit metadata key/value display to a single line of ~80 characters
    or less
show_field_metadata : boolean, default True
    Display Field-level KeyValueMetadata
show_schema_metadata : boolean, default True
    Display Schema-level KeyValueMetadata
element_size_limit : int, default 100
    Maximum number of characters of a single element before it is truncated.

Returns
-------
str : the formatted output
```
- `types` = getset_descriptor (name used in intelkb)

#### `Schema.with_metadata(self, metadata)`

```text
Schema.with_metadata(self, metadata)

Add metadata as dict of string keys and values to Schema

Parameters
----------
metadata : dict
    Keys and values must be string-like / coercible to bytes

Returns
-------
schema : pyarrow.Schema

Examples
--------
>>> import pyarrow as pa
>>> schema = pa.schema([
...     pa.field('n_legs', pa.int64()),
...     pa.field('animals', pa.string())])

Add metadata to existing schema field:

>>> schema.with_metadata({"n_legs": "Number of legs per animal"})
n_legs: int64
animals: string
-- schema metadata --
n_legs: 'Number of legs per animal'
```

### `pyarrow.field` (function)

Defined as `pyarrow.lib.field`.

Signature: `field(name, type=None, nullable=None, metadata=None)`

```text
field(name, type=None, nullable=None, metadata=None)

Create a pyarrow.Field instance.

Parameters
----------
name : str or bytes
    Name of the field.
    Alternatively, you can also pass an object that implements the Arrow
    PyCapsule Protocol for schemas (has an ``__arrow_c_schema__`` method).
type : pyarrow.DataType or str
    Arrow datatype of the field or a string matching one.
nullable : bool, default True
    Whether the field's values are nullable.
metadata : dict, default None
    Optional field metadata, the keys and values must be coercible to
    bytes.

Returns
-------
field : pyarrow.Field

Examples
--------
Create an instance of pyarrow.Field:

>>> import pyarrow as pa
>>> pa.field('key', pa.int32())
pyarrow.Field<key: int32>
>>> pa.field('key', pa.int32(), nullable=False)
pyarrow.Field<key: int32 not null>

>>> field = pa.field('key', pa.int32(),
...                  metadata={"key": "Something important"})
>>> field
pyarrow.Field<key: int32>
>>> field.metadata
{b'key': b'Something important'}

Use the field to create a struct type:

>>> pa.struct([field])
StructType(struct<key: int32>)

A str can also be passed for the type parameter:

>>> pa.field('key', 'int32')
pyarrow.Field<key: int32>
```

### `pyarrow.float32` (function)

Defined as `pyarrow.lib.float32`.

Signature: `float32()`

```text
float32()

Create single-precision floating point type.

Examples
--------
Create an instance of float32 type:

>>> import pyarrow as pa
>>> pa.float32()
DataType(float)
>>> print(pa.float32())
float

Create an array with float32 type:

>>> pa.array([0.0, 1.0, 2.0], type=pa.float32())
<pyarrow.lib.FloatArray object at ...>
[
  0,
  1,
  2
]
```

### `pyarrow.int32` (function)

Defined as `pyarrow.lib.int32`.

Signature: `int32()`

```text
int32()

Create instance of signed int32 type.

Examples
--------
Create an instance of int32 type:

>>> import pyarrow as pa
>>> pa.int32()
DataType(int32)
>>> print(pa.int32())
int32

Create an array with int32 type:

>>> pa.array([0, 1, 2], type=pa.int32())
<pyarrow.lib.Int32Array object at ...>
[
  0,
  1,
  2
]
```

### `pyarrow.list_` (function)

Defined as `pyarrow.lib.list_`.

Signature: `list_(value_type, list_size=-1)`

```text
list_(value_type, int list_size=-1)

Create ListType instance from child data type or field.

Parameters
----------
value_type : DataType or Field
list_size : int, optional, default -1
    If length == -1 then return a variable length list type. If length is
    greater than or equal to 0 then return a fixed size list type.

Returns
-------
list_type : DataType

Examples
--------
Create an instance of ListType:

>>> import pyarrow as pa
>>> pa.list_(pa.string())
ListType(list<item: string>)
>>> pa.list_(pa.int32(), 2)
FixedSizeListType(fixed_size_list<item: int32>[2])

Use the ListType to create a scalar:

>>> pa.scalar(['foo', None], type=pa.list_(pa.string(), 2))
<pyarrow.FixedSizeListScalar: ['foo', None]>

or an array:

>>> pa.array([[1, 2], [3, 4]], pa.list_(pa.int32(), 2))
<pyarrow.lib.FixedSizeListArray object at ...>
[
  [
    1,
    2
  ],
  [
    3,
    4
  ]
]
```

### `pyarrow.schema` (function)

Defined as `pyarrow.lib.schema`.

Signature: `schema(fields, metadata=None)`

```text
schema(fields, metadata=None)

Construct pyarrow.Schema from collection of fields.

Parameters
----------
fields : iterable of Fields or tuples, or mapping of strings to DataTypes
    Can also pass an object that implements the Arrow PyCapsule Protocol
    for schemas (has an ``__arrow_c_schema__`` method).
metadata : dict, default None
    Keys and values must be coercible to bytes.

Examples
--------
Create a Schema from iterable of tuples:

>>> import pyarrow as pa
>>> pa.schema([
...     ('some_int', pa.int32()),
...     ('some_string', pa.string()),
...     pa.field('some_required_string', pa.string(), nullable=False)
... ])
some_int: int32
some_string: string
some_required_string: string not null

Create a Schema from iterable of Fields:

>>> pa.schema([
...     pa.field('some_int', pa.int32()),
...     pa.field('some_string', pa.string())
... ])
some_int: int32
some_string: string

DataTypes can also be passed as strings. The following is equivalent to the
above example:

>>> pa.schema([
...     pa.field('some_int', "int32"),
...     pa.field('some_string', "string")
... ])
some_int: int32
some_string: string

Or more concisely:

>>> pa.schema([
...     ('some_int', "int32"),
...     ('some_string', "string")
... ])
some_int: int32
some_string: string

Returns
-------
schema : pyarrow.Schema
```

### `pyarrow.string` (function)

Defined as `pyarrow.lib.string`.

Signature: `string()`

```text
string()

Create UTF8 variable-length string type.

Examples
--------
Create an instance of a string type:

>>> import pyarrow as pa
>>> pa.string()
DataType(string)

and use the string type to create an array:

>>> pa.array(['foo', 'bar', 'baz'], type=pa.string())
<pyarrow.lib.StringArray object at ...>
[
  "foo",
  "bar",
  "baz"
]
```


## Modules intelkb imports from: public names

### `pyarrow`

```text
PyArrow is the python implementation of Apache Arrow.

Apache Arrow is a cross-language development platform for in-memory data.
It specifies a standardized language-independent columnar memory format for
flat and hierarchical data, organized for efficient analytic operations on
modern hardware. It also provides computational libraries and zero-copy
streaming messaging and interprocess communication.

For more information see the official page at https://arrow.apache.org
```

- `Array` (class): Array()
- `ArrowCancelled` (class): Common base class for all non-exit exceptions.
- `ArrowCapacityError` (class): Common base class for all non-exit exceptions.
- `ArrowException` (class): Common base class for all non-exit exceptions.
- `ArrowIndexError` (class): Sequence index out of range.
- `ArrowInvalid` (class): Inappropriate argument value (of correct type).
- `ArrowKeyError` (class): Mapping key not found.
- `ArrowMemoryError` (class): Out of memory.
- `ArrowNotImplementedError` (class): Method or function hasn't been implemented yet.
- `ArrowSerializationError` (class): Common base class for all non-exit exceptions.
- `ArrowTypeError` (class): Inappropriate argument type.
- `BaseExtensionType` (class): Concrete base class for extension types.
- `BinaryArray` (class): Concrete class for Arrow arrays of variable-sized binary data type.
- `BinaryScalar` (class): Concrete class for binary-like scalars.
- `BinaryViewArray` (class): Concrete class for Arrow arrays of variable-sized binary view data type.
- `BinaryViewScalar` (class): Concrete class for binary-like scalars.
- `Bool8Array` (class): Concrete class for bool8 extension arrays.
- `Bool8Scalar` (class): Concrete class for bool8 extension scalar.
- `Bool8Type` (class): Concrete class for bool8 extension type.
- `BooleanArray` (class): Concrete class for Arrow arrays of boolean data type.
- `BooleanScalar` (class): Concrete class for boolean scalars.
- `Buffer` (class): Buffer()
- `BufferOutputStream` (class): An output stream that writes to a resizable buffer.
- `BufferReader` (class): BufferReader(obj)
- `BufferedInputStream` (class): BufferedInputStream(NativeFile stream, int buffer_size, MemoryPool memory_pool=None)
- `BufferedOutputStream` (class): BufferedOutputStream(NativeFile stream, int buffer_size, MemoryPool memory_pool=None)
- `CacheOptions` (class): CacheOptions(hole_size_limit=None, *, range_size_limit=None, lazy=None, prefetch_limit=None)
- `ChunkedArray` (class): ChunkedArray()
- `Codec` (class): Codec(str compression, compression_level=None)
- `CompressedInputStream` (class): CompressedInputStream(stream, str compression)
- `CompressedOutputStream` (class): CompressedOutputStream(stream, str compression)
- `DataType` (class): DataType()
- `Date32Array` (class): Concrete class for Arrow arrays of date32 data type.
- `Date32Scalar` (class): Concrete class for date32 scalars.
- `Date64Array` (class): Concrete class for Arrow arrays of date64 data type.
- `Date64Scalar` (class): Concrete class for date64 scalars.
- `Decimal128Array` (class): Concrete class for Arrow arrays of decimal128 data type.
- `Decimal128Scalar` (class): Concrete class for decimal128 scalars.
- `Decimal128Type` (class): Concrete class for decimal128 data types.
- `Decimal256Array` (class): Concrete class for Arrow arrays of decimal256 data type.
- `Decimal256Scalar` (class): Concrete class for decimal256 scalars.
- `Decimal256Type` (class): Concrete class for decimal256 data types.
- `Decimal32Array` (class): Concrete class for Arrow arrays of a fixed-size binary data type.
- `Decimal32Scalar` (class): Concrete class for decimal32 scalars.
- `Decimal32Type` (class): Concrete class for decimal32 data types.
- `Decimal64Array` (class): Concrete class for Arrow arrays of decimal64 data type.
- `Decimal64Scalar` (class): Concrete class for decimal64 scalars.
- `Decimal64Type` (class): Concrete class for decimal64 data types.
- `DenseUnionType` (class): Concrete class for dense union types.
- `Device` (class): Device()
- `DeviceAllocationType` (class): Enum where members are also (and must be) ints
- `DictionaryArray` (class): Concrete class for dictionary-encoded Arrow arrays.
- `DictionaryMemo` (class): Tracking container for dictionary-encoded fields.
- `DictionaryScalar` (class): Concrete class for dictionary-encoded scalars.
- `DictionaryType` (class): Concrete class for dictionary data types.
- `DoubleArray` (class): Concrete class for Arrow arrays of float64 data type.
- `DoubleScalar` (class): Concrete class for double scalars.
- `DurationArray` (class): Concrete class for Arrow arrays of duration data type.
- `DurationScalar` (class): Concrete class for duration scalars.
- `DurationType` (class): Concrete class for duration data types.
- `ExtensionArray` (class): Concrete class for Arrow extension arrays.
- `ExtensionScalar` (class): Concrete class for Extension scalars.
- `ExtensionType` (class): ExtensionType(DataType storage_type, extension_name)
- `Field` (class): Field()
- `FixedShapeTensorArray` (class): Concrete class for fixed shape tensor extension arrays.
- `FixedShapeTensorScalar` (class): Concrete class for fixed shape tensor extension scalar.
- `FixedShapeTensorType` (class): Concrete class for fixed shape tensor extension type.
- `FixedSizeBinaryArray` (class): Concrete class for Arrow arrays of a fixed-size binary data type.
- `FixedSizeBinaryScalar` (class): Concrete class for binary-like scalars.
- `FixedSizeBinaryType` (class): Concrete class for fixed-size binary data types.
- `FixedSizeBufferWriter` (class): A stream writing to a Arrow buffer.
- `FixedSizeListArray` (class): Concrete class for Arrow arrays of a fixed size list data type.
- `FixedSizeListScalar` (class): Concrete class for list-like scalars.
- `FixedSizeListType` (class): Concrete class for fixed size list data types.
- `FloatArray` (class): Concrete class for Arrow arrays of float32 data type.
- `FloatScalar` (class): Concrete class for float scalars.
- `FloatingPointArray` (class): A base class for Arrow floating-point arrays.
- `HalfFloatArray` (class): Concrete class for Arrow arrays of float16 data type.
- `HalfFloatScalar` (class): Concrete class for float scalars.
- `Int16Array` (class): Concrete class for Arrow arrays of int16 data type.
- `Int16Scalar` (class): Concrete class for int16 scalars.
- `Int32Array` (class): Concrete class for Arrow arrays of int32 data type.
- `Int32Scalar` (class): Concrete class for int32 scalars.
- `Int64Array` (class): Concrete class for Arrow arrays of int64 data type.
- `Int64Scalar` (class): Concrete class for int64 scalars.
- `Int8Array` (class): Concrete class for Arrow arrays of int8 data type.
- `Int8Scalar` (class): Concrete class for int8 scalars.
- `IntegerArray` (class): A base class for Arrow integer arrays.
- `JsonArray` (class): Concrete class for Arrow arrays of JSON data type.
- `JsonScalar` (class): Concrete class for JSON extension scalar.
- `JsonType` (class): Concrete class for JSON extension type.
- `KeyValueMetadata` (class): KeyValueMetadata(__arg0__=None, **kwargs)
- `LargeBinaryArray` (class): Concrete class for Arrow arrays of large variable-sized binary data type.
- `LargeBinaryScalar` (class): Concrete class for binary-like scalars.
- `LargeListArray` (class): Concrete class for Arrow arrays of a large list data type.
- `LargeListScalar` (class): Concrete class for list-like scalars.
- `LargeListType` (class): Concrete class for large list data types (like ListType, but with 64-bit offsets).
- `LargeListViewArray` (class): Concrete class for Arrow arrays of a large list view data type.
- `LargeListViewScalar` (class): Concrete class for list-like scalars.
- `LargeListViewType` (class): Concrete class for large list view data types (like ListViewType, but with 64-bit offsets).
- `LargeStringArray` (class): Concrete class for Arrow arrays of large string (or utf8) data type.
- `LargeStringScalar` (class): Concrete class for string-like (utf8) scalars.
- `ListArray` (class): Concrete class for Arrow arrays of a list data type.
- `ListScalar` (class): Concrete class for list-like scalars.
- `ListType` (class): Concrete class for list data types.
- `ListViewArray` (class): Concrete class for Arrow arrays of a list view data type.
- `ListViewScalar` (class): Concrete class for list-like scalars.
- `ListViewType` (class): Concrete class for list view data types.
- `LoggingMemoryPool` (class): LoggingMemoryPool()
- `MapArray` (class): Concrete class for Arrow arrays of a map data type.
- `MapScalar` (class): Concrete class for map scalars.
- `MapType` (class): Concrete class for map data types.
- `MemoryManager` (class): MemoryManager()
- `MemoryMappedFile` (class): A stream that represents a memory-mapped file.
- `MemoryPool` (class): MemoryPool()
- `Message` (class): Message()
- `MessageReader` (class): MessageReader()
- `MetadataVersion` (class): Enum where members are also (and must be) ints
- `MockOutputStream` (class): The base class for all Arrow streams.
- `MonthDayNanoIntervalArray` (class): Concrete class for Arrow arrays of interval[MonthDayNano] type.
- `MonthDayNanoIntervalScalar` (class): Concrete class for month, day, nanosecond interval scalars.
- `NA` (NullScalar)
- `NULL` (NullScalar)
- `NativeFile` (class): The base class for all Arrow streams.
- `NullArray` (class): Concrete class for Arrow arrays of null data type.
- `NullScalar` (class): NullScalar()
- `NumericArray` (class): A base class for Arrow numeric arrays.
- `OSFile` (class): A stream backed by a regular file descriptor.
- `OpaqueArray` (class): Concrete class for opaque extension arrays.
- `OpaqueScalar` (class): Concrete class for opaque extension scalar.
- `OpaqueType` (class): Concrete class for opaque extension type.
- `ProxyMemoryPool` (class): ProxyMemoryPool()
- `PythonFile` (class): A stream backed by a Python file object.
- `RecordBatch` (class): Batch of rows of columns of equal length
- `RecordBatchFileReader` (class): Class for reading Arrow record batch data from the Arrow binary file format
- `RecordBatchFileWriter` (class): Writer to create the Arrow binary file format
- `RecordBatchReader` (class): RecordBatchReader()
- `RecordBatchStreamReader` (class): Reader for the Arrow streaming binary format.
- `RecordBatchStreamWriter` (class): Writer for the Arrow streaming binary format
- `ResizableBuffer` (class): A base class for buffers that can be resized.
- `RunEndEncodedArray` (class): Concrete class for Arrow run-end encoded arrays.
- `RunEndEncodedScalar` (class): Concrete class for RunEndEncoded scalars.
- `RunEndEncodedType` (class): Concrete class for run-end encoded types.
- `Scalar` (class): Scalar()
- `Schema` (class): Schema()
- `SparseCOOTensor` (class): SparseCOOTensor()
- `SparseCSCMatrix` (class): SparseCSCMatrix()
- `SparseCSFTensor` (class): SparseCSFTensor()
- `SparseCSRMatrix` (class): SparseCSRMatrix()
- `SparseUnionType` (class): Concrete class for sparse union types.
- `StringArray` (class): Concrete class for Arrow arrays of string (or utf8) data type.
- `StringScalar` (class): Concrete class for string-like (utf8) scalars.
- `StringViewArray` (class): Concrete class for Arrow arrays of string (or utf8) view data type.
- `StringViewScalar` (class): Concrete class for string-like (utf8) scalars.
- `StructArray` (class): Concrete class for Arrow arrays of a struct data type.
- `StructScalar` (class): Concrete class for struct scalars.
- `StructType` (class): Concrete class for struct data types.
- `Table` (class): A collection of top-level named, equal length Arrow arrays.
- `TableGroupBy` (class): A grouping of columns in a table on which to perform aggregations.
- `Tensor` (class): Tensor()
- `Time32Array` (class): Concrete class for Arrow arrays of time32 data type.
- `Time32Scalar` (class): Concrete class for time32 scalars.
- `Time32Type` (class): Concrete class for time32 data types.
- `Time64Array` (class): Concrete class for Arrow arrays of time64 data type.
- `Time64Scalar` (class): Concrete class for time64 scalars.
- `Time64Type` (class): Concrete class for time64 data types.
- `TimestampArray` (class): Concrete class for Arrow arrays of timestamp data type.
- `TimestampScalar` (class): Concrete class for timestamp scalars.
- `TimestampType` (class): Concrete class for timestamp data types.
- `TransformInputStream` (class): TransformInputStream(NativeFile stream, transform_func)
- `UInt16Array` (class): Concrete class for Arrow arrays of uint16 data type.
- `UInt16Scalar` (class): Concrete class for uint16 scalars.
- `UInt32Array` (class): Concrete class for Arrow arrays of uint32 data type.
- `UInt32Scalar` (class): Concrete class for uint32 scalars.
- `UInt64Array` (class): Concrete class for Arrow arrays of uint64 data type.
- `UInt64Scalar` (class): Concrete class for uint64 scalars.
- `UInt8Array` (class): Concrete class for Arrow arrays of uint8 data type.
- `UInt8Scalar` (class): Concrete class for uint8 scalars.
- `UnionArray` (class): Concrete class for Arrow arrays of a Union data type.
- `UnionScalar` (class): Concrete class for Union scalars.
- `UnionType` (class): Base class for union data types.
- `UnknownExtensionType` (class): UnknownExtensionType(DataType storage_type, serialized)
- `UuidArray` (class): Concrete class for Arrow arrays of UUID data type.
- `UuidScalar` (class): Concrete class for Uuid extension scalar.
- `UuidType` (class): Concrete class for UUID extension type.
- `allocate_buffer(size, memory_pool=None, resizable=False)` (function): allocate_buffer(int64_t size, MemoryPool memory_pool=None, resizable=False)
- `arange(start, stop, step=1, *, memory_pool=None)` (function): arange(int64_t start, int64_t stop, int64_t step=1, *, memory_pool=None)
- `array(obj, type=None, mask=None, size=None, from_pandas=None, safe=True, memory_pool=None)` (function): array(obj, type=None, mask=None, size=None, from_pandas=None, bool safe=True, MemoryPool memory_pool=None)
- `binary(length=-1)` (function): binary(int length=-1)
- `binary_view()` (function): binary_view()
- `bool8()` (function): bool8()
- `bool_()` (function): bool_()
- `build_info` (BuildInfo)
- `chunked_array(arrays, type=None)` (function): chunked_array(arrays, type=None)
- `compress(buf, codec='lz4', asbytes=False, memory_pool=None)` (function): compress(buf, codec='lz4', asbytes=False, memory_pool=None)
- `concat_arrays(arrays, memory_pool=None)` (function): concat_arrays(arrays, MemoryPool memory_pool=None)
- `concat_batches(recordbatches, memory_pool=None)` (function): concat_batches(recordbatches, MemoryPool memory_pool=None)
- `concat_tables(tables, memory_pool=None, promote_options='none', **kwargs)` (function): concat_tables(tables, MemoryPool memory_pool=None, str promote_options='none', **kwargs)
- `cpp_build_info` (CppBuildInfo)
- `cpp_version` (str)
- `cpp_version_info` (VersionInfo)
- `cpu_count()` (function): cpu_count()
- `create_library_symlinks()` (function): With Linux and macOS wheels, the bundled shared libraries have an embedded ABI version like libarrow.so.17 or libarrow.17.dylib and so linking to them with -larrow won't work unless we create symlinks
- `create_memory_map(path, size)` (function): create_memory_map(path, size)
- `date32()` (function): date32()
- `date64()` (function): date64()
- `decimal128(precision, scale=0)` (function): decimal128(int precision, int scale=0) -> DataType
- `decimal256(precision, scale=0)` (function): decimal256(int precision, int scale=0) -> DataType
- `decimal32(precision, scale=0)` (function): decimal32(int precision, int scale=0) -> DataType
- `decimal64(precision, scale=0)` (function): decimal64(int precision, int scale=0) -> DataType
- `decompress(buf, decompressed_size=None, codec='lz4', asbytes=False, memory_pool=None)` (function): decompress(buf, decompressed_size=None, codec='lz4', asbytes=False, memory_pool=None)
- `default_cpu_memory_manager()` (function): default_cpu_memory_manager()
- `default_memory_pool()` (function): default_memory_pool()
- `dense_union(child_fields, type_codes=None)` (function): dense_union(child_fields, type_codes=None)
- `deserialize_pandas(buf, *, use_threads=True)` (function): Deserialize a buffer protocol compatible object into a pandas DataFrame.
- `dictionary(index_type, value_type, ordered=False)` (function): dictionary(index_type, value_type, bool ordered=False) -> DictionaryType
- `duration(unit)` (function): duration(unit)
- `enable_signal_handlers(enable)` (function): enable_signal_handlers(bool enable)
- `field(name, type=None, nullable=None, metadata=None)` (function): field(name, type=None, nullable=None, metadata=None)
- `fixed_shape_tensor(value_type, shape, dim_names=None, permutation=None)` (function): fixed_shape_tensor(DataType value_type, shape, dim_names=None, permutation=None)
- `float16()` (function): float16()
- `float32()` (function): float32()
- `float64()` (function): float64()
- `foreign_buffer(address, size, base=None)` (function): foreign_buffer(address, size, base=None)
- `from_numpy_dtype(dtype)` (function): from_numpy_dtype(dtype)
- `get_include()` (function): Return absolute path to directory containing Arrow C++ include headers. Similar to numpy.get_include
- `get_libraries()` (function): Return list of library names to include in the `libraries` argument for C or Cython extensions using pyarrow
- `get_library_dirs()` (function): Return lists of directories likely to contain Arrow C++ libraries for linking C or Cython extensions using pyarrow
- `have_libhdfs()` (function): Return true if HDFS (HadoopFileSystem) library is set up correctly.
- `infer_type(values, mask=None, from_pandas=False)` (function): infer_type(values, mask=None, from_pandas=False)
- `input_stream(source, compression='detect', buffer_size=None)` (function): input_stream(source, compression='detect', buffer_size=None)
- `int16()` (function): int16()
- `int32()` (function): int32()
- `int64()` (function): int64()
- `int8()` (function): int8()
- `io_thread_count()` (function): io_thread_count()
- `ipc` (module)
- `is_opentelemetry_enabled() -> 'bool'` (function): is_opentelemetry_enabled() -> bool
- `jemalloc_memory_pool()` (function): jemalloc_memory_pool()
- `jemalloc_set_decay_ms(decay_ms)` (function): jemalloc_set_decay_ms(decay_ms)
- `json_(storage_type=DataType(string))` (function): json_(DataType storage_type=utf8())
- `large_binary()` (function): large_binary()
- `large_list(value_type)` (function): large_list(value_type) -> LargeListType
- `large_list_view(value_type)` (function): large_list_view(value_type) -> LargeListViewType
- `large_string()` (function): large_string()
- `large_utf8()` (function): large_utf8()
- `lib` (module)
- `list_(value_type, list_size=-1)` (function): list_(value_type, int list_size=-1)
- `list_view(value_type)` (function): list_view(value_type) -> ListViewType
- `log_memory_allocations(enable=True)` (function): log_memory_allocations(enable=True)
- ... (list cut)

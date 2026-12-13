# docling 2.156.0: API reference for intelkb

- Package: `docling` version **2.156.0** (installed in the build venv; the bundle locks the same version)
- Import as: `docling`
- Licence: MIT
- Summary: SDK and CLI for parsing PDF, DOCX, HTML, and more, to a unified document representation for powering downstream workflows such as gen AI applications.
- changelog: https://github.com/docling-project/docling/blob/main/CHANGELOG.md
- homepage: https://github.com/docling-project/docling
- issues: https://github.com/docling-project/docling/issues
- repository: https://github.com/docling-project/docling

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/docling/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `docling` | intelkb/parsers.py:195 |
| `docling.datamodel.accelerator_options.AcceleratorDevice` | intelkb/parsers.py:264 |
| `docling.datamodel.accelerator_options.AcceleratorDevice.CPU` | intelkb/parsers.py:265 |
| `docling.datamodel.accelerator_options.AcceleratorOptions` | intelkb/parsers.py:264 |
| `docling.datamodel.base_models.InputFormat` | intelkb/parsers.py:251 |
| `docling.datamodel.base_models.InputFormat.PDF` | intelkb/parsers.py:268 |
| `docling.datamodel.pipeline_options.PdfPipelineOptions` | intelkb/parsers.py:252 |
| `docling.datamodel.pipeline_options.TableFormerMode` | intelkb/parsers.py:259 |
| `docling.datamodel.pipeline_options.TableFormerMode.FAST` | intelkb/parsers.py:260 |
| `docling.document_converter.DocumentConverter` | intelkb/parsers.py:253 |
| `docling.document_converter.PdfFormatOption` | intelkb/parsers.py:253 |

## Names intelkb uses

### `docling.datamodel.accelerator_options.AcceleratorDevice` (class)

Source: `docling/datamodel/accelerator_options.py:16`.

Signature: `AcceleratorDevice(*values)`

```text
Devices to run model inference
```

Public members:

- `AUTO` = AcceleratorDevice
- `CPU` = AcceleratorDevice (used by intelkb)
- `CUDA` = AcceleratorDevice
- `MPS` = AcceleratorDevice
- `XPU` = AcceleratorDevice

#### `AcceleratorDevice.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `AcceleratorDevice.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `AcceleratorDevice.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `AcceleratorDevice.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `AcceleratorDevice.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `AcceleratorDevice.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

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

#### `AcceleratorDevice.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `AcceleratorDevice.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `AcceleratorDevice.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `AcceleratorDevice.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `AcceleratorDevice.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `AcceleratorDevice.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `AcceleratorDevice.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `AcceleratorDevice.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `AcceleratorDevice.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `AcceleratorDevice.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `AcceleratorDevice.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `AcceleratorDevice.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `AcceleratorDevice.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `AcceleratorDevice.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `AcceleratorDevice.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `AcceleratorDevice.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `AcceleratorDevice.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `AcceleratorDevice.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `AcceleratorDevice.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `AcceleratorDevice.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `AcceleratorDevice.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `AcceleratorDevice.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `AcceleratorDevice.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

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

#### `AcceleratorDevice.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `AcceleratorDevice.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `AcceleratorDevice.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `AcceleratorDevice.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `AcceleratorDevice.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `AcceleratorDevice.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `AcceleratorDevice.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `AcceleratorDevice.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `AcceleratorDevice.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `AcceleratorDevice.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `AcceleratorDevice.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `AcceleratorDevice.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `AcceleratorDevice.startswith(...)` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `AcceleratorDevice.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `AcceleratorDevice.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `AcceleratorDevice.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `AcceleratorDevice.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `AcceleratorDevice.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `AcceleratorDevice.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `docling.datamodel.accelerator_options.AcceleratorDevice.CPU` (AcceleratorDevice)


```text
Devices to run model inference
```

### `docling.datamodel.accelerator_options.AcceleratorOptions` (class)

Source: `docling/datamodel/accelerator_options.py:26`.

Signature: `AcceleratorOptions(_case_sensitive: 'bool | None' = None, _nested_model_default_partial_update: 'bool | None' = None, _env_prefix: 'str | None' = None, _env_prefix_target: 'EnvPrefixTarget | None' = None, _env_file: 'DotenvType | None' = WindowsPath('.'), _env_file_encoding: 'str | None' = None, _env_file_depth: 'int | None' = None, _env_ignore_empty: 'bool | None' = None, _env_nested_delimiter: 'str | None' = None, _env_nested_max_split: 'int | None' = None, _env_parse_none_str: 'str | None' = None, _env_parse_enums: 'bool | None' = None, _cli_prog_name: 'str | None' = None, _cli_parse_args: 'bool | list[str] | tuple[str, ...] | None' = None, _cli_settings_source: 'CliSettingsSource[Any] | None' = None, _cli_parse_none_str: 'str | None' = None, _cli_hide_none_type: 'bool | None' = None, _cli_avoid_json: 'bool | None' = None, _cli_enforce_required: 'bool | None' = None, _cli_use_class_docs_for_groups: 'bool | None' = None, _cli_show_env_vars: 'bool | None' = None, _cli_exit_on_error: 'bool | None' = None, _cli_prefix: 'str | None' = None, _cli_flag_prefix_char: 'str | None' = None, _cli_implicit_flags: "bool | Literal['dual', 'toggle'] | None" = None, _cli_ignore_unknown_args: 'bool | None' = None, _cli_kebab_case: "bool | Literal['all', 'no_enums'] | None" = None, _cli_shortcuts: 'Mapping[str, str | list[str]] | None' = None, _secrets_dir: 'PathType | None' = None, _build_sources: 'tuple[tuple[PydanticBaseSettingsSource, ...], dict[str, Any]] | None' = None, *, num_threads: int = 4, device: Union[str, docling.datamodel.accelerator_options.AcceleratorDevice] = 'auto', cuda_use_flash_attention2: bool = False) -> None`

```text
Hardware acceleration configuration for model inference.

Can be configured via environment variables with DOCLING_ prefix.
```

Public members:


#### `AcceleratorOptions.__init__(__pydantic_self__, _case_sensitive: 'bool | None' = None, _nested_model_default_partial_update: 'bool | None' = None, _env_prefix: 'str | None' = None, _env_prefix_target: 'EnvPrefixTarget | None' = None, _env_file: 'DotenvType | None' = WindowsPath('.'), _env_file_encoding: 'str | None' = None, _env_file_depth: 'int | None' = None, _env_ignore_empty: 'bool | None' = None, _env_nested_delimiter: 'str | None' = None, _env_nested_max_split: 'int | None' = None, _env_parse_none_str: 'str | None' = None, _env_parse_enums: 'bool | None' = None, _cli_prog_name: 'str | None' = None, _cli_parse_args: 'bool | list[str] | tuple[str, ...] | None' = None, _cli_settings_source: 'CliSettingsSource[Any] | None' = None, _cli_parse_none_str: 'str | None' = None, _cli_hide_none_type: 'bool | None' = None, _cli_avoid_json: 'bool | None' = None, _cli_enforce_required: 'bool | None' = None, _cli_use_class_docs_for_groups: 'bool | None' = None, _cli_show_env_vars: 'bool | None' = None, _cli_exit_on_error: 'bool | None' = None, _cli_prefix: 'str | None' = None, _cli_flag_prefix_char: 'str | None' = None, _cli_implicit_flags: "bool | Literal['dual', 'toggle'] | None" = None, _cli_ignore_unknown_args: 'bool | None' = None, _cli_kebab_case: "bool | Literal['all', 'no_enums'] | None" = None, _cli_shortcuts: 'Mapping[str, str | list[str]] | None' = None, _secrets_dir: 'PathType | None' = None, _build_sources: 'tuple[tuple[PydanticBaseSettingsSource, ...], dict[str, Any]] | None' = None, **values: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `AcceleratorOptions.check_alternative_envvars(data: Any) -> Any`

```text
Set num_threads from the "alternative" envvar OMP_NUM_THREADS.
The alternative envvar is used only if it is valid and the regular
envvar is not set.

Notice: The standard pydantic settings mechanism with parameter
"aliases" does not provide the same functionality. In case the alias
envvar is set and the user tries to override the parameter in settings
initialization, Pydantic treats the parameter provided in __init__()
as an extra input instead of simply overwriting the evvar value for
that parameter.
```

#### `AcceleratorOptions.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `AcceleratorOptions.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `AcceleratorOptions.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `AcceleratorOptions.from_orm(obj: 'Any') -> 'Self'`


#### `AcceleratorOptions.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)

- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `AcceleratorOptions.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `AcceleratorOptions.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `AcceleratorOptions.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `AcceleratorOptions.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `AcceleratorOptions.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `AcceleratorOptions.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `AcceleratorOptions.model_post_init(self, context: 'Any', /) -> 'None'`

```text
Override this method to perform additional initialization after `__init__` and `model_construct`.
This is useful if you want to do some validation that requires the entire model to be initialized.
```

#### `AcceleratorOptions.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `AcceleratorOptions.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `AcceleratorOptions.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `AcceleratorOptions.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `AcceleratorOptions.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `AcceleratorOptions.parse_obj(obj: 'Any') -> 'Self'`


#### `AcceleratorOptions.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `AcceleratorOptions.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `AcceleratorOptions.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `AcceleratorOptions.settings_cached() -> 'Self'`

```text
Return the cached default settings instance for this settings class.

The instance is constructed on first use and reused afterwards. Subclasses are cached
separately, so caching a class does not affect its parents or children.
```

#### `AcceleratorOptions.settings_clear_cache() -> 'None'`

```text
Remove the cached default settings instance for this settings class, if any.

Only the cache entry for this exact class is removed. Subclasses keep their own cached
instances and must be cleared individually.

A `settings_cached()` call already in flight may still return the instance it was
building, so clearing does not retroactively invalidate references other threads hold.
```

#### `AcceleratorOptions.settings_customise_sources(settings_cls: 'type[BaseSettings]', init_settings: 'PydanticBaseSettingsSource', env_settings: 'PydanticBaseSettingsSource', dotenv_settings: 'PydanticBaseSettingsSource', file_secret_settings: 'PydanticBaseSettingsSource') -> 'tuple[PydanticBaseSettingsSource, ...]'`

```text
Define the sources and their order for loading the settings values.

Args:
    settings_cls: The Settings class.
    init_settings: The `InitSettingsSource` instance.
    env_settings: The `EnvSettingsSource` instance.
    dotenv_settings: The `DotEnvSettingsSource` instance.
    file_secret_settings: The `SecretsSettingsSource` instance.

Returns:
    A tuple containing the sources and their order for loading the settings values.
```

#### `AcceleratorOptions.update_forward_refs(**localns: 'Any') -> 'None'`


#### `AcceleratorOptions.validate(value: 'Any') -> 'Self'` (name used in intelkb)


#### `AcceleratorOptions.validate_device(value)`


### `docling.datamodel.base_models.InputFormat` (class)

Source: `docling/datamodel/base_models.py:98`.

Signature: `InputFormat(*values)`

```text
A document format supported by document backend parsers.
```

Public members:

- `AFP` = InputFormat
- `ASCIIDOC` = InputFormat
- `AUDIO` = InputFormat
- `BOXNOTE` = InputFormat
- `CALENDAR` = InputFormat
- `CSV` = InputFormat
- `DCLX` = InputFormat
- `DOC` = InputFormat
- `DOCX` = InputFormat
- `EBCDIC` = InputFormat
- `EMAIL` = InputFormat
- `EPUB` = InputFormat
- `HTML` = InputFormat
- `IMAGE` = InputFormat
- `IWORK_KEYNOTE` = InputFormat
- `IWORK_NUMBERS` = InputFormat
- `IWORK_PAGES` = InputFormat
- `JSON_DOCLING` = InputFormat
- `LATEX` = InputFormat
- `MD` = InputFormat
- `METS_GBS` = InputFormat
- `MHTML` = InputFormat
- `ODP` = InputFormat
- `ODS` = InputFormat
- `ODT` = InputFormat
- `PDF` = InputFormat (used by intelkb)
- `PPT` = InputFormat
- `PPTX` = InputFormat
- `RTF` = InputFormat
- `VIDEO` = InputFormat
- `VTT` = InputFormat
- `XLS` = InputFormat
- `XLSX` = InputFormat
- `XML_DOCLANG` = InputFormat
- `XML_JATS` = InputFormat
- `XML_USPTO` = InputFormat
- `XML_XBRL` = InputFormat

#### `InputFormat.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `InputFormat.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `InputFormat.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `InputFormat.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `InputFormat.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `InputFormat.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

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

#### `InputFormat.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `InputFormat.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `InputFormat.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `InputFormat.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `InputFormat.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `InputFormat.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `InputFormat.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `InputFormat.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `InputFormat.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `InputFormat.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `InputFormat.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `InputFormat.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `InputFormat.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `InputFormat.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `InputFormat.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `InputFormat.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `InputFormat.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `InputFormat.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `InputFormat.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `InputFormat.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `InputFormat.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `InputFormat.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `InputFormat.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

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

#### `InputFormat.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `InputFormat.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `InputFormat.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `InputFormat.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `InputFormat.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `InputFormat.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `InputFormat.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `InputFormat.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `InputFormat.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `InputFormat.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `InputFormat.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `InputFormat.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `InputFormat.startswith(...)` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `InputFormat.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```
- ... 5 more public members (see the source)

### `docling.datamodel.base_models.InputFormat.PDF` (InputFormat)


```text
A document format supported by document backend parsers.
```

### `docling.datamodel.pipeline_options.PdfPipelineOptions` (class)

Source: `docling/datamodel/pipeline_options.py:2393`.

Signature: `PdfPipelineOptions(*, document_timeout: float | None = None, accelerator_options: docling.datamodel.accelerator_options.AcceleratorOptions = AcceleratorOptions(num_threads=4, device='auto', cuda_use_flash_attention2=False), enable_remote_services: bool = False, allow_external_plugins: bool = False, artifacts_path: pathlib.Path | str | None = None, do_picture_classification: bool = False, picture_classification_options: docling.datamodel.picture_classification_options.DocumentPictureClassifierOptions = DocumentPictureClassifierOptions(engine_options=TransformersImageClassificationEngineOptions(engine_type=<ImageClassificationEngineType.TRANSFORMERS: 'transformers'>, top_k=None, torch_dtype=None, compile_model=False), model_spec=ImageClassificationModelSpec(name='document_figure_classifier_v2', repo_id='docling-project/DocumentFigureClassifier-v2.5', revision='main', engine_overrides={})), do_picture_description: bool = False, picture_description_options: docling.datamodel.pipeline_options.PictureDescriptionBaseOptions = PictureDescriptionVlmEngineOptions(batch_size=8, scale=2.0, picture_area_threshold=0.05, classification_allow=None, classification_deny=None, classification_min_confidence=0.0, engine_options=AutoInlineVlmEngineOptions(engine_type=<VlmEngineType.AUTO_INLINE: 'auto_inline'>, prefer_vllm=False, trust_remote_code=False), model_spec=VlmModelSpec(name='SmolVLM-256M-Instruct', default_repo_id='HuggingFaceTB/SmolVLM-256M-Instruct', revision='main', prompt='Describe this image in a few sentences.', response_format=<ResponseFormat.PLAINTEXT: 'plaintext'>, supported_engines=None, engine_overrides={<VlmEngineType.MLX: 'mlx'>: EngineModelConfig(repo_id='moot20/SmolVLM-256M-Instruct-MLX', revision=None, torch_dtype=None, min_engine_version=None, extra_config={}), <VlmEngineType.TRANSFORMERS: 'transformers'>: EngineModelConfig(repo_id=None, revision=None, torch_dtype='bfloat16', min_engine_version=None, extra_config={'transformers_model_type': <TransformersModelType.AUTOMODEL_IMAGETEXTTOTEXT: 'automodel-imagetexttotext'>})}, api_overrides={<VlmEngineType.API_LMSTUDIO: 'api_lmstudio'>: ApiModelConfig(params={'model': 'smolvlm-256m-instruct'}, timeout=None, concurrency=None)}, trust_remote_code=False, stop_strings=[], temperature=0.0, max_new_tokens=4096, extra_generation_config={}), prompt='Describe this image in a few sentences.', generation_config={'max_new_tokens': 200, 'do_sample': False}), do_chart_extraction: bool = False, chart_extraction_options: docling.datamodel.chart_extraction_options.ChartExtractionVlmEngineOptions = ChartExtractionVlmEngineOptions(engine_options=AutoInlineVlmEngineOptions(engine_type=<VlmEngineType.AUTO_INLINE: 'auto_inline'>, prefer_vllm=False, trust_remote_code=False), model_spec=VlmModelSpec(name='Granite-Vision-4.1-4B', default_repo_id='ibm-granite/granite-vision-4.1-4b', revision='dd48e97503de471803850df70843cf9eb5da8712', prompt='<chart2csv>', response_format=<ResponseFormat.PLAINTEXT: 'plaintext'>, supported_engines={<VlmEngineType.MLX: 'mlx'>, <VlmEngineType.API_OLLAMA: 'api_ollama'>, <VlmEngineType.API_LMSTUDIO: 'api_lmstudio'>, <VlmEngineType.TRANSFORMERS: 'transformers'>, <VlmEngineType.API_OPENAI: 'api_openai'>}, engine_overrides={<VlmEngineType.TRANSFORMERS: 'transformers'>: EngineModelConfig(repo_id=None, revision=None, torch_dtype='bfloat16', min_engine_version=None, extra_config={'transformers_model_type': <TransformersModelType.AUTOMODEL_IMAGETEXTTOTEXT: 'automodel-imagetexttotext'>}), <VlmEngineType.MLX: 'mlx'>: EngineModelConfig(repo_id=None, revision=None, torch_dtype=None, min_engine_version='0.7.0', extra_config={})}, api_overrides={<VlmEngineType.API_LMSTUDIO: 'api_lmstudio'>: ApiModelConfig(params={'model': 'granite-vision-4.1-4b'}, timeout=None, concurrency=None), <VlmEngineType.API_OLLAMA: 'api_ollama'>: ApiModelConfig(params={'model': 'granite-vision-4.1-4b'}, timeout=None, concurrency=None), <VlmEngineType.API_OPENAI: 'api_openai'>: ApiModelConfig(params={'model': 'granite-vision-4.1-4b'}, timeout=None, concurrency=None)}, trust_remote_code=True, stop_strings=[], temperature=0.0, max_new_tokens=4096, extra_generation_config={}), chart2csv=True, chart2summary=False, chart2code=False, scale=4.0, output_format=<ChartExtractionOutputFormat.GRANITE_VISION_CHARTS: 'granite_vision_charts'>, use_natural_language_prompts=False), do_media_conversion: bool = False, keep_media: bool = False, media_asr_options: docling.datamodel.pipeline_options_asr_model.InlineAsrOptions = InlineAsrNativeWhisperOptions(kind='inline_model_options', repo_id='tiny', verbose=True, timestamps=True, temperature=0.0, max_new_tokens=256, max_time_chunk=30.0, torch_dtype=None, supported_devices=[<AcceleratorDevice.CPU: 'cpu'>, <AcceleratorDevice.CUDA: 'cuda'>], inference_framework=<InferenceAsrFramework.WHISPER: 'whisper'>, language=None, word_timestamps=True, beam_size=None, condition_on_previous_text=None), images_scale: float = 1.0, generate_page_images: bool = False, generate_picture_images: bool = False, do_table_structure: bool = True, extract_form_fields: bool = False, do_ocr: bool = True, do_code_enrichment: bool = False, do_formula_enrichment: bool = False, force_backend_text: bool = False, table_structure_options: docling.datamodel.pipeline_options.BaseTableStructureOptions = TableStructureOptions(do_cell_matching=True, mode=<TableFormerMode.ACCURATE: 'accurate'>), ocr_options: docling.datamodel.pipeline_options.OcrOptions = OcrAutoOptions(mode=<OcrMode.DEFAULT: 'default'>, lang=[], scale=3.0, replace_broken_text_layer=False, force_full_page_ocr=False), layout_options: docling.datamodel.pipeline_options.BaseLayoutOptions = <factory>, code_formula_options: docling.datamodel.pipeline_options.CodeFormulaVlmOptions = CodeFormulaVlmOptions(engine_options=AutoInlineVlmEngineOptions(engine_type=<VlmEngineType.AUTO_INLINE: 'auto_inline'>, prefer_vllm=False, trust_remote_code=False), model_spec=VlmModelSpec(name='CodeFormulaV2', default_repo_id='docling-project/CodeFormulaV2', revision='main', prompt='', response_format=<ResponseFormat.PLAINTEXT: 'plaintext'>, supported_engines=None, engine_overrides={<VlmEngineType.TRANSFORMERS: 'transformers'>: EngineModelConfig(repo_id=None, revision=None, torch_dtype=None, min_engine_version=None, extra_config={'transformers_model_type': <TransformersModelType.AUTOMODEL_IMAGETEXTTOTEXT: 'automodel-imagetexttotext'>, 'extra_generation_config': {'skip_special_tokens': False}, 'torch_dtype': 'bfloat16'})}, api_overrides={}, trust_remote_code=False, stop_strings=['</doctag>', '<end_of_utterance>'], temperature=0.0, max_new_tokens=4096, extra_generation_config={}), scale=2.0, max_size=None, extract_code=True, extract_formulas=True, expansion_factor=0.18, stop_on_repetition=True), use_embedded_picture_images: bool = False, generate_table_images: bool = False, generate_parsed_pages: bool = False, use_reading_order_separators: bool = True, heading_hierarchy_options: docling.datamodel.pipeline_options.HeadingHierarchyOptions = HeadingHierarchyOptions(enabled=False, use_bookmarks=True, use_numbering=True, use_style=True, use_font_style=True, style_size_tolerance=0.05, numbering_schemes=None, numbering_keywords={}, numbering_number_words=[], max_level=6, bookmark_match_threshold=0.8), script_position_options: docling.datamodel.pipeline_options.ScriptPositionOptions = ScriptPositionOptions(enabled=False), ocr_batch_size: int = 4, layout_batch_size: int = 4, table_batch_size: int = 4, batch_polling_interval_seconds: float = 0.5, queue_max_size: int = 100, stage_shutdown_timeout_seconds: float = 15.0) -> None`

```text
Configuration options for the PDF document processing pipeline.

Notes:
    - Enabling multiple features (OCR, table structure, formulas) increases the processing time significantly.
        Enable only necessary features for your use case.
    - For production systems processing large document volumes, implement a timeout protection (for instance, 90-120
        seconds via `document_timeout` parameter).
    - OCR requires a system installation of engines (Tesseract, EasyOCR). Verify the installation before enabling
        OCR via `do_ocr=True`.
    - RapidOCR has known issues with read-only filesystems (e.g., Databricks). Consider Tesseract or alternative
        backends for distributed systems.

See Also:
    - `examples/pipeline_options_advanced.py`: Comprehensive configuration examples.
```

Public members:


#### `PdfPipelineOptions.__init__(self, /, **data: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `PdfPipelineOptions.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `PdfPipelineOptions.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `PdfPipelineOptions.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `PdfPipelineOptions.from_orm(obj: 'Any') -> 'Self'`

- `generate_table_images` = _DeprecatedFieldDescriptor

#### `PdfPipelineOptions.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)

- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `PdfPipelineOptions.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `PdfPipelineOptions.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `PdfPipelineOptions.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `PdfPipelineOptions.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `PdfPipelineOptions.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `PdfPipelineOptions.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `PdfPipelineOptions.model_post_init(self, context: 'Any', /) -> 'None'`

```text
Override this method to perform additional initialization after `__init__` and `model_construct`.
This is useful if you want to do some validation that requires the entire model to be initialized.
```

#### `PdfPipelineOptions.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `PdfPipelineOptions.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `PdfPipelineOptions.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `PdfPipelineOptions.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `PdfPipelineOptions.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `PdfPipelineOptions.parse_obj(obj: 'Any') -> 'Self'`


#### `PdfPipelineOptions.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `PdfPipelineOptions.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `PdfPipelineOptions.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `PdfPipelineOptions.update_forward_refs(**localns: 'Any') -> 'None'`


#### `PdfPipelineOptions.validate(value: 'Any') -> 'Self'` (name used in intelkb)


### `docling.datamodel.pipeline_options.TableFormerMode` (class)

Source: `docling/datamodel/pipeline_options.py:127`.

Signature: `TableFormerMode(*values)`

```text
Operating modes for TableFormer table structure extraction model.

Controls the trade-off between processing speed and extraction accuracy.
Choose based on your performance requirements and document complexity.

Attributes:
    FAST: Fast mode prioritizes speed over precision. Suitable for simple tables or high-volume
        processing.
    ACCURATE: Accurate mode provides higher quality results with slower processing. Recommended for complex
        tables and production use.
```

Public members:

- `ACCURATE` = TableFormerMode
- `FAST` = TableFormerMode (used by intelkb)

#### `TableFormerMode.__init__(self, *args, **kwds)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `TableFormerMode.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `TableFormerMode.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `TableFormerMode.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `TableFormerMode.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `TableFormerMode.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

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

#### `TableFormerMode.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `TableFormerMode.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `TableFormerMode.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `TableFormerMode.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `TableFormerMode.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `TableFormerMode.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `TableFormerMode.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `TableFormerMode.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `TableFormerMode.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `TableFormerMode.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `TableFormerMode.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `TableFormerMode.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `TableFormerMode.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `TableFormerMode.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `TableFormerMode.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `TableFormerMode.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `TableFormerMode.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `TableFormerMode.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `TableFormerMode.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `TableFormerMode.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `TableFormerMode.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `TableFormerMode.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `TableFormerMode.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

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

#### `TableFormerMode.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `TableFormerMode.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `TableFormerMode.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `TableFormerMode.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `TableFormerMode.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `TableFormerMode.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `TableFormerMode.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `TableFormerMode.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `TableFormerMode.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `TableFormerMode.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `TableFormerMode.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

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

#### `TableFormerMode.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `TableFormerMode.startswith(...)` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `TableFormerMode.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `TableFormerMode.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `TableFormerMode.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `TableFormerMode.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `TableFormerMode.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `TableFormerMode.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `docling.datamodel.pipeline_options.TableFormerMode.FAST` (TableFormerMode)


```text
Operating modes for TableFormer table structure extraction model.

Controls the trade-off between processing speed and extraction accuracy.
Choose based on your performance requirements and document complexity.

Attributes:
    FAST: Fast mode prioritizes speed over precision. Suitable for simple tables or high-volume
        processing.
    ACCURATE: Accurate mode provides higher quality results with slower processing. Recommended for complex
        tables and production use.
```

### `docling.document_converter.DocumentConverter` (class)

Source: `docling/document_converter.py:555`.

Signature: `DocumentConverter(allowed_formats: Optional[list[docling.datamodel.base_models.InputFormat]] = None, format_options: Optional[dict[docling.datamodel.base_models.InputFormat, docling.document_converter.FormatOption]] = None, progress_callback: Optional[Callable[[Annotated[Union[docling.datamodel.progress.DocumentStartedProgress, docling.datamodel.progress.PhaseStartedProgress, docling.datamodel.progress.PageCompletedProgress, docling.datamodel.progress.EnrichmentProgress, docling.datamodel.progress.DocumentCompletedProgress], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]], NoneType]] = None, show_progress: bool = False) -> None`

```text
Convert documents of various input formats to Docling documents.

`DocumentConverter` is the main entry point for converting documents in Docling.
It handles various input formats (PDF, DOCX, PPTX, images, HTML, Markdown, etc.)
and provides both single-document and batch conversion capabilities.

The conversion methods return a `ConversionResult` instance for each document,
which wraps a `DoclingDocument` object if the conversion was successful, along
with metadata about the conversion process.

Attributes:
    allowed_formats: Allowed input formats.
    format_to_options: Mapping of formats to their options.
    initialized_pipelines: Cache of initialized pipelines keyed by
        (pipeline class, options hash).
```

Public members:


#### `DocumentConverter.__init__(self, allowed_formats: Optional[list[docling.datamodel.base_models.InputFormat]] = None, format_options: Optional[dict[docling.datamodel.base_models.InputFormat, docling.document_converter.FormatOption]] = None, progress_callback: Optional[Callable[[Annotated[Union[docling.datamodel.progress.DocumentStartedProgress, docling.datamodel.progress.PhaseStartedProgress, docling.datamodel.progress.PageCompletedProgress, docling.datamodel.progress.EnrichmentProgress, docling.datamodel.progress.DocumentCompletedProgress], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]], NoneType]] = None, show_progress: bool = False) -> None` (name used in intelkb)

```text
Initialize the converter based on format preferences.

Args:
    allowed_formats: List of allowed input formats. By default, any
        format supported by Docling is allowed.
    format_options: Dictionary of format-specific options.
    progress_callback: Optional callable that receives progress events
        (see `docling.datamodel.progress`) while documents convert:
        document start and end for every input, pipeline phases, and
        page and enrichment-item counts where they apply. It receives
        the events of every call; `convert` and `convert_all` also take
        a callback for one call. Exceptions it raises are logged and
        ignored. With
        `settings.perf.doc_batch_concurrency > 1` it is called from
        several threads at once and must be thread-safe.
    show_progress: Print progress to stderr with the built-in
        `ProgressPrinter`, without writing a callback. Can be combined
        with `progress_callback`.

Examples:
    Create a converter with default settings (all formats allowed):

    >>> converter = DocumentConverter()

    Allow only PDF and DOCX formats:

    >>> from docling.datamodel.base_models import InputFormat
    >>> converter = DocumentConverter(
    ...     allowed_formats=[InputFormat.PDF, InputFormat.DOCX]
    ... )

    Customize pipeline options for PDF:

    >>> from docling.datamodel.pipeline_options import PdfPipelineOptions
    >>> converter = DocumentConverter(
    ...     format_options={
    ...
... (docstring cut; full text in the package source or upstream/)
```

#### `DocumentConverter.convert(self, source: Union[pathlib.Path, str, docling_core.types.io.DocumentStream, docling.datamodel.base_models.HttpSource], headers: Optional[dict[str, str]] = None, raises_on_error: bool = True, max_num_pages: int = 9223372036854775807, max_file_size: int = 9223372036854775807, page_range: Annotated[Tuple[int, int], AfterValidator(func=<function _validate_page_range at 0x00000185A62E3D80>)] = (1, 9223372036854775807), max_zip_member_size: int = 268435456, max_zip_expanded_size: int = 1073741824, max_zip_member_count: int = 10000, progress_callback: Optional[Callable[[Annotated[Union[docling.datamodel.progress.DocumentStartedProgress, docling.datamodel.progress.PhaseStartedProgress, docling.datamodel.progress.PageCompletedProgress, docling.datamodel.progress.EnrichmentProgress, docling.datamodel.progress.DocumentCompletedProgress], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]], NoneType]] = None) -> docling.datamodel.document.ConversionResult` (name used in intelkb)

```text
Convert one document fetched from a file path, URL, or DocumentStream.

A generic ZIP archive can contain multiple documents. Use ``convert_all``
for such archives. This method raises ``ConversionError`` instead of
silently returning only the first converted member.

Note: If the document content is given as a string (Markdown or HTML
content), use the `convert_string` method.

Args:
    source: Source of input document given as file path, URL,
        DocumentStream, or HttpSource (a URL bundled with its own headers).
    headers: Optional headers given as a dictionary of string key-value pairs,
        in case of URL input source. Ignored for HttpSource inputs, which
        carry their own headers (these override the batch headers per key).
    raises_on_error: Whether to raise an error on the first conversion failure.
        If False, errors are captured in the ConversionResult objects.
    max_num_pages: Maximum number of pages accepted per document.
        Documents exceeding this number will not be converted.
    max_file_size: Maximum file size to convert.
    page_range: Range of pages to convert.
    max_zip_member_size: Maximum size in bytes of one member of a ZIP
        archive that is expanded into documents. Larger members are
        not converted.
    max_zip_expanded_size: Maximum total size in bytes of the members
        read from a ZIP archive that is expanded into documents.
    max_zip_member_count: Maximum number of members in a ZIP archive
        t
... (docstring cut; full text in the package source or upstream/)
```

#### `DocumentConverter.convert_all(self, source: collections.abc.Iterable[typing.Union[pathlib.Path, str, docling_core.types.io.DocumentStream, docling.datamodel.base_models.HttpSource]], headers: Optional[dict[str, str]] = None, raises_on_error: bool = True, max_num_pages: int = 9223372036854775807, max_file_size: int = 9223372036854775807, page_range: Annotated[Tuple[int, int], AfterValidator(func=<function _validate_page_range at 0x00000185A62E3D80>)] = (1, 9223372036854775807), max_zip_member_size: int = 268435456, max_zip_expanded_size: int = 1073741824, max_zip_member_count: int = 10000, progress_callback: Optional[Callable[[Annotated[Union[docling.datamodel.progress.DocumentStartedProgress, docling.datamodel.progress.PhaseStartedProgress, docling.datamodel.progress.PageCompletedProgress, docling.datamodel.progress.EnrichmentProgress, docling.datamodel.progress.DocumentCompletedProgress], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]], NoneType]] = None) -> collections.abc.Iterator[docling.datamodel.document.ConversionResult]`

```text
Convert multiple documents from file paths, URLs, or DocumentStreams.

Args:
    source: Source of input documents given as an iterable of file paths, URLs,
        DocumentStreams, or HttpSources (a URL bundled with its own headers).
    headers: Optional headers given as a (single) dictionary of string
        key-value pairs, in case of URL input source. Per-source HttpSource
        headers override these (merged per key) for that source only.
    raises_on_error: Whether to raise an error on the first conversion failure.
    max_num_pages: Maximum number of pages accepted per document.
        Documents exceeding this number will not be converted.
    max_file_size: Maximum file size in bytes. Documents exceeding this
        limit will be skipped.
    page_range: Range of pages to convert in each document.
    max_zip_member_size: Maximum size in bytes of one member of a ZIP
        archive that is expanded into documents. Members exceeding this
        limit will be skipped.
    max_zip_expanded_size: Maximum total size in bytes of the members
        read from a ZIP archive that is expanded into documents. Members
        exceeding the remaining budget will be skipped.
    max_zip_member_count: Maximum number of members in a ZIP archive
        that is expanded into documents. A larger archive will be
        skipped as a whole.
    progress_callback: Optional callable that receives the progress
        events of this call only, on top of the converter-level
        `
... (docstring cut; full text in the package source or upstream/)
```

#### `DocumentConverter.convert_string(self, content: str, format: docling.datamodel.base_models.InputFormat, name: Optional[str] = None, progress_callback: Optional[Callable[[Annotated[Union[docling.datamodel.progress.DocumentStartedProgress, docling.datamodel.progress.PhaseStartedProgress, docling.datamodel.progress.PageCompletedProgress, docling.datamodel.progress.EnrichmentProgress, docling.datamodel.progress.DocumentCompletedProgress], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]], NoneType]] = None) -> docling.datamodel.document.ConversionResult`

```text
Convert a document given as a string using the specified format.

        Only Markdown (`InputFormat.MD`), HTML (`InputFormat.HTML`), and DocLang
        (`InputFormat.XML_DOCLANG`) formats are supported. The content is wrapped
        in a `DocumentStream` and passed to the main conversion pipeline.

        Args:
            content: The document content as a string.
            format: The format of the input content.
            name: The filename to associate with the document. If not provided, a
                timestamp-based name is generated. The appropriate file extension is
                appended if missing.
            progress_callback: Optional callable that receives the progress
                events of this call only, on top of the converter-level
                `progress_callback`. Use it when one converter serves several
                callers, e.g. the tasks of a service.

        Returns:
            The conversion result, which contains a `DoclingDocument` in the `document`
                attribute, and metadata about the conversion process.

        Raises:
            ValueError: If format is not supported by `convert_string`.
            ConversionError: An error occurred during conversion.

        Examples:
            Convert a Markdown string:

            >>> from docling.datamodel.base_models import InputFormat
            >>> converter = DocumentConverter()
            >>> result = converter.convert_string(
            ...     "# Title
So
... (docstring cut; full text in the package source or upstream/)
```

#### `DocumentConverter.initialize_pipeline(self, format: docling.datamodel.base_models.InputFormat)`

```text
Initialize the conversion pipeline for the selected format.

Args:
    format: The input format for which to initialize the pipeline.

Raises:
    ConversionError: If no pipeline could be initialized for the
        given format.
    RuntimeError: If `artifacts_path` is set in
        `docling.datamodel.settings.settings` when required by
        the pipeline, but points to a non-directory file.
    FileNotFoundError: If local model files are not found.
```

### `docling.document_converter.PdfFormatOption` (class)

Source: `docling/document_converter.py:346`.

Signature: `PdfFormatOption(*, pipeline_options: docling.datamodel.pipeline_options.PipelineOptions | None = None, backend: Type[docling.backend.abstract_backend.AbstractDocumentBackend] = <class 'docling.backend.docling_parse_backend.ThreadedDoclingParseDocumentBackend'>, pipeline_cls: Type = <class 'docling.pipeline.standard_pdf_pipeline.StandardPdfPipeline'>, backend_options: Optional[docling.datamodel.backend_options.PdfBackendOptions] = None) -> None`

```text
Base class for format options used by _DocumentConversionInput.
```

Public members:


#### `PdfFormatOption.__init__(self, /, **data: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `PdfFormatOption.backend_options_for_input(self, source: pathlib.Path | str | docling_core.types.io.DocumentStream) -> Optional[Annotated[Union[docling.datamodel.backend_options.DeclarativeBackendOptions, docling.datamodel.backend_options.AsciiDocBackendOptions, docling.datamodel.backend_options.CalendarBackendOptions, docling.datamodel.backend_options.CsvBackendOptions, docling.datamodel.backend_options.EbcdicBackendOptions, docling.datamodel.backend_options.EpubBackendOptions, docling.datamodel.backend_options.HTMLBackendOptions, docling.datamodel.backend_options.JatsBackendOptions, docling.datamodel.backend_options.MarkdownBackendOptions, docling.datamodel.backend_options.PdfBackendOptions, docling.datamodel.backend_options.ThreadedDoclingParseBackendOptions, docling.datamodel.backend_options.MetsGbsBackendOptions, docling.datamodel.backend_options.IWorkBackendOptions, docling.datamodel.backend_options.MsExcelBackendOptions, docling.datamodel.backend_options.MsPowerpointBackendOptions, docling.datamodel.backend_options.MsWordBackendOptions, docling.datamodel.backend_options.OdsBackendOptions, docling.datamodel.backend_options.LatexBackendOptions, docling.datamodel.backend_options.EmailBackendOptions, docling.datamodel.backend_options.XBRLBackendOptions], FieldInfo(annotation=NoneType, required=True, discriminator='kind')]]`


#### `PdfFormatOption.configure_embedded_picture_images(self) -> Self`


#### `PdfFormatOption.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `PdfFormatOption.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `PdfFormatOption.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `PdfFormatOption.from_orm(obj: 'Any') -> 'Self'`


#### `PdfFormatOption.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)

- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `PdfFormatOption.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `PdfFormatOption.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `PdfFormatOption.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `PdfFormatOption.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `PdfFormatOption.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `PdfFormatOption.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `PdfFormatOption.model_post_init(self, context: 'Any', /) -> 'None'`

```text
Override this method to perform additional initialization after `__init__` and `model_construct`.
This is useful if you want to do some validation that requires the entire model to be initialized.
```

#### `PdfFormatOption.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `PdfFormatOption.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `PdfFormatOption.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `PdfFormatOption.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `PdfFormatOption.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `PdfFormatOption.parse_obj(obj: 'Any') -> 'Self'`


#### `PdfFormatOption.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `PdfFormatOption.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `PdfFormatOption.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `PdfFormatOption.set_optional_field_default(self) -> Self`


#### `PdfFormatOption.update_forward_refs(**localns: 'Any') -> 'None'`


#### `PdfFormatOption.validate(value: 'Any') -> 'Self'` (name used in intelkb)



## Related classes (returned by the names above)

### `docling.datamodel.document.ConversionResult` (class)

Source: `docling/datamodel/document.py:612`.

Signature: `ConversionResult(*, version: docling.datamodel.document.DoclingVersion = DoclingVersion(docling_version='2.156.0', docling_slim_version='2.156.0', docling_core_version='2.109.0', docling_ibm_models_version='4.0.5', docling_parse_version='7.28.0', platform_str='Windows-2025Server-10.0.26100-SP0', py_impl_version='cpython-312', py_lang_version='3.12.10'), timestamp: Optional[str] = None, status: docling.datamodel.base_models.ConversionStatus = <ConversionStatus.PENDING: 'pending'>, errors: list[docling.datamodel.base_models.ErrorItem] = [], pages: list[docling.datamodel.base_models.Page] = [], timings: dict[str, docling.utils.profiling.ProfilingItem] = {}, confidence: docling.datamodel.base_models.ConfidenceReport = <factory>, document: docling_core.types.doc.document.DoclingDocument = DoclingDocument(schema_name='DoclingDocument', version='1.12.0', name='dummy', origin=None, furniture=GroupItem(self_ref='#/furniture', parent=None, children=[], content_layer=<ContentLayer.FURNITURE: 'furniture'>, meta=None, name='_root_', label=<GroupLabel.UNSPECIFIED: 'unspecified'>), body=GroupItem(self_ref='#/body', parent=None, children=[], content_layer=<ContentLayer.BODY: 'body'>, meta=None, name='_root_', label=<GroupLabel.UNSPECIFIED: 'unspecified'>), groups=[], texts=[], pictures=[], tables=[], key_value_items=[], form_items=[], field_regions=[], field_items=[], tracks=[], pages={}), input: docling.datamodel.document.InputDocument, assembled: docling.datamodel.base_models.AssembledUnit = AssembledUnit(elements=[], body=[], headers=[])) -> None`

```text
!!! abstract "Usage Documentation"
    [Models](../concepts/models.md)

A base class for creating Pydantic models.

Attributes:
    __class_vars__: The names of the class variables defined on the model.
    __private_attributes__: Metadata about the private attributes of the model.
    __signature__: The synthesized `__init__` [`Signature`][inspect.Signature] of the model.

    __pydantic_complete__: Whether model building is completed, or if there are still undefined fields.
    __pydantic_core_schema__: The core schema of the model.
    __pydantic_custom_init__: Whether the model has a custom `__init__` function.
    __pydantic_decorators__: Metadata containing the decorators defined on the model.
        This replaces `Model.__validators__` and `Model.__root_validators__` from Pydantic V1.
    __pydantic_generic_metadata__: A dictionary containing metadata about generic Pydantic models.
        The `origin` and `args` items map to the [`__origin__`][genericalias.__origin__]
        and [`__args__`][genericalias.__args__] attributes of [generic aliases][types-genericalias],
        and the `parameter` item maps to the `__parameter__` attribute of generic classes.
    __pydantic_parent_namespace__: Parent namespace of the model, used for automatic rebuilding of models.
    __pydantic_post_init__: The name of the post-init method for the model, if defined.
    __pydantic_root_model__: Whether the model is a [`RootModel`][pydantic.root_model.RootModel].
    __pydantic_serializer__: The `pydantic-core` `SchemaSerializer` used to dump instances of the model.
    __pydantic_validator__: The `pydantic-core` `SchemaValidator` used to validate instances of the model.

    __pydantic_fields__: A dictionary of field names and their corresponding [`FieldInfo`][pydantic.fields.FieldInfo] objects.
    __pydantic_computed_fields__: A dictionary of computed field names and their corresponding [`ComputedFieldInfo`][pydantic.fields.ComputedFieldInfo] objects.

    __pydantic_extra__: A dictionary containing extra values, if [`extra`][pydantic.config.ConfigDict.extra]
        is set to `'allow'`.
    __pydantic_fields_set__: The names of fields explicitly set during instantiation.
    __pydantic_private__: Values of private attributes set on the model instance.
```

Public members:


#### `ConversionResult.__init__(self, /, **data: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `ConversionResult.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `ConversionResult.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `ConversionResult.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `ConversionResult.from_orm(obj: 'Any') -> 'Self'`


#### `ConversionResult.has_errors(self, category: Optional[docling.datamodel.base_models.FailureCategory] = None) -> bool`

```text
Whether any error was recorded.

Args:
    category: If given, only errors of this category count; otherwise
        any recorded error qualifies.
```

#### `ConversionResult.has_inference_errors(self) -> bool`

```text
Whether any error has category INFERENCE_FAILURE.
```

#### `ConversionResult.has_parse_errors(self) -> bool`

```text
Whether any error has category BACKEND_FAILURE (backend/parse failure).
```

#### `ConversionResult.has_timeout_errors(self) -> bool`

```text
Whether any error has category TIMEOUT.
```

#### `ConversionResult.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)


#### `ConversionResult.load(filename: Union[str, pathlib.Path]) -> 'ConversionAssets'` (name used in intelkb)

```text
Load a ConversionAssets.
```
- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `ConversionResult.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `ConversionResult.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `ConversionResult.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `ConversionResult.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `ConversionResult.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `ConversionResult.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `ConversionResult.model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`

```text
This function is meant to behave like a BaseModel method to initialize private attributes.

It takes context as an argument since that's what pydantic-core passes when calling it.

Args:
    self: The BaseModel instance.
    context: The context.
```

#### `ConversionResult.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `ConversionResult.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `ConversionResult.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `ConversionResult.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `ConversionResult.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `ConversionResult.parse_obj(obj: 'Any') -> 'Self'`


#### `ConversionResult.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `ConversionResult.save(self, *, filename: Union[str, pathlib.Path], indent: Optional[int] = 2)` (name used in intelkb)

```text
Serialize the full ConversionAssets to JSON.
```

#### `ConversionResult.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `ConversionResult.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `ConversionResult.update_forward_refs(**localns: 'Any') -> 'None'`


#### `ConversionResult.validate(value: 'Any') -> 'Self'` (name used in intelkb)



## Modules intelkb imports from: public names

### `docling`

```text
Docling: parse documents and convert them to a unified representation.
```


### `docling.datamodel.accelerator_options`

- `AcceleratorDevice` (class): Devices to run model inference
- `AcceleratorOptions` (class): Hardware acceleration configuration for model inference.
- `Union(*args, **kwds)` (function): Union type; Union[X, Y] means either X or Y.

### `docling.datamodel.base_models`

- `AbstractDocumentBackend` (class): Helper class that provides a standard way to create an ABC using inheritance.
- `ApiImageRequestResult` (class): Image API response with optional provider usage metadata.
- `ApiImageStreamingRequestResult` (class): Streaming image API response with optional provider usage metadata.
- `AssembledUnit` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `BaseFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `BasePageElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `BoundingBox` (class): BoundingBox.
- `Cluster` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `CodeLanguageLabel` (class): CodeLanguageLabel.
- `ConfidenceReport` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `ContainerElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `ConversionStatus` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `DocInputType` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `DocItemLabel` (class): DocItemLabel.
- `DoclingComponentType` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `DocumentStream` (class): Wrapper class for a bytes stream with a filename.
- `EquationPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `ErrorItem` (class): Structured error information from document conversion.
- `FailureCategory` (class): Error category shared by task-scope (``PublicFailureInfo``) and document/page-scope (``ErrorItem``) errors, so the jobkit bridge can pass one to the other without translation.
- `FieldItemPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FieldRegionElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FieldValuePrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FigureClassificationPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FigureElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FormFieldPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `FormatToExtensions` (dict)
- `FormatToMimeType` (dict)
- `HttpSource` (class): A remote document source: a URL bundled with the headers used to fetch it.
- `InputFormat` (class): A document format supported by document backend parsers.
- `ItemAndImageEnrichmentElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `LayoutPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `Literal(*args, **kwds)` (function): Special typing form to define literal types (a.k.a. value types).
- `MimeTypeToFormat` (dict)
- `NemotronParseInference` (class): Per-page model request counts, including unsuccessful crop requests.
- `NodeItem` (class): NodeItem.
- `OpenAiApiResponse` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiChatMessage` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiResponseChoice` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiResponseLogprobs` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiResponseUsage` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiTokenLogprob` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `OpenAiTopLogprob` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `Optional(*args, **kwds)` (function): Optional[X] is equivalent to Union[X, None].
- `Orientation` (class): Counter-clockwise rotation of a table on the page, in degrees.
- `OutputFormat` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `Page` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `PageConfidenceScores` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `PageElement(*args, **kwargs)` (function)
- `PagePredictions` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `PictureDataType(*args, **kwargs)` (function): Runtime representation of an annotated type.
- `PipelineOptions` (class): Base configuration for document processing pipelines.
- `PydanticSerCtxKey` (class): Pydantic serialization context keys.
- `QualityGrade` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `SegmentedPdfPage` (class): Extended segmented page model specific to PDF documents.
- `Size` (class): Size.
- `TYPE_CHECKING` (bool)
- `Table` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `TableCell` (class): A cell of a table, positioned in the table grid by row and column offsets.
- `TableFieldPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `TableStructurePrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `TextCell` (class): Model representing a text cell with positioning and content information.
- `TextElement` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `Type(*args, **kwargs)` (function): Deprecated alias to builtins.type.
- `Union(*args, **kwds)` (function): Union type; Union[X, Y] means either X or Y.
- `VlmPrediction` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `VlmPredictionToken` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `VlmStopReason` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `round_pydantic_float(val: float, ctx: Any, precision_ctx_key: docling_core.types.doc.base.PydanticSerCtxKey) -> float` (function): Round float, provided the precision is available in the context.

### `docling.datamodel.pipeline_options`

- `AcceleratorDevice` (class): Devices to run model inference
- `AcceleratorOptions` (class): Hardware acceleration configuration for model inference.
- `ApiAsrOptions` (class): Configuration for transcription by a remote, OpenAI-compatible service.
- `ApiVlmOptions` (class): Configuration for API-based vision-language model services.
- `AsrPipelineOptions` (class): Configuration options for the Automatic Speech Recognition (ASR) pipeline.
- `BaseLayoutOptions` (class): Base options for document layout analysis models.
- `BaseLayoutPostprocessorOptions` (class): Algorithm parameters consumed by ``LayoutPostprocessor``.
- `BaseObjectDetectionEngineOptions` (class): Base configuration shared across object-detection engines.
- `BaseOptions` (class): Base class for all pipeline option models.
- `BaseTableStructureOptions` (class): Base options for table structure extraction models.
- `BaseVlmEngineOptions` (class): Base configuration for VLM inference engines.
- `ChartExtractionModelKind` (class): Deprecated — use ``ChartExtractionVlmEngineOptions.from_preset()`` instead.
- `ChartExtractionModelOptions` (class): Deprecated — use ``ChartExtractionVlmEngineOptions`` instead.
- `ChartExtractionVlmEngineOptions` (class): Configuration for the chart extraction enrichment stage.
- `ClassVar(*args, **kwds)` (function): Special type construct to mark class variables.
- `CodeFormulaVlmOptions` (class): Configuration for VLM-based code and formula extraction.
- `ConvertPipelineOptions` (class): Base configuration for document conversion pipelines.
- `DEFAULT_NUMBERING_SCHEMES` (tuple)
- `DOCLING_LAYOUT_EGRET_LARGE` (LayoutModelConfig)
- `DOCLING_LAYOUT_EGRET_MEDIUM` (LayoutModelConfig)
- `DOCLING_LAYOUT_EGRET_XLARGE` (LayoutModelConfig)
- `DOCLING_LAYOUT_HERON` (LayoutModelConfig)
- `DOCLING_LAYOUT_HERON_101` (LayoutModelConfig)
- `DOCLING_LAYOUT_V2` (LayoutModelConfig)
- `DocLangOptions` (class): What a Granite Docling v2 model extracts from each page.
- `DocLangTask` (class): A task that Granite Docling v2 can do on a page: ``<doclang> [<task>, ...]``.
- `DocumentPictureClassifierOptions` (class): Options for configuring the DocumentPictureClassifier stage.
- `EasyOcrOptions` (class): Configuration for EasyOCR engine.
- `ExtractionPromptStyle` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `GRANITE_VISION_4_1_TRANSFORMERS` (InlineVlmOptions)
- `GraniteVisionTableStructureOptions` (class): Options for the table structure model using Granite Vision (VLM-based).
- `HeadingHierarchyOptions` (class): Options for inferring section-header levels in the PDF/image pipeline.
- `InferenceFramework` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `InlineAsrOptions` (class): Configuration for inline ASR models running locally.
- `InlineVlmOptions` (class): Configuration for inline vision-language models running locally.
- `KserveV2OcrOptions` (class): Configuration for KServe v2-based OCR (e.g., Triton Inference Server).
- `KserveV2OptionsMixin` (class): Mixin providing common KServe v2 API configuration fields.
- `LayoutModelConfig` (class): Configuration for document layout analysis models from HuggingFace.
- `LayoutObjectDetectionOptions` (class): Options for layout detection using object-detection runtimes.
- `LayoutOptions` (class): Deprecated. Use `LayoutObjectDetectionOptions` instead.
- `LayoutPostprocessorOptions` (class): Stage options for ``LayoutPostprocessingModel``.
- `Literal(*args, **kwds)` (function): Special typing form to define literal types (a.k.a. value types).
- `NUMBERING_KEYWORD_FAMILIES` (tuple)
- `NUMBERING_NUMERAL_SCHEMES` (tuple)
- `NU_EXTRACT_2B_TRANSFORMERS` (InlineVlmOptions)
- `NativePdfPipelineOptions` (class): Pipeline options for the native (model-free) PDF pipeline.
- `NemotronOcrOptions` (class): Configuration for NVIDIA Nemotron OCR.
- `NemotronParseOptions` (class): Nemotron 3.5 Parse stages. Single-pass preserves the preset defaults.
- `ObjectDetectionEngineOptionsMixin` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `ObjectDetectionModelSpec` (class): Specification for an object detection model.
- `ObjectDetectionStagePresetMixin` (class): Mixin to enable preset loading for object detection stages.
- `OcrAutoOptions` (class): Automatic OCR engine selection based on system availability.
- `OcrEngine` (class): Available OCR (Optical Character Recognition) engines for text extraction from images.
- `OcrLanguageResolver` (class): Canonicalizes user-supplied OCR language tokens into `OcrLanguage`.
- `OcrMacOptions` (class): Configuration for native macOS OCR using Vision framework.
- `OcrMode` (class): How to generate the input for the OCR model
- `OcrOptions` (class): Base configuration for Optical Character Recognition engines.
- `PaginatedPipelineOptions` (class): Configuration for pipelines processing paginated documents.
- `PdfBackend` (class): Available PDF parsing backends for document processing.
- `PdfPipelineOptions` (class): Configuration options for the PDF document processing pipeline.
- `PictureClassificationLabel` (class): PictureClassificationLabel.
- `PictureDescriptionApiOptions` (class): Configuration for API-based picture description services.
- `PictureDescriptionBaseOptions` (class): Base configuration for picture description models.
- `PictureDescriptionVlmEngineOptions` (class): Configuration for VLM runtime-based picture description.
- `PictureDescriptionVlmOptions` (class): Configuration for inline vision-language models for picture description.
- `PipelineOptions` (class): Base configuration for document processing pipelines.
- `PositiveInt(*args, **kwargs)` (function): Runtime representation of an annotated type.
- `ProcessingPipeline` (class): Available document processing pipeline types for different use cases.
- `RapidOcrBackend(*args, **kwargs)` (function)
- `RapidOcrOptions` (class): Configuration for RapidOCR engine with multiple backend support.
- `ResponseFormat` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `ScriptPositionOptions` (class): Options for recovering superscript and subscript text in the PDF pipeline.
- `Self(*args, **kwds)` (function): Used to spell the type of "self" in classes.
- `StagePresetMixin` (class): Mixin for stage options classes that support presets.
- `TableFormerMode` (class): Operating modes for TableFormer table structure extraction model.
- `TableStructureOptions` (class): Options for the table structure (TableFormer V1).
- `TableStructureV2Options` (class): Options for the table structure (TableFormer V2).
- `TesseractCliOcrOptions` (class): Configuration for Tesseract OCR via command-line interface.
- `TesseractOcrOptions` (class): Configuration for Tesseract OCR via Python bindings (tesserocr).
- `TextCellUnit` (class): Enumeration of text cell units for segmented PDF page processing.
- `ThreadedPdfPipelineOptions` (class): Pipeline options for the threaded PDF pipeline with batching and backpressure control.
- `VideoFrameSamplingMode` (class): Frame sampling strategy for the video pipeline.
- `VideoPipelineOptions` (class): Configuration options for the video pipeline.
- `VlmConvertOptions` (class): Configuration for VLM-based document conversion.
- `VlmEngineOptionsMixin` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `VlmExtractionPipelineOptions` (class): Options for VLM-based structured information extraction pipeline.
- `VlmModelSpec` (class): Specification for a VLM model.
- `VlmModelType` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `VlmPipelineOptions` (class): Pipeline configuration for vision-language model based document processing.
- `asr_model_specs` (module)
- `default_parser_threads() -> int` (function): All but one of the machine's CPU threads, so the machine stays responsive.
- `doclang_prompt(tasks: collections.abc.Iterable[docling.datamodel.vlm_prompts.DocLangTask] | None = None) -> str` (function): Build a Granite Docling v2 prompt.
- `granite_picture_description` (PictureDescriptionVlmOptions)
- `granite_vision_vlm_conversion_options` (InlineVlmOptions)
- `granite_vision_vlm_ollama_conversion_options` (ApiVlmOptions)
- `normalize_pdf_backend(backend: docling.datamodel.pipeline_options.PdfBackend) -> docling.datamodel.pipeline_options.PdfBackend` (function): Normalize deprecated backend enum values to current ones.
- `smoldocling_vlm_conversion_options` (InlineVlmOptions)
- `smoldocling_vlm_mlx_conversion_options` (InlineVlmOptions)
- `smolvlm_picture_description` (PictureDescriptionVlmOptions)
- `stage_model_specs` (module)
- `vlm_model_specs` (module)

### `docling.document_converter`

- `AbstractDocumentBackend` (class): Helper class that provides a standard way to create an ABC using inheritance.
- `AfpDocumentBackend` (class): Convert AFP MO:DCA pages and basic PTOCA text to a DoclingDocument.
- `AfpFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `AsciiDocBackend` (class): DeclarativeDocumentBackend.
- `AsciiDocBackendOptions` (class): Options specific to the AsciiDoc backend.
- `AsciiDocFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `AsrPipeline` (class): Helper class that provides a standard way to create an ABC using inheritance.
- `AudioFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `BackendOptions(*args, **kwargs)` (function): Runtime representation of an annotated type.
- `BaseFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `BasePipeline` (class): Helper class that provides a standard way to create an ABC using inheritance.
- `BoxNoteDocumentBackend` (class): Declarative backend for Box Notes (.boxnote files).
- `BoxNoteFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `CalendarBackendOptions` (class): Options specific to the iCalendar backend.
- `CalendarDocumentBackend` (class): Convert an iCalendar file into a DoclingDocument.
- `CalendarFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `ConversionError` (class): Unspecified run-time error.
- `ConversionPhase` (class): The steps every converted document goes through, in this order.
- `ConversionResult` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `ConversionStatus` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `ConvertPipelineOptions` (class): Base configuration for document conversion pipelines.
- `CsvBackendOptions` (class): Options specific to the CSV backend.
- `CsvDocumentBackend` (class): DeclarativeDocumentBackend.
- `CsvFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `DEFAULT_MAX_ZIP_EXPANDED_SIZE` (int)
- `DEFAULT_MAX_ZIP_MEMBER_COUNT` (int)
- `DEFAULT_MAX_ZIP_MEMBER_SIZE` (int)
- `DEFAULT_PAGE_RANGE` (tuple)
- `DclxFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `DeclarativeBackendOptions` (class): Default backend options for a declarative document backend.
- `DocLangArchiveBackend` (class): DeclarativeDocumentBackend.
- `DocLangDocumentBackend` (class): DeclarativeDocumentBackend.
- `DoclingComponentType` (class): str(object='') -> str str(bytes_or_buffer[, encoding[, errors]]) -> str
- `DoclingJSONBackend` (class): DeclarativeDocumentBackend.
- `DoclingJSONFormatOption` (class): Format option for DoclingDocument JSON input.
- `DocumentConverter` (class): Convert documents of various input formats to Docling documents.
- `DocumentLimits` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `DocumentStream` (class): Wrapper class for a bytes stream with a filename.
- `EbcdicBackendOptions` (class): Options specific to the EBCDIC backend.
- `EbcdicDocumentBackend` (class): Declarative backend converting EBCDIC data files to `DoclingDocument`.
- `EbcdicFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `EmailBackendOptions` (class): Options specific to the email backend (``.eml`` and ``.msg``).
- `EmailDocumentBackend` (class): DeclarativeDocumentBackend.
- `EmailFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `EpubBackendOptions` (class): Options specific to the EPUB backend.
- `EpubDocumentBackend` (class): Backend for converting EPUB files to DoclingDocument format.
- `EpubFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `ErrorItem` (class): Structured error information from document conversion.
- `ExcelFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `FailureCategory` (class): Error category shared by task-scope (``PublicFailureInfo``) and document/page-scope (``ErrorItem``) errors, so the jobkit bridge can pass one to the other without translation.
- `FormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `HTMLBackendOptions` (class): Options specific to the HTML backend.
- `HTMLDocumentBackend` (class): DeclarativeDocumentBackend.
- `HTMLFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `HttpSource` (class): A remote document source: a URL bundled with the headers used to fetch it.
- `IWorkBackendOptions` (class): Options specific to the Apple iWork document backends.
- `IWorkKeynoteDocumentBackend` (class): Extract slides from Apple Keynote presentations of any generation.
- `IWorkKeynoteFormatOption` (class): Format option for Apple Keynote input.
- `IWorkNumbersDocumentBackend` (class): Extract sheets and tables from Apple Numbers documents of either generation.
- `IWorkNumbersFormatOption` (class): Format option for Apple Numbers input.
- `IWorkPagesDocumentBackend` (class): Extract text from Apple Pages documents of either generation.
- `IWorkPagesFormatOption` (class): Format option for Apple Pages input.
- `ImageDocumentBackend` (class): Image-native backend that bypasses pypdfium2.
- `ImageFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `InputDocument` (class): A document as an input of a Docling conversion.
- `InputFormat` (class): A document format supported by document backend parsers.
- `JatsBackendOptions` (class): Options specific to the JATS XML backend.
- `JatsDocumentBackend` (class): Backend to parse articles in XML format tagged according to JATS definition.
- `LatexBackendOptions` (class): Options specific to the LaTeX backend.
- `LatexDocumentBackend` (class): DeclarativeDocumentBackend.
- `LatexFormatOption` (class): Format options for LaTeX documents.
- `MarkdownBackendOptions` (class): Options specific to the Markdown backend.
- `MarkdownDocumentBackend` (class): DeclarativeDocumentBackend.
- `MarkdownFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `MetsGbsBackendOptions` (class): Options specific to the METS-GBS document backend.
- `MetsGbsDocumentBackend` (class): PaginatedDocumentBackend.
- `MetsGbsFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `MsExcelDocumentBackend` (class): Backend for parsing Excel workbooks (XLSX and XLS files).
- `MsPowerpointDocumentBackend` (class): Backend for parsing PowerPoint presentations (PPTX and PPT files).
- `MsWordBackendOptions` (class): Options specific to the MS Word backend.
- `MsWordDocumentBackend` (class): Backend for parsing Word documents (DOCX and DOC files).
- `NativePdfFormatOption` (class): PDF format option for the model-free `NativePdfPipeline`.
- `NativePdfPipeline` (class): Model-free PDF pipeline built on the native content of the PDF.
- `NativePdfPipelineOptions` (class): Pipeline options for the native (model-free) PDF pipeline.
- `NoOpBackend` (class): A no-op backend that only validates input existence. Used e.g. for audio files where actual processing is handled by the ASR pipeline.
- `OdpDocumentBackend` (class): Backend for OpenDocument Presentation (``.odp``) files.
- `OdpFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `OdsDocumentBackend` (class): Backend for OpenDocument Spreadsheet (``.ods``) files.
- `OdsFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `OdtDocumentBackend` (class): Backend for OpenDocument Text (``.odt``) files.
- `OdtFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `Optional(*args, **kwds)` (function): Optional[X] is equivalent to Union[X, None].
- `PageRange(*args, **kwargs)` (function): Runtime representation of an annotated type.
- `PatentUsptoDocumentBackend` (class): DeclarativeDocumentBackend.
- `PatentUsptoFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `PdfBackendOptions` (class): Backend options for pdf document backends.
- `PdfFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `PdfPipelineOptions` (class): Configuration options for the PDF document processing pipeline.
- `PipelineOptions` (class): Base configuration for document processing pipelines.
- `PowerpointFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `ProgressCallback(*args, **kwargs)` (function)
- `ProgressPrinter` (class): Ready-made progress callback that prints to stderr.
- `ProgressReporter` (class): Per-document sink between the converter, the pipeline and the callbacks.
- `Self(*args, **kwds)` (function): Used to spell the type of "self" in classes.
- `SimplePipeline` (class): SimpleModelPipeline.
- `StandardPdfPipeline` (class): High-performance PDF pipeline with multi-threaded stages.
- `TextCellUnit` (class): Enumeration of text cell units for segmented PDF page processing.
- `ThreadedDoclingParseBackendOptions` (class): Options specific to the threaded docling-parse backend.
- `ThreadedDoclingParseDocumentBackend` (class): PaginatedDocumentBackend.
- `Type(*args, **kwargs)` (function): Deprecated alias to builtins.type.
- `Union(*args, **kwds)` (function): Union type; Union[X, Y] means either X or Y.
- `VideoFormatOption` (class): Format option for video input, processed via VideoPipeline.
- `VideoPipeline` (class): Pipeline that transcribes a video's audio and samples its frames, producing a DoclingDocument with transcript text and frame images interleaved by timestamp.
- `WebVTTDocumentBackend` (class): Declarative backend for WebVTT (.vtt) files.
- `WordFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `XBRLBackendOptions` (class): Options specific to the XBRL backend.
- `XBRLDocumentBackend` (class): Backend to parse XBRL and iXBRL (inline XBRL) documents.
- `XBRLFormatOption` (class): Format option for XBRL and iXBRL input.
- `XMLDocLangFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `XMLJatsFormatOption` (class): Base class for format options used by _DocumentConversionInput.
- `build_invalid_input_errors(in_doc: 'InputDocument') -> list[docling.datamodel.base_models.ErrorItem]` (function): Build the ErrorItem list for an invalid input document.
- `chunkify(iterator, chunk_size)` (function): Yield successive chunks of chunk_size from the iterable.
- `create_pipeline_options_hash(pipeline_options: docling.datamodel.pipeline_options.PipelineOptions) -> str` (function): Build a stable cache key from the public option values.
- `get_input_rejection_cause(in_doc: 'InputDocument') -> Optional[BaseException]` (function): Return the exception behind an invalid input document, if one exists.
- `settings` (AppSettings)

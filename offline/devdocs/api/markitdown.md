# markitdown 0.1.10: API reference for intelkb

- Package: `markitdown` version **0.1.10** (installed in the build venv; the bundle locks the same version)
- Import as: `markitdown`
- Licence: MIT
- Summary: Utility tool for converting various files to Markdown
- Documentation: https://github.com/microsoft/markitdown#readme
- Issues: https://github.com/microsoft/markitdown/issues
- Source: https://github.com/microsoft/markitdown

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/markitdown/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `markitdown.MarkItDown` | intelkb/parsers.py:53, intelkb/parsers.py:480 |
| `markitdown.StreamInfo` | intelkb/parsers.py:480 |

## Names intelkb uses

### `markitdown.MarkItDown` (class)

Defined as `markitdown._markitdown.MarkItDown` in `markitdown/_markitdown.py:146`.

Signature: `MarkItDown(*, enable_builtins: Optional[bool] = None, enable_plugins: Optional[bool] = None, archive_limits: Optional[markitdown._archive.ArchiveLimits] = None, pdf_limits: Optional[markitdown._pdf_limits.PdfLimits] = None, **kwargs)`

```text
(In preview) An extremely simple text-based document reader, suitable for LLM use.
This reader will convert common file-types or webpages to Markdown.
```

Public members:


#### `MarkItDown.__init__(self, *, enable_builtins: Optional[bool] = None, enable_plugins: Optional[bool] = None, archive_limits: Optional[markitdown._archive.ArchiveLimits] = None, pdf_limits: Optional[markitdown._pdf_limits.PdfLimits] = None, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `MarkItDown.convert(self, source: Union[str, requests.models.Response, pathlib.Path, BinaryIO], *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult` (name used in intelkb)

```text
Args:
    - source: can be a path (str or Path), url, or a requests.response object
    - stream_info: optional stream info to use for the conversion. If None, infer from source
    - kwargs: additional arguments to pass to the converter
```

#### `MarkItDown.convert_local(self, path: Union[str, pathlib.Path], *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, file_extension: Optional[str] = None, url: Optional[str] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult`


#### `MarkItDown.convert_response(self, response: requests.models.Response, *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, file_extension: Optional[str] = None, url: Optional[str] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult`


#### `MarkItDown.convert_stream(self, stream: <class 'BinaryIO'>, *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, file_extension: Optional[str] = None, url: Optional[str] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult` (name used in intelkb)


#### `MarkItDown.convert_uri(self, uri: str, *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, file_extension: Optional[str] = None, mock_url: Optional[str] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult`


#### `MarkItDown.convert_url(self, url: str, *, stream_info: Optional[markitdown._stream_info.StreamInfo] = None, file_extension: Optional[str] = None, mock_url: Optional[str] = None, **kwargs: Any) -> markitdown._base_converter.DocumentConverterResult`

```text
Alias for convert_uri()
```

#### `MarkItDown.enable_builtins(self, **kwargs) -> None`

```text
Enable and register built-in converters.
Built-in converters are enabled by default.
This method should only be called once, if built-ins were initially disabled.
```

#### `MarkItDown.enable_plugins(self, **kwargs) -> None`

```text
Enable and register converters provided by plugins.
Plugins are disabled by default.
This method should only be called once, if plugins were initially disabled.
```

#### `MarkItDown.register_converter(self, converter: markitdown._base_converter.DocumentConverter, *, priority: float = 0.0) -> None`

```text
Register a DocumentConverter with a given priority.

Priorities work as follows: By default, most converters get priority
PRIORITY_SPECIFIC_FILE_FORMAT (== 0). The exception
is the PlainTextConverter, HtmlConverter, and ZipConverter, which get
priority PRIORITY_GENERIC_FILE_FORMAT (== 10), with lower values
being tried first (i.e., higher priority).

Just prior to conversion, the converters are sorted by priority, using
a stable sort. This means that converters with the same priority will
remain in the same order, with the most recently registered converters
appearing first.

We have tight control over the order of built-in converters, but
plugins can register converters in any order. The registration's priority
field reasserts some control over the order of converters.

Plugins can register converters with any priority, to appear before or
after the built-ins. For example, a plugin with priority 9 will run
before the PlainTextConverter, but after the built-in converters.
```

#### `MarkItDown.register_page_converter(self, converter: markitdown._base_converter.DocumentConverter) -> None`

```text
DEPRECATED: Use register_converter instead.
```

### `markitdown.StreamInfo` (class)

Defined as `markitdown._stream_info.StreamInfo` in `markitdown/_stream_info.py:5`.

Signature: `StreamInfo(*, mimetype: Optional[str] = None, extension: Optional[str] = None, charset: Optional[str] = None, filename: Optional[str] = None, local_path: Optional[str] = None, url: Optional[str] = None) -> None`

```text
The StreamInfo class is used to store information about a file stream.
All fields can be None, and will depend on how the stream was opened.
```

Public members:


#### `StreamInfo.__init__(self, *, mimetype: Optional[str] = None, extension: Optional[str] = None, charset: Optional[str] = None, filename: Optional[str] = None, local_path: Optional[str] = None, url: Optional[str] = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `charset` = NoneType

#### `StreamInfo.copy_and_update(self, *args, **kwargs)`

```text
Copy the StreamInfo object and update it with the given StreamInfo
instance and/or other keyword arguments.
```
- `extension` = NoneType
- `filename` = NoneType (name used in intelkb)
- `local_path` = NoneType
- `mimetype` = NoneType
- `url` = NoneType (name used in intelkb)


## Related classes (returned by the names above)

### `markitdown._base_converter.DocumentConverterResult` (class)

Source: `markitdown/_base_converter.py:5`.

Signature: `DocumentConverterResult(markdown: str, *, title: Optional[str] = None)`

```text
The result of converting a document to Markdown.
```

Public members:


#### `DocumentConverterResult.__init__(self, markdown: str, *, title: Optional[str] = None)` (name used in intelkb)

```text
Initialize the DocumentConverterResult.

The only required parameter is the converted Markdown text.
The title, and any other metadata that may be added in the future, are optional.

Parameters:
- markdown: The converted Markdown text.
- title: Optional title of the document.
```
- `text_content` property (name used in intelkb): Soft-deprecated alias for `markdown`. New code should migrate to using `markdown` or __str__.


## Modules intelkb imports from: public names

### `markitdown`

- `ArchiveLimitExceeded` (class): Archive compression policy or resource limit violated; no fallback allowed.
- `ArchiveLimits` (class): Limits for application-owned archive reads in one conversion.
- `DocumentConverter` (class): Abstract superclass of all DocumentConverters.
- `DocumentConverterResult` (class): The result of converting a document to Markdown.
- `FailedConversionAttempt` (class): Represents a single attempt to convert a file.
- `FileConversionException` (class): Thrown when a suitable converter was found, but the conversion process fails for any reason.
- `MarkItDown` (class): (In preview) An extremely simple text-based document reader, suitable for LLM use. This reader will convert common file-types or webpages to Markdown.
- `MarkItDownException` (class): Base exception class for MarkItDown.
- `MissingDependencyException` (class): Converters shipped with MarkItDown may depend on optional dependencies. This exception is thrown when a converter's convert() method is called, but the required dependency is not installed. This is no
- `PRIORITY_GENERIC_FILE_FORMAT` (float)
- `PRIORITY_SPECIFIC_FILE_FORMAT` (float)
- `PdfLimits` (class): Finite limits for native PDF extraction, including the OCR converter.
- `ResourceLimitExceeded` (class): A conversion resource limit was violated; no fallback is allowed.
- `StreamInfo` (class): The StreamInfo class is used to store information about a file stream. All fields can be None, and will depend on how the stream was opened.
- `UnsupportedFormatException` (class): Thrown when no suitable converter was found for the given file.

# fastembed 0.9.1: API reference for intelkb

- Package: `fastembed` version **0.9.1** (installed in the build venv; the bundle locks the same version)
- Import as: `fastembed`
- Licence: Apache-2.0
- Summary: Fast, light, accurate library built for retrieval embedding generation
- Homepage: https://github.com/qdrant/fastembed
- Repository: https://github.com/qdrant/fastembed

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/fastembed/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `fastembed.TextEmbedding` | intelkb/embed.py:119 |

## Names intelkb uses

### `fastembed.TextEmbedding` (class)

Defined as `fastembed.text.text_embedding.TextEmbedding` in `fastembed/text/text_embedding.py:20`.

Signature: `TextEmbedding(model_name: str = 'BAAI/bge-small-en-v1.5', cache_dir: str | None = None, threads: int | None = None, providers: Optional[Sequence[str | tuple[str, dict[Any, Any]]]] = None, cuda: bool | fastembed.common.types.Device = <Device.AUTO: 'auto'>, device_ids: list[int] | None = None, lazy_load: bool = False, **kwargs: Any)`

```text
Abstract base class for generic types.

On Python 3.12 and newer, generic classes implicitly inherit from
Generic when they declare a parameter list after the class's name::

    class Mapping[KT, VT]:
        def __getitem__(self, key: KT) -> VT:
            ...
        # Etc.

On older versions of Python, however, generic classes have to
explicitly inherit from Generic.

After a class has been declared to be generic, it can then be used as
follows::

    def lookup_name[KT, VT](mapping: Mapping[KT, VT], key: KT, default: VT) -> VT:
        try:
            return mapping[key]
        except KeyError:
            return default
```

Public members:

- `EMBEDDINGS_REGISTRY` = list
- `METADATA_FILE` = str

#### `TextEmbedding.__init__(self, model_name: str = 'BAAI/bge-small-en-v1.5', cache_dir: str | None = None, threads: int | None = None, providers: Optional[Sequence[str | tuple[str, dict[Any, Any]]]] = None, cuda: bool | fastembed.common.types.Device = <Device.AUTO: 'auto'>, device_ids: list[int] | None = None, lazy_load: bool = False, **kwargs: Any)` (name used in intelkb)

```text
Args:
    model_name (str): The name of the model to use.
    cache_dir (str, optional): The path to the cache directory.
        Can be set using the `FASTEMBED_CACHE_PATH` env variable.
        Defaults to `fastembed_cache` in the system's temp directory.
    threads (int, optional): The number of threads single onnxruntime session can use.
    providers (Sequence[OnnxProvider], optional): The list of onnxruntime providers to use.
        Mutually exclusive with the `cuda` and `device_ids` arguments.
    cuda (Union[bool, Device], optional): Whether to use cuda for inference.
        Mutually exclusive with `providers`. Defaults to Device.AUTO.
    device_ids (list[int], optional): The list of device ids to use for data parallel
        processing in workers.
    lazy_load (bool, optional): Whether to load the model during class initialization or
        on demand. Defaults to False.
    **kwargs: Options passed on to the model class:
        local_files_only (bool): Only use the files in the cache, never download them.
            Defaults to False.
        specific_model_path (str): A local directory with the model files to load
            instead of downloading the model.
        enable_cpu_mem_arena (bool): For onnx models, whether onnxruntime uses its CPU
            memory arena. Defaults to onnxruntime's own default.
        mmap (bool): For static models (minishlab potion), whether to memory-map the
            embedding matrix instead of reading it into memory. De
... (docstring cut; full text in the package source or upstream/)
```

#### `TextEmbedding.add_custom_model(model: str, pooling: fastembed.common.model_description.PoolingType, normalization: bool, sources: fastembed.common.model_description.ModelSource, dim: int, model_file: str = 'onnx/model.onnx', description: str = '', license: str = '', size_in_gb: float = 0.0, additional_files: list[str] | None = None, output_name: str | None = None) -> None`

```text
Add a custom model to the existing embedding classes based on the passed model descriptions

Model description dict should contain the fields same as in one of the model descriptions presented
 in fastembed.common.model_description

 E.g. for BaseModelDescription:
      model: str
      sources: ModelSource
      model_file: str
      description: str
      license: str
      size_in_GB: float
      additional_files: list[str]

Returns:
    None
```

#### `TextEmbedding.decompress_to_cache(targz_path: str, cache_dir: str) -> str`

```text
Decompresses a .tar.gz file to a cache directory.

Nothing is deleted on failure, since `cache_dir` may hold more than this archive.
Cleaning up a partial extraction is the caller's job.

Args:
    targz_path (str): Path to the .tar.gz file.
    cache_dir (str): Path to the cache directory.

Returns:
    cache_dir (str): Path to the cache directory.

Raises:
    ValueError: If the archive is missing, corrupt, or holds an unsafe member.
```

#### `TextEmbedding.download_file_from_gcs(url: str, output_path: str, show_progress: bool = True) -> str`

```text
Downloads a file from Google Cloud Storage.

Args:
    url (str): The URL to download the file from.
    output_path (str): The path to save the downloaded file to.
    show_progress (bool, optional): Whether to show a progress bar. Defaults to True.

Returns:
    str: The path to the downloaded file.
```

#### `TextEmbedding.download_files_from_huggingface(hf_source_repo: str, cache_dir: str, extra_patterns: list[str], local_files_only: bool = False, **kwargs: Any) -> str`

```text
Downloads a model from HuggingFace Hub.
Args:
    hf_source_repo (str): Name of the model on HuggingFace Hub, e.g. "Qdrant/all-MiniLM-L6-v2-onnx".
    cache_dir (Optional[str]): The path to the cache directory.
    extra_patterns (list[str]): extra patterns to allow in the snapshot download, typically
        includes the required model files.
    local_files_only (bool, optional): Whether to only use local files. Defaults to False.
Returns:
    Path: The path to the model directory.
```

#### `TextEmbedding.download_model(model: ~T, cache_dir: str, retries: int = 3, **kwargs: Any) -> pathlib.Path`

```text
Downloads a model from HuggingFace Hub or Google Cloud Storage.

Args:
    model (T): The model description.
        Example:
        '''
        {
            "model": "BAAI/bge-base-en-v1.5",
            "dim": 768,
            "description": "Base English model, v1.5",
            "size_in_GB": 0.44,
            "sources": {
                "hf": "Qdrant/bge-base-en-v1.5-onnx-Q",
            }
        }
        '''
    cache_dir (str): The path to the cache directory.
    retries: (int): The number of times to retry (including the first attempt)

Returns:
    Path: The path to the downloaded model directory.
```

#### `TextEmbedding.embed(self, documents: Union[str, Iterable[str]], batch_size: int = 256, parallel: int | None = None, **kwargs: Any) -> Iterable[NDArray[numpy.float64] | NDArray[numpy.float32] | NDArray[numpy.float16] | NDArray[numpy.int8] | NDArray[numpy.int64] | NDArray[numpy.int32]]` (name used in intelkb)

```text
Encode a list of documents into list of embeddings.
We use mean pooling with attention so that the model can handle variable-length inputs.

Args:
    documents: Iterator of documents or single document to embed
    batch_size: Batch size for encoding -- higher values will use more memory, but be faster
    parallel:
        If > 1, data-parallel encoding will be used, recommended for offline encoding of large datasets.
        If 0, use all available cores.
        If None, don't use data-parallel processing, use default onnxruntime threading instead.

Returns:
    List of embeddings, one per document
```
- `embedding_size` property: Get the embedding size of the current model

#### `TextEmbedding.get_embedding_size(model_name: str) -> int`

```text
Get the embedding size of the passed model

Args:
    model_name (str): The name of the model to get embedding size for.

Returns:
    int: The size of the embedding.

Raises:
    ValueError: If the model name is not found in the supported models.
```

#### `TextEmbedding.list_supported_models() -> list[dict[str, typing.Any]]`

```text
Lists the supported models.

Returns:
    list[dict[str, Any]]: A list of dictionaries containing the model information.
```

#### `TextEmbedding.passage_embed(self, texts: Iterable[str], **kwargs: Any) -> Iterable[NDArray[numpy.float64] | NDArray[numpy.float32] | NDArray[numpy.float16] | NDArray[numpy.int8] | NDArray[numpy.int64] | NDArray[numpy.int32]]`

```text
Embeds a list of text passages into a list of embeddings.

Args:
    texts (Iterable[str]): The list of texts to embed.
    **kwargs: Additional keyword argument to pass to the embed method.

Yields:
    Iterable[SparseEmbedding]: The sparse embeddings.
```

#### `TextEmbedding.query_embed(self, query: Union[str, Iterable[str]], **kwargs: Any) -> Iterable[NDArray[numpy.float64] | NDArray[numpy.float32] | NDArray[numpy.float16] | NDArray[numpy.int8] | NDArray[numpy.int64] | NDArray[numpy.int32]]`

```text
Embeds queries

Args:
    query (Union[str, Iterable[str]]): The query to embed, or an iterable e.g. list of queries.

Returns:
    Iterable[NumpyArray]: The embeddings.
```

#### `TextEmbedding.retrieve_model_gcs(model_name: str, source_url: str, cache_dir: str, deprecated_tar_struct: bool = False, local_files_only: bool = False) -> pathlib.Path`


#### `TextEmbedding.token_count(self, texts: Union[str, Iterable[str]], batch_size: int = 1024, **kwargs: Any) -> int`

```text
Returns the number of tokens in the texts.

Args:
    texts (str | Iterable[str]): The list of texts to embed.
    batch_size (int): Batch size for encoding

Returns:
    int: Sum of number of tokens in the texts.
```


## Modules intelkb imports from: public names

### `fastembed`

- `ImageEmbedding` (class): Abstract base class for generic types.
- `LateInteractionMultimodalEmbedding` (class): Abstract base class for generic types.
- `LateInteractionTextEmbedding` (class): Abstract base class for generic types.
- `SparseEmbedding` (class): SparseEmbedding(values: NDArray[numpy.float64] | NDArray[numpy.float32] | NDArray[numpy.float16] | NDArray[numpy.int8] | NDArray[numpy.int64] | NDArray[numpy.int32], indices: NDArray[numpy.int64] | ND
- `SparseTextEmbedding` (class): Abstract base class for generic types.
- `TextEmbedding` (class): Abstract base class for generic types.

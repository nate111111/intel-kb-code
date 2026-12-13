# safetensors 0.8.0: API reference for intelkb

- Package: `safetensors` version **0.8.0** (installed in the build venv; the bundle locks the same version)
- Import as: `safetensors`
- Licence: Apache Software License
- Summary: 
- Homepage: https://github.com/huggingface/safetensors
- Source: https://github.com/huggingface/safetensors

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/safetensors/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `safetensors.torch.load_file` | intelkb/nli.py:94 |

## Names intelkb uses

### `safetensors.torch.load_file` (function)

Source: `safetensors/torch.py:328`.

Signature: `load_file(filename: Union[str, os.PathLike], device: Union[str, int] = 'cpu', *, backend: str = 'mmap') -> Dict[str, torch.Tensor]`

```text
Loads a safetensors file into torch format.

Args:
    filename (`str`, or `os.PathLike`):
        The name of the file which contains the tensors
    device (`Union[str, int]`, *optional*, defaults to `cpu`):
        The device where the tensors need to be located after load.
        available options are all regular torch device locations.
    backend (`str`, *optional*, defaults to `"mmap"`):
        Storage backend used to serve tensor bytes. `"mmap"` (default)
        and `"pread"` uses `pread(2)` to read tensor bytes.

Returns:
    `Dict[str, torch.Tensor]`: dictionary that contains name as key, value as `torch.Tensor`

Example:

'''python
from safetensors.torch import load_file

file_path = "./my_folder/bert.safetensors"
loaded = load_file(file_path)
'''
```


## Modules intelkb imports from: public names

### `safetensors`

- `SafetensorError` (class): Custom Python Exception for Safetensor errors.
- `deserialize(bytes)` (function): Opens a safetensors lazily and returns tensors as asked
- `serialize(tensor_dict, metadata=None)` (function): Serializes raw data.
- `serialize_file(tensor_dict, filename, metadata=None)` (function): Serializes raw data into file.
- `torch` (module)

### `safetensors.torch`

- `Dict(*args, **kwargs)` (function): A generic version of dict.
- `List(*args, **kwargs)` (function): A generic version of list.
- `Optional(*args, **kwds)` (function): Optional[X] is equivalent to Union[X, None].
- `Set(*args, **kwargs)` (function): A generic version of set.
- `Tuple(*args, **kwargs)` (function): Deprecated alias to builtins.tuple.
- `Union(*args, **kwds)` (function): Union type; Union[X, Y] means either X or Y.
- `deserialize(bytes)` (function): Opens a safetensors lazily and returns tensors as asked
- `load(data: bytes) -> Dict[str, torch.Tensor]` (function): Loads a safetensors file into torch format from pure bytes.
- `load_file(filename: Union[str, os.PathLike], device: Union[str, int] = 'cpu', *, backend: str = 'mmap') -> Dict[str, torch.Tensor]` (function): Loads a safetensors file into torch format.
- `load_model(model: torch.nn.modules.module.Module, filename: Union[str, os.PathLike], strict: bool = True, device: Union[str, int] = 'cpu', *, backend: str = 'mmap') -> Tuple[List[str], List[str]]` (function): Loads a given filename onto a torch model. This method exists specifically to avoid tensor sharing issues which are not allowed in `safetensors`. [More information on tensor sharing](../torch_shared_t
- `save(tensors: Dict[str, torch.Tensor], metadata: Optional[Dict[str, str]] = None) -> bytes` (function): Saves a dictionary of tensors into raw bytes in safetensors format.
- `save_file(tensors: Dict[str, torch.Tensor], filename: Union[str, os.PathLike], metadata: Optional[Dict[str, str]] = None)` (function): Saves a dictionary of tensors into `filename` in safetensors format. There is no mechanism in place to prevent the caller from modifying the data while a file save occurs, please be wary when calling 
- `save_model(model: torch.nn.modules.module.Module, filename: str, metadata: Optional[Dict[str, str]] = None, force_contiguous: bool = True)` (function): Saves a given torch model to specified filename. This method exists specifically to avoid tensor sharing issues which are not allowed in `safetensors`. [More information on tensor sharing](../torch_sh
- `serialize(tensor_dict, metadata=None)` (function): Serializes raw data.
- `serialize_file(tensor_dict, filename, metadata=None)` (function): Serializes raw data into file.
- `storage_ptr(tensor: torch.Tensor) -> int` (function)
- `storage_size(tensor: torch.Tensor) -> int` (function)

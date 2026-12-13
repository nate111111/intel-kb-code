# onnxruntime 1.32.0: API reference for intelkb

- Package: `onnxruntime` version **1.32.0** (installed in the build venv; the bundle locks the same version)
- Import as: `onnxruntime`
- Licence: MIT License
- Summary: ONNX Runtime is a runtime accelerator for Machine Learning models
- Homepage: https://onnxruntime.ai

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/onnxruntime/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `onnxruntime` | intelkb/embed.py:228, intelkb/rerank.py:52 |
| `onnxruntime.InferenceSession` | intelkb/embed.py:237, intelkb/rerank.py:61 |
| `onnxruntime.SessionOptions` | intelkb/embed.py:235, intelkb/rerank.py:59 |

## Names intelkb uses

### `onnxruntime.InferenceSession` (class)

Defined as `onnxruntime.capi.onnxruntime_inference_collection.InferenceSession` in `onnxruntime/capi/onnxruntime_inference_collection.py:629`.

Signature: `InferenceSession(path_or_bytes: 'str | bytes | os.PathLike', sess_options: 'C.SessionOptions | None' = None, providers: 'Sequence[str | tuple[str, dict[Any, Any]]] | None' = None, provider_options: 'Sequence[dict[Any, Any]] | None' = None, **kwargs) -> 'None'`

```text
This is the main class used to run a model.
```

Public members:


#### `InferenceSession.__init__(self, path_or_bytes: 'str | bytes | os.PathLike', sess_options: 'C.SessionOptions | None' = None, providers: 'Sequence[str | tuple[str, dict[Any, Any]]] | None' = None, provider_options: 'Sequence[dict[Any, Any]] | None' = None, **kwargs) -> 'None'` (name used in intelkb)

```text
:param path_or_bytes: Filename or serialized ONNX or ORT format model in a byte string.
:param sess_options: Session options.
:param providers: Optional sequence of providers in order of decreasing
    precedence. Values can either be provider names or tuples of
    (provider name, options dict). If not provided, then all available
    providers are used with the default precedence.
:param provider_options: Optional sequence of options dicts corresponding
    to the providers listed in 'providers'.

The model type will be inferred unless explicitly set in the SessionOptions.
To explicitly set:

::

    so = onnxruntime.SessionOptions()
    # so.add_session_config_entry('session.load_model_format', 'ONNX') or
    so.add_session_config_entry('session.load_model_format', 'ORT')

A file extension of '.ort' will be inferred as an ORT format model.
All other filenames are assumed to be ONNX format models.

'providers' can contain either names or names and options. When any options
are given in 'providers', 'provider_options' should not be used.

The list of providers is ordered by precedence. For example
`['CUDAExecutionProvider', 'CPUExecutionProvider']`
means execute a node using `CUDAExecutionProvider`
if capable, otherwise execute using `CPUExecutionProvider`.
```

#### `InferenceSession.create_ortvalue_from_shape_and_type(self, shape: 'Sequence[int]', element_type, device_type: 'str', device_id: 'int' = 0, vendor_id: 'int | OrtDeviceVendorId' = -1) -> 'OrtValue'`

```text
Create an OrtValue using this session's allocator.

The value retains this session and may only be updated or bound through it.
A matching allocator and a numeric tensor type are required.
```

#### `InferenceSession.disable_fallback(self) -> 'None'`

```text
Disable session.run() fallback mechanism.
```

#### `InferenceSession.enable_fallback(self) -> 'None'`

```text
Enable session.Run() fallback mechanism. If session.Run() fails due to an internal Execution Provider failure,
reset the Execution Providers enabled for this session.
If GPU is enabled, fall back to CUDAExecutionProvider.
otherwise fall back to CPUExecutionProvider.
```

#### `InferenceSession.end_profiling(self)`

```text
End profiling and return results in a file.

The results are stored in a filename if the option
:meth:`onnxruntime.SessionOptions.enable_profiling`.
```

#### `InferenceSession.get_input_epdevices(self) -> 'Sequence[C.OrtEpDevice]'`

```text
Return the execution providers for the inputs.
```

#### `InferenceSession.get_input_memory_infos(self) -> 'Sequence[C.OrtMemoryInfo]'`

```text
Return the memory info for the inputs.
```

#### `InferenceSession.get_inputs(self) -> 'Sequence[C.NodeArg]'` (name used in intelkb)

```text
Return the inputs metadata as a list of :class:`onnxruntime.NodeArg`.
```

#### `InferenceSession.get_modelmeta(self) -> 'C.ModelMetadata'`

```text
Return the metadata. See :class:`onnxruntime.ModelMetadata`.
```

#### `InferenceSession.get_output_memory_infos(self) -> 'Sequence[C.OrtMemoryInfo]'`

```text
Return the memory info for the outputs.
```

#### `InferenceSession.get_outputs(self) -> 'Sequence[C.NodeArg]'` (name used in intelkb)

```text
Return the outputs metadata as a list of :class:`onnxruntime.NodeArg`.
```

#### `InferenceSession.get_overridable_initializers(self) -> 'Sequence[C.NodeArg]'`

```text
Return the inputs (including initializers) metadata as a list of :class:`onnxruntime.NodeArg`.
```

#### `InferenceSession.get_profiling_start_time_ns(self)`

```text
Return the nanoseconds of profiling's start time
Comparable to time.monotonic_ns() after Python 3.3
On some platforms, this timer may not be as precise as nanoseconds
For instance, on Windows and MacOS, the precision will be ~100ns
```

#### `InferenceSession.get_provider_graph_assignment_info(self) -> 'Sequence[C.OrtEpAssignedSubgraph]'`

```text
Get information about the subgraphs assigned to each execution provider and the nodes within.

Application must enable the recording of graph assignment information by setting the session configuration
for the key "session.record_ep_graph_assignment_info" to "1".
```

#### `InferenceSession.get_provider_options(self)`

```text
Return registered execution providers' configurations.
```

#### `InferenceSession.get_providers(self) -> 'Sequence[str]'`

```text
Return list of registered execution providers.
```

#### `InferenceSession.get_session_options(self) -> 'C.SessionOptions'`

```text
Return the session options. See :class:`onnxruntime.SessionOptions`.
```

#### `InferenceSession.get_tuning_results(self)`


#### `InferenceSession.io_binding(self) -> 'IOBinding'`

```text
Return an onnxruntime.IOBinding object`.
```

#### `InferenceSession.release_captured_graph(self, graph_annotation_id: 'int' = 0) -> 'None'`

```text
Release a captured graph and unpin its IOBinding.

``graph_annotation_id`` matches the capture's ``gpu_graph_id`` and defaults to zero.
EPs without captured-graph release support treat this as a no-op.
```

#### `InferenceSession.run(self, output_names, input_feed, run_options=None) -> 'Sequence[np.ndarray | SparseTensor | list | dict]'` (name used in intelkb)

```text
Compute the predictions.

WebGPU graph capture requires fixed device OrtValues bound with
:meth:`run_with_iobinding`; do not use this convenience API for captured replay.

:param output_names: name of the outputs
:param input_feed: dictionary ``{ input_name: input_value }``
:param run_options: See :class:`onnxruntime.RunOptions`.
:return: list of results, every result is either a numpy array,
    a sparse tensor, a list or a dictionary.

::

    sess.run([output_name], {input_name: x})
```

#### `InferenceSession.run_async(self, output_names, input_feed, callback, user_data, run_options=None)`

```text
Compute the predictions asynchronously in a separate cxx thread from ort intra-op threadpool.

:param output_names: name of the outputs
:param input_feed: dictionary ``{ input_name: input_value }``
:param callback: python function that accept array of results, and a status string on error.
    The callback will be invoked by a cxx thread from ort intra-op threadpool.
:param run_options: See :class:`onnxruntime.RunOptions`.

::
    class MyData:
        def __init__(self):
            # ...
        def save_results(self, results):
            # ...

    def callback(results: np.ndarray, user_data: MyData, err: str) -> None:
      if err:
         print (err)
      else:
        # save results to user_data

    sess.run_async([output_name], {input_name: x}, callback)
```

#### `InferenceSession.run_with_iobinding(self, iobinding, run_options=None)`

```text
Compute the predictions.

:param iobinding: the iobinding object that has graph inputs/outputs bind.
:param run_options: See :class:`onnxruntime.RunOptions`.

WebGPU capture requires static shapes, disabled memory patterns, fixed WebGPU OrtValues
(session-owned or shared), and no CPU compute nodes other than shape-only nodes. Each
``gpu_graph_id`` pins one IOBinding and its buffers until :meth:`release_captured_graph`.
Update inputs in place and use :meth:`IOBinding.copy_outputs_to_cpu` for readback;
``gpu_graph_id=-1`` disables capture.
```

#### `InferenceSession.run_with_ort_values(self, output_names, input_dict_ort_values, run_options=None) -> 'Sequence[OrtValue]'`

```text
Compute the predictions.

:param output_names: name of the outputs
:param input_dict_ort_values: dictionary ``{ input_name: input_ort_value }``
    See ``OrtValue`` class how to create `OrtValue`
    from numpy array or `SparseTensor`
:param run_options: See :class:`onnxruntime.RunOptions`.
:return: an array of `OrtValue`

::

    sess.run([output_name], {input_name: x})
```

#### `InferenceSession.run_with_ortvaluevector(self, run_options, feed_names, feeds, fetch_names, fetches, fetch_devices)`

```text
Compute the predictions similar to other run_*() methods but with minimal C++/Python conversion overhead.

:param run_options: See :class:`onnxruntime.RunOptions`.
:param feed_names: list of input names.
:param feeds: list of input OrtValue.
:param fetch_names: list of output names.
:param fetches: list of output OrtValue.
:param fetch_devices: list of output devices.
```

#### `InferenceSession.set_ep_dynamic_options(self, options: 'dict[str, str]')`

```text
Set dynamic options for execution providers.

:param options: Dictionary of key-value pairs where both keys and values are strings.
                These options will be passed to the execution providers to modify
                their runtime behavior.
```

#### `InferenceSession.set_providers(self, providers=None, provider_options=None) -> 'None'`

```text
Register the input list of execution providers. The underlying session is re-created.

:param providers: Optional sequence of providers in order of decreasing
    precedence. Values can either be provider names or tuples of
    (provider name, options dict). If not provided, then all available
    providers are used with the default precedence.
:param provider_options: Optional sequence of options dicts corresponding
    to the providers listed in 'providers'.

'providers' can contain either names or names and options. When any options
are given in 'providers', 'provider_options' should not be used.

The list of providers is ordered by precedence. For example
`['CUDAExecutionProvider', 'CPUExecutionProvider']`
means execute a node using CUDAExecutionProvider if capable,
otherwise execute using CPUExecutionProvider.
```

#### `InferenceSession.set_tuning_results(self, results, *, error_on_invalid=False)`


### `onnxruntime.SessionOptions` (class)

Defined as `onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions`.

Signature: `SessionOptions(...)`

```text
Configuration information for a session.
```

Public members:


#### `SessionOptions.__init__(...)` (name used in intelkb)

```text
__init__(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions) -> None
```

#### `SessionOptions.add_external_initializers(...)`

```text
add_external_initializers(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: list, arg1: list) -> None
```

#### `SessionOptions.add_external_initializers_from_files_in_memory(...)`

```text
add_external_initializers_from_files_in_memory(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: collections.abc.Sequence[str], arg1: collections.abc.Sequence[collections.abc.Buffer], arg2: collections.abc.Sequence[typing.SupportsInt | typing.SupportsIndex]) -> None


Provide external initializer file contents from memory.

Args:
  names: sequence[str] of external file names (as referenced by the model's external_data locations).
  buffers: sequence[bytes-like] objects exposing the buffer protocol (e.g., bytes, bytearray, memoryview, numpy uint8 array) containing the corresponding file contents.
  lengths: sequence[int] sizes in bytes for each buffer.

Notes:
  - Keep the provided buffers alive until after session creation completes. ONNX Runtime copies needed data during session creation.
  - The bytestream must match the external file layout expected by the model (raw tensor bytes at the specified offsets).
```

#### `SessionOptions.add_free_dimension_override_by_denotation(...)`

```text
add_free_dimension_override_by_denotation(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str, arg1: typing.SupportsInt | typing.SupportsIndex) -> None

Specify the dimension size for each denotation associated with an input's free dimension.
```

#### `SessionOptions.add_free_dimension_override_by_name(...)`

```text
add_free_dimension_override_by_name(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str, arg1: typing.SupportsInt | typing.SupportsIndex) -> None

Specify values of named dimensions within model inputs.
```

#### `SessionOptions.add_initializer(...)`

```text
add_initializer(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str, arg1: object) -> None
```

#### `SessionOptions.add_provider(...)`

```text
add_provider(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str, arg1: collections.abc.Mapping[str, str]) -> None

Adds an explicit execution provider.
```

#### `SessionOptions.add_provider_for_devices(...)`

```text
add_provider_for_devices(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: collections.abc.Sequence[onnxruntime.capi.onnxruntime_pybind11_state.OrtEpDevice], arg1: collections.abc.Mapping[str, str]) -> None

Adds the execution provider that is responsible for the selected OrtEpDevice instances. All OrtEpDevice instances
must refer to the same execution provider.
```

#### `SessionOptions.add_session_config_entry(...)`

```text
add_session_config_entry(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str, arg1: str) -> None

Set a single session configuration entry as a pair of strings.
```

#### `SessionOptions.clear_ep_context_data_read_func(...)`

```text
clear_ep_context_data_read_func(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions) -> None

Clear the external EPContext data read callback.
```
- `enable_cpu_mem_arena` property: Enable memory arena on CPU. Default is true.
- `enable_mem_pattern` property: Enable the memory pattern optimization. Default is true.
- `enable_mem_reuse` property: Enable the memory reuse optimization. Default is true.
- `enable_profiling` property: Enable profiling for this session. Default is false.
- `execution_mode` property: Sets the execution mode. Default is sequential.
- `execution_order` property: Sets the execution order. Default is basic topological order.

#### `SessionOptions.get_session_config_entry(...)`

```text
get_session_config_entry(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str) -> str

Get a single session configuration value using the given configuration key.
```
- `graph_optimization_level` property: Graph optimization level for this session.

#### `SessionOptions.has_providers(...)`

```text
has_providers(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions) -> bool

Returns true if the SessionOptions has been configured with providers, OrtEpDevices, or
policies that will run the model.
```
- `inter_op_num_threads` property: Sets the number of threads used to parallelize the execution of the graph (across nodes). Default is 0 to let onnxruntime choose.
- `intra_op_num_threads` property (name used in intelkb): Sets the number of threads used to parallelize the execution within nodes. Default is 0 to let onnxruntime choose.
- `log_severity_level` property: Log severity level. Applies to session load, initialization, etc. 0:Verbose, 1:Info, 2:Warning. 3:Error, 4:Fatal. Default is 2.
- `log_verbosity_level` property: VLOG level if DEBUG build and session_log_severity_level is 0. Applies to session load, initialization, etc. Default is 0.
- `logid` property: Logger id to use for session output.
- `optimized_model_filepath` property: File path to serialize optimized model to. Optimized model is not serialized unless optimized_model_filepath is set. Serialized model format will default to ONNX unless: - add_session_config_entry is 
- `profile_file_prefix` property: The prefix of the profile file. The current time will be appended to the file name.

#### `SessionOptions.register_custom_ops_library(...)`

```text
register_custom_ops_library(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: str) -> None

Specify the path to the shared library containing the custom op kernels required to run a model.
```

#### `SessionOptions.set_ep_context_data_read_func(...)`

```text
set_ep_context_data_read_func(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, read_func: collections.abc.Callable[[str, onnxruntime.capi.onnxruntime_pybind11_state.OrtEpContextDataBuffer], None], max_data_size: typing.SupportsInt | typing.SupportsIndex) -> None

Register a bounded callback that supplies external EPContext data during session loading.

The callback receives the data name and an OrtEpContextDataBuffer. It must call allocate(size) exactly once,
where size is at most max_data_size, then populate that buffer with one or more write(data, offset) calls.
The output object and its allocator are valid only until the callback returns.
The Python callback registration retains and enforces max_data_size; the native API stores only the callback and state.

ORT may invoke the callback concurrently. Synchronize any shared Python state.
```

#### `SessionOptions.set_load_cancellation_flag(...)`

```text
set_load_cancellation_flag(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: bool) -> None

Request inference session load cancellation
```

#### `SessionOptions.set_provider_selection_policy(...)`

```text
set_provider_selection_policy(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: onnxruntime.capi.onnxruntime_pybind11_state.OrtExecutionProviderDevicePolicy) -> None

Sets the execution provider selection policy for the session. Allows users to specify a
selection policy for automatic execution provider (EP) selection.
```

#### `SessionOptions.set_provider_selection_policy_delegate(...)`

```text
set_provider_selection_policy_delegate(self: onnxruntime.capi.onnxruntime_pybind11_state.SessionOptions, arg0: collections.abc.Callable[[collections.abc.Sequence[onnxruntime.capi.onnxruntime_pybind11_state.OrtEpDevice], collections.abc.Mapping[str, str], collections.abc.Mapping[str, str], typing.SupportsInt | typing.SupportsIndex], list[onnxruntime.capi.onnxruntime_pybind11_state.OrtEpDevice]]) -> None

Sets the execution provider selection policy delegate for the session. Allows users to specify a
custom selection policy function for automatic execution provider (EP) selection. The delegate must return a list of
selected OrtEpDevice instances. The signature of the delegate is
def custom_delegate(ep_devices: Sequence[OrtEpDevice], model_metadata: dict[str, str], runtime_metadata: dict[str, str],
max_selections: int) -> Sequence[OrtEpDevice]
```
- `use_deterministic_compute` property: Whether to use deterministic compute. Default is false.
- `use_per_session_threads` property: Whether to use per-session thread pool. Default is True.


## Modules intelkb imports from: public names

### `onnxruntime`

```text
ONNX Runtime is a performance-focused scoring engine for Open Neural Network Exchange (ONNX) models.
For more information on ONNX Runtime, please see `aka.ms/onnxruntime <https://aka.ms/onnxruntime/>`_
or the `Github project <https://github.com/microsoft/onnxruntime/>`_.
```

- `AdapterFormat` (class): This class is used to create adapter files from python structures
- `ExecutionMode` (class): Members:
- `ExecutionOrder` (class): Members:
- `GraphOptimizationLevel` (class): Members:
- `IOBinding` (class): This class provides API to bind input/output to a specified device, e.g. GPU.
- `InferenceSession` (class): This is the main class used to run a model.
- `LoraAdapter` (class)
- `ModelCompiler` (class): This class is used to compile an ONNX model. A compiled ONNX model has EPContext nodes that each encapsulates a subgraph compiled/optimized for a specific execution provider.
- `ModelMetadata` (class): Pre-defined and custom metadata about the model. It is usually used to identify the model used to run the prediction and facilitate the comparison.
- `ModelPackage` (class): Author model packages using the native model package library. JSON arguments are strings.
- `ModelPackageComponentContext` (class): A selected component variant from an existing model package.
- `ModelPackageContext` (class): Open and inspect an existing model package.
- `ModelPackageOptions` (class): Execution provider configuration used for package variant selection.
- `ModelPackageWriteMode` (class): Members:
- `NodeArg` (class): Node argument definition, for both input and output, including arg name, arg type (contains both type and shape).
- `OrtAllocatorType` (class): Members:
- `OrtArenaCfg` (class)
- `OrtCompileApiFlags` (class): Members:
- `OrtDevice` (class): A data structure that exposes the underlying C++ OrtDevice
- `OrtDeviceMemoryType` (class): Members:
- `OrtDeviceVendorId` (class): Vendor IDs aligned with OrtDevice::VendorIds in ortdevice.h.
- `OrtEpAssignedNode` (class): Contains information about a node assigned to an execution provider
- `OrtEpAssignedSubgraph` (class): Contains information about a subgraph assigned to an execution provider
- `OrtEpContextData` (class): Non-owning view of named EPContext data, valid only during its write callback.
- `OrtEpContextDataBuffer` (class): Allocator-backed output valid only during its EPContext data read callback.
- `OrtEpDevice` (class): Represents a hardware device that an execution provider supports for model inference.
- `OrtExecutionProviderDevicePolicy` (class): Members:
- `OrtExternalInitializerInfo` (class): Location information for initializer data stored in an external file
- `OrtHardwareDevice` (class): ONNX Runtime hardware device information.
- `OrtHardwareDeviceType` (class): Members:
- `OrtMemType` (class): Members:
- `OrtMemoryInfo` (class)
- `OrtMemoryInfoDeviceType` (class): Members:
- `OrtSparseFormat` (class): Members:
- `OrtSyncStream` (class): Represents a synchronization stream for model inference.
- `OrtValue` (class): A data structure that supports all ONNX data formats (tensors and non-tensors) that allows users to place the data backing these on a device, for example, on a CUDA supported device. This class provid
- `RunOptions` (class): Configuration information for a single Run.
- `SessionIOBinding` (class)
- `SessionOptions` (class): Configuration information for a session.
- `SparseTensor` (class): A data structure that project the C++ SparseTensor object The class provides API to work with the object. Depending on the format, the class will hold more than one buffer depending on the format
- `capi` (module)
- `copy_tensors(src: 'Sequence[OrtValue]', dst: 'Sequence[OrtValue]', stream=None) -> 'None'` (function): Copy tensor data from source OrtValue sequence to destination OrtValue sequence.
- `create_and_register_allocator(...)` (function): create_and_register_allocator(arg0: OrtMemoryInfo, arg1: OrtArenaCfg) -> None
- `create_and_register_allocator_v2(...)` (function): create_and_register_allocator_v2(arg0: str, arg1: OrtMemoryInfo, arg2: collections.abc.Mapping[str, str], arg3: OrtArenaCfg) -> None
- `cuda_version` (str)
- `disable_telemetry_events(...)` (function): disable_telemetry_events() -> None
- `enable_telemetry_events(...)` (function): enable_telemetry_events() -> None
- `get_all_providers(...)` (function): get_all_providers() -> list[str]
- `get_available_providers(...)` (function): get_available_providers() -> list[str]
- `get_build_info(...)` (function): get_build_info() -> str
- `get_device(...)` (function): get_device() -> str
- `get_ep_devices(...)` (function): get_ep_devices() -> list[OrtEpDevice]
- `get_version_string(...)` (function): get_version_string() -> str
- `has_collective_ops(...)` (function): has_collective_ops() -> bool
- `import_capi_exception` (NoneType)
- `onnxruntime_validation` (module)
- `package_name` (str)
- `preload_dlls(cuda: bool = True, cudnn: bool = True, msvc: bool = True, directory=None)` (function): Preload CUDA 12.x+ and optional cuDNN 9.x DLLs in Windows or Linux, and MSVC runtime DLLs in Windows.
- `print_debug_info()` (function): Print information to help debugging.
- `register_execution_provider_library(...)` (function): register_execution_provider_library(arg0: str, arg1: str) -> None
- `set_default_logger_callback(...)` (function): set_default_logger_callback(callback: object, severity: typing.SupportsInt | typing.SupportsIndex = 2) -> None
- `set_default_logger_severity(...)` (function): set_default_logger_severity(arg0: typing.SupportsInt | typing.SupportsIndex) -> None
- `set_default_logger_verbosity(...)` (function): set_default_logger_verbosity(arg0: typing.SupportsInt | typing.SupportsIndex) -> None
- `set_global_thread_pool_sizes(...)` (function): set_global_thread_pool_sizes(intra_op_num_threads: typing.SupportsInt | typing.SupportsIndex = 0, inter_op_num_threads: typing.SupportsInt | typing.SupportsIndex = 0) -> None
- `set_seed(...)` (function): set_seed(arg0: typing.SupportsInt | typing.SupportsIndex) -> None
- `unregister_execution_provider_library(...)` (function): unregister_execution_provider_library(arg0: str) -> None
- `version` (str)

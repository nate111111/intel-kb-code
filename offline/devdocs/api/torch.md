# torch 2.15.0: API reference for intelkb

- Package: `torch` version **2.15.0** (installed in the build venv; the bundle locks the same version)
- Import as: `torch`
- Licence: Apache-2.0 AND Apache-2.0 WITH LLVM-exception AND BSD-2-Clause AND BSD-3-Clause AND BSL-1.0 AND ISC AND MIT AND Zlib
- Summary: Tensors and Dynamic neural networks in Python with strong GPU acceleration
- Documentation: https://pytorch.org/docs
- Forum: https://discuss.pytorch.org
- Homepage: https://pytorch.org
- Issue Tracker: https://github.com/pytorch/pytorch/issues
- Repository: https://github.com/pytorch/pytorch

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/torch/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `torch` | intelkb/nli.py:74, intelkb/nli.py:118, intelkb/nli.py:125 |
| `torch.no_grad` | intelkb/nli.py:128 |
| `torch.set_num_threads` | intelkb/nli.py:76 |
| `torch.softmax` | intelkb/nli.py:122 |

## Names intelkb uses

### `torch.no_grad` (class)

Defined as `torch.autograd.grad_mode.no_grad` in `torch/autograd/grad_mode.py:22`.

Signature: `no_grad() -> None`

```text
Context-manager that disables gradient calculation.

Disabling gradient calculation is useful for inference, when you are sure
that you will not call :meth:`Tensor.backward()`. It will reduce memory
consumption for computations that would otherwise have `requires_grad=True`.

In this mode, the result of every computation will have
`requires_grad=False`, even when the inputs have `requires_grad=True`.
There is an exception! All factory functions, or functions that create
a new Tensor and take a requires_grad kwarg, will NOT be affected by
this mode.

This context manager is thread local; it will not affect computation
in other threads.

Also functions as a decorator.

.. note::
    No-grad is one of several mechanisms that can enable or
    disable gradients locally see :ref:`locally-disable-grad-doc` for
    more information on how they compare.

.. note::
    This API does not apply to :ref:`forward-mode AD <forward-mode-ad>`.
    If you want to disable forward AD for a computation, you can unpack
    your dual tensors.

Example::
    >>> # xdoctest: +SKIP
    >>> x = torch.tensor([1.], requires_grad=True)
    >>> with torch.no_grad():
    ...     y = x * 2
    >>> y.requires_grad
    False
    >>> @torch.no_grad()
    ... def doubler(x):
    ...     return x * 2
    >>> z = doubler(x)
    >>> z.requires_grad
    False
    >>> @torch.no_grad()
    ... def tripler(x):
    ...     return x * 3
    >>> z = tripler(x)
    >>> z.requires_grad
    False
    >>> # factory function exception
    >>> with torch.no_grad():
    ...     a = torch.nn.Parameter(torch.rand(10))
    >>> a.requires_grad
    True
```

Public members:


#### `no_grad.__init__(self) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `no_grad.clone(self)`


### `torch.set_num_threads` (function)


Signature: `set_num_threads(...)`

```text
set_num_threads(int)

Sets the number of threads used for intraop parallelism on CPU.

.. warning::
    To ensure that the correct number of threads is used, set_num_threads
    must be called before running eager, JIT or autograd code.
```

### `torch.softmax` (function)

Defined as `torch._VariableFunctionsClass.softmax`.

Signature: `softmax(...)`

```text
softmax(input, dim, *, dtype=None) -> Tensor

Alias for :func:`torch.nn.functional.softmax`.
```


## Modules intelkb imports from: public names

### `torch`

```text
The torch package contains data structures for multi-dimensional
tensors and defines mathematical operations over these tensors.
Additionally, it provides many utilities for efficient serialization of
Tensors and arbitrary types, and other useful utilities.

It has a CUDA counterpart, that enables you to run your tensor computations
on an NVIDIA GPU with compute capability >= 3.0.
```

- `AVG` (AggregationType)
- `AcceleratorError` (class): Exception raised while executing on device
- `AggregationType` (class): Members:
- `AliasDb` (class)
- `AnyType` (class)
- `Argument` (class)
- `ArgumentSpec` (class)
- `AwaitType` (class)
- `BenchmarkConfig` (class)
- `BenchmarkExecutionStats` (class)
- `Block` (class)
- `BoolStorage` (class)
- `BoolTensor` (class)
- `BoolType` (class)
- `BufferDict` (class)
- `ByteStorage` (class)
- `ByteTensor` (class)
- `CallStack` (class)
- `Capsule` (class)
- `CharStorage` (class)
- `CharTensor` (class)
- `ClassType` (class)
- `Code` (class)
- `CompilationUnit` (class)
- `CompleteArgumentSpec` (class)
- `ComplexType` (class)
- `ConcreteModuleType` (class)
- `ConcreteModuleTypeBuilder` (class)
- `DeepCopyMemoTable` (class)
- `DeserializationStorageContext` (class)
- `DeviceObjType` (class)
- `DictType` (class)
- `DisableTorchFunction` (class)
- `DisableTorchFunctionSubclass` (class)
- `DispatchKey` (class): Members:
- `DispatchKeySet` (class)
- `DoubleStorage` (class)
- `DoubleTensor` (class)
- `EnumType` (class)
- `ErrorReport` (class)
- `Event` (class): Event(device=None, *, enable_timing=False, blocking=False, interprocess=False)
- `ExcludeDispatchKeyGuard` (class)
- `ExecutionPlan` (class)
- `FatalError` (class): Common base class for all non-exit exceptions.
- `FileCheck` (class)
- `FloatStorage` (class)
- `FloatTensor` (class)
- `FloatType` (class)
- `FunctionSchema` (class)
- `Future` (class)
- `FutureType` (class)
- `Generator` (class)
- `GradScaler` (class): An instance ``scaler`` of :class:`GradScaler`.
- `Gradient` (class)
- `Graph` (class)
- `GraphExecutorState` (class)
- `IODescriptor` (class)
- `InferredType` (class)
- `IntStorage` (class)
- `IntTensor` (class)
- `IntType` (class)
- `InterfaceType` (class)
- `JITException` (class): Common base class for all non-exit exceptions.
- `ListType` (class)
- `LiteScriptModule` (class)
- `LockingLogger` (class)
- `LongStorage` (class)
- `LongTensor` (class)
- `ModuleDict` (class)
- `Node` (class)
- `NoneType` (class)
- `NoopLogger` (class)
- `NumberType` (class)
- `OperatorInfo` (class)
- `OptionalType` (class)
- `OutOfMemoryError` (class): Exception raised when device is out of memory
- `ParameterDict` (class)
- `PyObjectType` (class)
- `PyTorchFileReader` (class)
- `PyTorchFileWriter` (class)
- `RRefType` (class)
- `SUM` (AggregationType)
- `ScriptClass` (class)
- `ScriptClassFunction` (class)
- `ScriptDict` (class)
- `ScriptDictIterator` (class)
- `ScriptDictKeyIterator` (class)
- `ScriptFunction` (class): Functionally equivalent to a :class:`ScriptModule`, but represents a single function and does not have any attributes or Parameters.
- `ScriptList` (class)
- `ScriptListIterator` (class)
- `ScriptMethod` (class)
- `ScriptModule` (class)
- `ScriptModuleSerializer` (class)
- `ScriptObject` (class)
- `ScriptObjectProperty` (class)
- `SerializationStorageContext` (class)
- `ShortStorage` (class)
- `ShortTensor` (class)
- `Size` (class): Built-in immutable sequence.
- `StaticModule` (class)
- `Stream` (class): Stream(device, *, priority) -> Stream
- `StreamObjType` (class)
- `StringType` (class)
- `SymBool` (class): Like a bool (including magic methods), but redirects all operations on the wrapped node. This is used in particular to symbolically record operations in the symbolic shape workflow.
- `SymBoolType` (class)
- `SymFloat` (class): Like a float (including magic methods), but redirects all operations on the wrapped node. This is used in particular to symbolically record operations in the symbolic shape workflow.
- `SymInt` (class): Like an int (including magic methods), but redirects all operations on the wrapped node. This is used in particular to symbolically record operations in the symbolic shape workflow.
- `SymIntType` (class)
- `Tag` (class): Members:
- `Tensor` (class)
- `TensorType` (class)
- `ThroughputBenchmark` (class)
- `TracingState` (class)
- `TupleType` (class)
- `Type` (class)
- `TypedStorage` (class)
- `UnionType` (class)
- `UntypedStorage` (class)
- `Use` (class)
- `Value` (class)
- `abs(...)` (function): abs(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `abs_(...)` (function): abs_(input) -> Tensor
- `absolute(...)` (function): absolute(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `acos(...)` (function): acos(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `acos_(...)` (function): acos_(input) -> Tensor
- `acosh(...)` (function): acosh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `acosh_(...)` (function): acosh_(input) -> Tensor
- `adaptive_avg_pool1d(...)` (function): adaptive_avg_pool1d(input, output_size) -> Tensor
- `adaptive_max_pool1d(...)` (function)
- `add(...)` (function): add(input, other, *, alpha=1, out=None) -> Tensor
- `addbmm(...)` (function): addbmm(input, batch1, batch2, *, beta=1, alpha=1, out=None) -> Tensor
- `addcdiv(...)` (function): addcdiv(input, tensor1, tensor2, *, value=1, out=None) -> Tensor
- `addcmul(...)` (function): addcmul(input, tensor1, tensor2, *, value=1, out=None) -> Tensor
- `addmm(...)` (function): addmm(input, mat1, mat2, *, beta=1, alpha=1, out=None) -> Tensor
- `addmv(...)` (function): addmv(input, mat, vec, *, beta=1, alpha=1, out=None) -> Tensor
- `addmv_(...)` (function): addmv_(input, mat, vec, *, beta=1, alpha=1) -> Tensor
- `addr(...)` (function): addr(input, vec1, vec2, *, beta=1, alpha=1, out=None) -> Tensor
- `adjoint(...)` (function): adjoint(input: Tensor) -> Tensor Returns a view of the tensor conjugated and with the last two dimensions transposed.
- `affine_grid_generator(...)` (function)
- `alias_copy(...)` (function): Performs the same operation as :func:`torch.alias`, but all output tensors are freshly created instead of aliasing the input.
- `all(...)` (function): all(input: Tensor, *, out=None) -> Tensor
- `allclose(...)` (function): allclose(input: Tensor, other: Tensor, rtol: float = 1e-05, atol: float = 1e-08, equal_nan: bool = False) -> bool
- `alpha_dropout(...)` (function)
- `alpha_dropout_(...)` (function): alpha_dropout_(input, p, train) -> Tensor
- `amax(...)` (function): amax(input, dim=None, keepdim=False, *, out=None) -> Tensor
- `amin(...)` (function): amin(input, dim=None, keepdim=False, *, out=None) -> Tensor
- `aminmax(...)` (function): aminmax(input, *, dim=None, keepdim=False, out=None) -> (Tensor min, Tensor max)
- `angle(...)` (function): angle(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `any(...)` (function): any(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arange(...)` (function): arange(start=0, end, step=1, *, out=None, dtype=None, layout=torch.strided, device=None, requires_grad=False) -> Tensor
- `arccos(...)` (function): arccos(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arccos_(...)` (function): arccos_(input) -> Tensor
- `arccosh(...)` (function): arccosh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arccosh_(...)` (function): arccosh_(input) -> Tensor
- `arcsin(...)` (function): arcsin(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arcsin_(...)` (function): arcsin_(input) -> Tensor
- `arcsinh(...)` (function): arcsinh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arcsinh_(...)` (function): arcsinh_(input) -> Tensor
- `arctan(...)` (function): arctan(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arctan2(...)` (function): arctan2(input: Tensor, other: Tensor, *, out: Optional[Tensor]) -> Tensor Alias for :func:`torch.atan2`.
- `arctan_(...)` (function): arctan_(input) -> Tensor
- `arctanh(...)` (function): arctanh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `arctanh_(...)` (function): arctanh_(input) -> Tensor
- `are_deterministic_algorithms_enabled() -> bool` (function): Returns True if the global deterministic flag is turned on. Refer to :func:`torch.use_deterministic_algorithms` documentation for more details.
- `argmax(...)` (function): argmax(input) -> LongTensor
- `argmin(...)` (function): argmin(input, dim=None, keepdim=False) -> LongTensor
- `argsort(...)` (function): argsort(input, dim=-1, descending=False, *, stable=False) -> Tensor
- `argwhere(...)` (function): argwhere(input) -> Tensor
- `as_strided(...)` (function): as_strided(input, size, stride, storage_offset=None) -> Tensor
- `as_strided_(...)` (function): as_strided_(input, size, stride, storage_offset=None) -> Tensor
- `as_strided_copy(...)` (function): Performs the same operation as :func:`torch.as_strided`, but all output tensors are freshly created instead of aliasing the input.
- `as_strided_scatter(...)` (function): as_strided_scatter(input, src, size, stride, storage_offset=None) -> Tensor
- `as_tensor(...)` (function): as_tensor(data: Any, *, dtype: Optional[dtype] = None, device: Optional[DeviceLikeType]) -> Tensor
- `asarray(...)` (function): asarray(obj: Any, *, dtype: Optional[dtype], device: Optional[DeviceLikeType], copy: Optional[bool] = None, requires_grad: Optional[bool] = None) -> Tensor # noqa: B950
- `asin(...)` (function): asin(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `asin_(...)` (function): asin_(input) -> Tensor
- `asinh(...)` (function): asinh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `asinh_(...)` (function): asinh_(input) -> Tensor
- `atan(...)` (function): atan(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `atan2(...)` (function): atan2(input: Tensor, other: Tensor, *, out: Optional[Tensor]) -> Tensor
- `atan_(...)` (function): atan_(input) -> Tensor
- `atanh(...)` (function): atanh(input: Tensor, *, out: Optional[Tensor]) -> Tensor
- `atanh_(...)` (function): atanh_(input) -> Tensor
- `atleast_1d(*tensors)` (function): Returns a 1-dimensional view of each input tensor with zero dimensions. Input tensors with one or more dimensions are returned as-is.
- `atleast_2d(*tensors)` (function): Returns a 2-dimensional view of each input tensor with zero dimensions. Input tensors with two or more dimensions are returned as-is.
- `atleast_3d(*tensors)` (function): Returns a 3-dimensional view of each input tensor with zero dimensions. Input tensors with three or more dimensions are returned as-is.
- `autocast` (class): Instances of :class:`autocast` serve as context managers or decorators that allow regions of your script to run in mixed precision.
- `autocast_decrement_nesting(...)` (function)
- `autocast_increment_nesting(...)` (function)
- `avg_pool1d(...)` (function): avg_pool1d(input, kernel_size, stride=None, padding=0, ceil_mode=False, count_include_pad=True) -> Tensor
- `baddbmm(...)` (function): baddbmm(input, batch1, batch2, *, beta=1, alpha=1, out=None) -> Tensor
- `bartlett_window(...)` (function): bartlett_window(window_length, periodic=True, *, dtype=None, layout=torch.strided, device=None, requires_grad=False) -> Tensor
- `batch_norm(...)` (function)
- `batch_norm_backward_elemt(...)` (function)
- `batch_norm_backward_reduce(...)` (function)
- `batch_norm_elemt(...)` (function)
- `batch_norm_gather_stats(...)` (function)
- `batch_norm_gather_stats_with_counts(...)` (function)
- `batch_norm_stats(...)` (function)
- `batch_norm_update_stats(...)` (function)
- `bcomplex32` (dtype)
- `bernoulli(...)` (function): bernoulli(input: Tensor, *, generator: Optional[Generator], out: Optional[Tensor]) -> Tensor
- `bfloat16` (dtype)
- `bilinear(...)` (function): bilinear(input1, input2, weight, bias=None) -> Tensor
- `binary_cross_entropy_with_logits(...)` (function)
- `bincount(...)` (function): bincount(input, weights=None, minlength=0) -> Tensor
- `binomial(...)` (function)
- `bit` (dtype)
- `bits16` (dtype)
- `bits1x8` (dtype)
- `bits2x4` (dtype)
- `bits4x2` (dtype)
- `bits8` (dtype)
- `bitwise_and(...)` (function): bitwise_and(input, other, *, out=None) -> Tensor
- `bitwise_left_shift(...)` (function): bitwise_left_shift(input, other, *, out=None) -> Tensor
- `bitwise_not(...)` (function): bitwise_not(input, *, out=None) -> Tensor
- `bitwise_or(...)` (function): bitwise_or(input: Tensor, other: Tensor, *, out: Optional[Tensor]) -> Tensor
- `bitwise_right_shift(...)` (function): bitwise_right_shift(input, other, *, out=None) -> Tensor
- `bitwise_xor(...)` (function): bitwise_xor(input, other, *, out=None) -> Tensor
- `blackman_window(...)` (function): blackman_window(window_length, periodic=True, *, dtype=None, layout=torch.strided, device=None, requires_grad=False) -> Tensor
- `block_diag(*tensors)` (function): Create a block diagonal matrix from provided tensors.
- `bmm(...)` (function): bmm(input, mat2, *, out=None) -> Tensor
- `bool` (dtype)
- `broadcast_tensors(*tensors)` (function): broadcast_tensors(*tensors) -> List of Tensors
- `broadcast_to(...)` (function): broadcast_to(input, shape) -> Tensor
- `bucketize(...)` (function): bucketize(input, boundaries, *, out_int32=False, right=False, out=None) -> Tensor
- `can_cast(...)` (function): can_cast(from_, to) -> bool
- `cartesian_prod(*tensors: torch.Tensor) -> torch.Tensor` (function): Do cartesian product of the given sequence of tensors. The behavior is similar to python's `itertools.product`.
- `cat(...)` (function): cat(tensors, dim=0, *, out=None) -> Tensor
- `ccol_indices_copy(...)` (function)
- `cdist(x1, x2, p=2.0, compute_mode='use_mm_for_euclid_dist_if_necessary')` (function): Computes the batched p-norm distance between each pair of the two collections of row vectors.
- `cdouble` (dtype)
- `ceil(...)` (function): ceil(input, *, out=None) -> Tensor
- `ceil_(...)` (function): ceil_(input) -> Tensor
- `celu(...)` (function)
- `celu_(...)` (function): celu_(input, alpha=1.) -> Tensor
- `cfloat` (dtype)
- `chain_matmul(*matrices, out=None)` (function): Returns the matrix product of the :math:`N` 2-D tensors. This product is efficiently computed using the matrix chain order algorithm which selects the order in which incurs the lowest cost in terms of
- `chalf` (dtype)
- `channel_shuffle(...)` (function): channel_shuffle(input, groups) -> Tensor
- `cholesky_inverse(...)` (function): cholesky_inverse(L, upper=False, *, out=None) -> Tensor
- `cholesky_solve(...)` (function): cholesky_solve(B, L, upper=False, *, out=None) -> Tensor
- `choose_qparams_optimized(...)` (function)
- `chunk(...)` (function): chunk(input: Tensor, chunks: int, dim: int = 0) -> Tuple[Tensor, ...]
- `clamp(...)` (function): clamp(input, min=None, max=None, *, out=None) -> Tensor
- `clamp_(...)` (function): clamp_(input, min=None, max=None) -> Tensor
- `clamp_max(...)` (function)
- `clamp_max_(...)` (function)
- `clamp_min(...)` (function)
- `clamp_min_(...)` (function)
- ... (list cut)

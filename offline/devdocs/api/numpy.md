# numpy 2.5.5: API reference for intelkb

- Package: `numpy` version **2.5.5** (installed in the build venv; the bundle locks the same version)
- Import as: `numpy`
- Licence: BSD-3-Clause AND 0BSD AND MIT AND Zlib AND CC0-1.0
- Summary: Fundamental package for array computing in Python
- documentation: https://numpy.org/doc/
- download: https://pypi.org/project/numpy/#files
- homepage: https://numpy.org
- release notes: https://numpy.org/doc/stable/release
- source: https://github.com/numpy/numpy
- tracker: https://github.com/numpy/numpy/issues

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/numpy/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `numpy` | intelkb/embed.py:152, intelkb/embed.py:254, intelkb/embed.py:276, intelkb/embed.py:298, intelkb/index.py:967, intelkb/index.py:1000, intelkb/rerank.py:82 |
| `numpy.add.at` | intelkb/index.py:1013 |
| `numpy.arange` | intelkb/index.py:981 |
| `numpy.argsort` | intelkb/embed.py:285, intelkb/index.py:982, intelkb/index.py:1016 |
| `numpy.asarray` | intelkb/embed.py:156, intelkb/embed.py:255, intelkb/embed.py:256, intelkb/index.py:978, intelkb/index.py:979, intelkb/index.py:980, intelkb/rerank.py:95 |
| `numpy.clip` | intelkb/embed.py:328, intelkb/embed.py:332 |
| `numpy.diff` | intelkb/index.py:981 |
| `numpy.float32` | intelkb/embed.py:156, intelkb/embed.py:179, intelkb/embed.py:185, intelkb/embed.py:255, intelkb/embed.py:256, intelkb/index.py:979, intelkb/index.py:1009, intelkb/rerank.py:95 |
| `numpy.frombuffer` | intelkb/embed.py:178, intelkb/embed.py:184 |
| `numpy.fromiter` | intelkb/embed.py:280 |
| `numpy.int64` | intelkb/embed.py:280, intelkb/embed.py:300, intelkb/embed.py:301, intelkb/index.py:978, intelkb/index.py:980, intelkb/index.py:981, intelkb/rerank.py:87, intelkb/rerank.py:88 |
| `numpy.isin` | intelkb/embed.py:283 |
| `numpy.linalg.norm` | intelkb/embed.py:331 |
| `numpy.load` | intelkb/embed.py:155 |
| `numpy.maximum` | intelkb/embed.py:279 |
| `numpy.repeat` | intelkb/index.py:981 |
| `numpy.searchsorted` | intelkb/index.py:1011 |
| `numpy.size` | intelkb/embed.py:256 |
| `numpy.uint32` | intelkb/embed.py:178 |
| `numpy.zeros` | intelkb/embed.py:300, intelkb/embed.py:301, intelkb/index.py:1009, intelkb/rerank.py:87, intelkb/rerank.py:88 |
| `numpy.zeros_like` | intelkb/embed.py:307, intelkb/rerank.py:92 |

## Names intelkb uses

### `numpy.add.at` (function)


Signature: `at(a, indices, b=None, /)`

```text
at(a, indices, b=None, /)

Performs unbuffered in place operation on operand 'a' for elements
specified by 'indices'. For addition ufunc, this method is equivalent to
``a[indices] += b``, except that results are accumulated for elements that
are indexed more than once. For example, ``a[[0,0]] += 1`` will only
increment the first element once because of buffering, whereas
``add.at(a, [0,0], 1)`` will increment the first element twice.

Parameters
----------
a : array_like
    The array to perform in place operation on.
indices : array_like or tuple
    Array like index object or slice object for indexing into first
    operand. If first operand has multiple dimensions, indices can be a
    tuple of array like index objects or slice objects.
b : array_like
    Second operand for ufuncs requiring two operands. Operand must be
    broadcastable over first operand after indexing or slicing.

Examples
--------
Set items 0 and 1 to their negative values:

>>> import numpy as np
>>> a = np.array([1, 2, 3, 4])
>>> np.negative.at(a, [0, 1])
>>> a
array([-1, -2,  3,  4])

Increment items 0 and 1, and increment item 2 twice:

>>> a = np.array([1, 2, 3, 4])
>>> np.add.at(a, [0, 1, 2, 2], 1)
>>> a
array([2, 3, 5, 4])

Add items 0 and 1 in first array to second array,
and store results in first array:

>>> a = np.array([1, 2, 3, 4])
>>> b = np.array([1, 2])
>>> np.add.at(a, [0, 1], b)
>>> a
array([2, 4, 3, 4])
```

### `numpy.arange` (function)


Signature: `arange(start_or_stop, /, stop=None, step=1, *, dtype=None, device=None, like=None)`

```text
arange([start,] stop[, step,], dtype=None, *, device=None, like=None)

Return evenly spaced values within a given interval.

``arange`` can be called with a varying number of positional arguments:

* ``arange(stop)``: Values are generated within the half-open interval
  ``[0, stop)`` (in other words, the interval including `start` but
  excluding `stop`).
* ``arange(start, stop)``: Values are generated within the half-open
  interval ``[start, stop)``.
* ``arange(start, stop, step)`` Values are generated within the half-open
  interval ``[start, stop)``, with spacing between values given by
  ``step``.

For integer arguments the function is roughly equivalent to the Python
built-in :py:class:`range`, but returns an ndarray rather than a ``range``
instance.

When using a non-integer step, such as 0.1, it is often better to use
`numpy.linspace`.

See the Warning sections below for more information.

Parameters
----------
start : integer or real, optional
    Start of interval.  The interval includes this value.  The default
    start value is 0.
stop : integer or real
    End of interval.  The interval does not include this value, except
    in some cases where `step` is not an integer and floating point
    round-off affects the length of `out`.
step : integer or real, optional
    Spacing between values.  For any output `out`, this is the distance
    between two adjacent values, ``out[i+1] - out[i]``.  The default
    step size is 1.  If `step` is specified as a position argument,
    `start` must also be given.
dtype : dtype, optional
    The type of the output array.  If `dtype` is not given, infer the data
    type from the other input arguments.
device : str, optional
    The device on which to place the created array. Default: ``None``.
    For Array-API interoperability only, so must be ``"cpu"`` if passed.

    .. versionadded:: 2.0.0
like : array_like, optional
    Reference object to allow the creation of arrays which are not
    NumPy arrays. If an array-like passed in as ``like`` supports
    the ``__array_function__`` protocol, the result will be defined
    by it. In this case, it ensures the creation of an array object
    compatible with that passed in via this argument.

    .. versionadded:: 1.20.0

Returns
-------
arange : ndarray
    Array of evenly spaced values.

    For floating point arguments, the length of the result is
    ``ceil((stop - start)/step)``.  Because of floating point overflow,
    this rule may result in the last element of `out` being greater
    than `stop`.

Warnings
--------
The length of the output might not be numerically stable.

Another stability issue is due to the internal implementation of
`numpy.arange`.
The actual step value used to populate the array is
``dtype(start + step) - dtype(start)`` and not `step`. Precision loss
can occur here, due to casting or due to using floating points when
`start` is much larger than `step`. This can lead to unexpected
behaviour. For example::

  >>> np.arange(0, 5, 0.5, dtype=np.int_)
  array([0, 0, 0, 0, 0, 0, 0, 0, 0, 0])
  >>> np.arange(-3, 3, 0.5, dtype=np.int_)
  array([-3, -2, -1,  0,  1,  2,  3,  4,  5,  6,  7,  8])

In such cases, the use of `numpy.linspace` should be preferred.

The built-in :py:class:`range` generates :std:doc:`Python built-in integers
that have arbitrary size <python:c-api/long>`, while `numpy.arange`
produces `numpy.int32` or `numpy.int64` numbers. This may result in
incorrect results for large integer values::

  >>> power = 40
  >>> modulo = 10000
  >>> x1 = [(n ** power) % modulo for n in range(8)]
  >>> x2 = [(n ** power) % modulo for n in np.arange(8)]
  >>> print(x1)
  [0, 1, 7776, 8801, 6176, 625, 6576, 4001]  # correct
  >>> print(x2)
  [0, 1, 7776, 7185, 0, 5969, 4816, 3361]  # incorrect

See Also
--------
numpy.linspace : Evenly spaced numbers with careful handling of endpoints.
numpy.ogrid: Arrays of evenly spaced numbers in N-dimensions.
numpy.mgrid: Grid-shaped arrays of evenly spaced numbers in N-dimensions.
:ref:`how-to-partition`

Examples
--------
>>> import numpy as np
>>> np.arange(3)
array([0, 1, 2])
>>> np.arange(3.0)
array([ 0.,  1.,  2.])
>>> np.arange(3,7)
array([3, 4, 5, 6])
>>> np.arange(3,7,2)
array([3, 5])
```

### `numpy.argsort` (function)


Signature: `argsort(a, axis=-1, kind=None, order=None, *, stable=None, descending=<no value>)`

```text
Returns the indices that would sort an array.

Perform an indirect sort along the given axis using the algorithm specified
by the `kind` keyword. It returns an array of indices of the same shape as
`a` that index data along the given axis in sorted order.

Parameters
----------
a : array_like
    Array to sort.
axis : int or None, optional
    Axis along which to sort.  The default is -1 (the last axis). If None,
    the flattened array is used.
kind : {'quicksort', 'mergesort', 'heapsort', 'stable'}, optional
    Sorting algorithm. The default is 'quicksort'. Note that both 'stable'
    and 'mergesort' use timsort under the covers and, in general, the
    actual implementation will vary with data type. The 'mergesort' option
    is retained for backwards compatibility.
order : str or list of str, optional
    When `a` is an array with fields defined, this argument specifies
    which fields to compare first, second, etc.  A single field can
    be specified as a string, and not all fields need be specified,
    but unspecified fields will still be used, in the order in which
    they come up in the dtype, to break ties.
stable : bool, optional
    Sort stability. If ``True``, the returned array will maintain
    the relative order of ``a`` values which compare as equal.
    If ``False`` or ``None``, this is not guaranteed. Internally,
    this option selects ``kind='stable'``. Default: ``None``.

    .. versionadded:: 2.0.0
descending : bool, optional
    Sort order. If ``True``, the returned array will be sorted in
    descending order. If ``False`` or ``None``, the returned array will
    be sorted in ascending order. Values that are NaN are sorted to the
    end for both orders. Default: ``None``.

    .. versionadded:: 2.5.0

Returns
-------
index_array : ndarray, int
    Array of indices that sort `a` along the specified `axis`.
    If `a` is one-dimensional, ``a[index_array]`` yields a sorted `a`.
    More generally, ``np.take_along_axis(a, index_array, axis=axis)``
    always yields the sorted `a`, irrespective of dimensionality.

See Also
--------
sort : Describes sorting algorithms used.
lexsort : Indirect stable sort with multiple keys.
ndarray.sort : Inplace sort.
argpartition : Indirect partial sort.
take_along_axis : Apply ``index_array`` from argsort
                  to an array as if by calling sort.

Notes
-----
See `sort` for notes on the different sorting algorithms.

As of NumPy 1.4.0 `argsort` works with real/complex arrays containing
nan values. The enhanced sort order is documented in `sort`.

Examples
--------
One dimensional array:

>>> import numpy as np
>>> x = np.array([3, 1, 2])
>>> np.argsort(x)
array([1, 2, 0])

Two-dimensional array:

>>> x = np.array([[0, 3], [2, 2]])
>>> x
array([[0, 3],
       [2, 2]])

>>> ind = np.argsort(x, axis=0)  # sorts along first axis (down)
>>> ind
array([[0, 1],
       [1, 0]])
>>> np.take_along_axis(x, ind, axis=0)  # same as np.sort(x, axis=0)
array([[0, 2],
       [2, 3]])

>>> ind = np.argsort(x, axis=1)  # sorts along last axis (across)
>>> ind
array([[0, 1],
       [0, 1]])
>>> np.take_along_axis(x, ind, axis=1)  # same as np.sort(x, axis=1)
array([[0, 3],
       [2, 2]])

Indices of the sorted elements of an N-dimensional array:

>>> ind = np.unravel_index(np.argsort(x, axis=None), x.shape)
>>> ind
(array([0, 1, 1, 0]), array([0, 0, 1, 1]))
>>> x[ind]  # same as np.sort(x, axis=None)
array([0, 2, 2, 3])

Sorting with keys:

>>> x = np.array([(1, 0), (0, 1)], dtype=[('x', '<i4'), ('y', '<i4')])
>>> x
array([(1, 0), (0, 1)],
      dtype=[('x', '<i4'), ('y', '<i4')])

>>> np.argsort(x, order=('x','y'))
array([1, 0])

>>> np.argsort(x, order=('y','x'))
array([0, 1])
```

### `numpy.asarray` (function)


Signature: `asarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)`

```text
asarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)

Convert the input to an array.

Parameters
----------
a : array_like
    Input data, in any form that can be converted to an array.  This
    includes lists, lists of tuples, tuples, tuples of tuples, tuples
    of lists and ndarrays.
dtype : data-type, optional
    By default, the data-type is inferred from the input data.
order : {'C', 'F', 'A', 'K'}, optional
    The memory layout of the output.
    'C' gives a row-major layout (C-style),
    'F' gives a column-major layout (Fortran-style).
    'C' and 'F' will copy if needed to ensure the output format.
    'A' (any) is equivalent to 'F' if input a is non-contiguous or Fortran-contiguous, otherwise, it is equivalent to 'C'.
    Unlike 'C' or 'F', 'A' does not ensure that the result is contiguous.
    'K' (keep) is the default and preserves the input order for the output.
device : str, optional
    The device on which to place the created array. Default: ``None``.
    For Array-API interoperability only, so must be ``"cpu"`` if passed.

    .. versionadded:: 2.0.0
copy : bool, optional
    If ``True``, then the object is copied. If ``None`` then the object is
    copied only if needed, i.e. if ``__array__`` returns a copy, if obj
    is a nested sequence, or if a copy is needed to satisfy any of
    the other requirements (``dtype``, ``order``, etc.).
    For ``False`` it raises a ``ValueError`` if a copy cannot be avoided.
    Default: ``None``.

    .. versionadded:: 2.0.0
like : array_like, optional
    Reference object to allow the creation of arrays which are not
    NumPy arrays. If an array-like passed in as ``like`` supports
    the ``__array_function__`` protocol, the result will be defined
    by it. In this case, it ensures the creation of an array object
    compatible with that passed in via this argument.

    .. versionadded:: 1.20.0

Returns
-------
out : ndarray
    Array interpretation of ``a``.  No copy is performed if the input
    is already an ndarray with matching dtype and order.  If ``a`` is a
    subclass of ndarray, a base class ndarray is returned.

See Also
--------
asanyarray : Similar function which passes through subclasses.
ascontiguousarray : Convert input to a contiguous array.
asfortranarray : Convert input to an ndarray with column-major memory order.
asarray_chkfinite : Similar function which checks input for NaNs and Infs.
fromiter : Create an array from an iterator.
fromfunction : Construct an array by executing a function on grid positions.

Examples
--------
Convert a list into an array:

>>> a = [1, 2]
>>> import numpy as np
>>> np.asarray(a)
array([1, 2])

Existing arrays are not copied:

>>> a = np.array([1, 2])
>>> np.asarray(a) is a
True

If `dtype` is set, array is copied only if dtype does not match:

>>> a = np.array([1, 2], dtype=np.float32)
>>> np.shares_memory(np.asarray(a, dtype=np.float32), a)
True
>>> np.shares_memory(np.asarray(a, dtype=np.float64), a)
False

Contrary to `asanyarray`, ndarray subclasses are not passed through:

>>> issubclass(np.recarray, np.ndarray)
True
>>> a = np.array([(1., 2), (3., 4)], dtype='f4,i4').view(np.recarray)
>>> np.asarray(a) is a
False
>>> np.asanyarray(a) is a
True
```

### `numpy.clip` (function)


Signature: `clip(a, a_min=<no value>, a_max=<no value>, out=None, *, min=<no value>, max=<no value>, **kwargs)`

```text
Clip (limit) the values in an array.

Given an interval, values outside the interval are clipped to
the interval edges.  For example, if an interval of ``[0, 1]``
is specified, values smaller than 0 become 0, and values larger
than 1 become 1.

Equivalent to but faster than ``np.minimum(a_max, np.maximum(a, a_min))``.

No check is performed to ensure ``a_min < a_max``.

Parameters
----------
a : array_like
    Array containing elements to clip.
a_min, a_max : array_like or None
    Minimum and maximum value. If ``None``, clipping is not performed on
    the corresponding edge. If both ``a_min`` and ``a_max`` are ``None``,
    the elements of the returned array stay the same. Both are broadcasted
    against ``a``.
out : ndarray, optional
    The results will be placed in this array. It may be the input
    array for in-place clipping.  `out` must be of the right shape
    to hold the output.  Its type is preserved.
min, max : array_like or None
    Array API compatible alternatives for ``a_min`` and ``a_max``
    arguments. Either ``a_min`` and ``a_max`` or ``min`` and ``max``
    can be passed at the same time. Default: ``None``.

    .. versionadded:: 2.1.0
**kwargs
    For other keyword-only arguments, see the
    :ref:`ufunc docs <ufuncs.kwargs>`.

Returns
-------
clipped_array : ndarray
    An array with the elements of `a`, but where values
    < `a_min` are replaced with `a_min`, and those > `a_max`
    with `a_max`.

See Also
--------
:ref:`ufuncs-output-type`

Notes
-----
When `a_min` is greater than `a_max`, `clip` returns an
array in which all values are equal to `a_max`,
as shown in the second example.

Examples
--------
>>> import numpy as np
>>> a = np.arange(10)
>>> a
array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
>>> np.clip(a, 1, 8)
array([1, 1, 2, 3, 4, 5, 6, 7, 8, 8])
>>> np.clip(a, 8, 1)
array([1, 1, 1, 1, 1, 1, 1, 1, 1, 1])
>>> np.clip(a, 3, 6, out=a)
array([3, 3, 3, 3, 4, 5, 6, 6, 6, 6])
>>> a
array([3, 3, 3, 3, 4, 5, 6, 6, 6, 6])
>>> a = np.arange(10)
>>> a
array([0, 1, 2, 3, 4, 5, 6, 7, 8, 9])
>>> np.clip(a, [3, 4, 1, 1, 1, 4, 4, 4, 4, 4], 8)
array([3, 4, 2, 3, 4, 5, 6, 7, 8, 8])
```

### `numpy.diff` (function)


Signature: `diff(a, n=1, axis=-1, prepend=<no value>, append=<no value>)`

```text
Calculate the n-th discrete difference along the given axis.

The first difference is given by ``out[i] = a[i+1] - a[i]`` along
the given axis, higher differences are calculated by using `diff`
recursively.

Parameters
----------
a : array_like
    Input array
n : int, optional
    The number of times values are differenced. If zero, the input
    is returned as-is.
axis : int, optional
    The axis along which the difference is taken, default is the
    last axis.
prepend, append : array_like, optional
    Values to prepend or append to `a` along axis prior to
    performing the difference.  Scalar values are expanded to
    arrays with length 1 in the direction of axis and the shape
    of the input array in along all other axes.  Otherwise the
    dimension and shape must match `a` except along axis.

Returns
-------
diff : ndarray
    The n-th differences. The shape of the output is the same as `a`
    except along `axis` where the dimension is smaller by `n`. The
    type of the output is the same as the type of the difference
    between any two elements of `a`. This is the same as the type of
    `a` in most cases. A notable exception is `datetime64`, which
    results in a `timedelta64` output array.

See Also
--------
gradient, ediff1d, cumsum

Notes
-----
Type is preserved for boolean arrays, so the result will contain
`False` when consecutive elements are the same and `True` when they
differ.

For unsigned integer arrays, the results will also be unsigned. This
should not be surprising, as the result is consistent with
calculating the difference directly:

>>> u8_arr = np.array([1, 0], dtype=np.uint8)
>>> np.diff(u8_arr)
array([255], dtype=uint8)
>>> u8_arr[1,...] - u8_arr[0,...]
np.uint8(255)

If this is not desirable, then the array should be cast to a larger
integer type first:

>>> i16_arr = u8_arr.astype(np.int16)
>>> np.diff(i16_arr)
array([-1], dtype=int16)

Examples
--------
>>> import numpy as np
>>> x = np.array([1, 2, 4, 7, 0])
>>> np.diff(x)
array([ 1,  2,  3, -7])
>>> np.diff(x, n=2)
array([  1,   1, -10])

>>> x = np.array([[1, 3, 6, 10], [0, 5, 6, 8]])
>>> np.diff(x)
array([[2, 3, 4],
       [5, 1, 2]])
>>> np.diff(x, axis=0)
array([[-1,  2,  0, -2]])

>>> x = np.arange('1066-10-13', '1066-10-16', dtype=np.datetime64)
>>> np.diff(x)
array([1, 1], dtype='timedelta64[D]')
```

### `numpy.float32` (class)


Signature: `float32(value=0, /)`

```text
Single-precision floating-point number type, compatible with C ``float``.

:Character code: ``'f'``
:Canonical name: `numpy.single`
:Alias on this platform (win32 AMD64): `numpy.float32`: 32-bit-precision floating-point number type: sign bit, 8 bits exponent, 23 bits mantissa.
```

Public members:

- `T` = getset_descriptor

#### `float32.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `float32.all(self, /, axis=None, out=None, keepdims=False, *, where=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.all`.
```

#### `float32.any(self, /, axis=None, out=None, keepdims=False, *, where=True)`

```text
Scalar method identical to `ndarray.any`.
```

#### `float32.argmax(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmax`.
```

#### `float32.argmin(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmin`.
```

#### `float32.argsort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.argsort`.
```

#### `float32.as_integer_ratio(self, /)`

```text
single.as_integer_ratio() -> (int, int)

Return a pair of integers, whose ratio is exactly equal to the original
floating point number, and with a positive denominator.
Raise `OverflowError` on infinities and a `ValueError` on NaNs.

>>> np.single(10.0).as_integer_ratio()
(10, 1)
>>> np.single(0.0).as_integer_ratio()
(0, 1)
>>> np.single(-.25).as_integer_ratio()
(-1, 4)
```

#### `float32.astype(self, /, dtype, order='K', casting='unsafe', subok=True, copy=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.astype`.
```
- `base` = getset_descriptor (name used in intelkb)

#### `float32.byteswap(self, /, inplace=False)`

```text
Scalar method identical to `ndarray.byteswap`.
```

#### `float32.choose(self, /, choices, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.choose`.
```

#### `float32.clip(self, /, min=None, max=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.clip`.
```

#### `float32.compress(self, /, condition, axis=None, out=None)`

```text
Scalar method identical to `ndarray.compress`.
```

#### `float32.conj(self, /)`

```text
Scalar method identical to `ndarray.conj`.
```

#### `float32.conjugate(self, /)`

```text
Scalar method identical to `ndarray.conjugate`.
```

#### `float32.copy(self, /, order='C')`

```text
Scalar method identical to `ndarray.copy`.
```

#### `float32.cumprod(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumprod`.
```

#### `float32.cumsum(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumsum`.
```
- `data` = getset_descriptor (name used in intelkb)
- `device` = getset_descriptor

#### `float32.diagonal(self, /, offset=0, axis1=0, axis2=1)`

```text
Scalar method identical to `ndarray.diagonal`.
```
- `dtype` = getset_descriptor (name used in intelkb)

#### `float32.dump(self, /, file)`

```text
Scalar method identical to `ndarray.dump`.
```

#### `float32.dumps(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.dumps`.
```

#### `float32.fill(self, /, value)`

```text
Scalar method identical to `ndarray.fill`.
```
- `flags` = getset_descriptor (name used in intelkb)
- `flat` = getset_descriptor

#### `float32.flatten(self, /, order='C')` (name used in intelkb)

```text
Scalar method identical to `ndarray.flatten`.
```

#### `float32.getfield(self, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.getfield`.
```
- `imag` = getset_descriptor

#### `float32.is_integer(self, /)` (name used in intelkb)

```text
single.is_integer() -> bool

Return ``True`` if the floating point number is finite with integral
value, and ``False`` otherwise.

.. versionadded:: 1.22

Examples
--------
>>> np.single(-2.0).is_integer()
True
>>> np.single(3.2).is_integer()
False
```

#### `float32.item(self, /, *args)` (name used in intelkb)

```text
Scalar method identical to `ndarray.item`.
```
- `itemsize` = getset_descriptor

#### `float32.max(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.max`.
```

#### `float32.mean(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.mean`.
```

#### `float32.min(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.min`.
```
- `nbytes` = getset_descriptor
- `ndim` = getset_descriptor

#### `float32.nonzero(self, /)`

```text
Scalar method identical to `ndarray.nonzero`.
```

#### `float32.prod(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.prod`.
```

#### `float32.put(self, indices, values, /, mode='raise')` (name used in intelkb)

```text
Scalar method identical to `ndarray.put`.
```

#### `float32.ravel(self, /, order='C')`

```text
Scalar method identical to `ndarray.ravel`.
```
- `real` = getset_descriptor

#### `float32.repeat(self, repeats, /, axis=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.repeat`.
```

#### `float32.reshape(self, /, *shape, order='C', copy=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.reshape`.
```

#### `float32.resize(self, /, *new_shape, refcheck=True)`

```text
Scalar method identical to `ndarray.resize`.
```

#### `float32.round(self, /, decimals=0, out=None)`

```text
Scalar method identical to `ndarray.round`.
```

#### `float32.searchsorted(self, v, /, side='left', sorter=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.searchsorted`.
```

#### `float32.setfield(self, val, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.setfield`.
```

#### `float32.setflags(self, /, *, write=None, align=None, uic=None)`

```text
Scalar method identical to `ndarray.setflags`.
```
- `shape` = getset_descriptor (name used in intelkb)
- `size` = getset_descriptor (name used in intelkb)

#### `float32.sort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sort`.
```

#### `float32.squeeze(self, /, axis=None)`

```text
Scalar method identical to `ndarray.squeeze`.
```

#### `float32.std(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.std`.
```
- `strides` = getset_descriptor

#### `float32.sum(self, /, axis=None, dtype=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sum`.
```

#### `float32.swapaxes(self, axis1, axis2, /)`

```text
Scalar method identical to `ndarray.swapaxes`.
```

#### `float32.take(self, indices, /, axis=None, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.take`.
```

#### `float32.to_device(self, device, /, *, stream=None)`

```text
Scalar method identical to `ndarray.to_device`.
```

#### `float32.tobytes(self, /, order='C')`

```text
Scalar method identical to `ndarray.tobytes`.
```

#### `float32.tofile(self, fid, /, sep='', format='%s')`

```text
Scalar method identical to `ndarray.tofile`.
```

#### `float32.tolist(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.tolist`.
```

#### `float32.trace(self, /, offset=0, axis1=0, axis2=1, dtype=None, out=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.trace`.
```

#### `float32.transpose(self, /, *axes)`

```text
Scalar method identical to `ndarray.transpose`.
```

#### `float32.var(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.var`.
```

#### `float32.view(self, /, *args, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.view`.
```

### `numpy.frombuffer` (function)


Signature: `frombuffer(buffer, dtype=None, count=-1, offset=0, *, like=None)`

```text
frombuffer(buffer, dtype=np.float64, count=-1, offset=0, *, like=None)

Interpret a buffer as a 1-dimensional array.

Parameters
----------
buffer : buffer_like
    An object that exposes the buffer interface.
dtype : data-type, optional
    Data-type of the returned array.  Default is `numpy.float64`.
count : int, optional
    Number of items to read. ``-1`` means all data in the buffer.
offset : int, optional
    Start reading the buffer from this offset (in bytes); default: 0.
like : array_like, optional
    Reference object to allow the creation of arrays which are not
    NumPy arrays. If an array-like passed in as ``like`` supports
    the ``__array_function__`` protocol, the result will be defined
    by it. In this case, it ensures the creation of an array object
    compatible with that passed in via this argument.

    .. versionadded:: 1.20.0

Returns
-------
out : ndarray

See also
--------
ndarray.tobytes
    Inverse of this operation, construct Python bytes from the raw data
    bytes in the array.

Notes
-----
If the buffer has data that is not in machine byte-order, this should
be specified as part of the data-type, e.g.::

  >>> dt = np.dtype(np.int_)
  >>> dt = dt.newbyteorder('>')
  >>> np.frombuffer(buf, dtype=dt) # doctest: +SKIP

The data of the resulting array will not be byteswapped, but will be
interpreted correctly.

This function creates a view into the original object.  This should be safe
in general, but it may make sense to copy the result when the original
object is mutable or untrusted.

Examples
--------
>>> import numpy as np
>>> s = b'hello world'
>>> np.frombuffer(s, dtype='S1', count=5, offset=6)
array([b'w', b'o', b'r', b'l', b'd'], dtype='|S1')

>>> np.frombuffer(b'\x01\x02', dtype=np.uint8)
array([1, 2], dtype=uint8)
>>> np.frombuffer(b'\x01\x02\x03\x04\x05', dtype=np.uint8, count=3)
array([1, 2, 3], dtype=uint8)
```

### `numpy.fromiter` (function)


Signature: `fromiter(iter, dtype, count=-1, *, like=None)`

```text
fromiter(iter, dtype, count=-1, *, like=None)

Create a new 1-dimensional array from an iterable object.

Parameters
----------
iter : iterable object
    An iterable object providing data for the array.
dtype : data-type
    The data-type of the returned array.

    .. versionchanged:: 1.23
        Object and subarray dtypes are now supported (note that the final
        result is not 1-D for a subarray dtype).

count : int, optional
    The number of items to read from *iterable*.  The default is -1,
    which means all data is read.
like : array_like, optional
    Reference object to allow the creation of arrays which are not
    NumPy arrays. If an array-like passed in as ``like`` supports
    the ``__array_function__`` protocol, the result will be defined
    by it. In this case, it ensures the creation of an array object
    compatible with that passed in via this argument.

    .. versionadded:: 1.20.0

Returns
-------
out : ndarray
    The output array.

Notes
-----
Specify `count` to improve performance.  It allows ``fromiter`` to
pre-allocate the output array, instead of resizing it on demand.

Examples
--------
>>> import numpy as np
>>> iterable = (x*x for x in range(5))
>>> np.fromiter(iterable, float)
array([  0.,   1.,   4.,   9.,  16.])

A carefully constructed subarray dtype will lead to higher dimensional
results:

>>> iterable = ((x+1, x+2) for x in range(5))
>>> np.fromiter(iterable, dtype=np.dtype((int, 2)))
array([[1, 2],
       [2, 3],
       [3, 4],
       [4, 5],
       [5, 6]])
```

### `numpy.int64` (class)


Signature: `int64(value=0, /)`

```text
Default signed integer type, 64bit on 64bit systems and 32bit on 32bit systems.

:Character code: ``'q'``
:Canonical name: `numpy.int_`
:Alias on this platform (win32 AMD64): `numpy.int64`: 64-bit signed integer (``-9_223_372_036_854_775_808`` to ``9_223_372_036_854_775_807``).
:Alias on this platform (win32 AMD64): `numpy.intp`: Signed integer large enough to fit pointer, compatible with C ``intptr_t``.
```

Public members:

- `T` = getset_descriptor

#### `int64.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `int64.all(self, /, axis=None, out=None, keepdims=False, *, where=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.all`.
```

#### `int64.any(self, /, axis=None, out=None, keepdims=False, *, where=True)`

```text
Scalar method identical to `ndarray.any`.
```

#### `int64.argmax(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmax`.
```

#### `int64.argmin(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmin`.
```

#### `int64.argsort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.argsort`.
```

#### `int64.astype(self, /, dtype, order='K', casting='unsafe', subok=True, copy=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.astype`.
```
- `base` = getset_descriptor (name used in intelkb)

#### `int64.bit_count(self, /)`

```text
int64.bit_count() -> int

Computes the number of 1-bits in the absolute value of the input.
Analogous to the builtin `int.bit_count` or ``popcount`` in C++.

Examples
--------
>>> np.int64(127).bit_count()
7
>>> np.int64(-127).bit_count()
7
```

#### `int64.byteswap(self, /, inplace=False)`

```text
Scalar method identical to `ndarray.byteswap`.
```

#### `int64.choose(self, /, choices, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.choose`.
```

#### `int64.clip(self, /, min=None, max=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.clip`.
```

#### `int64.compress(self, /, condition, axis=None, out=None)`

```text
Scalar method identical to `ndarray.compress`.
```

#### `int64.conj(self, /)`

```text
Scalar method identical to `ndarray.conj`.
```

#### `int64.conjugate(self, /)`

```text
Scalar method identical to `ndarray.conjugate`.
```

#### `int64.copy(self, /, order='C')`

```text
Scalar method identical to `ndarray.copy`.
```

#### `int64.cumprod(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumprod`.
```

#### `int64.cumsum(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumsum`.
```
- `data` = getset_descriptor (name used in intelkb)
- `denominator` = getset_descriptor
- `device` = getset_descriptor

#### `int64.diagonal(self, /, offset=0, axis1=0, axis2=1)`

```text
Scalar method identical to `ndarray.diagonal`.
```
- `dtype` = getset_descriptor (name used in intelkb)

#### `int64.dump(self, /, file)`

```text
Scalar method identical to `ndarray.dump`.
```

#### `int64.dumps(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.dumps`.
```

#### `int64.fill(self, /, value)`

```text
Scalar method identical to `ndarray.fill`.
```
- `flags` = getset_descriptor (name used in intelkb)
- `flat` = getset_descriptor

#### `int64.flatten(self, /, order='C')` (name used in intelkb)

```text
Scalar method identical to `ndarray.flatten`.
```

#### `int64.getfield(self, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.getfield`.
```
- `imag` = getset_descriptor

#### `int64.is_integer(self, /)` (name used in intelkb)

```text
integer.is_integer() -> bool

Return ``True`` if the number is finite with integral value.

.. versionadded:: 1.22

Examples
--------
>>> import numpy as np
>>> np.int64(-2).is_integer()
True
>>> np.uint32(5).is_integer()
True
```

#### `int64.item(self, /, *args)` (name used in intelkb)

```text
Scalar method identical to `ndarray.item`.
```
- `itemsize` = getset_descriptor

#### `int64.max(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.max`.
```

#### `int64.mean(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.mean`.
```

#### `int64.min(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.min`.
```
- `nbytes` = getset_descriptor
- `ndim` = getset_descriptor

#### `int64.nonzero(self, /)`

```text
Scalar method identical to `ndarray.nonzero`.
```
- `numerator` = getset_descriptor

#### `int64.prod(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.prod`.
```

#### `int64.put(self, indices, values, /, mode='raise')` (name used in intelkb)

```text
Scalar method identical to `ndarray.put`.
```

#### `int64.ravel(self, /, order='C')`

```text
Scalar method identical to `ndarray.ravel`.
```
- `real` = getset_descriptor

#### `int64.repeat(self, repeats, /, axis=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.repeat`.
```

#### `int64.reshape(self, /, *shape, order='C', copy=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.reshape`.
```

#### `int64.resize(self, /, *new_shape, refcheck=True)`

```text
Scalar method identical to `ndarray.resize`.
```

#### `int64.round(self, /, decimals=0, out=None)`

```text
Scalar method identical to `ndarray.round`.
```

#### `int64.searchsorted(self, v, /, side='left', sorter=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.searchsorted`.
```

#### `int64.setfield(self, val, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.setfield`.
```

#### `int64.setflags(self, /, *, write=None, align=None, uic=None)`

```text
Scalar method identical to `ndarray.setflags`.
```
- `shape` = getset_descriptor (name used in intelkb)
- `size` = getset_descriptor (name used in intelkb)

#### `int64.sort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sort`.
```

#### `int64.squeeze(self, /, axis=None)`

```text
Scalar method identical to `ndarray.squeeze`.
```

#### `int64.std(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.std`.
```
- `strides` = getset_descriptor

#### `int64.sum(self, /, axis=None, dtype=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sum`.
```

#### `int64.swapaxes(self, axis1, axis2, /)`

```text
Scalar method identical to `ndarray.swapaxes`.
```

#### `int64.take(self, indices, /, axis=None, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.take`.
```

#### `int64.to_device(self, device, /, *, stream=None)`

```text
Scalar method identical to `ndarray.to_device`.
```

#### `int64.tobytes(self, /, order='C')`

```text
Scalar method identical to `ndarray.tobytes`.
```

#### `int64.tofile(self, fid, /, sep='', format='%s')`

```text
Scalar method identical to `ndarray.tofile`.
```

#### `int64.tolist(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.tolist`.
```

#### `int64.trace(self, /, offset=0, axis1=0, axis2=1, dtype=None, out=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.trace`.
```

#### `int64.transpose(self, /, *axes)`

```text
Scalar method identical to `ndarray.transpose`.
```

#### `int64.var(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.var`.
```

#### `int64.view(self, /, *args, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.view`.
```

### `numpy.isin` (function)


Signature: `isin(element, test_elements, assume_unique=False, invert=False, *, kind=None)`

```text
Calculates ``element in test_elements``, broadcasting over `element` only.
Returns a boolean array of the same shape as `element` that is True
where an element of `element` is in `test_elements` and False otherwise.

Parameters
----------
element : array_like
    Input array.
test_elements : array_like
    The values against which to test each value of `element`.
    This argument is flattened if it is an array or array_like.
    See notes for behavior with non-array-like parameters.
assume_unique : bool, optional
    If True, the input arrays are both assumed to be unique, which
    can speed up the calculation.  Default is False.
invert : bool, optional
    If True, the values in the returned array are inverted, as if
    calculating `element not in test_elements`. Default is False.
    ``np.isin(a, b, invert=True)`` is equivalent to (but faster
    than) ``np.invert(np.isin(a, b))``.
kind : {None, 'sort', 'table'}, optional
    The algorithm to use. This will not affect the final result,
    but will affect the speed and memory use. The default, None,
    will select automatically based on memory considerations.

    * If 'sort', will use a mergesort-based approach. This will have
      a memory usage of roughly 6 times the sum of the sizes of
      `element` and `test_elements`, not accounting for size of dtypes.
    * If 'table', will use a lookup table approach similar
      to a counting sort. This is only available for boolean and
      integer arrays. This will have a memory usage of the
      size of `element` plus the max-min value of `test_elements`.
      `assume_unique` has no effect when the 'table' option is used.
    * If None, will automatically choose 'table' if
      the required memory allocation is less than or equal to
      6 times the sum of the sizes of `element` and `test_elements`,
      otherwise will use 'sort'. This is done to not use
      a large amount of memory by default, even though
      'table' may be faster in most cases. If 'table' is chosen,
      `assume_unique` will have no effect.


Returns
-------
isin : ndarray, bool
    Has the same shape as `element`. The values `element[isin]`
    are in `test_elements`.

Notes
-----
`isin` is an element-wise function version of the python keyword `in`.
``isin(a, b)`` is roughly equivalent to
``np.array([item in b for item in a])`` if `a` and `b` are 1-D sequences.

`element` and `test_elements` are converted to arrays if they are not
already. If `test_elements` is a set (or other non-sequence collection)
it will be converted to an object array with one element, rather than an
array of the values contained in `test_elements`. This is a consequence
of the `array` constructor's way of handling non-sequence collections.
Converting the set to a list usually gives the desired behavior.

Using ``kind='table'`` tends to be faster than `kind='sort'` if the
following relationship is true:
``log10(len(test_elements)) >
(log10(max(test_elements)-min(test_elements)) - 2.27) / 0.927``,
but may use greater memory. The default value for `kind` will
be automatically selected based only on memory usage, so one may
manually set ``kind='table'`` if memory constraints can be relaxed.

Examples
--------
>>> import numpy as np
>>> element = 2*np.arange(4).reshape((2, 2))
>>> element
array([[0, 2],
       [4, 6]])
>>> test_elements = [1, 2, 4, 8]
>>> mask = np.isin(element, test_elements)
>>> mask
array([[False,  True],
       [ True, False]])
>>> element[mask]
array([2, 4])

The indices of the matched values can be obtained with `nonzero`:

>>> np.nonzero(mask)
(array([0, 1]), array([1, 0]))

The test can also be inverted:

>>> mask = np.isin(element, test_elements, invert=True)
>>> mask
array([[ True, False],
       [False,  True]])
>>> element[mask]
array([0, 6])

Because of how `array` handles sets, the following does not
work as expected:

>>> test_set = {1, 2, 4, 8}
>>> np.isin(element, test_set)
array([[False, False],
       [False, False]])

Casting the set to a list gives the expected result:

>>> np.isin(element, list(test_set))
array([[False,  True],
       [ True, False]])
```

### `numpy.linalg.norm` (function)


Signature: `norm(x, ord=None, axis=None, keepdims=False)`

```text
Matrix or vector norm.

This function is able to return one of eight different matrix norms,
or one of an infinite number of vector norms (described below), depending
on the value of the ``ord`` parameter.

Parameters
----------
x : array_like
    Input array.  If `axis` is None, `x` must be 1-D or 2-D, unless `ord`
    is None. If both `axis` and `ord` are None, the 2-norm of
    ``x.ravel`` will be returned.
ord : {int, float, inf, -inf, 'fro', 'nuc'}, optional
    Order of the norm (see table under ``Notes`` for what values are
    supported for matrices and vectors respectively). inf means numpy's
    `inf` object. The default is None.
axis : {None, int, 2-tuple of ints}, optional.
    If `axis` is an integer, it specifies the axis of `x` along which to
    compute the vector norms.  If `axis` is a 2-tuple, it specifies the
    axes that hold 2-D matrices, and the matrix norms of these matrices
    are computed.  If `axis` is None then either a vector norm (when `x`
    is 1-D) or a matrix norm (when `x` is 2-D) is returned. The default
    is None.

keepdims : bool, optional
    If this is set to True, the axes which are normed over are left in the
    result as dimensions with size one.  With this option the result will
    broadcast correctly against the original `x`.

Returns
-------
n : float or ndarray
    Norm of the matrix or vector(s).

See Also
--------
scipy.linalg.norm : Similar function in SciPy.

Notes
-----
For values of ``ord < 1``, the result is, strictly speaking, not a
mathematical 'norm', but it may still be useful for various numerical
purposes.

The following norms can be calculated:

=====  ============================  ==========================
ord    norm for matrices             norm for vectors
=====  ============================  ==========================
None   Frobenius norm                2-norm
'fro'  Frobenius norm                --
'nuc'  nuclear norm                  --
inf    max(sum(abs(x), axis=1))      max(abs(x))
-inf   min(sum(abs(x), axis=1))      min(abs(x))
0      --                            sum(x != 0)
1      max(sum(abs(x), axis=0))      as below
-1     min(sum(abs(x), axis=0))      as below
2      2-norm (largest sing. value)  as below
-2     smallest singular value       as below
other  --                            sum(abs(x)**ord)**(1./ord)
=====  ============================  ==========================

The Frobenius norm is given by [1]_:

:math:`||A||_F = [\sum_{i,j} abs(a_{i,j})^2]^{1/2}`

The nuclear norm is the sum of the singular values.

Both the Frobenius and nuclear norm orders are only defined for
matrices and raise a ValueError when ``x.ndim != 2``.

References
----------
.. [1] G. H. Golub and C. F. Van Loan, *Matrix Computations*,
       Baltimore, MD, Johns Hopkins University Press, 1985, pg. 15

Examples
--------

>>> import numpy as np
>>> from numpy import linalg as LA
>>> a = np.arange(9) - 4
>>> a
array([-4, -3, -2, ...,  2,  3,  4])
>>> b = a.reshape((3, 3))
>>> b
array([[-4, -3, -2],
       [-1,  0,  1],
       [ 2,  3,  4]])

>>> LA.norm(a)
7.745966692414834
>>> LA.norm(b)
7.745966692414834
>>> LA.norm(b, 'fro')
7.745966692414834
>>> LA.norm(a, np.inf)
4.0
>>> LA.norm(b, np.inf)
9.0
>>> LA.norm(a, -np.inf)
0.0
>>> LA.norm(b, -np.inf)
2.0

>>> LA.norm(a, 1)
20.0
>>> LA.norm(b, 1)
7.0
>>> LA.norm(a, -1)
-4.6566128774142013e-010
>>> LA.norm(b, -1)
6.0
>>> LA.norm(a, 2)
7.745966692414834
>>> LA.norm(b, 2)
7.3484692283495345

>>> LA.norm(a, -2)
0.0
>>> LA.norm(b, -2)
1.8570331885190563e-016 # may vary
>>> LA.norm(a, 3)
5.8480354764257312 # may vary
>>> LA.norm(a, -3)
0.0

Using the `axis` argument to compute vector norms:

>>> c = np.array([[ 1, 2, 3],
...               [-1, 1, 4]])
>>> LA.norm(c, axis=0)
array([ 1.41421356,  2.23606798,  5.        ])
>>> LA.norm(c, axis=1)
array([ 3.74165739,  4.24264069])
>>> LA.norm(c, ord=1, axis=1)
array([ 6.,  6.])

Using the `axis` argument to compute matrix norms:

>>> m = np.arange(8).reshape(2,2,2)
>>> LA.norm(m, axis=(1,2))
array([  3.74165739,  11.22497216])
>>> LA.norm(m[0, :, :]), LA.norm(m[1, :, :])
(3.7416573867739413, 11.224972160321824)
```

### `numpy.load` (function)

Source: `numpy/lib/_npyio_impl.py:311`.

Signature: `load(file, mmap_mode=None, allow_pickle=False, fix_imports=True, encoding='ASCII', *, max_header_size=10000)`

```text
Load arrays or pickled objects from ``.npy``, ``.npz`` or pickled files.

.. warning:: Loading files that contain object arrays uses the ``pickle``
             module, which is not secure against erroneous or maliciously
             constructed data. Consider passing ``allow_pickle=False`` to
             load data that is known not to contain object arrays for the
             safer handling of untrusted sources.

Parameters
----------
file : file-like object, string, or pathlib.Path
    The file to read. File-like objects must support the
    ``seek()`` and ``read()`` methods and must always
    be opened in binary mode.  Pickled files require that the
    file-like object support the ``readline()`` method as well.
mmap_mode : {None, 'r+', 'r', 'w+', 'c'}, optional
    If not None, then memory-map the file, using the given mode (see
    `numpy.memmap` for a detailed description of the modes).  A
    memory-mapped array is kept on disk. However, it can be accessed
    and sliced like any ndarray.  Memory mapping is especially useful
    for accessing small fragments of large files without reading the
    entire file into memory.
allow_pickle : bool, optional
    Allow loading pickled object arrays stored in npy files. Reasons for
    disallowing pickles include security, as loading pickled data can
    execute arbitrary code. If pickles are disallowed, loading object
    arrays will fail. Default: False
fix_imports : bool, optional
    Only useful when loading Python 2 generated pickled files,
    which includes npy/npz files containing object arrays. If `fix_imports`
    is True, pickle will try to map the old Python 2 names to the new names
    used in Python 3.
encoding : str, optional
    What encoding to use when reading Python 2 strings. Only useful when
    loading Python 2 generated pickled files, which includes
    npy/npz files containing object arrays. Values other than 'latin1',
    'ASCII', and 'bytes' are not allowed, as they can corrupt numerical
    data. Default: 'ASCII'
max_header_size : int, optional
    Maximum allowed size of the header.  Large headers may not be safe
    to load securely and thus require explicitly passing a larger value.
    See :py:func:`ast.literal_eval()` for details.
    This option is ignored when `allow_pickle` is passed.  In that case
    the file is by definition trusted and the limit is unnecessary.

Returns
-------
result : array, tuple, dict, etc.
    Data stored in the file. For ``.npz`` files, the returned instance
    of NpzFile class must be closed to avoid leaking file descriptors.

Raises
------
OSError
    If the input file does not exist or cannot be read.
UnpicklingError
    If ``allow_pickle=True``, but the file cannot be loaded as a pickle.
ValueError
    The file contains an object array, but ``allow_pickle=False`` given.
EOFError
    When calling ``np.load`` multiple times on the same file handle,
    if all data has already been read

See Also
--------
save, savez, savez_compressed, loadtxt
memmap : Create a memory-map to an array stored in a file on disk.
lib.format.open_memmap : Create or load a memory-mapped ``.npy`` file.

Notes
-----
- If the file contains pickle data, then whatever object is stored
  in the pickle is returned.
- If the file is a ``.npy`` file, then a single array is returned.
- If the file is a ``.npz`` file, then a dictionary-like object is
  returned, containing ``{filename: array}`` key-value pairs, one for
  each file in the archive.
- If the file is a ``.npz`` file, the returned value supports the
  context manager protocol in a similar fashion to the open function::

    with load('foo.npz') as data:
        a = data['a']

  The underlying file descriptor is closed when exiting the 'with'
  block.

Examples
--------
>>> import numpy as np

Store data to disk, and load it again:

>>> np.save('/tmp/123', np.array([[1, 2, 3], [4, 5, 6]]))
>>> np.load('/tmp/123.npy')
array([[1, 2, 3],
       [4, 5, 6]])

Store compressed data to disk, and load it again:

>>> a=np.array([[1, 2, 3], [4, 5, 6]])
>>> b=np.array([1, 2])
>>> np.savez('/tmp/123.npz', a=a, b=b)
>>> data = np.load('/tmp/123.npz')
>>> data['a']
array([[1, 2, 3],
       [4, 5, 6]])
>>> data['b']
array([1, 2])
>>> data.close()

Mem-map the stored array, and then access the second row
directly from disk:

>>> X = np.load('/tmp/123.npy', mmap_mode='r')
>>> X[1, :]
memmap([4, 5, 6])
```

### `numpy.maximum` (function)


Signature: `maximum(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)`

```text
maximum(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])

Element-wise maximum of array elements.

Compare two arrays and return a new array containing the element-wise
maxima. If one of the elements being compared is a NaN, then that
element is returned. If both elements are NaNs then the first is
returned. The latter distinction is important for complex NaNs, which
are defined as at least one of the real or imaginary parts being a NaN.
The net effect is that NaNs are propagated.

Parameters
----------
x1, x2 : array_like
    The arrays holding the elements to be compared.
    If ``x1.shape != x2.shape``, they must be broadcastable to a common
    shape (which becomes the shape of the output).
out : ndarray, None, or tuple of ndarray and None, optional
    A location into which the result is stored. If provided, it must have
    a shape that the inputs broadcast to. If not provided or None,
    a freshly-allocated array is returned. A tuple (possible only as a
    keyword argument) must have length equal to the number of outputs.
where : array_like, optional
    This condition is broadcast over the input. At locations where the
    condition is True, the `out` array will be set to the ufunc result.
    Elsewhere, the `out` array will retain its original value.
    Note that if an uninitialized `out` array is created via the default
    ``out=None``, locations within it where the condition is False will
    remain uninitialized.
**kwargs
    For other keyword-only arguments, see the
    :ref:`ufunc docs <ufuncs.kwargs>`.

Returns
-------
y : ndarray or scalar
    The maximum of `x1` and `x2`, element-wise.
    This is a scalar if both `x1` and `x2` are scalars.

See Also
--------
minimum :
    Element-wise minimum of two arrays, propagates NaNs.
fmax :
    Element-wise maximum of two arrays, ignores NaNs.
amax :
    The maximum value of an array along a given axis, propagates NaNs.
nanmax :
    The maximum value of an array along a given axis, ignores NaNs.

fmin, amin, nanmin

Notes
-----
The maximum is equivalent to ``np.where(x1 >= x2, x1, x2)`` when
neither x1 nor x2 are nans, but it is faster and does proper
broadcasting.

Examples
--------
>>> import numpy as np
>>> np.maximum([2, 3, 4], [1, 5, 2])
array([2, 5, 4])

>>> np.maximum(np.eye(2), [0.5, 2]) # broadcasting
array([[ 1. ,  2. ],
       [ 0.5,  2. ]])

>>> np.maximum([np.nan, 0, np.nan], [0, np.nan, np.nan])
array([nan, nan, nan])
>>> np.maximum(np.inf, 1)
inf
```

### `numpy.repeat` (function)


Signature: `repeat(a, repeats, axis=None)`

```text
Repeat each element of an array after themselves

Parameters
----------
a : array_like
    Input array.
repeats : int or array of ints
    The number of repetitions for each element.  `repeats` is broadcasted
    to fit the shape of the given axis.
axis : int, optional
    The axis along which to repeat values.  By default, use the
    flattened input array, and return a flat output array.

Returns
-------
repeated_array : ndarray
    Output array which has the same shape as `a`, except along
    the given axis.

See Also
--------
tile : Tile an array.
unique : Find the unique elements of an array.

Examples
--------
>>> import numpy as np
>>> np.repeat(3, 4)
array([3, 3, 3, 3])
>>> x = np.array([[1,2],[3,4]])
>>> np.repeat(x, 2)
array([1, 1, 2, 2, 3, 3, 4, 4])
>>> np.repeat(x, 3, axis=1)
array([[1, 1, 1, 2, 2, 2],
       [3, 3, 3, 4, 4, 4]])
>>> np.repeat(x, [1, 2], axis=0)
array([[1, 2],
       [3, 4],
       [3, 4]])
```

### `numpy.searchsorted` (function)


Signature: `searchsorted(a, v, side='left', sorter=None)`

```text
Find indices where elements should be inserted to maintain order.

Find the indices into a sorted array `a` such that, if the
corresponding elements in `v` were inserted before the indices, the
order of `a` would be preserved.

Assuming that `a` is sorted:

======  ============================
`side`  returned index `i` satisfies
======  ============================
left    ``a[i-1] < v <= a[i]``
right   ``a[i-1] <= v < a[i]``
======  ============================

Parameters
----------
a : 1-D array_like
    Input array. If `sorter` is None, then it must be sorted in
    ascending order, otherwise `sorter` must be an array of indices
    that sort it.
v : array_like
    Values to insert into `a`.
side : {'left', 'right'}, optional
    If 'left', the index of the first suitable location found is given.
    If 'right', return the last such index.  If there is no suitable
    index, return either 0 or N (where N is the length of `a`).
sorter : 1-D array_like, optional
    Optional array of integer indices that sort array a into ascending
    order. They are typically the result of argsort.

Returns
-------
indices : int or array of ints
    Array of insertion points with the same shape as `v`,
    or an integer if `v` is a scalar.

See Also
--------
sort : Return a sorted copy of an array.
histogram : Produce histogram from 1-D data.

Notes
-----
Binary search is used to find the required insertion points.

As of NumPy 1.4.0 `searchsorted` works with real/complex arrays containing
`nan` values. The enhanced sort order is documented in `sort`.

This function uses the same algorithm as the builtin python
`bisect.bisect_left` (``side='left'``) and `bisect.bisect_right`
(``side='right'``) functions, which is also vectorized
in the `v` argument.

Examples
--------
>>> import numpy as np
>>> np.searchsorted([11,12,13,14,15], 13)
2
>>> np.searchsorted([11,12,13,14,15], 13, side='right')
3
>>> np.searchsorted([11,12,13,14,15], [-10, 20, 12, 13])
array([0, 5, 1, 2])

When `sorter` is used, the returned indices refer to the sorted
array of `a` and not `a` itself:

>>> a = np.array([40, 10, 20, 30])
>>> sorter = np.argsort(a)
>>> sorter
array([1, 2, 3, 0])  # Indices that would sort the array 'a'
>>> result = np.searchsorted(a, 25, sorter=sorter)
>>> result
2
>>> a[sorter[result]]
30  # The element at index 2 of the sorted array is 30.
```

### `numpy.size` (function)


Signature: `size(a, axis=None)`

```text
Return the number of elements along a given axis.

Parameters
----------
a : array_like
    Input data.
axis : None or int or tuple of ints, optional
    Axis or axes along which the elements are counted.  By default, give
    the total number of elements.

    .. versionchanged:: 2.4
       Extended to accept multiple axes.

Returns
-------
element_count : int
    Number of elements along the specified axis.

See Also
--------
shape : dimensions of array
ndarray.shape : dimensions of array
ndarray.size : number of elements in array

Examples
--------
>>> import numpy as np
>>> a = np.array([[1,2,3],[4,5,6]])
>>> np.size(a)
6
>>> np.size(a,axis=1)
3
>>> np.size(a,axis=0)
2
>>> np.size(a,axis=(0,1))
6
```

### `numpy.uint32` (class)


Signature: `uint32(value=0, /)`

```text
Unsigned integer type, compatible with C ``unsigned long``.

:Character code: ``'L'``
:Canonical name: `numpy.ulong`
:Alias on this platform (win32 AMD64): `numpy.uint32`: 32-bit unsigned integer (``0`` to ``4_294_967_295``).
```

Public members:

- `T` = getset_descriptor

#### `uint32.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `uint32.all(self, /, axis=None, out=None, keepdims=False, *, where=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.all`.
```

#### `uint32.any(self, /, axis=None, out=None, keepdims=False, *, where=True)`

```text
Scalar method identical to `ndarray.any`.
```

#### `uint32.argmax(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmax`.
```

#### `uint32.argmin(self, /, axis=None, out=None, *, keepdims=False)`

```text
Scalar method identical to `ndarray.argmin`.
```

#### `uint32.argsort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.argsort`.
```

#### `uint32.astype(self, /, dtype, order='K', casting='unsafe', subok=True, copy=True)` (name used in intelkb)

```text
Scalar method identical to `ndarray.astype`.
```
- `base` = getset_descriptor (name used in intelkb)

#### `uint32.bit_count(self, /)`

```text
uint32.bit_count() -> int

Computes the number of 1-bits in the absolute value of the input.
Analogous to the builtin `int.bit_count` or ``popcount`` in C++.

Examples
--------
>>> np.uint32(127).bit_count()
7
```

#### `uint32.byteswap(self, /, inplace=False)`

```text
Scalar method identical to `ndarray.byteswap`.
```

#### `uint32.choose(self, /, choices, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.choose`.
```

#### `uint32.clip(self, /, min=None, max=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.clip`.
```

#### `uint32.compress(self, /, condition, axis=None, out=None)`

```text
Scalar method identical to `ndarray.compress`.
```

#### `uint32.conj(self, /)`

```text
Scalar method identical to `ndarray.conj`.
```

#### `uint32.conjugate(self, /)`

```text
Scalar method identical to `ndarray.conjugate`.
```

#### `uint32.copy(self, /, order='C')`

```text
Scalar method identical to `ndarray.copy`.
```

#### `uint32.cumprod(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumprod`.
```

#### `uint32.cumsum(self, /, axis=None, dtype=None, out=None)`

```text
Scalar method identical to `ndarray.cumsum`.
```
- `data` = getset_descriptor (name used in intelkb)
- `denominator` = getset_descriptor
- `device` = getset_descriptor

#### `uint32.diagonal(self, /, offset=0, axis1=0, axis2=1)`

```text
Scalar method identical to `ndarray.diagonal`.
```
- `dtype` = getset_descriptor (name used in intelkb)

#### `uint32.dump(self, /, file)`

```text
Scalar method identical to `ndarray.dump`.
```

#### `uint32.dumps(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.dumps`.
```

#### `uint32.fill(self, /, value)`

```text
Scalar method identical to `ndarray.fill`.
```
- `flags` = getset_descriptor (name used in intelkb)
- `flat` = getset_descriptor

#### `uint32.flatten(self, /, order='C')` (name used in intelkb)

```text
Scalar method identical to `ndarray.flatten`.
```

#### `uint32.getfield(self, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.getfield`.
```
- `imag` = getset_descriptor

#### `uint32.is_integer(self, /)` (name used in intelkb)

```text
integer.is_integer() -> bool

Return ``True`` if the number is finite with integral value.

.. versionadded:: 1.22

Examples
--------
>>> import numpy as np
>>> np.int64(-2).is_integer()
True
>>> np.uint32(5).is_integer()
True
```

#### `uint32.item(self, /, *args)` (name used in intelkb)

```text
Scalar method identical to `ndarray.item`.
```
- `itemsize` = getset_descriptor

#### `uint32.max(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.max`.
```

#### `uint32.mean(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.mean`.
```

#### `uint32.min(self, /, axis=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.min`.
```
- `nbytes` = getset_descriptor
- `ndim` = getset_descriptor

#### `uint32.nonzero(self, /)`

```text
Scalar method identical to `ndarray.nonzero`.
```
- `numerator` = getset_descriptor

#### `uint32.prod(self, /, axis=None, dtype=None, out=None, **kwargs)`

```text
Scalar method identical to `ndarray.prod`.
```

#### `uint32.put(self, indices, values, /, mode='raise')` (name used in intelkb)

```text
Scalar method identical to `ndarray.put`.
```

#### `uint32.ravel(self, /, order='C')`

```text
Scalar method identical to `ndarray.ravel`.
```
- `real` = getset_descriptor

#### `uint32.repeat(self, repeats, /, axis=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.repeat`.
```

#### `uint32.reshape(self, /, *shape, order='C', copy=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.reshape`.
```

#### `uint32.resize(self, /, *new_shape, refcheck=True)`

```text
Scalar method identical to `ndarray.resize`.
```

#### `uint32.round(self, /, decimals=0, out=None)`

```text
Scalar method identical to `ndarray.round`.
```

#### `uint32.searchsorted(self, v, /, side='left', sorter=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.searchsorted`.
```

#### `uint32.setfield(self, val, /, dtype, offset=0)`

```text
Scalar method identical to `ndarray.setfield`.
```

#### `uint32.setflags(self, /, *, write=None, align=None, uic=None)`

```text
Scalar method identical to `ndarray.setflags`.
```
- `shape` = getset_descriptor (name used in intelkb)
- `size` = getset_descriptor (name used in intelkb)

#### `uint32.sort(self, /, axis=-1, kind=None, order=None, *, stable=None, descending=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sort`.
```

#### `uint32.squeeze(self, /, axis=None)`

```text
Scalar method identical to `ndarray.squeeze`.
```

#### `uint32.std(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.std`.
```
- `strides` = getset_descriptor

#### `uint32.sum(self, /, axis=None, dtype=None, out=None, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.sum`.
```

#### `uint32.swapaxes(self, axis1, axis2, /)`

```text
Scalar method identical to `ndarray.swapaxes`.
```

#### `uint32.take(self, indices, /, axis=None, out=None, mode='raise')`

```text
Scalar method identical to `ndarray.take`.
```

#### `uint32.to_device(self, device, /, *, stream=None)`

```text
Scalar method identical to `ndarray.to_device`.
```

#### `uint32.tobytes(self, /, order='C')`

```text
Scalar method identical to `ndarray.tobytes`.
```

#### `uint32.tofile(self, fid, /, sep='', format='%s')`

```text
Scalar method identical to `ndarray.tofile`.
```

#### `uint32.tolist(self, /)` (name used in intelkb)

```text
Scalar method identical to `ndarray.tolist`.
```

#### `uint32.trace(self, /, offset=0, axis1=0, axis2=1, dtype=None, out=None)` (name used in intelkb)

```text
Scalar method identical to `ndarray.trace`.
```

#### `uint32.transpose(self, /, *axes)`

```text
Scalar method identical to `ndarray.transpose`.
```

#### `uint32.var(self, /, axis=None, dtype=None, out=None, ddof=0, **kwargs)`

```text
Scalar method identical to `ndarray.var`.
```

#### `uint32.view(self, /, *args, **kwargs)` (name used in intelkb)

```text
Scalar method identical to `ndarray.view`.
```

### `numpy.zeros` (function)


Signature: `zeros(shape, dtype=None, order='C', *, device=None, like=None)`

```text
zeros(shape, dtype=None, order='C', *, device=None, like=None)

Return a new array of given shape and type, filled with zeros.

Parameters
----------
shape : int or tuple of ints
    Shape of the new array, e.g., ``(2, 3)`` or ``2``.
dtype : data-type, optional
    The desired data-type for the array, e.g., `numpy.int8`.  Default is
    `numpy.float64`.
order : {'C', 'F'}, optional, default: 'C'
    Whether to store multi-dimensional data in row-major
    (C-style) or column-major (Fortran-style) order in memory.
device : str, optional
    The device on which to place the created array. Default: ``None``.
    For Array-API interoperability only, so must be ``"cpu"`` if passed.

    .. versionadded:: 2.0.0
like : array_like, optional
    Reference object to allow the creation of arrays which are not
    NumPy arrays. If an array-like passed in as ``like`` supports
    the ``__array_function__`` protocol, the result will be defined
    by it. In this case, it ensures the creation of an array object
    compatible with that passed in via this argument.

    .. versionadded:: 1.20.0

Returns
-------
out : ndarray
    Array of zeros with the given shape, dtype, and order.

See Also
--------
zeros_like : Return an array of zeros with shape and type of input.
empty : Return a new uninitialized array.
ones : Return a new array setting values to one.
full : Return a new array of given shape filled with value.

Examples
--------
>>> import numpy as np
>>> np.zeros(5)
array([ 0.,  0.,  0.,  0.,  0.])

>>> np.zeros((5,), dtype=np.int_)
array([0, 0, 0, 0, 0])

>>> np.zeros((2, 1))
array([[ 0.],
       [ 0.]])

>>> s = (2,2)
>>> np.zeros(s)
array([[ 0.,  0.],
       [ 0.,  0.]])

>>> np.zeros((2,), dtype=[('x', 'i4'), ('y', 'i4')]) # custom dtype
array([(0, 0), (0, 0)],
      dtype=[('x', '<i4'), ('y', '<i4')])
```

### `numpy.zeros_like` (function)


Signature: `zeros_like(a, dtype=None, order='K', subok=True, shape=None, *, device=None)`

```text
Return an array of zeros with the same shape and type as a given array.

Parameters
----------
a : array_like
    The shape and data-type of `a` define these same attributes of
    the returned array.
dtype : data-type, optional
    Overrides the data type of the result.
order : {'C', 'F', 'A', or 'K'}, optional
    Overrides the memory layout of the result. 'C' means C-order,
    'F' means F-order, 'A' means 'F' if `a` is Fortran contiguous,
    'C' otherwise. 'K' means match the layout of `a` as closely
    as possible.
subok : bool, optional.
    If True, then the newly created array will use the sub-class
    type of `a`, otherwise it will be a base-class array. Defaults
    to True.
shape : int or sequence of ints, optional.
    Overrides the shape of the result. If order='K' and the number of
    dimensions is unchanged, will try to keep order, otherwise,
    order='C' is implied.
device : str, optional
    The device on which to place the created array. Default: None.
    For Array-API interoperability only, so must be ``"cpu"`` if passed.

    .. versionadded:: 2.0.0

Returns
-------
out : ndarray
    Array of zeros with the same shape and type as `a`.

See Also
--------
empty_like : Return an empty array with shape and type of input.
ones_like : Return an array of ones with shape and type of input.
full_like : Return a new array with shape of input filled with value.
zeros : Return a new array setting values to zero.

Examples
--------
>>> import numpy as np
>>> x = np.arange(6)
>>> x = x.reshape((2, 3))
>>> x
array([[0, 1, 2],
       [3, 4, 5]])
>>> np.zeros_like(x)
array([[0, 0, 0],
       [0, 0, 0]])

>>> y = np.arange(3, dtype=np.float64)
>>> y
array([0., 1., 2.])
>>> np.zeros_like(y)
array([0.,  0.,  0.])
```


## Modules intelkb imports from: public names

### `numpy`

```text
NumPy
=====

Provides
  1. An array object of arbitrary homogeneous items
  2. Fast mathematical operations over arrays
  3. Linear Algebra, Fourier Transforms, Random Number Generation

How to use the documentation
----------------------------
Documentation is available in two forms: docstrings provided
with the code, and a loose standing reference guide, available from
`the NumPy homepage <https://numpy.org>`_.

We recommend exploring the docstrings using
`IPython <https://ipython.org>`_, an advanced Python shell with
TAB-completion and introspection capabilities.  See below for further
instructions.

The docstring examples assume that `numpy` has been imported as ``np``::

  >>> import numpy as np

Code snippets are indicated by three greater-than signs::

  >>> x = 42
  >>> x = x + 1

Use the built-in ``help`` function to view a function's docstring::

  >>> help(np.sort)
  ... # doctest: +SKIP

For some objects, ``np.info(obj)`` may provide additional help.  This is
particularly true if you see the line "Help on ufunc object:" at the top
of the help() page.  Ufuncs are implemented in C, not Python, for speed.
The native Python help() does not know how to view their help, but our
np.info() function does.

Available subpackages
---------------------
lib
    Basic functions used by several sub-packages.
random
    Core Random Tools
linalg
    Core Linear Algebra Tools
fft
    Core FFT routines
polynomial
    Polynomial tools
testing
    NumPy testing tools

Utilities
------
... (docstring cut; full text in the package source or upstream/)
```

- `False_` (bool)
- `ScalarType` (tuple)
- `True_` (bool)
- `abs(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): absolute(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `absolute(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): absolute(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `acos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arccos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `acosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arccosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `add(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): add(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `all(a, axis=None, out=None, keepdims=<no value>, *, where=<no value>)` (function): Test whether all array elements along a given axis evaluate to True.
- `allclose(a, b, rtol=1e-05, atol=1e-08, equal_nan=False)` (function): Returns True if two arrays are element-wise equal within a tolerance.
- `amax(a, axis=None, out=None, keepdims=<no value>, initial=<no value>, where=<no value>)` (function): Return the maximum of an array or maximum along an axis.
- `amin(a, axis=None, out=None, keepdims=<no value>, initial=<no value>, where=<no value>)` (function): Return the minimum of an array or minimum along an axis.
- `angle(z, deg=False)` (function): Return the angle of the complex argument.
- `any(a, axis=None, out=None, keepdims=<no value>, *, where=<no value>)` (function): Test whether any array element along a given axis evaluates to True.
- `append(arr, values, axis=None)` (function): Append values to the end of an array.
- `apply_along_axis(func1d, axis, arr, *args, **kwargs)` (function): Apply a function to 1-D slices along the given axis.
- `apply_over_axes(func, a, axes)` (function): Apply a function repeatedly over multiple axes.
- `arange(start_or_stop, /, stop=None, step=1, *, dtype=None, device=None, like=None)` (function): arange([start,] stop[, step,], dtype=None, *, device=None, like=None)
- `arccos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arccos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arccosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arccosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arcsin(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arcsin(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arcsinh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arcsinh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arctan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arctan2(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctan2(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `arctanh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctanh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `argmax(a, axis=None, out=None, *, keepdims=<no value>)` (function): Returns the indices of the maximum values along an axis.
- `argmin(a, axis=None, out=None, *, keepdims=<no value>)` (function): Returns the indices of the minimum values along an axis.
- `argpartition(a, kth, axis=-1, kind='introselect', order=None)` (function): Perform an indirect partition along the given axis using the algorithm specified by the `kind` keyword. It returns an array of indices of the same shape as `a` that index data along the given axis in 
- `argsort(a, axis=-1, kind=None, order=None, *, stable=None, descending=<no value>)` (function): Returns the indices that would sort an array.
- `argwhere(a)` (function): Find the indices of array elements that are non-zero, grouped by element.
- `around(a, decimals=0, out=None)` (function): Round an array to the given number of decimals.
- `array(object, dtype=None, *, copy=True, order='K', subok=False, ndmin=0, ndmax=0, like=None)` (function): array(object, dtype=None, *, copy=True, order='K', subok=False, ndmin=0,       ndmax=0, like=None)
- `array2string(a, max_line_width=None, precision=None, suppress_small=None, separator=' ', prefix='', *, formatter=None, threshold=None, edgeitems=None, sign=None, floatmode=None, suffix='', legacy=None)` (function): Return a string representation of an array.
- `array_equal(a1, a2, equal_nan=False)` (function): True if two arrays have the same shape and elements, False otherwise.
- `array_equiv(a1, a2)` (function): Returns True if input arrays are shape consistent and all elements equal.
- `array_repr(arr, max_line_width=None, precision=None, suppress_small=None)` (function): Return the string representation of an array.
- `array_split(ary, indices_or_sections, axis=0)` (function): Split an array into multiple sub-arrays.
- `array_str(a, max_line_width=None, precision=None, suppress_small=None)` (function): Return a string representation of the data in an array.
- `asanyarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)` (function): asanyarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)
- `asarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)` (function): asarray(a, dtype=None, order=None, *, device=None, copy=None, like=None)
- `asarray_chkfinite(a, dtype=None, order=None)` (function): Convert the input to an array, checking for NaNs or Infs.
- `ascontiguousarray(a, dtype=None, *, like=None)` (function): ascontiguousarray(a, dtype=None, *, like=None)
- `asfortranarray(a, dtype=None, *, like=None)` (function): asfortranarray(a, dtype=None, *, like=None)
- `asin(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arcsin(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `asinh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arcsinh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `asmatrix(data, dtype=None)` (function): Interpret the input as a matrix.
- `astype(x, dtype, /, *, copy=True, device=None)` (function): Copies an array to a specified data type.
- `atan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `atan2(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctan2(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `atanh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): arctanh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `atleast_1d(*arys)` (function): Convert inputs to arrays with at least one dimension.
- `atleast_2d(*arys)` (function): View inputs as arrays with at least two dimensions.
- `atleast_3d(*arys)` (function): View inputs as arrays with at least three dimensions.
- `average(a, axis=None, weights=None, returned=False, *, keepdims=<no value>)` (function): Compute the weighted average along the specified axis.
- `bartlett(M)` (function): Return the Bartlett window.
- `base_repr(number, base=2, padding=0)` (function): Return a string representation of a number in the given base system.
- `binary_repr(num, width=None)` (function): Return the binary representation of the input number as a string.
- `bincount(x, /, weights=None, minlength=0)` (function): bincount(x, /, weights=None, minlength=0)
- `bitwise_and(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): bitwise_and(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_count(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): bitwise_count(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_invert(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): invert(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_left_shift(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): left_shift(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_not(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): invert(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_or(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): bitwise_or(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_right_shift(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): right_shift(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `bitwise_xor(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): bitwise_xor(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `blackman(M)` (function): Return the Blackman window.
- `block(arrays)` (function): Assemble an nd-array from nested lists of blocks.
- `bmat(obj, ldict=None, gdict=None)` (function): Build a matrix object from a string, nested sequence, or array.
- `bool` (class): Boolean type (True or False), stored as a byte.
- `bool_` (class): Boolean type (True or False), stored as a byte.
- `broadcast` (class): Produce an object that mimics broadcasting.
- `broadcast_arrays(*args, subok=False)` (function): Broadcast any number of arrays against each other.
- `broadcast_shapes(*args)` (function): Broadcast the input shapes into a single shape.
- `broadcast_to(array, shape, subok=False)` (function): Broadcast an array to a new shape.
- `busday_count(begindates, enddates, weekmask='1111100', holidays=(), busdaycal=None, out=None)` (function): busday_count(     begindates,     enddates,     weekmask='1111100',     holidays=[],     busdaycal=None,     out=None )
- `busday_offset(dates, offsets, roll='raise', weekmask='1111100', holidays=None, busdaycal=None, out=None)` (function): busday_offset(     dates,     offsets,     roll='raise',     weekmask='1111100',     holidays=None,     busdaycal=None,     out=None, )
- `busdaycalendar` (class): busdaycalendar(weekmask='1111100', holidays=None)
- `byte` (class): Signed integer type, compatible with C ``char``.
- `bytes_` (class): A byte string.
- `c_` (CClass)
- `can_cast(from_, to, casting='safe')` (function): can_cast(from_, to, casting='safe')
- `cbrt(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): cbrt(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `cdouble` (class): Complex number type composed of two double-precision floating-point numbers, compatible with Python :class:`complex`.
- `ceil(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): ceil(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `char` (module)
- `character` (class): Abstract base class of all character string scalar types.
- `choose(a, choices, out=None, mode='raise')` (function): Construct an array from an index array and a list of arrays to choose from.
- `clip(a, a_min=<no value>, a_max=<no value>, out=None, *, min=<no value>, max=<no value>, **kwargs)` (function): Clip (limit) the values in an array.
- `clongdouble` (class): Complex number type composed of two extended-precision floating-point numbers.
- `column_stack(tup)` (function): Stack 1-D arrays as columns into a 2-D array.
- `common_type(*arrays)` (function): Return a scalar type which is common to the input arrays.
- `complex128` (class): Complex number type composed of two double-precision floating-point numbers, compatible with Python :class:`complex`.
- `complex64` (class): Complex number type composed of two single-precision floating-point numbers.
- `complexfloating` (class): Abstract base class of all complex number scalar types that are made up of floating-point numbers.
- `compress(condition, a, axis=None, out=None)` (function): Return selected slices of an array along given axis.
- `concat(arrays, /, axis=0, out=None, *, dtype=None, casting='same_kind')` (function): Join a sequence of arrays along an existing axis.
- `concatenate(arrays, /, axis=0, out=None, *, dtype=None, casting='same_kind')` (function): Join a sequence of arrays along an existing axis.
- `conj(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): conjugate(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `conjugate(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): conjugate(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `convolve(a, v, mode='full')` (function): Returns the discrete, linear convolution of two one-dimensional sequences.
- `copy(a, order='K', subok=False)` (function): Return an array copy of the given object.
- `copysign(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): copysign(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `copyto(dst, src, casting='same_kind', where=True)` (function): copyto(dst, src, casting='same_kind', where=True)
- `core` (module)
- `corrcoef(x, y=None, rowvar=True, *, dtype=None)` (function): Return Pearson product-moment correlation coefficients.
- `correlate(a, v, mode='valid')` (function): Cross-correlation of two 1-dimensional sequences.
- `cos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): cos(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `cosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): cosh(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `count_nonzero(a, axis=None, *, keepdims=False)` (function): Counts the number of non-zero values in the array ``a``.
- `cov(m, y=None, rowvar=True, bias=False, ddof=None, fweights=None, aweights=None, *, dtype=None)` (function): Estimate a covariance matrix, given data and weights.
- `cross(a, b, axisa=-1, axisb=-1, axisc=-1, axis=None)` (function): Return the cross product of two (arrays of) vectors.
- `csingle` (class): Complex number type composed of two single-precision floating-point numbers.
- `ctypeslib` (module)
- `cumprod(a, axis=None, dtype=None, out=None)` (function): Return the cumulative product of elements along a given axis.
- `cumsum(a, axis=None, dtype=None, out=None)` (function): Return the cumulative sum of the elements along a given axis.
- `cumulative_prod(x, /, *, axis=None, dtype=None, out=None, include_initial=False)` (function): Return the cumulative product of elements along a given axis.
- `cumulative_sum(x, /, *, axis=None, dtype=None, out=None, include_initial=False)` (function): Return the cumulative sum of the elements along a given axis.
- `datetime64` (class): If created from a 64-bit integer, it represents an offset from ``1970-01-01T00:00:00``. If created from string, the string can be in ISO 8601 date or datetime format.
- `datetime_as_string(arr, unit=None, timezone='naive', casting='same_kind')` (function): datetime_as_string(arr, unit=None, timezone='naive', casting='same_kind')
- `datetime_data(dtype, /)` (function): datetime_data(dtype, /)
- `deg2rad(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): deg2rad(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `degrees(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): degrees(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `delete(arr, obj, axis=None)` (function): Return a new array with sub-arrays along an axis deleted. For a one dimensional array, this returns those entries not returned by `arr[obj]`.
- `diag(v, k=0)` (function): Extract a diagonal or construct a diagonal array.
- `diag_indices(n, ndim=2)` (function): Return the indices to access the main diagonal of an array.
- `diag_indices_from(arr)` (function): Return the indices to access the main diagonal of an n-dimensional array.
- `diagflat(v, k=0)` (function): Create a two-dimensional array with the flattened input as a diagonal.
- `diagonal(a, offset=0, axis1=0, axis2=1)` (function): Return specified diagonals.
- `diff(a, n=1, axis=-1, prepend=<no value>, append=<no value>)` (function): Calculate the n-th discrete difference along the given axis.
- `digitize(x, bins, right=False)` (function): Return the indices of the bins to which each value in input array belongs.
- `divide(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): divide(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `divmod(x1, x2, /, out=(None, None), *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): divmod(x1, x2[, out1, out2], / [, out=(None, None)], *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `dot(a, b, out=None)` (function): dot(a, b, out=None)
- `double` (class): Double-precision floating-point number type, compatible with Python :class:`float` and C ``double``.
- `dsplit(ary, indices_or_sections)` (function): Split array into multiple sub-arrays along the 3rd axis (depth).
- `dstack(tup)` (function): Stack arrays in sequence depth wise (along third axis).
- `dtype` (class): dtype(dtype, align=False, copy=False, **kwargs) --
- `dtypes` (module)
- `e` (float)
- `ediff1d(ary, to_end=None, to_begin=None)` (function): The differences between consecutive elements of an array.
- `einsum(*operands, out=None, optimize=False, **kwargs)` (function): einsum(subscripts, *operands, out=None, dtype=None, order='K',        casting='safe', optimize=False)
- `einsum_path(*operands, optimize='greedy', einsum_call=False)` (function): einsum_path(subscripts, *operands, optimize='greedy')
- `emath` (module)
- `empty(shape, dtype=None, order='C', *, device=None, like=None)` (function): empty(shape, dtype=None, order='C', *, device=None, like=None)
- `empty_like(prototype, /, dtype=None, order='K', subok=True, shape=None, *, device=None)` (function): Return a new array with the same shape and type as a given array.
- `equal(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): equal(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `errstate` (class): errstate(**kwargs)
- `euler_gamma` (float)
- `exceptions` (module)
- `exp(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): exp(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `exp2(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): exp2(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `expand_dims(a, axis)` (function): Expand the shape of an array.
- `expm1(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): expm1(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `extract(condition, arr)` (function): Return the elements of an array that satisfy some condition.
- `eye(N, M=None, k=0, dtype=<class 'float'>, order='C', *, device=None, like=None)` (function): Return a 2-D array with ones on the diagonal and zeros elsewhere.
- `f2py` (module)
- `fabs(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): fabs(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `fft` (module)
- `fill_diagonal(a, val, wrap=False)` (function): Fill the main diagonal of the given array of any dimensionality.
- `finfo` (class): finfo(dtype)
- `fix(x, out=None)` (function): Round to nearest integer towards zero.
- `flatiter` (class): Flat iterator object to iterate over arrays.
- `flatnonzero(a)` (function): Return indices that are non-zero in the flattened version of a.
- `flexible` (class): Abstract base class of all scalar types without predefined length. The actual size of these types depends on the specific `numpy.dtype` instantiation.
- `flip(m, axis=None)` (function): Reverse the order of elements in an array along the given axis.
- `fliplr(m)` (function): Reverse the order of elements along axis 1 (left/right).
- `flipud(m)` (function): Reverse the order of elements along axis 0 (up/down).
- `float16` (class): Half-precision floating-point number type.
- `float32` (class): Single-precision floating-point number type, compatible with C ``float``.
- `float64` (class): Double-precision floating-point number type, compatible with Python :class:`float` and C ``double``.
- `float_power(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): float_power(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `floating` (class): Abstract base class of all floating-point scalar types.
- `floor(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): floor(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `floor_divide(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): floor_divide(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `fmax(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): fmax(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `fmin(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): fmin(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `fmod(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): fmod(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `format_float_positional(x, precision=None, unique=True, fractional=True, trim='k', sign=False, pad_left=None, pad_right=None, min_digits=None)` (function): Format a floating-point scalar as a decimal string in positional notation.
- `format_float_scientific(x, precision=None, unique=True, trim='k', sign=False, pad_left=None, exp_digits=None, min_digits=None)` (function): Format a floating-point scalar as a decimal string in scientific notation.
- `frexp(x, /, out=(None, None), *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): frexp(x[, out1, out2], / [, out=(None, None)], *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `from_dlpack(x, /, *, device=None, copy=None)` (function): from_dlpack(x, /, *, device=None, copy=None)
- `frombuffer(buffer, dtype=None, count=-1, offset=0, *, like=None)` (function): frombuffer(buffer, dtype=np.float64, count=-1, offset=0, *, like=None)
- `fromfile(file, dtype=None, count=-1, sep='', offset=0, *, like=None)` (function): fromfile(file, dtype=np.float64, count=-1, sep='', offset=0, *, like=None)
- `fromfunction(function, shape, *, dtype=<class 'float'>, like=None, **kwargs)` (function): Construct an array by executing a function over each coordinate.
- `fromiter(iter, dtype, count=-1, *, like=None)` (function): fromiter(iter, dtype, count=-1, *, like=None)
- `frompyfunc(func, /, nin, nout, **kwargs)` (function): frompyfunc(func, /, nin, nout, *[, identity])
- `fromregex(file, regexp, dtype, encoding=None)` (function): Construct an array from a text file, using regular expression parsing.
- `fromstring(string, dtype=None, count=-1, *, sep, like=None)` (function): fromstring(string, dtype=np.float64, count=-1, *, sep, like=None)
- `full(shape, fill_value, dtype=None, order='C', *, device=None, like=None)` (function): Return a new array of given shape and type, filled with `fill_value`.
- `full_like(a, fill_value, dtype=None, order='K', subok=True, shape=None, *, device=None)` (function): Return a full array with the same shape and type as a given array.
- `gcd(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): gcd(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `generic` (class): Base class for numpy scalar types.
- `genfromtxt(fname, dtype=<class 'float'>, comments='#', delimiter=None, skip_header=0, skip_footer=0, converters=None, missing_values=None, filling_values=None, usecols=None, names=None, excludelist=None, deletechars=" !#$%&'()*+,-./:;<=>?@[\\]^{|}~", replace_space='_', autostrip=False, case_sensitive=True, defaultfmt='f%i', unpack=None, usemask=False, loose=True, invalid_raise=True, max_rows=None, encoding=None, *, ndmin=0, like=None)` (function): Load data from a text file, with missing values handled as specified.
- `geomspace(start, stop, num=50, endpoint=True, dtype=None, axis=0)` (function): Return numbers spaced evenly on a log scale (a geometric progression).
- `get_include()` (function): Return the directory that contains the NumPy \*.h header files.
- `get_printoptions()` (function): Return the current print options.
- `getbufsize()` (function): Return the size of the buffer used in ufuncs.
- `geterr()` (function): Get the current way of handling floating-point errors.
- `geterrcall()` (function): Return the current callback function used on floating-point errors.
- `gradient(f, *varargs, axis=None, edge_order=1)` (function): Return the gradient of an N-dimensional array.
- `greater(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): greater(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `greater_equal(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): greater_equal(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `half` (class): Half-precision floating-point number type.
- `hamming(M)` (function): Return the Hamming window.
- `hanning(M)` (function): Return the Hanning window.
- `heaviside(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): heaviside(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `histogram(a, bins=10, range=None, density=None, weights=None)` (function): Compute the histogram of a dataset.
- `histogram2d(x, y, bins=10, range=None, density=None, weights=None)` (function): Compute the bi-dimensional histogram of two data samples.
- `histogram_bin_edges(a, bins=10, range=None, weights=None)` (function): Function to calculate only the edges of the bins used by the `histogram` function.
- `histogramdd(sample, bins=10, range=None, density=None, weights=None)` (function): Compute the multidimensional histogram of some data.
- `hsplit(ary, indices_or_sections)` (function): Split an array into multiple sub-arrays horizontally (column-wise).
- `hstack(tup, *, dtype=None, casting='same_kind')` (function): Stack arrays in sequence horizontally (column wise).
- `hypot(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): hypot(x1, x2, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `i0(x)` (function): Modified Bessel function of the first kind, order 0.
- `identity(n, dtype=None, *, like=None)` (function): Return the identity array.
- `iinfo` (class): iinfo(type)
- `imag(val)` (function): Return the imaginary part of the complex argument.
- `index_exp` (IndexExpression)
- `indices(dimensions, dtype=<class 'int'>, sparse=False)` (function): Return an array representing the indices of a grid.
- `inexact` (class): Abstract base class of all numeric scalar types with a (potentially) inexact representation of the values in its range, such as floating-point numbers.
- `inf` (float)
- `info(object=None, maxwidth=76, output=None, toplevel='numpy')` (function): Get help information for an array, function, class, or module.
- `inner(a, b, /)` (function): inner(a, b, /)
- `insert(arr, obj, values, axis=None)` (function): Insert values along the given axis before the given indices.
- `int16` (class): Signed integer type, compatible with C ``short``.
- `int32` (class): Signed integer type, compatible with C ``long``.
- `int64` (class): Default signed integer type, 64bit on 64bit systems and 32bit on 32bit systems.
- `int8` (class): Signed integer type, compatible with C ``char``.
- `int_` (class): Default signed integer type, 64bit on 64bit systems and 32bit on 32bit systems.
- `intc` (class): Signed integer type, compatible with C ``int``.
- `integer` (class): Abstract base class of all integer scalar types.
- `interp(x, xp, fp, left=None, right=None, period=None)` (function): One-dimensional linear interpolation for monotonically increasing sample points.
- `intersect1d(ar1, ar2, assume_unique=False, return_indices=False)` (function): Find the intersection of two arrays.
- `intp` (class): Default signed integer type, 64bit on 64bit systems and 32bit on 32bit systems.
- `invert(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): invert(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `is_busday(dates, weekmask='1111100', holidays=None, busdaycal=None, out=None)` (function): is_busday(     dates,     weekmask='1111100',     holidays=None,     busdaycal=None,     out=None, )
- `isclose(a, b, rtol=1e-05, atol=1e-08, equal_nan=False)` (function): Returns a boolean array where two arrays are element-wise equal within a tolerance.
- `iscomplex(x)` (function): Returns a bool array, where True if input element is complex.
- `iscomplexobj(x)` (function): Check for a complex type or an array of complex numbers.
- `isdtype(dtype, kind)` (function): Determine if a provided dtype is of a specified data type ``kind``.
- `isfinite(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): isfinite(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `isfortran(a)` (function): Check if the array is Fortran contiguous but *not* C contiguous.
- `isin(element, test_elements, assume_unique=False, invert=False, *, kind=None)` (function): Calculates ``element in test_elements``, broadcasting over `element` only. Returns a boolean array of the same shape as `element` that is True where an element of `element` is in `test_elements` and F
- `isinf(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): isinf(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `isnan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): isnan(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `isnat(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True, signature=None)` (function): isnat(x, /, out=None, *, where=True, casting='same_kind', order='K', dtype=None, subok=True[, signature])
- `isneginf(x, out=None)` (function): Test element-wise for negative infinity, return result as bool array.
- `isposinf(x, out=None)` (function): Test element-wise for positive infinity, return result as bool array.
- `isreal(x)` (function): Returns a bool array, where True if input element is real.
- ... (list cut)

### `numpy.linalg`

```text
``numpy.linalg``
================

The NumPy linear algebra functions rely on BLAS and LAPACK to provide efficient
low level implementations of standard linear algebra algorithms. Those
libraries may be provided by NumPy itself using C versions of a subset of their
reference implementations but, when possible, highly optimized libraries that
take advantage of specialized processor functionality are preferred. Examples
of such libraries are OpenBLAS, MKL (TM), and ATLAS. Because those libraries
are multithreaded and processor dependent, environmental variables and external
packages such as threadpoolctl may be needed to control the number of threads
or specify the processor architecture.

- OpenBLAS: https://www.openblas.net/
- threadpoolctl: https://github.com/joblib/threadpoolctl

Please note that the most-used linear algebra functions in NumPy are present in
the main ``numpy`` namespace rather than in ``numpy.linalg``.  There are:
``dot``, ``vdot``, ``inner``, ``outer``, ``matmul``, ``tensordot``, ``einsum``,
``einsum_path`` and ``kron``.

Functions present in numpy.linalg are listed below.


Matrix and vector products
--------------------------

   cross
   multi_dot
   matrix_power
   tensordot
   matmul
   outer

Decompositions
--------------

   cholesky
   qr
   svd
   svdvals

Matrix eigenvalues
------------------

   eig
   eigh
   eigvals
   eigvalsh

Norms and other numbers
-----------------------

   norm
   matrix_norm
   vector_norm
   cond
   det
   matrix_rank
... (docstring cut; full text in the package source or upstream/)
```

- `LinAlgError` (class): Generic Python-exception-derived object raised by linalg functions.
- `cholesky(a, /, *, upper=False)` (function): Cholesky decomposition.
- `cond(x, p=None)` (function): Compute the condition number of a matrix.
- `cross(x1, x2, /, *, axis=-1)` (function): Returns the cross product of 3-element vectors.
- `det(a)` (function): Compute the determinant of an array.
- `diagonal(x, /, *, offset=0)` (function): Returns specified diagonals of a matrix (or a stack of matrices) ``x``.
- `eig(a)` (function): Compute the eigenvalues and right eigenvectors of a square array.
- `eigh(a, UPLO='L')` (function): Return the eigenvalues and eigenvectors of a complex Hermitian (conjugate symmetric) or a real symmetric matrix.
- `eigvals(a)` (function): Compute the eigenvalues of a general matrix.
- `eigvalsh(a, UPLO='L')` (function): Compute the eigenvalues of a complex Hermitian or real symmetric matrix.
- `inv(a)` (function): Compute the inverse of a matrix.
- `lstsq(a, b, rcond=None)` (function): Return the least-squares solution to a linear matrix equation.
- `matmul(x1, x2, /)` (function): Computes the matrix product.
- `matrix_norm(x, /, *, keepdims=False, ord='fro')` (function): Computes the matrix norm of a matrix (or a stack of matrices) ``x``.
- `matrix_power(a, n)` (function): Raise a square matrix to the (integer) power `n`.
- `matrix_rank(A, tol=None, hermitian=False, *, rtol=None)` (function): Return matrix rank of array using SVD method
- `matrix_transpose(x, /)` (function): Transposes a matrix (or a stack of matrices) ``x``.
- `multi_dot(arrays, *, out=None)` (function): Compute the dot product of two or more arrays in a single function call, while automatically selecting the fastest evaluation order.
- `norm(x, ord=None, axis=None, keepdims=False)` (function): Matrix or vector norm.
- `outer(x1, x2, /)` (function): Compute the outer product of two vectors.
- `pinv(a, rcond=None, hermitian=False, *, rtol=<no value>)` (function): Compute the (Moore-Penrose) pseudo-inverse of a matrix.
- `qr(a, mode='reduced')` (function): Compute the qr factorization of a matrix.
- `slogdet(a)` (function): Compute the sign and (natural) logarithm of the determinant of an array.
- `solve(a, b)` (function): Solve a linear matrix equation, or system of linear scalar equations.
- `svd(a, full_matrices=True, compute_uv=True, hermitian=False)` (function): Singular Value Decomposition.
- `svdvals(x, /)` (function): Returns the singular values of a matrix (or a stack of matrices) ``x``. When x is a stack of matrices, the function will compute the singular values for each matrix in the stack.
- `tensordot(x1, x2, /, *, axes=2)` (function): Compute tensor dot product along specified axes.
- `tensorinv(a, ind=2)` (function): Compute the 'inverse' of an N-dimensional array.
- `tensorsolve(a, b, axes=None)` (function): Solve the tensor equation ``a x = b`` for x.
- `trace(x, /, *, offset=0, dtype=None)` (function): Returns the sum along the specified diagonals of a matrix (or a stack of matrices) ``x``.
- `vecdot(x1, x2, /, *, axis=-1)` (function): Computes the vector dot product.
- `vector_norm(x, /, *, axis=None, keepdims=False, ord=2)` (function): Computes the vector norm of a vector (or batch of vectors) ``x``.

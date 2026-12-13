# rapidfuzz 3.14.7: API reference for intelkb

- Package: `rapidfuzz` version **3.14.7** (installed in the build venv; the bundle locks the same version)
- Import as: `rapidfuzz`
- Licence: MIT
- Summary: rapid fuzzy string matching
- Changelog: https://github.com/rapidfuzz/RapidFuzz/blob/main/CHANGELOG.rst
- Documentation: https://rapidfuzz.github.io/RapidFuzz/
- Homepage: https://github.com/rapidfuzz/RapidFuzz
- Issues: https://github.com/rapidfuzz/RapidFuzz/issues
- Repository: https://github.com/rapidfuzz/RapidFuzz.git

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/rapidfuzz/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `rapidfuzz.distance.JaroWinkler` | intelkb/names.py:48 |
| `rapidfuzz.distance.JaroWinkler.similarity` | intelkb/names.py:721, intelkb/names.py:724 |
| `rapidfuzz.fuzz` | intelkb/checks.py:22, intelkb/cite.py:15, intelkb/entities.py:28, intelkb/evaluate.py:391, intelkb/facts.py:132, intelkb/gaps.py:19, intelkb/names.py:47, intelkb/ontology.py:118, intelkb/ontology_ops.py:116, intelkb/questions.py:139 |
| `rapidfuzz.fuzz.partial_ratio` | intelkb/cite.py:127 |
| `rapidfuzz.fuzz.partial_ratio_alignment` | intelkb/cite.py:140, intelkb/facts.py:136 |
| `rapidfuzz.fuzz.ratio` | intelkb/ontology.py:124, intelkb/ontology_ops.py:117 |
| `rapidfuzz.fuzz.token_set_ratio` | intelkb/gaps.py:87, intelkb/names.py:734, intelkb/names.py:735, intelkb/questions.py:140 |
| `rapidfuzz.fuzz.token_sort_ratio` | intelkb/checks.py:183, intelkb/entities.py:307, intelkb/evaluate.py:397, intelkb/names.py:443 |
| `rapidfuzz.process` | intelkb/entities.py:28 |
| `rapidfuzz.process.extract` | intelkb/entities.py:307 |

## Names intelkb uses

### `rapidfuzz.distance.JaroWinkler.similarity` (function)

Defined as `rapidfuzz.distance.metrics_cpp_avx2.similarity`.

Signature: `similarity(s1, s2, *, prefix_weight=0.1, processor=None, score_cutoff=None)`

```text
Calculates the jaro winkler similarity

Parameters
----------
s1 : Sequence[Hashable]
    First string to compare.
s2 : Sequence[Hashable]
    Second string to compare.
prefix_weight : float, optional
    Weight used for the common prefix of the two strings.
    Has to be between 0 and 0.25. Default is 0.1.
processor: callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
score_cutoff : float, optional
    Optional argument for a score threshold as a float between 0 and 1.0.
    For ratio < score_cutoff 0 is returned instead. Default is None,
    which deactivates this behaviour.

Returns
-------
similarity : float
    similarity between s1 and s2 as a float between 0 and 1.0

Raises
------
ValueError
    If prefix_weight is invalid
```

### `rapidfuzz.fuzz.partial_ratio` (function)

Defined as `rapidfuzz.fuzz_cpp_avx2.partial_ratio`.

Signature: `partial_ratio(s1, s2, *, processor=None, score_cutoff=None)`

```text
Searches for the optimal alignment of the shorter string in the
longer string and returns the fuzz.ratio for this alignment.

Parameters
----------
s1 : Sequence[Hashable]
    First string to compare.
s2 : Sequence[Hashable]
    Second string to compare.
processor: callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
score_cutoff : float, optional
    Optional argument for a score threshold as a float between 0 and 100.
    For ratio < score_cutoff 0 is returned instead. Default is 0,
    which deactivates this behaviour.

Returns
-------
similarity : float
    similarity between s1 and s2 as a float between 0 and 100

Notes
-----
Depending on the length of the needle (shorter string) different
implementations are used to improve the performance.

short needle (length ≤ 64):
    When using a short needle length the fuzz.ratio is calculated for all
    alignments that could result in an optimal alignment. It is
    guaranteed to find the optimal alignment. For short needles this is very
    fast, since for them fuzz.ratio runs in ``O(N)`` time. This results in a worst
    case performance of ``O(NM)``.

.. image:: img/partial_ratio_short_needle.svg

long needle (length > 64):
    For long needles a similar implementation to FuzzyWuzzy is used.
    This implementation only considers alignments which start at one
    of the longest common substrings. This results in a worst case performance
    of ``O(N[N/64]M)``. However usually most of the alignments can be skipped.
    The following Python code shows the concept:

    .. code-block:: python

        blocks = SequenceMatcher(None, needle, longer, False).get_matching_blocks()
        score = 0
        for block in blocks:
            long_start = block[1] - block[0] if (block[1] - block[0]) > 0 else 0
            long_end = long_start + len(shorter)
            long_substr = longer[long_start:long_end]
            score = max(score, fuzz.ratio(needle, long_substr))

    This is a lot faster than checking all possible alignments. However it
    only finds one of the best alignments and not necessarily the optimal one.

.. image:: img/partial_ratio_long_needle.svg

Examples
--------
>>> fuzz.partial_ratio("this is a test", "this is a test!")
100.0
```

### `rapidfuzz.fuzz.partial_ratio_alignment` (function)

Defined as `rapidfuzz.fuzz_cpp_avx2.partial_ratio_alignment`.

Signature: `partial_ratio_alignment(s1, s2, *, processor=None, score_cutoff=None)`

### `rapidfuzz.fuzz.ratio` (function)

Defined as `rapidfuzz.fuzz_cpp_avx2.ratio`.

Signature: `ratio(s1, s2, *, processor=None, score_cutoff=None)`

```text
Calculates the normalized Indel similarity.

Parameters
----------
s1 : Sequence[Hashable]
    First string to compare.
s2 : Sequence[Hashable]
    Second string to compare.
processor: callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
score_cutoff : float, optional
    Optional argument for a score threshold as a float between 0 and 100.
    For ratio < score_cutoff 0 is returned instead. Default is 0,
    which deactivates this behaviour.

Returns
-------
similarity : float
    similarity between s1 and s2 as a float between 0 and 100

See Also
--------
rapidfuzz.distance.Indel.normalized_similarity : Normalized Indel similarity

Notes
-----
.. image:: img/ratio.svg

Examples
--------
>>> fuzz.ratio("this is a test", "this is a test!")
96.55171966552734
```

### `rapidfuzz.fuzz.token_set_ratio` (function)

Defined as `rapidfuzz.fuzz_cpp_avx2.token_set_ratio`.

Signature: `token_set_ratio(s1, s2, *, processor=None, score_cutoff=None)`

```text
Compares the words in the strings based on unique and common words between them
using fuzz.ratio

Parameters
----------
s1 : str
    First string to compare.
s2 : str
    Second string to compare.
processor: callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
score_cutoff : float, optional
    Optional argument for a score threshold as a float between 0 and 100.
    For ratio < score_cutoff 0 is returned instead. Default is 0,
    which deactivates this behaviour.

Returns
-------
similarity : float
    similarity between s1 and s2 as a float between 0 and 100

Notes
-----
.. image:: img/token_set_ratio.svg

Examples
--------
>>> fuzz.token_sort_ratio("fuzzy was a bear", "fuzzy fuzzy was a bear")
83.8709716796875
>>> fuzz.token_set_ratio("fuzzy was a bear", "fuzzy fuzzy was a bear")
100.0
# Returns 100.0 if one string is a subset of the other, regardless of extra content in the longer string
>>> fuzz.token_set_ratio("fuzzy was a bear but not a dog", "fuzzy was a bear")
100.0
# Score is reduced only when there is explicit disagreement in the two strings
>>> fuzz.token_set_ratio("fuzzy was a bear but not a dog", "fuzzy was a bear but not a cat")
92.3076923076923
```

### `rapidfuzz.fuzz.token_sort_ratio` (function)

Defined as `rapidfuzz.fuzz_cpp_avx2.token_sort_ratio`.

Signature: `token_sort_ratio(s1, s2, *, processor=None, score_cutoff=None)`

```text
Sorts the words in the strings and calculates the fuzz.ratio between them

Parameters
----------
s1 : str
    First string to compare.
s2 : str
    Second string to compare.
processor: callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
score_cutoff : float, optional
    Optional argument for a score threshold as a float between 0 and 100.
    For ratio < score_cutoff 0 is returned instead. Default is 0,
    which deactivates this behaviour.

Returns
-------
similarity : float
    similarity between s1 and s2 as a float between 0 and 100

Notes
-----
.. image:: img/token_sort_ratio.svg

Examples
--------
>>> fuzz.token_sort_ratio("fuzzy wuzzy was a bear", "wuzzy fuzzy was a bear")
100.0
```

### `rapidfuzz.process.extract` (function)

Defined as `rapidfuzz.process_cpp_impl.extract`.

Signature: `extract(query, choices, *, scorer=<cyfunction WRatio at 0x000001EFE016DF10>, processor=None, limit=5, score_cutoff=None, score_hint=None, scorer_kwargs=None)`

```text
Find the best matches in a list of choices. The list is sorted by the similarity.
When multiple choices have the same similarity, they are sorted by their index

Parameters
----------
query : Sequence[Hashable]
    string we want to find
choices : Collection[Sequence[Hashable]] | Mapping[Sequence[Hashable]]
    list of all strings the query should be compared with or dict with a mapping
    {<result>: <string to compare>}
scorer : Callable, optional
    Optional callable that is used to calculate the matching score between
    the query and each choice. This can be any of the scorers included in RapidFuzz
    (both scorers that calculate the edit distance or the normalized edit distance), or
    a custom function, which returns a normalized edit distance.
    fuzz.WRatio is used by default.
processor : Callable, optional
    Optional callable that is used to preprocess the strings before
    comparing them. Default is None, which deactivates this behaviour.
limit : int, optional
    maximum amount of results to return. None can be passed to disable this behavior.
    Default is 5.
score_cutoff : Any, optional
    Optional argument for a score threshold. When an edit distance is used this represents the maximum
    edit distance and matches with a `distance > score_cutoff` are ignored. When a
    normalized edit distance is used this represents the minimal similarity
    and matches with a `similarity < score_cutoff` are ignored. Default is None, which deactivates this behaviour.
score_hint : Any, optional
    Optional argument for an expected score to be passed to the scorer.
    This is used to select a faster implementation. Default is None,
    which deactivates this behaviour.
scorer_kwargs : dict[str, Any], optional
    any other named parameters are passed to the scorer. This can be used to pass
    e.g. weights to `Levenshtein.distance`

Returns
-------
list[tuple[Sequence[Hashable], Any, Any]]
    The return type is always a List of Tuples with 3 elements. However the values stored in the
    tuple depend on the types of the input arguments.

    * The first element is always the `choice`, which is the value that's compared to the query.

    * The second value represents the similarity calculated by the scorer. This can be:

      * An edit distance (distance is 0 for a perfect match and > 0 for non perfect matches).
        In this case only choices which have a `distance <= score_cutoff` are returned.
        An example of a scorer with this behavior is `Levenshtein.distance`.
      * A normalized edit distance (similarity is a score between 0 and 100, with 100 being a perfect match).
        In this case only choices which have a `similarity >= score_cutoff` are returned.
        An example of a scorer with this behavior is `Levenshtein.normalized_similarity`.

      Note, that for all scorers, which are not provided by RapidFuzz, only normalized edit distances are supported.

    * The third parameter depends on the type of the `choices` argument it is:

      * The `index of choice` when choices is a simple iterable like a list
      * The `key of choice` when choices is a mapping like a dict, or a pandas Series

    The list is sorted by similarity or distance depending on the scorer used. The first element in the list
    has the `highest similarity`/`smallest distance`.
```


## Modules intelkb imports from: public names

### `rapidfuzz`

```text
rapid string matching library
```

- `distance` (module)
- `fuzz` (module)
- `get_include() -> 'str'` (function): Return the directory that contains the RapidFuzz \*.h header files. Extension modules that need to compile against RapidFuzz should use this function to locate the appropriate include directory. Notes
- `process` (module)
- `utils` (module)

### `rapidfuzz.distance.JaroWinkler`

- `distance(s1, s2, *, prefix_weight=0.1, processor=None, score_cutoff=None)` (function): Calculates the jaro winkler distance
- `normalized_distance(s1, s2, *, prefix_weight=0.1, processor=None, score_cutoff=None)` (function): Calculates the normalized jaro winkler distance
- `normalized_similarity(s1, s2, *, prefix_weight=0.1, processor=None, score_cutoff=None)` (function): Calculates the normalized jaro winkler similarity
- `similarity(s1, s2, *, prefix_weight=0.1, processor=None, score_cutoff=None)` (function): Calculates the jaro winkler similarity

### `rapidfuzz.fuzz`

- `QRatio(s1, s2, *, processor=None, score_cutoff=None)` (function): Calculates a quick ratio between two strings using fuzz.ratio.
- `WRatio(s1, s2, *, processor=None, score_cutoff=None)` (function): Calculates a weighted ratio based on the other ratio algorithms
- `partial_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Searches for the optimal alignment of the shorter string in the longer string and returns the fuzz.ratio for this alignment.
- `partial_ratio_alignment(s1, s2, *, processor=None, score_cutoff=None)` (function)
- `partial_token_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Helper method that returns the maximum of fuzz.partial_token_set_ratio and fuzz.partial_token_sort_ratio (faster than manually executing the two functions)
- `partial_token_set_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Compares the words in the strings based on unique and common words between them using fuzz.partial_ratio
- `partial_token_sort_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): sorts the words in the strings and calculates the fuzz.partial_ratio between them
- `ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Calculates the normalized Indel similarity.
- `token_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Helper method that returns the maximum of fuzz.token_set_ratio and fuzz.token_sort_ratio (faster than manually executing the two functions)
- `token_set_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Compares the words in the strings based on unique and common words between them using fuzz.ratio
- `token_sort_ratio(s1, s2, *, processor=None, score_cutoff=None)` (function): Sorts the words in the strings and calculates the fuzz.ratio between them

### `rapidfuzz.process`

- `cdist(queries, choices, *, scorer=<cyfunction ratio at 0x000001EFE016D9D0>, processor=None, score_cutoff=None, score_hint=None, score_multiplier=1, dtype=None, workers=1, **kwargs)` (function): Compute distance/similarity between each pair of the two collections of inputs.
- `cpdist(queries, choices, *, scorer=<cyfunction ratio at 0x000001EFE016D9D0>, processor=None, score_cutoff=None, score_hint=None, score_multiplier=1, dtype=None, workers=1, **kwargs)` (function): Compute the pairwise distance/similarity between corresponding elements of the queries & choices.
- `extract(query, choices, *, scorer=<cyfunction WRatio at 0x000001EFE016DF10>, processor=None, limit=5, score_cutoff=None, score_hint=None, scorer_kwargs=None)` (function): Find the best matches in a list of choices. The list is sorted by the similarity. When multiple choices have the same similarity, they are sorted by their index
- `extractOne(query, choices, *, scorer=<cyfunction WRatio at 0x000001EFE016DF10>, processor=None, score_cutoff=None, score_hint=None, scorer_kwargs=None)` (function): Find the best match in a list of choices. When multiple elements have the same similarity, the first element is returned.
- `extract_iter(query, choices, *, scorer=<cyfunction WRatio at 0x000001EFE016DF10>, processor=None, score_cutoff=None, score_hint=None, scorer_kwargs=None)` (function): Find the best match in a list of choices

# tokenizers 0.23.3: API reference for intelkb

- Package: `tokenizers` version **0.23.3** (installed in the build venv; the bundle locks the same version)
- Import as: `tokenizers`
- Licence: Apache Software License
- Summary: 
- Homepage: https://github.com/huggingface/tokenizers
- Source: https://github.com/huggingface/tokenizers

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/tokenizers/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `tokenizers.Tokenizer` | intelkb/embed.py:219, intelkb/rerank.py:43 |
| `tokenizers.Tokenizer.from_file` | intelkb/embed.py:223, intelkb/rerank.py:47 |

## Names intelkb uses

### `tokenizers.Tokenizer` (class)


Signature: `Tokenizer(self, model)`

```text
A :obj:`Tokenizer` works as a pipeline. It processes some raw text as input
and outputs an :class:`~tokenizers.Encoding`.

The pipeline is structured as follows:

    1. The :class:`~tokenizers.normalizers.Normalizer` normalizes the raw input text.
    2. The :class:`~tokenizers.pre_tokenizers.PreTokenizer` splits the normalized text
       into word-level tokens.
    3. The :class:`~tokenizers.models.Model` tokenizes each word into subword tokens
       and maps them to IDs.
    4. The :class:`~tokenizers.processors.PostProcessor` applies any final
       transformations (e.g., adding special tokens like ``[CLS]`` and ``[SEP]``).

Args:
    model (:class:`~tokenizers.models.Model`):
        The core algorithm that this :obj:`Tokenizer` should be using.

Example::

    >>> from tokenizers import Tokenizer
    >>> from tokenizers.models import BPE
    >>> from tokenizers.normalizers import Lowercase
    >>> from tokenizers.pre_tokenizers import Whitespace
    >>> tokenizer = Tokenizer(BPE(unk_token="<unk>"))
    >>> tokenizer.normalizer = Lowercase()
    >>> tokenizer.pre_tokenizer = Whitespace()
    >>> # Load a pre-built tokenizer from HuggingFace Hub
    >>> tokenizer = Tokenizer.from_pretrained("bert-base-uncased")
```

Public members:


#### `Tokenizer.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Tokenizer.add_special_tokens(self, tokens)`

```text
Add the given special tokens to the Tokenizer.

If these tokens are already part of the vocabulary, it just let the Tokenizer know about
them. If they don't exist, the Tokenizer creates them, giving them a new id.

These special tokens will never be processed by the model (ie won't be split into
multiple tokens), and they can be removed from the output when decoding.

Args:
    tokens (A :obj:`List` of :class:`~tokenizers.AddedToken` or :obj:`str`):
        The list of special tokens we want to add to the vocabulary. Each token can either
        be a string or an instance of :class:`~tokenizers.AddedToken` for more
        customization.

Returns:
    :obj:`int`: The number of tokens that were created in the vocabulary
```

#### `Tokenizer.add_tokens(self, tokens)`

```text
Add the given tokens to the vocabulary

The given tokens are added only if they don't already exist in the vocabulary.
Each token then gets a new attributed id.

Args:
    tokens (A :obj:`List` of :class:`~tokenizers.AddedToken` or :obj:`str`):
        The list of tokens we want to add to the vocabulary. Each token can be either a
        string or an instance of :class:`~tokenizers.AddedToken` for more customization.

Returns:
    :obj:`int`: The number of tokens that were created in the vocabulary
```

#### `Tokenizer.async_decode_batch(self, sequences, skip_special_tokens=True)`

```text
Decode a batch of ids back to their corresponding string

Args:
    sequences (:obj:`List` of :obj:`List[int]`):
        The batch of sequences we want to decode

    skip_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether the special tokens should be removed from the decoded strings

Returns:
    :obj:`List[str]`: A list of decoded strings
```

#### `Tokenizer.async_encode(self, sequence, pair=None, is_pretokenized=False, add_special_tokens=True)`

```text
Asynchronously encode the given input with character offsets.

This is an async version of encode that can be awaited in async Python code.

Example:
    Here are some examples of the inputs that are accepted::

        await async_encode("A single sequence")

Args:
    sequence (:obj:`~tokenizers.InputSequence`):
        The main input sequence we want to encode. This sequence can be either raw
        text or pre-tokenized, according to the ``is_pretokenized`` argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextInputSequence`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedInputSequence`

    pair (:obj:`~tokenizers.InputSequence`, `optional`):
        An optional input sequence. The expected format is the same that for ``sequence``.

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    :class:`~tokenizers.Encoding`: The encoded result
```

#### `Tokenizer.async_encode_batch(self, input, is_pretokenized=False, add_special_tokens=True)`

```text
Asynchronously encode the given batch of inputs with character offsets.

This is an async version of encode_batch that can be awaited in async Python code.

Example:
    Here are some examples of the inputs that are accepted::

        await async_encode_batch([
            "A single sequence",
            ("A tuple with a sequence", "And its pair"),
            [ "A", "pre", "tokenized", "sequence" ],
            ([ "A", "pre", "tokenized", "sequence" ], "And its pair")
        ])

Args:
    input (A :obj:`List`/:obj:`Tuple` of :obj:`~tokenizers.EncodeInput`):
        A list of single sequences or pair sequences to encode. Each sequence
        can be either raw text or pre-tokenized, according to the ``is_pretokenized``
        argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextEncodeInput`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedEncodeInput`

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    A :obj:`List` of :class:`~tokenizers.Encoding`: The encoded batch
```

#### `Tokenizer.async_encode_batch_fast(self, input, is_pretokenized=False, add_special_tokens=True)`

```text
Asynchronously encode the given batch of inputs without tracking character offsets.

This is an async version of encode_batch_fast that can be awaited in async Python code.

Example:
    Here are some examples of the inputs that are accepted::

        await async_encode_batch_fast([
            "A single sequence",
            ("A tuple with a sequence", "And its pair"),
            [ "A", "pre", "tokenized", "sequence" ],
            ([ "A", "pre", "tokenized", "sequence" ], "And its pair")
        ])

Args:
    input (A :obj:`List`/:obj:`Tuple` of :obj:`~tokenizers.EncodeInput`):
        A list of single sequences or pair sequences to encode. Each sequence
        can be either raw text or pre-tokenized, according to the ``is_pretokenized``
        argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextEncodeInput`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedEncodeInput`

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    A :obj:`List` of :class:`~tokenizers.Encoding`: The encoded batch
```

#### `Tokenizer.decode(self, ids, skip_special_tokens=True)` (name used in intelkb)

```text
Decode the given list of ids back to a string

This is used to decode anything coming back from a Language Model

Args:
    ids (A :obj:`List/Tuple` of :obj:`int`):
        The list of ids that we want to decode

    skip_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether the special tokens should be removed from the decoded string

Returns:
    :obj:`str`: The decoded string
```

#### `Tokenizer.decode_batch(self, sequences, skip_special_tokens=True)`

```text
Decode a batch of ids back to their corresponding string

Args:
    sequences (:obj:`List` of :obj:`List[int]`):
        The batch of sequences we want to decode

    skip_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether the special tokens should be removed from the decoded strings

Returns:
    :obj:`List[str]`: A list of decoded strings
```
- `decoder` = getset_descriptor

#### `Tokenizer.enable_padding(self, direction='right', pad_id=0, pad_type_id=0, pad_token='[PAD]', length=None, pad_to_multiple_of=None)`

```text
Enable the padding

Args:
    direction (:obj:`str`, `optional`, defaults to :obj:`right`):
        The direction in which to pad. Can be either ``right`` or ``left``

    pad_to_multiple_of (:obj:`int`, `optional`):
        If specified, the padding length should always snap to the next multiple of the
        given value. For example if we were going to pad witha length of 250 but
        ``pad_to_multiple_of=8`` then we will pad to 256.

    pad_id (:obj:`int`, defaults to 0):
        The id to be used when padding

    pad_type_id (:obj:`int`, defaults to 0):
        The type id to be used when padding

    pad_token (:obj:`str`, defaults to :obj:`[PAD]`):
        The pad token to be used when padding

    length (:obj:`int`, `optional`):
        If specified, the length at which to pad. If not specified we pad using the size of
        the longest sequence in a batch.
```

#### `Tokenizer.enable_truncation(self, max_length, stride=0, strategy='longest_first', direction='right')`

```text
Enable truncation

Args:
    max_length (:obj:`int`):
        The max length at which to truncate

    stride (:obj:`int`, `optional`):
        The length of the previous first sequence to be included in the overflowing
        sequence

    strategy (:obj:`str`, `optional`, defaults to :obj:`longest_first`):
        The strategy used to truncation. Can be one of ``longest_first``, ``only_first`` or
        ``only_second``.

    direction (:obj:`str`, defaults to :obj:`right`):
        Truncate direction
```

#### `Tokenizer.encode(self, sequence, pair=None, is_pretokenized=False, add_special_tokens=True)` (name used in intelkb)

```text
Encode the given sequence and pair. This method can process raw text sequences
as well as already pre-tokenized sequences.

Example:
    Here are some examples of the inputs that are accepted::

        encode("A single sequence")`
        encode("A sequence", "And its pair")`
        encode([ "A", "pre", "tokenized", "sequence" ], is_pretokenized=True)`
        encode(
            [ "A", "pre", "tokenized", "sequence" ], [ "And", "its", "pair" ],
            is_pretokenized=True
        )

Args:
    sequence (:obj:`~tokenizers.InputSequence`):
        The main input sequence we want to encode. This sequence can be either raw
        text or pre-tokenized, according to the ``is_pretokenized`` argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextInputSequence`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedInputSequence`

    pair (:obj:`~tokenizers.InputSequence`, `optional`):
        An optional input sequence. The expected format is the same that for ``sequence``.

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    :class:`~tokenizers.Encoding`: The encoded result
```

#### `Tokenizer.encode_batch(self, input, is_pretokenized=False, add_special_tokens=True)`

```text
Encode the given batch of inputs. This method accept both raw text sequences
as well as already pre-tokenized sequences. The reason we use `PySequence` is
because it allows type checking with zero-cost (according to PyO3) as we don't
have to convert to check.

Example:
    Here are some examples of the inputs that are accepted::

        encode_batch([
            "A single sequence",
            ("A tuple with a sequence", "And its pair"),
            [ "A", "pre", "tokenized", "sequence" ],
            ([ "A", "pre", "tokenized", "sequence" ], "And its pair")
        ])

Args:
    input (A :obj:`List`/:obj:`Tuple` of :obj:`~tokenizers.EncodeInput`):
        A list of single sequences or pair sequences to encode. Each sequence
        can be either raw text or pre-tokenized, according to the ``is_pretokenized``
        argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextEncodeInput`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedEncodeInput`

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    A :obj:`List` of :class:`~tokenizers.Encoding`: The encoded batch
```

#### `Tokenizer.encode_batch_fast(self, input, is_pretokenized=False, add_special_tokens=True)`

```text
Encode the given batch of inputs. This method is faster than `encode_batch`
because it doesn't keep track of offsets, they will be all zeros.

Example:
    Here are some examples of the inputs that are accepted::

        encode_batch_fast([
            "A single sequence",
            ("A tuple with a sequence", "And its pair"),
            [ "A", "pre", "tokenized", "sequence" ],
            ([ "A", "pre", "tokenized", "sequence" ], "And its pair")
        ])

Args:
    input (A :obj:`List`/:obj:`Tuple` of :obj:`~tokenizers.EncodeInput`):
        A list of single sequences or pair sequences to encode. Each sequence
        can be either raw text or pre-tokenized, according to the ``is_pretokenized``
        argument:

        - If ``is_pretokenized=False``: :class:`~tokenizers.TextEncodeInput`
        - If ``is_pretokenized=True``: :class:`~tokenizers.PreTokenizedEncodeInput`

    is_pretokenized (:obj:`bool`, defaults to :obj:`False`):
        Whether the input is already pre-tokenized

    add_special_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to add the special tokens

Returns:
    A :obj:`List` of :class:`~tokenizers.Encoding`: The encoded batch
```
- `encode_special_tokens` = getset_descriptor

#### `Tokenizer.from_buffer(buffer)`

```text
Instantiate a new :class:`~tokenizers.Tokenizer` from the given buffer.

Args:
    buffer (:obj:`bytes`):
        A buffer containing a previously serialized :class:`~tokenizers.Tokenizer`

Returns:
    :class:`~tokenizers.Tokenizer`: The new tokenizer
```

#### `Tokenizer.from_file(path)` (used by intelkb)

```text
Instantiate a new :class:`~tokenizers.Tokenizer` from the file at the given path.

Args:
    path (:obj:`str`):
        A path to a local JSON file representing a previously serialized
        :class:`~tokenizers.Tokenizer`

Returns:
    :class:`~tokenizers.Tokenizer`: The new tokenizer
```

#### `Tokenizer.from_pretrained(identifier, revision='main', token=None)` (name used in intelkb)

```text
Instantiate a new :class:`~tokenizers.Tokenizer` from an existing file on the
Hugging Face Hub.

Args:
    identifier (:obj:`str`):
        The identifier of a Model on the Hugging Face Hub, that contains
        a tokenizer.json file
    revision (:obj:`str`, defaults to `main`):
        A branch or commit id
    token (:obj:`str`, `optional`, defaults to `None`):
        An optional auth token used to access private repositories on the
        Hugging Face Hub

Returns:
    :class:`~tokenizers.Tokenizer`: The new tokenizer
```

#### `Tokenizer.from_str(json)`

```text
Instantiate a new :class:`~tokenizers.Tokenizer` from the given JSON string.

Args:
    json (:obj:`str`):
        A valid JSON string representing a previously serialized
        :class:`~tokenizers.Tokenizer`

Returns:
    :class:`~tokenizers.Tokenizer`: The new tokenizer
```

#### `Tokenizer.get_added_tokens_decoder(self)`

```text
Get the underlying vocabulary

Returns:
    :obj:`Dict[int, AddedToken]`: The vocabulary
```

#### `Tokenizer.get_vocab(self, with_added_tokens=True)`

```text
Get the underlying vocabulary

Args:
    with_added_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to include the added tokens

Returns:
    :obj:`Dict[str, int]`: The vocabulary
```

#### `Tokenizer.get_vocab_size(self, with_added_tokens=True)`

```text
Get the size of the underlying vocabulary

Args:
    with_added_tokens (:obj:`bool`, defaults to :obj:`True`):
        Whether to include the added tokens

Returns:
    :obj:`int`: The size of the vocabulary
```

#### `Tokenizer.id_to_token(self, id)`

```text
Convert the given id to its corresponding token if it exists

Args:
    id (:obj:`int`):
        The id to convert

Returns:
    :obj:`Optional[str]`: An optional token, :obj:`None` if out of vocabulary
```
- `model` = getset_descriptor (name used in intelkb)

#### `Tokenizer.no_padding(self)` (name used in intelkb)

```text
Disable padding
```

#### `Tokenizer.no_truncation(self)` (name used in intelkb)

```text
Disable truncation
```
- `normalizer` = getset_descriptor

#### `Tokenizer.num_special_tokens_to_add(self, is_pair)`

```text
Return the number of special tokens that would be added for single/pair sentences.
:param is_pair: Boolean indicating if the input would be a single sentence or a pair
:return:
```
- `padding` = getset_descriptor

#### `Tokenizer.post_process(self, encoding, pair=None, add_special_tokens=True)`

```text
Apply all the post-processing steps to the given encodings.

The various steps are:

    1. Truncate according to the set truncation params (provided with
       :meth:`~tokenizers.Tokenizer.enable_truncation`)
    2. Apply the :class:`~tokenizers.processors.PostProcessor`
    3. Pad according to the set padding params (provided with
       :meth:`~tokenizers.Tokenizer.enable_padding`)

Args:
    encoding (:class:`~tokenizers.Encoding`):
        The :class:`~tokenizers.Encoding` corresponding to the main sequence.

    pair (:class:`~tokenizers.Encoding`, `optional`):
        An optional :class:`~tokenizers.Encoding` corresponding to the pair sequence.

    add_special_tokens (:obj:`bool`):
        Whether to add the special tokens

Returns:
    :class:`~tokenizers.Encoding`: The final post-processed encoding
```
- `post_processor` = getset_descriptor
- `pre_tokenizer` = getset_descriptor

#### `Tokenizer.save(self, path, pretty=True)` (name used in intelkb)

```text
Save the :class:`~tokenizers.Tokenizer` to the file at the given path.

Args:
    path (:obj:`str`):
        A path to a file in which to save the serialized tokenizer.

    pretty (:obj:`bool`, defaults to :obj:`True`):
        Whether the JSON file should be pretty formatted.
```

#### `Tokenizer.to_str(self, pretty=False)`

```text
Gets a serialized string representing this :class:`~tokenizers.Tokenizer`.

Args:
    pretty (:obj:`bool`, defaults to :obj:`False`):
        Whether the JSON string should be pretty formatted.

Returns:
    :obj:`str`: A string representing the serialized Tokenizer
```

#### `Tokenizer.token_to_id(self, token)`

```text
Convert the given token to its corresponding id if it exists

Args:
    token (:obj:`str`):
        The token to convert

Returns:
    :obj:`Optional[int]`: An optional id, :obj:`None` if out of vocabulary
```

#### `Tokenizer.train(self, files, trainer=None)`

```text
Train the Tokenizer using the given files.

Reads the files line by line, while keeping all the whitespace, even new lines.
If you want to train from data store in-memory, you can check
:meth:`~tokenizers.Tokenizer.train_from_iterator`

Args:
    files (:obj:`List[str]`):
        A list of path to the files that we should use for training

    trainer (:obj:`~tokenizers.trainers.Trainer`, `optional`):
        An optional trainer that should be used to train our Model
```

#### `Tokenizer.train_from_iterator(self, iterator, trainer=None, length=None)`

```text
Train the Tokenizer using the provided iterator.

You can provide anything that is a Python Iterator

    * A list of sequences :obj:`List[str]`
    * A generator that yields :obj:`str` or :obj:`List[str]`
    * A Numpy array of strings
    * ...

Args:
    iterator (:obj:`Iterator`):
        Any iterator over strings or list of strings

    trainer (:obj:`~tokenizers.trainers.Trainer`, `optional`):
        An optional trainer that should be used to train our Model

    length (:obj:`int`, `optional`):
        The total number of sequences in the iterator. This is used to
        provide meaningful progress tracking
```
- `truncation` = getset_descriptor

### `tokenizers.Tokenizer.from_file` (function)


Signature: `from_file(path)`

```text
Instantiate a new :class:`~tokenizers.Tokenizer` from the file at the given path.

Args:
    path (:obj:`str`):
        A path to a local JSON file representing a previously serialized
        :class:`~tokenizers.Tokenizer`

Returns:
    :class:`~tokenizers.Tokenizer`: The new tokenizer
```


## Modules intelkb imports from: public names

### `tokenizers`

```text
Tokenizers — fast, batteries-included tokenization library.

Free-threaded Python (3.14t) note:
    Wheels built against free-threaded CPython declare ``Py_MOD_GIL_NOT_USED``
    and use ``RwLock``-guarded interior mutability so component setters are
    safe to call from multiple threads. Compound mutations
    (``tokenizer.post_processor.special_tokens = …``) are still not atomic —
    use a Python lock if you need the read-then-write to be serialized.
    See ``docs/free-threading-audit.md`` for the full analysis.
```

- `AddedToken` (class): Represents a token that can be be added to a :class:`~tokenizers.Tokenizer`. It can have special options that defines the way it should behave.
- `BertWordPieceTokenizer` (class): Bert WordPiece Tokenizer
- `ByteLevelBPETokenizer` (class): ByteLevelBPETokenizer
- `CharBPETokenizer` (class): Original BPE Tokenizer
- `EncodeInput(*args, **kwargs)` (function)
- `Encoding` (class): The :class:`~tokenizers.Encoding` represents the output of a :class:`~tokenizers.Tokenizer`.
- `InputSequence(*args, **kwargs)` (function)
- `List(*args, **kwargs)` (function): A generic version of list.
- `NormalizedString` (class): NormalizedString
- `OffsetReferential` (class): Create a collection of name/value pairs.
- `OffsetType` (class): Create a collection of name/value pairs.
- `Offsets(*args, **kwargs)` (function)
- `PreTokenizedEncodeInput(*args, **kwargs)` (function)
- `PreTokenizedInputSequence(*args, **kwargs)` (function)
- `PreTokenizedString` (class): PreTokenizedString
- `Regex` (class): Instantiate a new Regex with the given pattern
- `SentencePieceBPETokenizer` (class): SentencePiece BPE Tokenizer
- `SentencePieceUnigramTokenizer` (class): SentencePiece Unigram Tokenizer
- `SplitDelimiterBehavior` (class): Create a collection of name/value pairs.
- `TextEncodeInput(*args, **kwargs)` (function)
- `Token` (class)
- `Tokenizer` (class): A :obj:`Tokenizer` works as a pipeline. It processes some raw text as input and outputs an :class:`~tokenizers.Encoding`.
- `Tuple(*args, **kwargs)` (function): Deprecated alias to builtins.tuple.
- `Union(*args, **kwds)` (function): Union type; Union[X, Y] means either X or Y.
- `decoders` (module)
- `implementations` (module)
- `models` (module)
- `normalizers` (module)
- `pre_tokenizers` (module)
- `processors` (module)
- `tokenizers` (module)

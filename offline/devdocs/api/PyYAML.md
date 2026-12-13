# PyYAML 6.0.4: API reference for intelkb

- Package: `PyYAML` version **6.0.4** (installed in the build venv; the bundle locks the same version)
- Import as: `yaml`
- Licence: MIT
- Summary: YAML parser and emitter for Python
- Bug Tracker: https://github.com/yaml/pyyaml/issues
- CI: https://github.com/yaml/pyyaml/actions
- Documentation: https://pyyaml.org/wiki/PyYAMLDocumentation
- Homepage: https://pyyaml.org/
- Mailing lists: http://lists.sourceforge.net/lists/listinfo/yaml-core
- Source Code: https://github.com/yaml/pyyaml

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/PyYAML/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `yaml` | intelkb/access.py:176, intelkb/ach.py:30, intelkb/backup.py:135, intelkb/cli.py:894, intelkb/discover.py:26, intelkb/evaluate.py:28, intelkb/facts.py:14, intelkb/importkb.py:37, intelkb/index.py:30, intelkb/lifecycle.py:30, intelkb/mdstore.py:9, intelkb/migrations/__init__.py:36, ... (22 places) |
| `yaml.YAMLError` | intelkb/importkb.py:172, intelkb/migrations/__init__.py:73, intelkb/tradecraft.py:66 |
| `yaml.safe_dump` | intelkb/access.py:177, intelkb/cli.py:898, intelkb/discover.py:109, intelkb/facts.py:339, intelkb/importkb.py:337, intelkb/importkb.py:859, intelkb/importkb.py:871, intelkb/importkb.py:1008, intelkb/importkb.py:1037, intelkb/lifecycle.py:55, intelkb/lifecycle.py:146, intelkb/mdstore.py:26, ... (20 places) |
| `yaml.safe_load` | intelkb/ach.py:44, intelkb/backup.py:138, intelkb/evaluate.py:283, intelkb/facts.py:75, intelkb/facts.py:346, intelkb/importkb.py:171, intelkb/importkb.py:357, intelkb/importkb.py:1056, intelkb/index.py:843, intelkb/lifecycle.py:47, intelkb/mdstore.py:19, intelkb/migrations/__init__.py:72, ... (26 places) |

## Names intelkb uses

### `yaml.YAMLError` (class)

Defined as `yaml.error.YAMLError` in `yaml/error.py:45`.

Signature: `YAMLError(...)`

```text
Common base class for all non-exit exceptions.
```

Public members:


#### `YAMLError.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `YAMLError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)

#### `YAMLError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `yaml.safe_dump` (function)

Source: `yaml/__init__.py:263`.

Signature: `safe_dump(data, stream=None, **kwds)`

```text
Serialize a Python object into a YAML stream.
Produce only basic YAML tags.
If stream is None, return the produced string instead.
```

### `yaml.safe_load` (function)

Source: `yaml/__init__.py:117`.

Signature: `safe_load(stream)`

```text
Parse the first YAML document in a stream
and produce the corresponding Python object.

Resolve only basic YAML tags. This is known
to be safe for untrusted input.
```


## Modules intelkb imports from: public names

### `yaml`

- `AliasEvent` (class)
- `AliasToken` (class)
- `AnchorToken` (class)
- `BaseDumper` (class)
- `BaseLoader` (class)
- `BlockEndToken` (class)
- `BlockEntryToken` (class)
- `BlockMappingStartToken` (class)
- `BlockSequenceStartToken` (class)
- `CBaseDumper` (class)
- `CBaseLoader` (class)
- `CDumper` (class)
- `CFullLoader` (class)
- `CLoader` (class)
- `CSafeDumper` (class)
- `CSafeLoader` (class)
- `CUnsafeLoader` (class)
- `CollectionEndEvent` (class)
- `CollectionNode` (class)
- `CollectionStartEvent` (class)
- `DirectiveToken` (class)
- `DocumentEndEvent` (class)
- `DocumentEndToken` (class)
- `DocumentStartEvent` (class)
- `DocumentStartToken` (class)
- `Dumper` (class)
- `Event` (class)
- `FlowEntryToken` (class)
- `FlowMappingEndToken` (class)
- `FlowMappingStartToken` (class)
- `FlowSequenceEndToken` (class)
- `FlowSequenceStartToken` (class)
- `FullLoader` (class)
- `KeyToken` (class)
- `Loader` (class)
- `MappingEndEvent` (class)
- `MappingNode` (class)
- `MappingStartEvent` (class)
- `Mark` (class)
- `MarkedYAMLError` (class): Common base class for all non-exit exceptions.
- `Node` (class)
- `NodeEvent` (class)
- `SafeDumper` (class)
- `SafeLoader` (class)
- `ScalarEvent` (class)
- `ScalarNode` (class)
- `ScalarToken` (class)
- `SequenceEndEvent` (class)
- `SequenceNode` (class)
- `SequenceStartEvent` (class)
- `StreamEndEvent` (class)
- `StreamEndToken` (class)
- `StreamStartEvent` (class)
- `StreamStartToken` (class)
- `TagToken` (class)
- `Token` (class)
- `UnsafeLoader` (class)
- `ValueToken` (class)
- `YAMLError` (class): Common base class for all non-exit exceptions.
- `YAMLObject` (class): An object that can dump itself to a YAML stream and load itself from a YAML stream.
- `YAMLObjectMetaclass` (class): The metaclass for YAMLObject.
- `add_constructor(tag, constructor, Loader=None)` (function): Add a constructor for the given tag. Constructor is a function that accepts a Loader instance and a node object and produces the corresponding Python object.
- `add_implicit_resolver(tag, regexp, first=None, Loader=None, Dumper=<class 'yaml.dumper.Dumper'>)` (function): Add an implicit scalar detector. If an implicit scalar value matches the given regexp, the corresponding tag is assigned to the scalar. first is a sequence of possible initial characters or None.
- `add_multi_constructor(tag_prefix, multi_constructor, Loader=None)` (function): Add a multi-constructor for the given tag prefix. Multi-constructor is called for a node if its tag starts with tag_prefix. Multi-constructor accepts a Loader instance, a tag suffix, and a node object
- `add_multi_representer(data_type, multi_representer, Dumper=<class 'yaml.dumper.Dumper'>)` (function): Add a representer for the given type. Multi-representer is a function accepting a Dumper instance and an instance of the given data type or subtype and producing the corresponding representation node.
- `add_path_resolver(tag, path, kind=None, Loader=None, Dumper=<class 'yaml.dumper.Dumper'>)` (function): Add a path based resolver for the given tag. A path is a list of keys that forms a path to a node in the representation tree. Keys can be string values, integers, or None.
- `add_representer(data_type, representer, Dumper=<class 'yaml.dumper.Dumper'>)` (function): Add a representer for the given type. Representer is a function accepting a Dumper instance and an instance of the given data type and producing the corresponding representation node.
- `compose(stream, Loader=<class 'yaml.loader.Loader'>)` (function): Parse the first YAML document in a stream and produce the corresponding representation tree.
- `compose_all(stream, Loader=<class 'yaml.loader.Loader'>)` (function): Parse all YAML documents in a stream and produce corresponding representation trees.
- `composer` (module)
- `constructor` (module)
- `cyaml` (module)
- `dump(data, stream=None, Dumper=<class 'yaml.dumper.Dumper'>, **kwds)` (function): Serialize a Python object into a YAML stream. If stream is None, return the produced string instead.
- `dump_all(documents, stream=None, Dumper=<class 'yaml.dumper.Dumper'>, default_style=None, default_flow_style=False, canonical=None, indent=None, width=None, allow_unicode=None, line_break=None, encoding=None, explicit_start=None, explicit_end=None, version=None, tags=None, sort_keys=True)` (function): Serialize a sequence of Python objects into a YAML stream. If stream is None, return the produced string instead.
- `dumper` (module)
- `emit(events, stream=None, Dumper=<class 'yaml.dumper.Dumper'>, canonical=None, indent=None, width=None, allow_unicode=None, line_break=None)` (function): Emit YAML parsing events into a stream. If stream is None, return the produced string instead.
- `emitter` (module)
- `error` (module)
- `events` (module)
- `full_load(stream)` (function): Parse the first YAML document in a stream and produce the corresponding Python object.
- `full_load_all(stream)` (function): Parse all YAML documents in a stream and produce corresponding Python objects.
- `load(stream, Loader)` (function): Parse the first YAML document in a stream and produce the corresponding Python object.
- `load_all(stream, Loader)` (function): Parse all YAML documents in a stream and produce corresponding Python objects.
- `loader` (module)
- `nodes` (module)
- `parse(stream, Loader=<class 'yaml.loader.Loader'>)` (function): Parse a YAML stream and produce parsing events.
- `parser` (module)
- `reader` (module)
- `representer` (module)
- `resolver` (module)
- `safe_dump(data, stream=None, **kwds)` (function): Serialize a Python object into a YAML stream. Produce only basic YAML tags. If stream is None, return the produced string instead.
- `safe_dump_all(documents, stream=None, **kwds)` (function): Serialize a sequence of Python objects into a YAML stream. Produce only basic YAML tags. If stream is None, return the produced string instead.
- `safe_load(stream)` (function): Parse the first YAML document in a stream and produce the corresponding Python object.
- `safe_load_all(stream)` (function): Parse all YAML documents in a stream and produce corresponding Python objects.
- `scan(stream, Loader=<class 'yaml.loader.Loader'>)` (function): Scan a YAML stream and produce scanning tokens.
- `scanner` (module)
- `serialize(node, stream=None, Dumper=<class 'yaml.dumper.Dumper'>, **kwds)` (function): Serialize a representation tree into a YAML stream. If stream is None, return the produced string instead.
- `serialize_all(nodes, stream=None, Dumper=<class 'yaml.dumper.Dumper'>, canonical=None, indent=None, width=None, allow_unicode=None, line_break=None, encoding=None, explicit_start=None, explicit_end=None, version=None, tags=None)` (function): Serialize a sequence of representation trees into a YAML stream. If stream is None, return the produced string instead.
- `serializer` (module)
- `tokens` (module)
- `unsafe_load(stream)` (function): Parse the first YAML document in a stream and produce the corresponding Python object.
- `unsafe_load_all(stream)` (function): Parse all YAML documents in a stream and produce corresponding Python objects.
- `warnings(settings=None)` (function)

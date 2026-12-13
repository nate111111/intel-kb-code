# pyshacl 0.40.2: API reference for intelkb

- Package: `pyshacl` version **0.40.2** (installed in the build venv; the bundle locks the same version)
- Import as: `pyshacl`
- Licence: Apache Software License
- Summary: Python SHACL Validator
- Homepage: https://github.com/RDFLib/pySHACL
- changelog: https://github.com/RDFLib/pySHACL/blob/master/CHANGELOG.md
- download: https://github.com/RDFLib/pySHACL/releases
- issues: https://github.com/RDFLib/pySHACL/issues
- source: https://github.com/RDFLib/pySHACL

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/pyshacl/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `pyshacl.validate` | intelkb/export.py:59 |

## Names intelkb uses

### `pyshacl.validate` (function)

Defined as `pyshacl.entrypoints.validate` in `pyshacl/entrypoints.py:33`.

Signature: `validate(data_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, collections.abc.Sequence[Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes]]], *args, shacl_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, ont_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, advanced: Optional[bool] = False, inference: Optional[str] = None, inplace: Optional[bool] = False, abort_on_first: Optional[bool] = False, allow_infos: Optional[bool] = False, allow_warnings: Optional[bool] = False, max_validation_depth: Optional[int] = None, sparql_mode: Optional[bool] = False, focus_nodes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, use_shapes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, multi_data_graphs_mode: Optional[str] = None, **kwargs)`

```text
:param data_graph: rdflib.Graph, file path, web URL, or a array-like sequence of those to validate
:type data_graph: rdflib.Graph | str | bytes | Sequence
:param args:
:type args: list
:param shacl_graph: rdflib.Graph or file path or web url of the SHACL Shapes graph to use to
validate the data graph
:type shacl_graph: rdflib.Graph | str | bytes
:param ont_graph: rdflib.Graph or file path or web url of an extra ontology document to mix into the data graph
:type ont_graph: rdflib.Graph | str | bytes
:param advanced: Enable advanced SHACL features, default=False
:type advanced: bool | None
:param inference: One of "rdfs", "owlrl", "both", "none", or None
:type inference: str | None
:param inplace: If this is enabled, do not clone the datagraph, manipulate it in-place
:type inplace: bool
:param abort_on_first: Stop evaluating constraints after first violation is found
:type abort_on_first: bool | None
:param allow_infos: Shapes marked with severity of sh:Info will not cause result to be invalid.
:type allow_infos: bool | None
:param allow_warnings: Shapes marked with severity of sh:Warning or sh:Info will not cause result to be invalid.
:type allow_warnings: bool | None
:param max_validation_depth: The maximum number of SHACL shapes "deep" that the validator can go before reaching an "endpoint" constraint.
:type max_validation_depth: int | None
:param sparql_mode: Treat the DataGraph as a SPARQL endpoint, validate the graph at the SPARQL endpoint.
:type sparql_mode: bool | None
:param focus_nodes: A list of IRIs to validate only those nodes.
:type focus_nodes: list | None
:param use_shapes: A list of IRIs to use only those shapes from the SHACL ShapesGraph.
:type use_shapes: list | None
:param multi_data_graphs_mode: "combine" or "validate_each" for multiple data graphs
:type multi_data_graphs_mode: str | None
:param kwargs:
:return:
```


## Modules intelkb imports from: public names

### `pyshacl`

- `RuleExpandRunner` (class)
- `Shape` (class)
- `ShapesGraph` (class)
- `Validator` (class)
- `shacl_rules(data_graph: Union[rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes], *args, shacl_graph: Union[rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, ont_graph: Union[rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, inference: Optional[str] = None, inplace: Optional[bool] = False, focus_nodes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, use_shapes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, **kwargs) -> Union[str, rdflib.graph.Dataset, rdflib.graph.Graph]` (function): :param data_graph: rdflib.Graph or file path or web url of the data to validate :type data_graph: rdflib.Graph | str | bytes :param args: :type args: list :param shacl_graph: rdflib.Graph or file path
- `validate(data_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, collections.abc.Sequence[Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes]]], *args, shacl_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, ont_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, advanced: Optional[bool] = False, inference: Optional[str] = None, inplace: Optional[bool] = False, abort_on_first: Optional[bool] = False, allow_infos: Optional[bool] = False, allow_warnings: Optional[bool] = False, max_validation_depth: Optional[int] = None, sparql_mode: Optional[bool] = False, focus_nodes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, use_shapes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, multi_data_graphs_mode: Optional[str] = None, **kwargs)` (function): :param data_graph: rdflib.Graph, file path, web URL, or a array-like sequence of those to validate :type data_graph: rdflib.Graph | str | bytes | Sequence :param args: :type args: list :param shacl_gr
- `validate_each(data_graphs: collections.abc.Sequence[typing.Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes]], *args, shacl_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, ont_graph: Union[pyshacl.graph_abstraction.DataGraph, rdflib.graph.Dataset, rdflib.graph.Graph, io.BufferedIOBase, io.TextIOBase, str, bytes, NoneType] = None, advanced: Optional[bool] = False, inference: Optional[str] = None, inplace: Optional[bool] = False, abort_on_first: Optional[bool] = False, allow_infos: Optional[bool] = False, allow_warnings: Optional[bool] = False, max_validation_depth: Optional[int] = None, sparql_mode: Optional[bool] = False, focus_nodes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, use_shapes: Optional[List[Union[rdflib.term.URIRef, str]]] = None, **kwargs) -> Dict[int, Tuple[bool, Union[rdflib.graph.Dataset, rdflib.graph.Graph, bytes, pyshacl.errors.ValidationFailure], str]]` (function): :param data_graphs: Sequence of data graphs or sources to validate independently :type data_graphs: Sequence :param multi_data_graphs_mode: Optional mode hint for compatibility with validate() :type m

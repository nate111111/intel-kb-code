# rdflib 7.6.0: API reference for intelkb

- Package: `rdflib` version **7.6.0** (installed in the build venv; the bundle locks the same version)
- Import as: `rdflib`
- Licence: BSD-3-Clause
- Summary: RDFLib is a Python library for working with RDF, a simple yet powerful language for representing information.
- Documentation: https://rdflib.readthedocs.org/
- Homepage: https://github.com/RDFLib/rdflib
- Repository: https://github.com/RDFLib/rdflib

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/rdflib/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `rdflib.Graph` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.Literal` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.Namespace` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.OWL` | intelkb/ontology.py:19 |
| `rdflib.OWL.AnnotationProperty` | intelkb/ontology.py:251 |
| `rdflib.OWL.Class` | intelkb/ontology.py:166, intelkb/ontology.py:250, intelkb/ontology.py:268 |
| `rdflib.OWL.DatatypeProperty` | intelkb/ontology.py:173, intelkb/ontology.py:251 |
| `rdflib.OWL.FunctionalProperty` | intelkb/ontology.py:176 |
| `rdflib.OWL.ObjectProperty` | intelkb/ontology.py:173, intelkb/ontology.py:250 |
| `rdflib.OWL.Ontology` | intelkb/ontology.py:190, intelkb/ontology.py:261 |
| `rdflib.OWL.deprecated` | intelkb/ontology.py:183, intelkb/ontology.py:184, intelkb/ontology.py:276 |
| `rdflib.OWL.inverseOf` | intelkb/ontology.py:182 |
| `rdflib.OWL.versionIRI` | intelkb/ontology.py:192 |
| `rdflib.OWL.versionInfo` | intelkb/ontology.py:191, intelkb/ontology.py:263 |
| `rdflib.RDF` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.RDF.Statement` | intelkb/export.py:36 |
| `rdflib.RDF.object` | intelkb/export.py:37 |
| `rdflib.RDF.predicate` | intelkb/export.py:37 |
| `rdflib.RDF.subject` | intelkb/export.py:37 |
| `rdflib.RDF.type` | intelkb/export.py:25, intelkb/export.py:36, intelkb/ontology.py:166, intelkb/ontology.py:174, intelkb/ontology.py:176, intelkb/ontology.py:190, intelkb/ontology.py:261, intelkb/ontology.py:265, intelkb/ontology.py:268 |
| `rdflib.RDFS` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.RDFS.Class` | intelkb/ontology.py:250 |
| `rdflib.RDFS.comment` | intelkb/ontology.py:170, intelkb/ontology.py:179, intelkb/ontology.py:275 |
| `rdflib.RDFS.domain` | intelkb/ontology.py:177 |
| `rdflib.RDFS.label` | intelkb/export.py:26, intelkb/ontology.py:156, intelkb/ontology.py:273 |
| `rdflib.RDFS.range` | intelkb/ontology.py:178 |
| `rdflib.RDFS.subClassOf` | intelkb/ontology.py:171 |
| `rdflib.RDFS.subPropertyOf` | intelkb/ontology.py:180 |
| `rdflib.URIRef` | intelkb/export.py:9, intelkb/ontology.py:19 |
| `rdflib.namespace.DCTERMS` | intelkb/ontology.py:20 |
| `rdflib.namespace.DCTERMS.isReplacedBy` | intelkb/ontology.py:185 |
| `rdflib.namespace.SKOS` | intelkb/ontology.py:20 |
| `rdflib.namespace.SKOS.Concept` | intelkb/ontology.py:252 |
| `rdflib.namespace.SKOS.ConceptScheme` | intelkb/ontology.py:252 |
| `rdflib.namespace.SKOS.altLabel` | intelkb/ontology.py:156 |
| `rdflib.namespace.SKOS.hiddenLabel` | intelkb/ontology.py:156 |
| `rdflib.namespace.SKOS.prefLabel` | intelkb/ontology.py:156, intelkb/ontology.py:274 |

## Names intelkb uses

### `rdflib.Graph` (class)

Defined as `rdflib.graph.Graph` in `rdflib/graph.py:439`.

Signature: `Graph(store: 'Union[Store, str]' = 'default', identifier: 'Optional[Union[_ContextIdentifierType, str]]' = None, namespace_manager: 'Optional[NamespaceManager]' = None, base: 'Optional[str]' = None, bind_namespaces: '_NamespaceSetString' = 'rdflib')`

```text
An RDF Graph: a Python object containing nodes and relations between them as
RDF 'triples'.

This is the central RDFLib object class and Graph objects are almost always present
in all uses of RDFLib.

Example:
    The basic use is to create a Graph and iterate through or query its content:

    '''python
    >>> from rdflib import Graph, URIRef
    >>> g = Graph()
    >>> g.add((
    ...     URIRef("http://example.com/s1"),   # subject
    ...     URIRef("http://example.com/p1"),   # predicate
    ...     URIRef("http://example.com/o1"),   # object
    ... )) # doctest: +ELLIPSIS
    <Graph identifier=... (<class 'rdflib.graph.Graph'>)>

    >>> g.add((
    ...     URIRef("http://example.com/s2"),   # subject
    ...     URIRef("http://example.com/p2"),   # predicate
    ...     URIRef("http://example.com/o2"),   # object
    ... )) # doctest: +ELLIPSIS
    <Graph identifier=... (<class 'rdflib.graph.Graph'>)>

    >>> for triple in sorted(g):  # simple looping
    ...     print(triple)
    (rdflib.term.URIRef('http://example.com/s1'), rdflib.term.URIRef('http://example.com/p1'), rdflib.term.URIRef('http://example.com/o1'))
    (rdflib.term.URIRef('http://example.com/s2'), rdflib.term.URIRef('http://example.com/p2'), rdflib.term.URIRef('http://example.com/o2'))

    >>> # get the object of the triple with subject s1 and predicate p1
    >>> o = g.value(
    ...     subject=URIRef("http://example.com/s1"),
    ...     predicate=URIRef("http://example.com/p1")
    ... )

    '''


Args:
    store: The constructor accepts one argument, the "store" that will be used to store the
        graph data with the default being the [`Memory`][rdflib.plugins.stores.memory.Memory]
        (in memory) Store. Other Stores that persist content to disk using various file
        databases or Stores that use remote servers (SPARQL systems) are supported.
        All [builtin storetypes][rdflib.plugins.stores] can be accessed via
        their registered names.
        Other Stores not shipped with RDFLib can be added as plugins, such as
        [HDT](https://github.com/rdflib/rdflib-hdt/).
        Registration of external plugins
        is described in [`rdflib.plugin`][rdflib.plugin].

        Stores can be context-aware or unaware. Unaware stores take up
        (some) less space but cannot support features that require
        context, such as true merging/demerging of sub-graphs and
        provenance.

        Even if used with a context-aware store, Graph will only expose the quads which
        belong to the default graph. To access the rest of the data the
        `Dataset` class can be used instead.

        The Graph constructor can take an identifier which identifies the Graph
        by name. If none is given, the graph is assigned a BNode for its
        identifier.

        For more on Named Graphs, see the RDFLib `Dataset` class and the TriG Specification,
        <https://www.w3.org/TR/trig/>.
    identifier: identifier of the graph itself
    namespace_manager: Used namespace manager.
        Create with bind_namespaces if `None`.
    base: Base used for [URIs][rdflib.term.URIRef]
    bind_namespaces: Used bind_namespaces for namespace_manager
        Is only used, when no namespace_manager is provided.
```

Public members:


#### `Graph.__init__(self, store: 'Union[Store, str]' = 'default', identifier: 'Optional[Union[_ContextIdentifierType, str]]' = None, namespace_manager: 'Optional[NamespaceManager]' = None, base: 'Optional[str]' = None, bind_namespaces: '_NamespaceSetString' = 'rdflib')` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Graph.absolutize(self, uri: 'str', defrag: 'int' = 1) -> 'URIRef'`

```text
Turn uri into an absolute URI if it's not one already
```

#### `Graph.add(self: '_GraphT', triple: '_TripleType') -> '_GraphT'` (name used in intelkb)

```text
Add a triple with self as context.

Args:
    triple: The triple to add to the graph.

Returns:
    The graph instance.
```

#### `Graph.addN(self: '_GraphT', quads: 'Iterable[_QuadType]') -> '_GraphT'`

```text
Add a sequence of triple with context
```

#### `Graph.all_nodes(self) -> 'Set[Node]'`


#### `Graph.bind(self, prefix: 'Optional[str]', namespace: 'Any', override: 'bool' = True, replace: 'bool' = False) -> 'None'` (name used in intelkb)

```text
Bind prefix to namespace

If override is True will bind namespace to given prefix even
if namespace was already bound to a different prefix.

if replace, replace any existing prefix with the new namespace

Args:
    prefix: The prefix to bind
    namespace: The namespace to bind the prefix to
    override: If True, override any existing prefix binding
    replace: If True, replace any existing namespace binding

Example:
    '''python
    graph.bind("foaf", "http://xmlns.com/foaf/0.1/")
    '''
```

#### `Graph.cbd(self, resource: '_SubjectType', *, target_graph: 'Graph | None' = None, include_reifications: 'bool' = True) -> 'Graph'`

```text
Retrieves the Concise Bounded Description of a Resource from a Graph.

Args:
    resource: A URIRef object, the Resource to query for.
    target_graph: Optionally, a graph to add the CBD to; otherwise,
        a new graph is created for the CBD.
    include_reifications: If False, skip Rule 3 to exclude reified statements (default: True)

Returns:
    A Graph, subgraph of self if no graph was provided otherwise the provided graph.

Note:
    Concise Bounded Description (CBD) is defined as:

    Given a particular node (the starting node) in a particular RDF graph (the source graph),
    a subgraph of that particular graph, taken to comprise a concise bounded description of
    the resource denoted by the starting node, can be identified as follows:

    1. Include in the subgraph all statements in the source graph where the subject of the
        statement is the starting node;

    2. Recursively, for all statements identified in the subgraph thus far having a blank
        node object, include in the subgraph all statements in the source graph where the
        subject of the statement is the blank node in question and which are not already
        included in the subgraph.

    3. Recursively, for all statements included in the subgraph thus far, for all
        reifications of each statement in the source graph, include the concise bounded
        description beginning from the rdf:Statement node of each reification.

    This results in a subgraph where the object nodes
... (docstring cut; full text in the package source or upstream/)
```

#### `Graph.close(self, commit_pending_transaction: 'bool' = False) -> 'None'` (name used in intelkb)

```text
Close the graph store

Might be necessary for stores that require closing a connection to a
database or releasing some resource.
```

#### `Graph.collection(self, identifier: '_SubjectType') -> 'Collection'`

```text
Create a new `Collection` instance.

Args:
    identifier: A URIRef or BNode instance.

Returns:
    A new Collection instance.

Example:
    '''python
    >>> graph = Graph()
    >>> uri = URIRef("http://example.org/resource")
    >>> collection = graph.collection(uri)
    >>> assert isinstance(collection, Collection)
    >>> assert collection.uri is uri
    >>> assert collection.graph is graph
    >>> collection += [ Literal(1), Literal(2) ]

    '''
```

#### `Graph.commit(self: '_GraphT') -> '_GraphT'`

```text
Commits active transactions
```

#### `Graph.compute_qname(self, uri: 'str', generate: 'bool' = True) -> 'Tuple[str, URIRef, str]'`


#### `Graph.connected(self) -> 'bool'`

```text
Check if the Graph is connected.

The Graph is considered undirectional.

Returns:
    True if all nodes have been visited and there are no unvisited nodes left,
    False otherwise.

Note:
    Performs a search on the Graph, starting from a random node. Then
    iteratively goes depth-first through the triplets where the node is
    subject and object.
```

#### `Graph.de_skolemize(self, new_graph: 'Optional[Graph]' = None, uriref: 'Optional[URIRef]' = None) -> 'Graph'`


#### `Graph.destroy(self: '_GraphT', configuration: 'str') -> '_GraphT'`

```text
Destroy the store identified by `configuration` if supported
```
- `identifier` property

#### `Graph.isomorphic(self, other: 'Graph') -> 'bool'`

```text
Check if this graph is isomorphic to another graph.

Performs a basic check if these graphs are the same.
If no BNodes are involved, this is accurate.

Args:
    other: The graph to compare with.

Returns:
    True if the graphs are isomorphic, False otherwise.

Note:
    This is only an approximation. See rdflib.compare for a correct
    implementation of isomorphism checks.
```

#### `Graph.items(self, list: 'Node') -> 'Generator[Node, None, None]'` (name used in intelkb)

```text
Generator over all items in the resource specified by list

Args:
    list: An RDF collection.
```

#### `Graph.n3(self, namespace_manager: 'Optional[NamespaceManager]' = None) -> 'str'`

```text
Return an n3 identifier for the Graph
```
- `namespace_manager` property (name used in intelkb): this graph's namespace-manager

#### `Graph.namespaces(self) -> 'Generator[Tuple[str, URIRef], None, None]'`

```text
Generator over all the prefix, namespace tuples

Returns:
    Generator yielding prefix, namespace tuples
```

#### `Graph.objects(self, subject: 'Optional[Union[_SubjectType, List[_SubjectType]]]' = None, predicate: 'Union[None, Path, _PredicateType]' = None, unique: 'bool' = False) -> 'Generator[_ObjectType, None, None]'` (name used in intelkb)

```text
A generator of (optionally unique) objects with the given
subject(s) and predicate

Args:
    subject: A specific subject or a list of subjects to match or None to match any subject.
    predicate: A specific predicate to match or None to match any predicate.
    unique: If True, only yield unique objects.

Yields:
    Objects matching the given subject and predicate.
```

#### `Graph.open(self, configuration: 'Union[str, tuple[str, str]]', create: 'bool' = False) -> 'Optional[int]'` (name used in intelkb)

```text
Open the graph store

Might be necessary for stores that require opening a connection to a
database or acquiring some resource.
```

#### `Graph.parse(self, source: 'Optional[Union[IO[bytes], TextIO, InputSource, str, bytes, pathlib.PurePath]]' = None, publicID: 'Optional[str]' = None, format: 'Optional[str]' = None, location: 'Optional[str]' = None, file: 'Optional[Union[BinaryIO, TextIO]]' = None, data: 'Optional[Union[str, bytes]]' = None, **args: 'Any') -> 'Graph'` (name used in intelkb)

```text
Parse an RDF source adding the resulting triples to the Graph.

The source is specified using one of source, location, file or data.

Args:
    source: An `xml.sax.xmlreader.InputSource`, file-like object,
        `pathlib.Path` like object, or string. In the case of a string the string
        is the location of the source.
    publicID: The logical URI to use as the document base. If None
        specified the document location is used (at least in the case where
        there is a document location). This is used as the base URI when
        resolving relative URIs in the source document, as defined in `IETF
        RFC 3986 <https://datatracker.ietf.org/doc/html/rfc3986#section-5.1.4>`_,
        given the source document does not define a base URI.
    format: Used if format can not be determined from source, e.g.
        file extension or Media Type. Format support is managed
        with [plugins][rdflib.plugin].
        Available formats are e.g. "turle", "xml", "n3", "nt" and "trix"
        or see [parser module][rdflib.plugins.parsers].
    location: A string indicating the relative or absolute URL of the
        source. `Graph`'s absolutize method is used if a relative location
        is specified.
    file: A file-like object.
    data: A string containing the data to be parsed.
    args: Additional arguments to pass to the parser.

Returns:
    self, i.e. the Graph instance.

Example:
    '''python
    >>> my_data = '''
    ... <rdf:RDF
    ...   xmlns:rdf="http:
... (docstring cut; full text in the package source or upstream/)
```

#### `Graph.predicate_objects(self, subject: 'Optional[_SubjectType]' = None, unique: 'bool' = False) -> 'Generator[Tuple[_PredicateType, _ObjectType], None, None]'`

```text
A generator of (optionally unique) (predicate, object) tuples
for the given subject
```

#### `Graph.predicates(self, subject: 'Optional[_SubjectType]' = None, object: 'Optional[_ObjectType]' = None, unique: 'bool' = False) -> 'Generator[_PredicateType, None, None]'`

```text
Generate predicates with the given subject and object.

Args:
    subject: A specific subject to match or None to match any subject.
    object: A specific object to match or None to match any object.
    unique: If True, only yield unique predicates.

Yields:
    Predicates matching the given subject and object.
```

#### `Graph.print(self, format: 'str' = 'turtle', encoding: 'str' = 'utf-8', out: 'Optional[TextIO]' = None) -> 'None'`


#### `Graph.qname(self, uri: 'str') -> 'str'`


#### `Graph.query(self, query_object: 'Union[str, Query]', processor: 'Union[str, query.Processor]' = 'sparql', result: 'Union[str, Type[query.Result]]' = 'sparql', initNs: 'Optional[Mapping[str, Any]]' = None, initBindings: 'Optional[Mapping[str, Identifier]]' = None, use_store_provided: 'bool' = True, **kwargs: 'Any') -> 'query.Result'` (name used in intelkb)

```text
Query this graph.

Args:
    query_object: The query string or object to execute.
    processor: The query processor to use. Default is "sparql".
    result: The result format to use. Default is "sparql".
    initNs: Initial namespaces to use for resolving prefixes in the query.
        If none are given, the namespaces from the graph's namespace manager are used.
    initBindings: Initial variable bindings to use. A type of 'prepared queries'
        can be realized by providing these bindings.
    use_store_provided: Whether to use the store's query method if available.
    kwargs: Additional arguments to pass to the query processor.

Returns:
    A [`rdflib.query.Result`][`rdflib.query.Result`] instance.

!!! warning "Caution"
    This method can access indirectly requested network endpoints, for
    example, query processing will attempt to access network endpoints
    specified in `SERVICE` directives.

    When processing untrusted or potentially malicious queries, measures
    should be taken to restrict network and file access.

    For information on available security measures, see the RDFLib
    [Security Considerations](../security_considerations.md)
    documentation.
```

#### `Graph.remove(self: '_GraphT', triple: '_TriplePatternType') -> '_GraphT'` (name used in intelkb)

```text
Remove a triple from the graph

If the triple does not provide a context attribute, removes the triple
from all contexts.
```

#### `Graph.resource(self, identifier: 'Union[Node, str]') -> 'Resource'`

```text
Create a new ``Resource`` instance.

Args:
    identifier: A URIRef or BNode instance.

Returns:
    A new Resource instance.

Example:
    '''python
    >>> graph = Graph()
    >>> uri = URIRef("http://example.org/resource")
    >>> resource = graph.resource(uri)
    >>> assert isinstance(resource, Resource)
    >>> assert resource.identifier is uri
    >>> assert resource.graph is graph

    '''
```

#### `Graph.rollback(self: '_GraphT') -> '_GraphT'` (name used in intelkb)

```text
Rollback active transactions
```

#### `Graph.serialize(self: '_GraphT', destination: 'Optional[Union[str, pathlib.PurePath, IO[bytes]]]' = None, format: 'str' = 'turtle', base: 'Optional[str]' = None, encoding: 'Optional[str]' = None, **args: 'Any') -> 'Union[bytes, str, _GraphT]'` (name used in intelkb)

```text
Serialize the graph.

Args:
    destination: The destination to serialize the graph to. This can be a path as a
        string or pathlib.PurePath object, or it can be an IO[bytes] like object.
        If this parameter is not supplied the serialized graph will be returned.
    format: The format that the output should be written in. This value
        references a Serializer plugin.
        Format support is managed with [plugins][rdflib.plugin].
        Defaults to "turtle" and some other formats are builtin,
        like "xml" and "trix".
        See also [serialize module][rdflib.plugins.parsers].
    base: The base IRI for formats that support it. For the turtle format this
        will be used as the @base directive.
    encoding: Encoding of output.
    args: Additional arguments to pass to the Serializer that will be used.

Returns:
    The serialized graph if `destination` is None. The serialized graph is returned
    as str if no encoding is specified, and as bytes if an encoding is specified.

    self (i.e. the Graph instance) if `destination` is not None.
```

#### `Graph.set(self: '_GraphT', triple: 'Tuple[_SubjectType, _PredicateType, _ObjectType]') -> '_GraphT'` (name used in intelkb)

```text
Convenience method to update the value of object

Remove any existing triples for subject and predicate before adding
(subject, predicate, object).
```

#### `Graph.skolemize(self, new_graph: 'Optional[Graph]' = None, bnode: 'Optional[BNode]' = None, authority: 'Optional[str]' = None, basepath: 'Optional[str]' = None) -> 'Graph'`

- `store` property (name used in intelkb)

#### `Graph.subject_objects(self, predicate: 'Union[None, Path, _PredicateType]' = None, unique: 'bool' = False) -> 'Generator[Tuple[_SubjectType, _ObjectType], None, None]'` (name used in intelkb)

```text
A generator of (optionally unique) (subject, object) tuples
for the given predicate
```

#### `Graph.subject_predicates(self, object: 'Optional[_ObjectType]' = None, unique: 'bool' = False) -> 'Generator[Tuple[_SubjectType, _PredicateType], None, None]'`

```text
A generator of (optionally unique) (subject, predicate) tuples
for the given object
```

#### `Graph.subjects(self, predicate: 'Union[None, Path, _PredicateType]' = None, object: 'Optional[Union[_ObjectType, List[_ObjectType]]]' = None, unique: 'bool' = False) -> 'Generator[_SubjectType, None, None]'` (name used in intelkb)

```text
A generator of (optionally unique) subjects with the given
predicate and object(s)

Args:
    predicate: A specific predicate to match or None to match any predicate.
    object: A specific object or list of objects to match or None to match any object.
    unique: If True, only yield unique subjects.
```

#### `Graph.toPython(self: '_GraphT') -> '_GraphT'`


#### `Graph.transitiveClosure(self, func: 'Callable[[_TCArgT, Graph], Iterable[_TCArgT]]', arg: '_TCArgT', seen: 'Optional[Dict[_TCArgT, int]]' = None)`

```text
Generates transitive closure of a user-defined function against the graph

'''python
from rdflib.collection import Collection
g = Graph()
a = BNode("foo")
b = BNode("bar")
c = BNode("baz")
g.add((a,RDF.first,RDF.type))
g.add((a,RDF.rest,b))
g.add((b,RDF.first,namespace.RDFS.label))
g.add((b,RDF.rest,c))
g.add((c,RDF.first,namespace.RDFS.comment))
g.add((c,RDF.rest,RDF.nil))
def topList(node,g):
   for s in g.subjects(RDF.rest, node):
      yield s
def reverseList(node,g):
   for f in g.objects(node, RDF.first):
      print(f)
   for s in g.subjects(RDF.rest, node):
      yield s

[rt for rt in g.transitiveClosure(
    topList,RDF.nil)]
# [rdflib.term.BNode('baz'),
#  rdflib.term.BNode('bar'),
#  rdflib.term.BNode('foo')]

[rt for rt in g.transitiveClosure(
    reverseList,RDF.nil)]
# http://www.w3.org/2000/01/rdf-schema#comment
# http://www.w3.org/2000/01/rdf-schema#label
# http://www.w3.org/1999/02/22-rdf-syntax-ns#type
# [rdflib.term.BNode('baz'),
#  rdflib.term.BNode('bar'),
#  rdflib.term.BNode('foo')]
'''

Args:
    func: A function that generates a sequence of nodes
    arg: The starting node
    seen: A dict of visited nodes
```

#### `Graph.transitive_objects(self, subject: 'Optional[_SubjectType]', predicate: 'Optional[_PredicateType]', remember: 'Optional[Dict[Optional[_SubjectType], int]]' = None) -> 'Generator[Optional[_SubjectType], None, None]'`

```text
Transitively generate objects for the ``predicate`` relationship

Generated objects belong to the depth first transitive closure of the
`predicate` relationship starting at `subject`.

Args:
    subject: The subject to start the transitive closure from
    predicate: The predicate to follow
    remember: A dict of visited nodes
```

#### `Graph.transitive_subjects(self, predicate: 'Optional[_PredicateType]', object: 'Optional[_ObjectType]', remember: 'Optional[Dict[Optional[_ObjectType], int]]' = None) -> 'Generator[Optional[_ObjectType], None, None]'`

```text
Transitively generate subjects for the ``predicate`` relationship

Generated subjects belong to the depth first transitive closure of the
`predicate` relationship starting at `object`.

Args:
    predicate: The predicate to follow
    object: The object to start the transitive closure from
    remember: A dict of visited nodes
```

#### `Graph.triples(self, triple: '_TripleSelectorType') -> 'Generator[_TripleOrTriplePathType, None, None]'`

```text
Generator over the triple store.

Returns triples that match the given triple pattern. If the triple pattern
does not provide a context, all contexts will be searched.

Args:
    triple: A triple pattern where each component can be a specific value or None
        as a wildcard. The predicate can also be a path expression.

Yields:
    Triples matching the given pattern.
```

#### `Graph.triples_choices(self, triple: '_TripleChoiceType', context: 'Optional[_ContextType]' = None) -> 'Generator[_TripleType, None, None]'`


#### `Graph.update(self, update_object: 'Union[Update, str]', processor: 'Union[str, rdflib.query.UpdateProcessor]' = 'sparql', initNs: 'Optional[Mapping[str, Any]]' = None, initBindings: 'Optional[Mapping[str, Identifier]]' = None, use_store_provided: 'bool' = True, **kwargs: 'Any') -> 'None'` (name used in intelkb)

```text
Update this graph with the given update query.

Args:
    update_object: The update query string or object to execute.
    processor: The update processor to use. Default is "sparql".
    initNs: Initial namespaces to use for resolving prefixes in the query.
        If none are given, the namespaces from the graph's namespace manager are used.
    initBindings: Initial variable bindings to use.
    use_store_provided: Whether to use the store's update method if available.
    kwargs: Additional arguments to pass to the update processor.

!!! warning "Caution"
    This method can access indirectly requested network endpoints, for
    example, query processing will attempt to access network endpoints
    specified in `SERVICE` directives.

    When processing untrusted or potentially malicious queries, measures
    should be taken to restrict network and file access.

    For information on available security measures, see the RDFLib
    Security Considerations documentation.
```

#### `Graph.value(self, subject: 'Optional[_SubjectType]' = None, predicate: 'Optional[_PredicateType]' = rdflib.term.URIRef('http://www.w3.org/1999/02/22-rdf-syntax-ns#value'), object: 'Optional[_ObjectType]' = None, default: 'Optional[Node]' = None, any: 'bool' = True) -> 'Optional[Node]'` (name used in intelkb)

```text
Get a value for a pair of two criteria

Exactly one of subject, predicate, object must be None. Useful if one
knows that there may only be one value.

It is one of those situations that occur a lot, hence this
'macro' like utility

Args:
    subject: Subject of the triple pattern, exactly one of subject, predicate, object must be None
    predicate: Predicate of the triple pattern, exactly one of subject, predicate, object must be None
    object: Object of the triple pattern, exactly one of subject, predicate, object must be None
    default: Value to be returned if no values found
    any: If True, return any value in the case there is more than one, else, raise UniquenessError
```

### `rdflib.Literal` (class)

Defined as `rdflib.term.Literal` in `rdflib/term.py:525`.

Signature: `Literal(lexical_or_value: 'Any', lang: 'Optional[str]' = None, datatype: 'Optional[str]' = None, normalize: 'Optional[bool]' = None)`

```text
RDF 1.1's Literals Section: http://www.w3.org/TR/rdf-concepts/#section-Graph-Literal

Literals are used for values such as strings, numbers, and dates.

A literal in an RDF graph consists of two or three elements:

* a lexical form, being a Unicode string, which SHOULD be in Normal Form C
* a datatype IRI, being an IRI identifying a datatype that determines how the lexical form maps to a literal value, and
* if and only if the datatype IRI is `http://www.w3.org/1999/02/22-rdf-syntax-ns#langString`, a non-empty language tag. The language tag MUST be well-formed according to section 2.2.9 of `Tags for identifying languages <http://tools.ietf.org/html/bcp47>`_.

A literal is a language-tagged string if the third element is present. Lexical representations of language tags MAY be converted to lower case. The value space of language tags is always in lower case.

---

For valid XSD datatypes, the lexical form is optionally normalized
at construction time. Default behaviour is set by `rdflib.NORMALIZE_LITERALS`
and can be overridden by the normalize parameter to `__new__`

Equality and hashing of Literals are done based on the lexical form, i.e.:

'''python
>>> from rdflib.namespace import XSD
>>> Literal('01') != Literal('1')  # clear - strings differ
True

'''

but with data-type they get normalized:

'''python
>>> Literal('01', datatype=XSD.integer) != Literal('1', datatype=XSD.integer)
False

'''

unless disabled:

'''python
>>> Literal('01', datatype=XSD.integer, normalize=False) != Literal('1', datatype=XSD.integer)
True

'''

Value based comparison is possible:

'''python
>>> Literal('01', datatype=XSD.integer).eq(Literal('1', datatype=XSD.float))
True

'''

The eq method also provides limited support for basic python types:

'''python
>>> Literal(1).eq(1) # fine - int compatible with xsd:integer
True
>>> Literal('a').eq('b') # fine - str compatible with plain-lit
False
>>> Literal('a', datatype=XSD.string).eq('a') # fine - str compatible with xsd:string
True
>>> Literal('a').eq(1) # not fine, int incompatible with plain-lit
NotImplemented

'''

Greater-than/less-than ordering comparisons are also done in value
space, when compatible datatypes are used.  Incompatible datatypes
are ordered by DT, or by lang-tag.  For other nodes the ordering
is None < BNode < URIRef < Literal

Any comparison with non-rdflib Node are "NotImplemented"
In PY3 this is an error.

'''python
>>> from rdflib import Literal, XSD
>>> lit2006 = Literal('2006-01-01',datatype=XSD.date)
>>> lit2006.toPython()
datetime.date(2006, 1, 1)
>>> lit2006 < Literal('2007-01-01',datatype=XSD.date)
True
>>> Literal(datetime.utcnow()).datatype
rdflib.term.URIRef('http://www.w3.org/2001/XMLSchema#dateTime')
>>> Literal(1) > Literal(2) # by value
False
>>> Literal(1) > Literal(2.0) # by value
False
>>> Literal('1') > Literal(1) # by DT
True
>>> Literal('1') < Literal('1') # by lexical form
False
>>> Literal('a', lang='en') > Literal('a', lang='fr') # by lang-tag
False
>>> Literal(1) > URIRef('foo') # by node-type
True

'''

The > < operators will eat this NotImplemented and throw a TypeError (py3k):

'''python
>>> Literal(1).__gt__(2.0)
NotImplemented

'''
```

Public members:


#### `Literal.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Literal.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `Literal.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `Literal.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Literal.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```
- `datatype` property

#### `Literal.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

```text
Encode the string using the codec registered for encoding.

encoding
  The encoding in which to encode the string.
errors
  The error handling scheme to use for encoding errors.
  The default is 'strict' meaning that encoding errors raise a
  UnicodeEncodeError.  Other possible values are 'ignore', 'replace' and
  'xmlcharrefreplace' as well as any other name registered with
  codecs.register_error that can handle UnicodeEncodeErrors.
```

#### `Literal.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `Literal.eq(self, other: 'Any') -> 'bool'`

```text
Compare the value of this literal with something else.

This comparison can be done in two ways:

1. With the value of another literal - comparisons are then done in literal "value space"
    according to the rules of XSD subtype-substitution/type-promotion

2. With a Python object:
   * string objects can be compared with plain-literals or those with datatype xsd:string
   * bool objects with xsd:boolean
   * int, long or float with numeric xsd types
   * date, time, datetime objects with xsd:date, xsd:time, xsd:datetime

Any other operations returns NotImplemented.
```

#### `Literal.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `Literal.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `Literal.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `Literal.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```
- `ill_typed` property: For `recognized datatype IRIs <https://www.w3.org/TR/rdf11-concepts/#dfn-recognized-datatype-iris>`_, this value will be `True` if the literal is ill formed, otherwise it will be `False`. `Literal.val

#### `Literal.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `Literal.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `Literal.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `Literal.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `Literal.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `Literal.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `Literal.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `Literal.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `Literal.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `Literal.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `Literal.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `Literal.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `Literal.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `Literal.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```
- `language` property

#### `Literal.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Literal.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `Literal.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Literal.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

```text
Return a translation table usable for str.translate().

If there is only one argument, it must be a dictionary mapping Unicode
ordinals (integers) or characters to Unicode ordinals, strings or None.
Character keys will be then converted to ordinals.
If there are two arguments, they must be strings of equal length, and
in the resulting dictionary, each character in x will be mapped to the
character at the same position in y. If there is a third argument, it
must be a string, whose characters will be mapped to None in the result.
```

#### `Literal.n3(self, namespace_manager: 'Optional[NamespaceManager]' = None) -> 'str'`

```text
Returns a representation in the N3 format.

'''python
>>> Literal("foo").n3()
'"foo"'

'''

Strings with newlines or triple-quotes:

'''python
>>> Literal("foo\nbar").n3()
'"""foo\nbar"""'
>>> Literal("''\'").n3()
'"\'\'\'"'
>>> Literal('"""').n3()
'"\\"\\"\\""'

'''

Language:

'''python
>>> Literal("hello", lang="en").n3()
'"hello"@en'

'''

Datatypes:

'''python
>>> Literal(1).n3()
'"1"^^<http://www.w3.org/2001/XMLSchema#integer>'
>>> Literal(1.0).n3()
'"1.0"^^<http://www.w3.org/2001/XMLSchema#double>'
>>> Literal(True).n3()
'"true"^^<http://www.w3.org/2001/XMLSchema#boolean>'

'''

Datatype and language isn't allowed (datatype takes precedence):

'''python
>>> Literal(1, lang="en").n3()
'"1"^^<http://www.w3.org/2001/XMLSchema#integer>'

'''

Custom datatype:

'''python
>>> footype = URIRef("http://example.org/ns#foo")
>>> Literal("1", datatype=footype).n3()
'"1"^^<http://example.org/ns#foo>'

'''

Passing a namespace-manager will use it to abbreviate datatype URIs:

'''python
>>> from rdflib import Graph
>>> Literal(1).n3(Graph().namespace_manager)
'"1"^^xsd:integer'

'''
```

#### `Literal.neq(self, other: 'Any') -> 'bool'`

```text
A "semantic"/interpreted not equal function,
by default, same as __ne__
```

#### `Literal.normalize(self) -> 'Literal'` (name used in intelkb)

```text
Returns a new literal with a normalised lexical representation
of this literal

'''python
>>> from rdflib import XSD
>>> Literal("01", datatype=XSD.integer, normalize=False).normalize()
rdflib.term.Literal('1', datatype=rdflib.term.URIRef('http://www.w3.org/2001/XMLSchema#integer'))

'''

Illegal lexical forms for the datatype given are simply passed on

'''python
>>> Literal("a", datatype=XSD.integer, normalize=False)
rdflib.term.Literal('a', datatype=rdflib.term.URIRef('http://www.w3.org/2001/XMLSchema#integer'))

'''
```

#### `Literal.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `Literal.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `Literal.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `Literal.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `Literal.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `Literal.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `Literal.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Literal.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `Literal.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the end of the string and works to the front.
```

#### `Literal.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Literal.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the front of the string and works to the end.

Note, str.split() is mainly useful for data that has been intentionally
delimited.  With natural text that includes punctuation, consider using
the regular expression module.
```

#### `Literal.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `Literal.startswith(self, prefix: 'str', start=Ellipsis, end=Ellipsis) -> 'bool'` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `Literal.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Literal.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `Literal.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `Literal.toPython(self) -> 'Any'`

```text
Returns an appropriate python datatype derived from this RDF Literal
```

#### `Literal.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `Literal.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```
- `value` property (name used in intelkb)

#### `Literal.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `rdflib.Namespace` (class)

Defined as `rdflib.namespace.Namespace` in `rdflib/namespace/__init__.py:144`.

Signature: `Namespace(value: 'Union[str, bytes]') -> 'Namespace'`

```text
Utility class for quickly generating URIRefs with a common prefix.

'''python
>>> from rdflib.namespace import Namespace
>>> n = Namespace("http://example.org/")
>>> n.Person # as attribute
rdflib.term.URIRef('http://example.org/Person')
>>> n['first-name'] # as item - for things that are not valid python identifiers
rdflib.term.URIRef('http://example.org/first-name')
>>> n.Person in n
True
>>> n2 = Namespace("http://example2.org/")
>>> n.Person in n2
False

'''
```

Public members:


#### `Namespace.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Namespace.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `Namespace.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `Namespace.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Namespace.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `Namespace.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

```text
Encode the string using the codec registered for encoding.

encoding
  The encoding in which to encode the string.
errors
  The error handling scheme to use for encoding errors.
  The default is 'strict' meaning that encoding errors raise a
  UnicodeEncodeError.  Other possible values are 'ignore', 'replace' and
  'xmlcharrefreplace' as well as any other name registered with
  codecs.register_error that can handle UnicodeEncodeErrors.
```

#### `Namespace.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `Namespace.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `Namespace.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `Namespace.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `Namespace.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `Namespace.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `Namespace.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `Namespace.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `Namespace.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `Namespace.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `Namespace.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `Namespace.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `Namespace.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `Namespace.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `Namespace.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `Namespace.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `Namespace.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `Namespace.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `Namespace.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `Namespace.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Namespace.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `Namespace.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Namespace.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

```text
Return a translation table usable for str.translate().

If there is only one argument, it must be a dictionary mapping Unicode
ordinals (integers) or characters to Unicode ordinals, strings or None.
Character keys will be then converted to ordinals.
If there are two arguments, they must be strings of equal length, and
in the resulting dictionary, each character in x will be mapped to the
character at the same position in y. If there is a third argument, it
must be a string, whose characters will be mapped to None in the result.
```

#### `Namespace.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `Namespace.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `Namespace.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `Namespace.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `Namespace.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `Namespace.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `Namespace.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `Namespace.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `Namespace.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the end of the string and works to the front.
```

#### `Namespace.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Namespace.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the front of the string and works to the end.

Note, str.split() is mainly useful for data that has been intentionally
delimited.  With natural text that includes punctuation, consider using
the regular expression module.
```

#### `Namespace.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `Namespace.startswith(...)` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `Namespace.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `Namespace.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `Namespace.term(self, name: 'str') -> 'URIRef'`

- `title` property (name used in intelkb): Return a version of the string where each word is titlecased.

#### `Namespace.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `Namespace.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `Namespace.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `rdflib.OWL` (class)

Defined as `rdflib.namespace._OWL.OWL` in `rdflib/namespace/_OWL.py:5`.

Signature: `OWL()`

```text
The OWL 2 Schema vocabulary (OWL 2)

This ontology partially describes the built-in classes and    properties that together form the basis of
the RDF/XML syntax of OWL 2.    The content of this ontology is based on Tables 6.1 and 6.2    in Section 6.4
of the OWL 2 RDF-Based Semantics specification,    available at http://www.w3.org/TR/owl2-rdf-based-
semantics/.    Please note that those tables do not include the different annotations    (labels, comments and
rdfs:isDefinedBy links) used in this file.    Also note that the descriptions provided in this ontology do not
provide a complete and correct formal description of either the syntax    or the semantics of the introduced
terms (please see the OWL 2    recommendations for the complete and normative specifications).    Furthermore,
the information provided by this ontology may be    misleading if not used with care. This ontology SHOULD NOT
be imported    into OWL ontologies. Importing this file into an OWL 2 DL ontology    will cause it to become
an OWL 2 Full ontology and may have other,    unexpected, consequences.

Generated from: http://www.w3.org/2002/07/owl#
Date: 2020-05-26 14:20:03.193795
```

Public members:


### `rdflib.OWL.AnnotationProperty` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.Class` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.DatatypeProperty` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.FunctionalProperty` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.ObjectProperty` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.Ontology` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.deprecated` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.inverseOf` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.versionIRI` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.OWL.versionInfo` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDF` (class)

Defined as `rdflib.namespace._RDF.RDF` in `rdflib/namespace/_RDF.py:5`.

Signature: `RDF()`

```text
The RDF Concepts Vocabulary (RDF)

This is the RDF Schema for the RDF vocabulary terms in the RDF Namespace, defined in RDF 1.1 Concepts.

Generated from: http://www.w3.org/1999/02/22-rdf-syntax-ns#
Date: 2020-05-26 14:20:05.642859

dc:date "2019-12-16"
```

Public members:


### `rdflib.RDF.Statement` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDF.object` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDF.predicate` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDF.subject` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDF.type` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS` (class)

Defined as `rdflib.namespace._RDFS.RDFS` in `rdflib/namespace/_RDFS.py:5`.

Signature: `RDFS()`

```text
The RDF Schema vocabulary (RDFS)

Generated from: http://www.w3.org/2000/01/rdf-schema#
Date: 2020-05-26 14:20:05.794866
```

Public members:


### `rdflib.RDFS.Class` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.comment` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.domain` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.label` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.range` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.subClassOf` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.RDFS.subPropertyOf` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.URIRef` (class)

Defined as `rdflib.term.URIRef` in `rdflib/term.py:266`.

Signature: `URIRef(value: 'str', base: 'Optional[str]' = None)`

```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

Public members:


#### `URIRef.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `URIRef.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `URIRef.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `URIRef.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `URIRef.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `URIRef.de_skolemize(self) -> 'BNode'`

```text
Create a Blank Node from a skolem URI, in accordance
with http://www.w3.org/TR/rdf11-concepts/#section-skolemization.
This function accepts only rdflib type skolemization, to provide
a round-tripping within the system.

Added in version 4.0
```

#### `URIRef.defrag(self) -> 'URIRef'`


#### `URIRef.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

```text
Encode the string using the codec registered for encoding.

encoding
  The encoding in which to encode the string.
errors
  The error handling scheme to use for encoding errors.
  The default is 'strict' meaning that encoding errors raise a
  UnicodeEncodeError.  Other possible values are 'ignore', 'replace' and
  'xmlcharrefreplace' as well as any other name registered with
  codecs.register_error that can handle UnicodeEncodeErrors.
```

#### `URIRef.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `URIRef.eq(self, other: 'Any') -> 'bool'`

```text
A "semantic"/interpreted equality function,
by default, same as __eq__
```

#### `URIRef.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `URIRef.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `URIRef.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `URIRef.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```
- `fragment` property: Return the URL Fragment

#### `URIRef.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `URIRef.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `URIRef.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `URIRef.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `URIRef.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `URIRef.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `URIRef.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `URIRef.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `URIRef.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `URIRef.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `URIRef.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `URIRef.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `URIRef.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `URIRef.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `URIRef.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `URIRef.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `URIRef.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `URIRef.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

```text
Return a translation table usable for str.translate().

If there is only one argument, it must be a dictionary mapping Unicode
ordinals (integers) or characters to Unicode ordinals, strings or None.
Character keys will be then converted to ordinals.
If there are two arguments, they must be strings of equal length, and
in the resulting dictionary, each character in x will be mapped to the
character at the same position in y. If there is a third argument, it
must be a string, whose characters will be mapped to None in the result.
```

#### `URIRef.n3(self, namespace_manager: 'Optional[NamespaceManager]' = None) -> 'str'`

```text
This will do a limited check for valid URIs,
essentially just making sure that the string includes no illegal
characters (`<, >, ", {, }, |, \, `, ^`)

Args:
    namespace_manager: if not None, will be used to make up a prefixed name
```

#### `URIRef.neq(self, other: 'Any') -> 'bool'`

```text
A "semantic"/interpreted not equal function,
by default, same as __ne__
```

#### `URIRef.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `URIRef.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `URIRef.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `URIRef.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `URIRef.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `URIRef.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `URIRef.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `URIRef.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `URIRef.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the end of the string and works to the front.
```

#### `URIRef.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `URIRef.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the front of the string and works to the end.

Note, str.split() is mainly useful for data that has been intentionally
delimited.  With natural text that includes punctuation, consider using
the regular expression module.
```

#### `URIRef.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `URIRef.startswith(self, prefix: 'str', start=Ellipsis, end=Ellipsis) -> 'bool'` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `URIRef.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `URIRef.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `URIRef.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `URIRef.toPython(self) -> 'str'`


#### `URIRef.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `URIRef.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `URIRef.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```

### `rdflib.namespace.DCTERMS` (class)

Defined as `rdflib.namespace._DCTERMS.DCTERMS` in `rdflib/namespace/_DCTERMS.py:5`.

Signature: `DCTERMS()`

```text
DCMI Metadata Terms - other

Generated from: https://www.dublincore.org/specifications/dublin-core/dcmi-terms/dublin_core_terms.ttl
Date: 2020-05-26 14:20:00.590514
```

Public members:


### `rdflib.namespace.DCTERMS.isReplacedBy` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.namespace.SKOS` (class)

Defined as `rdflib.namespace._SKOS.SKOS` in `rdflib/namespace/_SKOS.py:5`.

Signature: `SKOS()`

```text
SKOS Vocabulary

An RDF vocabulary for describing the basic structure and content of concept schemes such as thesauri,
classification schemes, subject heading lists, taxonomies, 'folksonomies', other types of controlled
vocabulary, and also concept schemes embedded in glossaries and terminologies.

Generated from: https://www.w3.org/2009/08/skos-reference/skos.rdf
Date: 2020-05-26 14:20:08.489187
```

Public members:


### `rdflib.namespace.SKOS.Concept` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.namespace.SKOS.ConceptScheme` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.namespace.SKOS.altLabel` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.namespace.SKOS.hiddenLabel` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```

### `rdflib.namespace.SKOS.prefLabel` (URIRef)


```text
[RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)

!!! info "Terminology"
    Documentation on RDF outside of RDFLib uses the term IRI or URI whereas this class is called URIRef. This is because it was made when the first version of the RDF specification was current, and it used the term *URIRef*, see [RDF 1.0 URIRef](http://www.w3.org/TR/rdf-concepts/#section-Graph-URIref)

An IRI (Internationalized Resource Identifier) within an RDF graph is a Unicode string that conforms to the syntax defined in RFC 3987.

IRIs in the RDF abstract syntax MUST be absolute, and MAY contain a fragment identifier.

IRIs are a generalization of URIs [RFC3986] that permits a wider range of Unicode characters.
```


## Related classes (returned by the names above)

### `rdflib.term.Node` (class)

Source: `rdflib/term.py:136`.

Signature: `Node()`

```text
A Node in the Graph.
```

Public members:


#### `Node.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Node.n3(self, namespace_manager: 'Optional[NamespaceManager]' = None) -> 'str'`


### `rdflib.collection.Collection` (class)

Source: `rdflib/collection.py:14`.

Signature: `Collection(graph: 'Graph', uri: 'Node', seq: 'List[Node]' = [])`

```text
See "Emulating container types": <https://docs.python.org/reference/datamodel.html#emulating-container-types>

'''python
>>> from rdflib.term import Literal
>>> from rdflib.graph import Graph
>>> from pprint import pprint
>>> listname = BNode()
>>> g = Graph('Memory')
>>> listItem1 = BNode()
>>> listItem2 = BNode()
>>> g.add((listname, RDF.first, Literal(1))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listname, RDF.rest, listItem1)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem1, RDF.first, Literal(2))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem1, RDF.rest, listItem2)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem2, RDF.rest, RDF.nil)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem2, RDF.first, Literal(3))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> c = Collection(g,listname)
>>> pprint([term.n3() for term in c])
['"1"^^<http://www.w3.org/2001/XMLSchema#integer>',
 '"2"^^<http://www.w3.org/2001/XMLSchema#integer>',
 '"3"^^<http://www.w3.org/2001/XMLSchema#integer>']
>>> Literal(1) in c
True
>>> len(c)
3
>>> c._get_container(1) == listItem1
True
>>> c.index(Literal(2)) == 1
True

'''

The collection is immutable if `uri` is the empty list (`http://www.w3.org/1999/02/22-rdf-syntax-ns#nil`).
```

Public members:


#### `Collection.__init__(self, graph: 'Graph', uri: 'Node', seq: 'List[Node]' = [])` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Collection.append(self, item: 'Node') -> 'Collection'` (name used in intelkb)

```text
'''python
>>> from rdflib.term import Literal
>>> from rdflib.graph import Graph
>>> listname = BNode()
>>> g = Graph()
>>> c = Collection(g,listname,[Literal(1),Literal(2)])
>>> links = [
...     list(g.subjects(object=i, predicate=RDF.first))[0] for i in c]
>>> len([i for i in links if (i, RDF.rest, RDF.nil) in g])
1

'''
```

#### `Collection.clear(self)` (name used in intelkb)


#### `Collection.index(self, item: 'Node') -> 'int'` (name used in intelkb)

```text
Returns the 0-based numerical index of the item in the list
```

#### `Collection.n3(self) -> 'str'`

```text
'''python
>>> from rdflib.term import Literal
>>> from rdflib.graph import Graph
>>> listname = BNode()
>>> g = Graph('Memory')
>>> listItem1 = BNode()
>>> listItem2 = BNode()
>>> g.add((listname, RDF.first, Literal(1))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listname, RDF.rest, listItem1)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem1, RDF.first, Literal(2))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem1, RDF.rest, listItem2)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem2, RDF.rest, RDF.nil)) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> g.add((listItem2, RDF.first, Literal(3))) # doctest: +ELLIPSIS
<Graph identifier=... (<class 'rdflib.graph.Graph'>)>
>>> c = Collection(g, listname)
>>> print(c.n3()) #doctest: +NORMALIZE_WHITESPACE
( "1"^^<http://www.w3.org/2001/XMLSchema#integer>
    "2"^^<http://www.w3.org/2001/XMLSchema#integer>
    "3"^^<http://www.w3.org/2001/XMLSchema#integer> )

'''
```

### `rdflib.resource.Resource` (class)

Source: `rdflib/resource.py:360`.

Signature: `Resource(graph, subject)`

```text
A Resource is a wrapper for a graph and a resource identifier.
```

Public members:


#### `Resource.__init__(self, graph, subject)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Resource.add(self, p, o)` (name used in intelkb)

- `graph` property (name used in intelkb)
- `identifier` property

#### `Resource.items(self)` (name used in intelkb)


#### `Resource.objects(self, predicate=None)` (name used in intelkb)


#### `Resource.predicate_objects(self)`


#### `Resource.predicates(self, o=None)`


#### `Resource.qname(self)`


#### `Resource.remove(self, p, o=None)` (name used in intelkb)


#### `Resource.set(self, p, o)` (name used in intelkb)


#### `Resource.subject_objects(self)` (name used in intelkb)


#### `Resource.subject_predicates(self)`


#### `Resource.subjects(self, predicate=None)` (name used in intelkb)


#### `Resource.transitive_objects(self, predicate, remember=None)`


#### `Resource.transitive_subjects(self, predicate, remember=None)`


#### `Resource.value(self, p=rdflib.term.URIRef('http://www.w3.org/1999/02/22-rdf-syntax-ns#value'), o=None, default=None, any=True)` (name used in intelkb)


### `rdflib.term.BNode` (class)

Source: `rdflib/term.py:437`.

Signature: `BNode(value: 'Optional[str]' = None, _sn_gen: 'Optional[Union[Callable[[], str], Generator]]' = None, _prefix: 'str' = 'N')`

```text
RDF 1.1's Blank Nodes Section: https://www.w3.org/TR/rdf11-concepts/#section-blank-nodes

Blank Nodes are local identifiers for unnamed nodes in RDF graphs that are used in
some concrete RDF syntaxes or RDF store implementations. They are always locally
scoped to the file or RDF store, and are not persistent or portable identifiers for
blank nodes. The identifiers for Blank Nodes are not part of the RDF abstract
syntax, but are entirely dependent on particular concrete syntax or implementation
(such as Turtle, JSON-LD).

---

RDFLib's `BNode` class makes unique IDs for all the Blank Nodes in a Graph but you
should *never* expect, or reply on, BNodes' IDs to match across graphs, or even for
multiple copies of the same graph, if they are regenerated from some non-RDFLib
source, such as loading from RDF data.
```

Public members:


#### `BNode.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `BNode.capitalize(self, /)`

```text
Return a capitalized version of the string.

More specifically, make the first character have upper case and the rest lower
case.
```

#### `BNode.casefold(self, /)` (name used in intelkb)

```text
Return a version of the string suitable for caseless comparisons.
```

#### `BNode.center(self, width, fillchar=' ', /)`

```text
Return a centered string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `BNode.count(...)` (name used in intelkb)

```text
S.count(sub[, start[, end]]) -> int

Return the number of non-overlapping occurrences of substring sub in
string S[start:end].  Optional arguments start and end are
interpreted as in slice notation.
```

#### `BNode.encode(self, /, encoding='utf-8', errors='strict')` (name used in intelkb)

```text
Encode the string using the codec registered for encoding.

encoding
  The encoding in which to encode the string.
errors
  The error handling scheme to use for encoding errors.
  The default is 'strict' meaning that encoding errors raise a
  UnicodeEncodeError.  Other possible values are 'ignore', 'replace' and
  'xmlcharrefreplace' as well as any other name registered with
  codecs.register_error that can handle UnicodeEncodeErrors.
```

#### `BNode.endswith(...)` (name used in intelkb)

```text
S.endswith(suffix[, start[, end]]) -> bool

Return True if S ends with the specified suffix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
suffix can also be a tuple of strings to try.
```

#### `BNode.eq(self, other: 'Any') -> 'bool'`

```text
A "semantic"/interpreted equality function,
by default, same as __eq__
```

#### `BNode.expandtabs(self, /, tabsize=8)`

```text
Return a copy where all tab characters are expanded using spaces.

If tabsize is not given, a tab size of 8 characters is assumed.
```

#### `BNode.find(...)` (name used in intelkb)

```text
S.find(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `BNode.format(...)` (name used in intelkb)

```text
S.format(*args, **kwargs) -> str

Return a formatted version of S, using substitutions from args and kwargs.
The substitutions are identified by braces ('{' and '}').
```

#### `BNode.format_map(...)`

```text
S.format_map(mapping) -> str

Return a formatted version of S, using substitutions from mapping.
The substitutions are identified by braces ('{' and '}').
```

#### `BNode.index(...)` (name used in intelkb)

```text
S.index(sub[, start[, end]]) -> int

Return the lowest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `BNode.isalnum(self, /)` (name used in intelkb)

```text
Return True if the string is an alpha-numeric string, False otherwise.

A string is alpha-numeric if all characters in the string are alpha-numeric and
there is at least one character in the string.
```

#### `BNode.isalpha(self, /)` (name used in intelkb)

```text
Return True if the string is an alphabetic string, False otherwise.

A string is alphabetic if all characters in the string are alphabetic and there
is at least one character in the string.
```

#### `BNode.isascii(self, /)` (name used in intelkb)

```text
Return True if all characters in the string are ASCII, False otherwise.

ASCII characters have code points in the range U+0000-U+007F.
Empty string is ASCII too.
```

#### `BNode.isdecimal(self, /)`

```text
Return True if the string is a decimal string, False otherwise.

A string is a decimal string if all characters in the string are decimal and
there is at least one character in the string.
```

#### `BNode.isdigit(self, /)` (name used in intelkb)

```text
Return True if the string is a digit string, False otherwise.

A string is a digit string if all characters in the string are digits and there
is at least one character in the string.
```

#### `BNode.isidentifier(self, /)`

```text
Return True if the string is a valid Python identifier, False otherwise.

Call keyword.iskeyword(s) to test whether string s is a reserved identifier,
such as "def" or "class".
```

#### `BNode.islower(self, /)`

```text
Return True if the string is a lowercase string, False otherwise.

A string is lowercase if all cased characters in the string are lowercase and
there is at least one cased character in the string.
```

#### `BNode.isnumeric(self, /)`

```text
Return True if the string is a numeric string, False otherwise.

A string is numeric if all characters in the string are numeric and there is at
least one character in the string.
```

#### `BNode.isprintable(self, /)`

```text
Return True if all characters in the string are printable, False otherwise.

A character is printable if repr() may use it in its output.
```

#### `BNode.isspace(self, /)` (name used in intelkb)

```text
Return True if the string is a whitespace string, False otherwise.

A string is whitespace if all characters in the string are whitespace and there
is at least one character in the string.
```

#### `BNode.istitle(self, /)`

```text
Return True if the string is a title-cased string, False otherwise.

In a title-cased string, upper- and title-case characters may only
follow uncased characters and lowercase characters only cased ones.
```

#### `BNode.isupper(self, /)` (name used in intelkb)

```text
Return True if the string is an uppercase string, False otherwise.

A string is uppercase if all cased characters in the string are uppercase and
there is at least one cased character in the string.
```

#### `BNode.join(self, iterable, /)` (name used in intelkb)

```text
Concatenate any number of strings.

The string whose method is called is inserted in between each given string.
The result is returned as a new string.

Example: '.'.join(['ab', 'pq', 'rs']) -> 'ab.pq.rs'
```

#### `BNode.ljust(self, width, fillchar=' ', /)`

```text
Return a left-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `BNode.lower(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to lowercase.
```

#### `BNode.lstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `BNode.maketrans(x, y=<unrepresentable>, z=<unrepresentable>, /)` (name used in intelkb)

```text
Return a translation table usable for str.translate().

If there is only one argument, it must be a dictionary mapping Unicode
ordinals (integers) or characters to Unicode ordinals, strings or None.
Character keys will be then converted to ordinals.
If there are two arguments, they must be strings of equal length, and
in the resulting dictionary, each character in x will be mapped to the
character at the same position in y. If there is a third argument, it
must be a string, whose characters will be mapped to None in the result.
```

#### `BNode.n3(self, namespace_manager: 'Optional[NamespaceManager]' = None) -> 'str'`


#### `BNode.neq(self, other: 'Any') -> 'bool'`

```text
A "semantic"/interpreted not equal function,
by default, same as __ne__
```

#### `BNode.partition(self, sep, /)` (name used in intelkb)

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string.  If the separator is found,
returns a 3-tuple containing the part before the separator, the separator
itself, and the part after it.

If the separator is not found, returns a 3-tuple containing the original string
and two empty strings.
```

#### `BNode.removeprefix(self, prefix, /)`

```text
Return a str with the given prefix string removed if present.

If the string starts with the prefix string, return string[len(prefix):].
Otherwise, return a copy of the original string.
```

#### `BNode.removesuffix(self, suffix, /)` (name used in intelkb)

```text
Return a str with the given suffix string removed if present.

If the string ends with the suffix string and that suffix is not empty,
return string[:-len(suffix)]. Otherwise, return a copy of the original
string.
```

#### `BNode.replace(self, old, new, count=-1, /)` (name used in intelkb)

```text
Return a copy with all occurrences of substring old replaced by new.

  count
    Maximum number of occurrences to replace.
    -1 (the default value) means replace all occurrences.

If the optional argument count is given, only the first count occurrences are
replaced.
```

#### `BNode.rfind(...)` (name used in intelkb)

```text
S.rfind(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Return -1 on failure.
```

#### `BNode.rindex(...)`

```text
S.rindex(sub[, start[, end]]) -> int

Return the highest index in S where substring sub is found,
such that sub is contained within S[start:end].  Optional
arguments start and end are interpreted as in slice notation.

Raises ValueError when the substring is not found.
```

#### `BNode.rjust(self, width, fillchar=' ', /)`

```text
Return a right-justified string of length width.

Padding is done using the specified fill character (default is a space).
```

#### `BNode.rpartition(self, sep, /)`

```text
Partition the string into three parts using the given separator.

This will search for the separator in the string, starting at the end. If
the separator is found, returns a 3-tuple containing the part before the
separator, the separator itself, and the part after it.

If the separator is not found, returns a 3-tuple containing two empty strings
and the original string.
```

#### `BNode.rsplit(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the end of the string and works to the front.
```

#### `BNode.rstrip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `BNode.skolemize(self, authority: 'Optional[str]' = None, basepath: 'Optional[str]' = None) -> 'URIRef'`

```text
Create a URIRef "skolem" representation of the BNode, in accordance
with http://www.w3.org/TR/rdf11-concepts/#section-skolemization

Added in version 4.0
```

#### `BNode.split(self, /, sep=None, maxsplit=-1)` (name used in intelkb)

```text
Return a list of the substrings in the string, using sep as the separator string.

  sep
    The separator used to split the string.

    When set to None (the default value), will split on any whitespace
    character (including \n \r \t \f and spaces) and will discard
    empty strings from the result.
  maxsplit
    Maximum number of splits.
    -1 (the default value) means no limit.

Splitting starts at the front of the string and works to the end.

Note, str.split() is mainly useful for data that has been intentionally
delimited.  With natural text that includes punctuation, consider using
the regular expression module.
```

#### `BNode.splitlines(self, /, keepends=False)` (name used in intelkb)

```text
Return a list of the lines in the string, breaking at line boundaries.

Line breaks are not included in the resulting list unless keepends is given and
true.
```

#### `BNode.startswith(self, prefix: 'str', start=Ellipsis, end=Ellipsis) -> 'bool'` (name used in intelkb)

```text
S.startswith(prefix[, start[, end]]) -> bool

Return True if S starts with the specified prefix, False otherwise.
With optional start, test S beginning at that position.
With optional end, stop comparing S at that position.
prefix can also be a tuple of strings to try.
```

#### `BNode.strip(self, chars=None, /)` (name used in intelkb)

```text
Return a copy of the string with leading and trailing whitespace removed.

If chars is given and not None, remove characters in chars instead.
```

#### `BNode.swapcase(self, /)`

```text
Convert uppercase characters to lowercase and lowercase characters to uppercase.
```

#### `BNode.title(self, /)` (name used in intelkb)

```text
Return a version of the string where each word is titlecased.

More specifically, words start with uppercased characters and all remaining
cased characters have lower case.
```

#### `BNode.toPython(self) -> 'str'`


#### `BNode.translate(self, table, /)` (name used in intelkb)

```text
Replace each character in the string using the given translation table.

  table
    Translation table, which must be a mapping of Unicode ordinals to
    Unicode ordinals, strings, or None.

The table must implement lookup/indexing via __getitem__, for instance a
dictionary or list.  If this operation raises LookupError, the character is
left untouched.  Characters mapped to None are deleted.
```

#### `BNode.upper(self, /)` (name used in intelkb)

```text
Return a copy of the string converted to uppercase.
```

#### `BNode.zfill(self, width, /)`

```text
Pad a numeric string with zeros on the left, to fill a field of the given width.

The string is never truncated.
```


## Modules intelkb imports from: public names

### `rdflib`

```text
A pure Python package providing the core RDF constructs.

The packages is intended to provide the core RDF types and interfaces
for working with RDF. The package defines a plugin interface for
parsers, stores, and serializers that other packages can use to
implement parsers, stores, and serializers that will plug into the
rdflib package.

The primary interface `rdflib` exposes to work with RDF is
[`rdflib.graph.Graph`][rdflib.graph.Graph].

A tiny example:

'''python
>>> from rdflib import Graph, URIRef, Literal

>>> g = Graph()
>>> result = g.parse("http://www.w3.org/2000/10/swap/test/meet/blue.rdf")

>>> print("graph has %s statements." % len(g))
graph has 4 statements.
>>>
>>> for s, p, o in g:
...     if (s, p, o) not in g:
...         raise Exception("It better be!")

>>> s = g.serialize(format='nt')
>>>
>>> sorted(g) == [
...  (URIRef("http://meetings.example.com/cal#m1"),
...   URIRef("http://www.example.org/meeting_organization#homePage"),
...   URIRef("http://meetings.example.com/m1/hp")),
...  (URIRef("http://www.example.org/people#fred"),
...   URIRef("http://www.example.org/meeting_organization#attending"),
...   URIRef("http://meetings.example.com/cal#m1")),
...  (URIRef("http://www.example.org/people#fred"),
...   URIRef("http://www.example.org/personal_details#GivenName"),
...   Literal("Fred")),
...  (URIRef("http://www.example.org/people#fred"),
...   URIRef("http://www.example.org/personal_details#hasEmail"),
...   URIRef("mailto:fred@example.com"))
... ]
Tr
... (docstring cut; full text in the package source or upstream/)
```

- `BNode` (class): RDF 1.1's Blank Nodes Section: https://www.w3.org/TR/rdf11-concepts/#section-blank-nodes
- `BRICK` (class): Brick Ontology classes, properties and entity properties. See https://brickschema.org/ for more information.
- `CSVW` (class): CSVW Namespace Vocabulary Terms
- `ConjunctiveGraph` (class): A ConjunctiveGraph is an (unnamed) aggregation of all the named graphs in a store.
- `DC` (class): Dublin Core Metadata Element Set, Version 1.1
- `DCAT` (class): The data catalog vocabulary
- `DCMITYPE` (class): DCMI Type Vocabulary
- `DCTERMS` (class): DCMI Metadata Terms - other
- `DOAP` (class): Description of a Project (DOAP) vocabulary
- `Dataset` (class): An RDFLib Dataset is an object that stores multiple Named Graphs - instances of RDFLib Graph identified by IRI - within it and allows whole-of-dataset or single Graph use.
- `FOAF` (class): Friend of a Friend (FOAF) vocabulary
- `Graph` (class): An RDF Graph: a Python object containing nodes and relations between them as RDF 'triples'.
- `IdentifiedNode` (class): An abstract class, primarily defined to identify Nodes that are not Literals.
- `Literal` (class): RDF 1.1's Literals Section: http://www.w3.org/TR/rdf-concepts/#section-Graph-Literal
- `NORMALIZE_LITERALS` (bool)
- `Namespace` (class): Utility class for quickly generating URIRefs with a common prefix.
- `Node` (class): A Node in the Graph.
- `ODRL2` (class): ODRL Version 2.2
- `ORG` (class): Core organization ontology
- `OWL` (class): The OWL 2 Schema vocabulary (OWL 2)
- `PROF` (class): Profiles Vocabulary
- `PROV` (class): W3C PROVenance Interchange Ontology (PROV-O)
- `QB` (class): Vocabulary for multi-dimensional (e.g. statistical) data publishing
- `RDF` (class): The RDF Concepts Vocabulary (RDF)
- `RDFS` (class): The RDF Schema vocabulary (RDFS)
- `SDO` (class): schema.org namespace elements
- `SH` (class): W3C Shapes Constraint Language (SHACL) Vocabulary
- `SKOS` (class): SKOS Vocabulary
- `SOSA` (class): Sensor, Observation, Sample, and Actuator (SOSA) Ontology
- `SSN` (class): Semantic Sensor Network Ontology
- `TIME` (class): OWL-Time
- `URIRef` (class): [RDF 1.1's IRI Section](https://www.w3.org/TR/rdf11-concepts/#section-IRIs)
- `VANN` (class): VANN: A vocabulary for annotating vocabulary descriptions
- `VOID` (class): Vocabulary of Interlinked Datasets (VoID)
- `Variable` (class): A Variable - this is used for querying, or in Formula aware graphs, where Variables can be stored
- `XMLNS` (Namespace)
- `XSD` (class): W3C XML Schema Definition Language (XSD) 1.1 Part 2: Datatypes
- `plugin` (module)
- `query` (module)
- `util` (module)

### `rdflib.namespace`

```text
# Namespace Utilities

RDFLib provides mechanisms for managing Namespaces.

In particular, there is a [`Namespace`][rdflib.namespace.Namespace] class
that takes as its argument the base URI of the namespace.

'''python
>>> from rdflib.namespace import Namespace
>>> RDFS = Namespace("http://www.w3.org/1999/02/22-rdf-syntax-ns#")

'''

Fully qualified URIs in the namespace can be constructed either by attribute
or by dictionary access on Namespace instances:

'''python
>>> RDFS.seeAlso
rdflib.term.URIRef('http://www.w3.org/1999/02/22-rdf-syntax-ns#seeAlso')
>>> RDFS['seeAlso']
rdflib.term.URIRef('http://www.w3.org/1999/02/22-rdf-syntax-ns#seeAlso')

'''

## Automatic handling of unknown predicates

As a programming convenience, a namespace binding is automatically
created when [`URIRef`][rdflib.term.URIRef] predicates are added to the graph.

## Importable namespaces

The following namespaces are available by directly importing from rdflib:

* BRICK
* CSVW
* DC
* DCAT
* DCMITYPE
* DCTERMS
* DCAM
* DOAP
* FOAF
* ODRL2
* ORG
* OWL
* PROF
* PROV
* QB
* RDF
* RDFS
* SDO
* SH
* SKOS
* SOSA
* SSN
* TIME
* VANN
* VOID
* WGS
* XSD

'''python
>>> from rdflib.namespace import RDFS
>>> RDFS.seeAlso
rdflib.term.URIRef('http://www.w3.org/2000/01/rdf-schema#seeAlso')

'''
```

- `BRICK` (class): Brick Ontology classes, properties and entity properties. See https://brickschema.org/ for more information.
- `CSVW` (class): CSVW Namespace Vocabulary Terms
- `ClosedNamespace` (class): A namespace with a closed list of members
- `DC` (class): Dublin Core Metadata Element Set, Version 1.1
- `DCAM` (class): Metadata terms for vocabulary description
- `DCAT` (class): The data catalog vocabulary
- `DCMITYPE` (class): DCMI Type Vocabulary
- `DCTERMS` (class): DCMI Metadata Terms - other
- `DOAP` (class): Description of a Project (DOAP) vocabulary
- `DefinedNamespace` (class): A Namespace with an enumerated list of members.
- `FOAF` (class): Friend of a Friend (FOAF) vocabulary
- `GEO` (class): An RDF/OWL vocabulary for representing spatial information
- `Namespace` (class): Utility class for quickly generating URIRefs with a common prefix.
- `NamespaceManager` (class): Class for managing prefix => namespace mappings
- `ODRL2` (class): ODRL Version 2.2
- `ORG` (class): Core organization ontology
- `OWL` (class): The OWL 2 Schema vocabulary (OWL 2)
- `PROF` (class): Profiles Vocabulary
- `PROV` (class): W3C PROVenance Interchange Ontology (PROV-O)
- `QB` (class): Vocabulary for multi-dimensional (e.g. statistical) data publishing
- `RDF` (class): The RDF Concepts Vocabulary (RDF)
- `RDFS` (class): The RDF Schema vocabulary (RDFS)
- `SDO` (class): schema.org namespace elements
- `SH` (class): W3C Shapes Constraint Language (SHACL) Vocabulary
- `SKOS` (class): SKOS Vocabulary
- `SOSA` (class): Sensor, Observation, Sample, and Actuator (SOSA) Ontology
- `SSN` (class): Semantic Sensor Network Ontology
- `TIME` (class): OWL-Time
- `VANN` (class): VANN: A vocabulary for annotating vocabulary descriptions
- `VOID` (class): Vocabulary of Interlinked Datasets (VoID)
- `WGS` (class): Basic Geo (WGS84 lat/long) Vocabulary
- `XSD` (class): W3C XML Schema Definition Language (XSD) 1.1 Part 2: Datatypes
- `is_ncname(name: 'str') -> 'int'` (function)
- `split_uri(uri: 'str', split_start: 'List[str]' = ['Ll', 'Lu', 'Lo', 'Lt', 'Nl', 'Nd']) -> 'Tuple[str, str]'` (function)

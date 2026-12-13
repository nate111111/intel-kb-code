# lxml 6.2.1: API reference for intelkb

- Package: `lxml` version **6.2.1** (installed in the build venv; the bundle locks the same version)
- Import as: `lxml`
- Licence: BSD-3-Clause
- Summary: Powerful and Pythonic XML processing library combining libxml2/libxslt with the ElementTree API.
- Bug Tracker: https://bugs.launchpad.net/lxml
- Homepage: https://lxml.de/
- Source: https://github.com/lxml/lxml

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/lxml/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `lxml.etree` | intelkb/docx_export.py:23 |
| `lxml.etree.Element` | intelkb/docx_export.py:53, intelkb/docx_export.py:152, intelkb/docx_export.py:197, intelkb/docx_export.py:211, intelkb/docx_export.py:275, intelkb/docx_export.py:293 |
| `lxml.etree.QName` | intelkb/docx_export.py:68, intelkb/docx_export.py:316 |
| `lxml.etree.SubElement` | intelkb/docx_export.py:60 |
| `lxml.etree.XMLSyntaxError` | intelkb/docx_export.py:372 |
| `lxml.etree._Element` | intelkb/docx_export.py:52, intelkb/docx_export.py:59 |
| `lxml.etree.fromstring` | intelkb/docx_export.py:150, intelkb/docx_export.py:371, intelkb/docx_export.py:374, intelkb/docx_export.py:386 |
| `lxml.etree.tostring` | intelkb/docx_export.py:286 |

## Names intelkb uses

### `lxml.etree.Element` (class)


Signature: `Element(_tag, attrib=None, nsmap=None, **_extra)`

```text
Element(_tag, attrib=None, nsmap=None, **_extra)

Element factory, as a class.

An instance of this class is an object implementing the
Element interface.

>>> element = Element("test")
>>> type(element)
<class 'lxml.etree._Element'>
>>> isinstance(element, Element)
True
>>> issubclass(_Element, Element)
True

Also look at the `_Element.makeelement()` and
`_BaseParser.makeelement()` methods, which provide a faster way to
create an Element within a specific document or parser context.
```

Public members:


#### `Element.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

### `lxml.etree.QName` (class)


Signature: `QName(...)`

```text
QName(text_or_uri_or_element, tag=None)

QName wrapper for qualified XML names.

Pass a tag name by itself or a namespace URI and a tag name to
create a qualified name.  Alternatively, pass an Element to
extract its tag name.  ``None`` as first argument is ignored in
order to allow for generic 2-argument usage.

The ``text`` property holds the qualified name in
``{namespace}tagname`` notation.  The ``namespace`` and
``localname`` properties hold the respective parts of the tag
name.

You can pass QName objects wherever a tag name is expected.  Also,
setting Element text from a QName will resolve the namespace prefix
on assignment and set a qualified text value.  This is helpful in XML
languages like SOAP or XML-Schema that use prefixed tag names in
their text content.
```

Public members:


#### `QName.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `localname` = getset_descriptor (name used in intelkb)
- `namespace` = getset_descriptor
- `text` = getset_descriptor (name used in intelkb)

### `lxml.etree.SubElement` (function)


Signature: `SubElement(_parent, _tag, attrib=None, nsmap=None, **_extra)`

```text
SubElement(_parent, _tag, attrib=None, nsmap=None, **_extra)

Subelement factory.  This function creates an element instance, and
appends it to an existing element.
```

### `lxml.etree.XMLSyntaxError` (class)


Signature: `XMLSyntaxError(message, code, line, column, filename=None)`

```text
Syntax error while parsing an XML document.
```

Public members:


#### `XMLSyntaxError.__init__(self, message, code, line, column, filename=None)` (name used in intelkb)


#### `XMLSyntaxError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `end_lineno` = member_descriptor
- `end_offset` = member_descriptor
- `filename` = member_descriptor (name used in intelkb)
- `lineno` = member_descriptor
- `msg` = member_descriptor
- `offset` = member_descriptor
- `position` property
- `print_file_and_line` = member_descriptor
- `text` = member_descriptor (name used in intelkb)

#### `XMLSyntaxError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `lxml.etree._Element` (class)


Signature: `_Element(...)`

```text
Element class.

References a document object and a libxml node.

By pointing to a Document instance, a reference is kept to
_Document as long as there is some pointer to a node in it.
```

Public members:


#### `_Element.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `_Element.addnext(self, element)`

```text
addnext(self, element)

Adds the element as a following sibling directly after this
element.

This is normally used to set a processing instruction or comment after
the root node of a document.  Note that tail text is automatically
discarded when adding at the root level.
```

#### `_Element.addprevious(self, element)`

```text
addprevious(self, element)

Adds the element as a preceding sibling directly before this
element.

This is normally used to set a processing instruction or comment
before the root node of a document.  Note that tail text is
automatically discarded when adding at the root level.
```

#### `_Element.append(self, element)` (name used in intelkb)

```text
append(self, element)

Adds a subelement to the end of this element.
```
- `attrib` = getset_descriptor
- `base` = getset_descriptor (name used in intelkb)

#### `_Element.clear(self, keep_tail=False)` (name used in intelkb)

```text
clear(self, keep_tail=False)

Resets an element.  This function removes all subelements, clears
all attributes and sets the text and tail properties to None.

Pass ``keep_tail=True`` to leave the tail text untouched.
```

#### `_Element.cssselect(self, expr, *, translator='xml')`

```text
Run the CSS expression on this element and its children,
returning a list of the results.

Equivalent to lxml.cssselect.CSSSelect(expr)(self) -- note
that pre-compiling the expression can provide a substantial
speedup.
```

#### `_Element.extend(self, elements)` (name used in intelkb)

```text
extend(self, elements)

Extends the current children by the elements in the iterable.
```

#### `_Element.find(self, path, namespaces=None)` (name used in intelkb)

```text
find(self, path, namespaces=None)

Finds the first matching subelement, by tag name or path.

The optional ``namespaces`` argument accepts a
prefix-to-namespace mapping that allows the usage of XPath
prefixes in the path expression.
```

#### `_Element.findall(self, path, namespaces=None)` (name used in intelkb)

```text
findall(self, path, namespaces=None)

Finds all matching subelements, by tag name or path.

The optional ``namespaces`` argument accepts a
prefix-to-namespace mapping that allows the usage of XPath
prefixes in the path expression.
```

#### `_Element.findtext(self, path, default=None, namespaces=None)`

```text
findtext(self, path, default=None, namespaces=None)

Finds text for the first matching subelement, by tag name or path.

The optional ``namespaces`` argument accepts a
prefix-to-namespace mapping that allows the usage of XPath
prefixes in the path expression.
```

#### `_Element.get(self, key, default=None)` (name used in intelkb)

```text
get(self, key, default=None)

Gets an element attribute.
```

#### `_Element.getchildren(self)`

```text
getchildren(self)

Returns all direct children.  The elements are returned in document
order.

:deprecated: Note that this method has been deprecated as of
  ElementTree 1.3 and lxml 2.0.  New code should use
  ``list(element)`` or simply iterate over elements.
```

#### `_Element.getiterator(self, tag=None, *tags)`

```text
getiterator(self, tag=None, *tags)

Returns a sequence or iterator of all elements in the subtree in
document order (depth first pre-order), starting with this
element.

Can be restricted to find only elements with specific tags,
see `iter`.

:deprecated: Note that this method is deprecated as of
  ElementTree 1.3 and lxml 2.0.  It returns an iterator in
  lxml, which diverges from the original ElementTree
  behaviour.  If you want an efficient iterator, use the
  ``element.iter()`` method instead.  You should only use this
  method in new code if you require backwards compatibility
  with older versions of lxml or ElementTree.
```

#### `_Element.getnext(self)`

```text
getnext(self)

Returns the following sibling of this element or None.
```

#### `_Element.getparent(self)`

```text
getparent(self)

Returns the parent of this element or None for the root element.
```

#### `_Element.getprevious(self)`

```text
getprevious(self)

Returns the preceding sibling of this element or None.
```

#### `_Element.getroottree(self)`

```text
getroottree(self)

Return an ElementTree for the root node of the document that
contains this element.

This is the same as following element.getparent() up the tree until it
returns None (for the root element) and then build an ElementTree for
the last parent that was returned.
```

#### `_Element.index(self, child: '_Element', start: 'int' = None, stop: 'int' = None)` (name used in intelkb)

```text
index(self, child, start=None, stop=None)

Find the position of the child within the parent.

This method is not part of the original ElementTree API.
```

#### `_Element.insert(self, index: 'int', element)` (name used in intelkb)

```text
insert(self, index, element)

Inserts a subelement at the given position in this element
```

#### `_Element.items(self)` (name used in intelkb)

```text
items(self)

Gets element attributes, as a sequence. The attributes are returned in
an arbitrary order.
```

#### `_Element.iter(self, tag=None, *tags)` (name used in intelkb)

```text
iter(self, tag=None, *tags)

Iterate over all elements in the subtree in document order (depth
first pre-order), starting with this element.

Can be restricted to find only elements with specific tags:
pass ``"{ns}localname"`` as tag. Either or both of ``ns`` and
``localname`` can be ``*`` for a wildcard; ``ns`` can be empty
for no namespace. ``"localname"`` is equivalent to ``"{}localname"``
(i.e. no namespace) but ``"*"`` is ``"{*}*"`` (any or no namespace),
not ``"{}*"``.

You can also pass the Element, Comment, ProcessingInstruction and
Entity factory functions to look only for the specific element type.

Passing multiple tags (or a sequence of tags) instead of a single tag
will let the iterator return all elements matching any of these tags,
in document order.
```

#### `_Element.iterancestors(self, tag=None, *tags)`

```text
iterancestors(self, tag=None, *tags)

Iterate over the ancestors of this element (from parent to parent).

Can be restricted to find only elements with specific tags,
see `iter`.
```

#### `_Element.iterchildren(self, tag=None, *tags, reversed=False)`

```text
iterchildren(self, tag=None, *tags, reversed=False)

Iterate over the children of this element.

As opposed to using normal iteration on this element, the returned
elements can be reversed with the 'reversed' keyword and restricted
to find only elements with specific tags, see `iter`.
```

#### `_Element.iterdescendants(self, tag=None, *tags)`

```text
iterdescendants(self, tag=None, *tags)

Iterate over the descendants of this element in document order.

As opposed to ``el.iter()``, this iterator does not yield the element
itself.  The returned elements can be restricted to find only elements
with specific tags, see `iter`.
```

#### `_Element.iterfind(self, path, namespaces=None)`

```text
iterfind(self, path, namespaces=None)

Iterates over all matching subelements, by tag name or path.

The optional ``namespaces`` argument accepts a
prefix-to-namespace mapping that allows the usage of XPath
prefixes in the path expression.
```

#### `_Element.itersiblings(self, tag=None, *tags, preceding=False)`

```text
itersiblings(self, tag=None, *tags, preceding=False)

Iterate over the following or preceding siblings of this element.

The direction is determined by the 'preceding' keyword which
defaults to False, i.e. forward iteration over the following
siblings.  When True, the iterator yields the preceding
siblings in reverse document order, i.e. starting right before
the current element and going backwards.

Can be restricted to find only elements with specific tags,
see `iter`.
```

#### `_Element.itertext(self, tag=None, *tags, with_tail=True)`

```text
itertext(self, tag=None, *tags, with_tail=True)

Iterates over the text content of a subtree.

You can pass tag names to restrict text content to specific elements,
see `iter`.

You can set the ``with_tail`` keyword argument to ``False`` to skip
over tail text.
```

#### `_Element.keys(self)` (name used in intelkb)

```text
keys(self)

Gets a list of attribute names.  The names are returned in an
arbitrary order (just like for an ordinary Python dictionary).
```

#### `_Element.makeelement(self, _tag, attrib=None, nsmap=None, **_extra)`

```text
makeelement(self, _tag, attrib=None, nsmap=None, **_extra)

Creates a new element associated with the same document.
```
- `nsmap` = getset_descriptor
- `prefix` = getset_descriptor

#### `_Element.remove(self, element)` (name used in intelkb)

```text
remove(self, element)

Removes a matching subelement. Unlike the find methods, this
method compares elements based on identity, not on tag value
or contents.
```

#### `_Element.replace(self, old_element, new_element)` (name used in intelkb)

```text
replace(self, old_element, new_element)

Replaces a subelement with the element passed as second argument.
```

#### `_Element.set(self, key, value)` (name used in intelkb)

```text
set(self, key, value)

Sets an element attribute.
In HTML documents (not XML or XHTML), the value None is allowed and creates
an attribute without value (just the attribute name).
```
- `sourceline` = getset_descriptor
- `tag` = getset_descriptor
- `tail` = getset_descriptor
- `text` = getset_descriptor (name used in intelkb)

#### `_Element.values(self)` (name used in intelkb)

```text
values(self)

Gets element attribute values as a sequence of strings.  The
attributes are returned in an arbitrary order.
```

#### `_Element.xpath(self, _path, *, namespaces=None, extensions=None, smart_strings=True, **_variables)` (name used in intelkb)

```text
xpath(self, _path, namespaces=None, extensions=None, smart_strings=True, **_variables)

Evaluate an xpath expression using the element as context node.
```

### `lxml.etree.fromstring` (function)


Signature: `fromstring(text, parser=None, *, base_url=None)`

```text
fromstring(text, parser=None, base_url=None)

Parses an XML document or fragment from a string.  Returns the
root node (or the result returned by a parser target).

To override the default parser with a different parser you can pass it to
the ``parser`` keyword argument.

The ``base_url`` keyword argument allows to set the original base URL of
the document to support relative Paths when looking up external entities
(DTD, XInclude, ...).
```

### `lxml.etree.tostring` (function)


Signature: `tostring(element_or_tree, *, encoding=None, method='xml', xml_declaration=None, pretty_print=False, with_tail=True, standalone=None, doctype=None, exclusive=False, inclusive_ns_prefixes=None, with_comments=True, strip_text=False)`

```text
tostring(element_or_tree, encoding=None, method="xml",
             xml_declaration=None, pretty_print=False, with_tail=True,
             standalone=None, doctype=None,
             exclusive=False, inclusive_ns_prefixes=None,
             with_comments=True, strip_text=False,
             )

Serialize an element to an encoded string representation of its XML
tree.

Defaults to ASCII encoding without XML declaration.  This
behaviour can be configured with the keyword arguments 'encoding'
(string) and 'xml_declaration' (bool).  Note that changing the
encoding to a non UTF-8 compatible encoding will enable a
declaration by default.

You can also serialise to a Unicode string without declaration by
passing the name ``'unicode'`` as encoding (or the ``str`` function
in Py3 or ``unicode`` in Py2).  This changes the return value from
a byte string to an unencoded unicode string.

The keyword argument 'pretty_print' (bool) enables formatted XML.

The keyword argument 'method' selects the output method: 'xml',
'html', plain 'text' (text content without tags), 'c14n' or 'c14n2'.
Default is 'xml'.

With ``method="c14n"`` (C14N version 1), the options ``exclusive``,
``with_comments`` and ``inclusive_ns_prefixes`` request exclusive
C14N, include comments, and list the inclusive prefixes respectively.

With ``method="c14n2"`` (C14N version 2), the ``with_comments`` and
``strip_text`` options control the output of comments and text space
according to C14N 2.0.

Passing a boolean value to the ``standalone`` option will output
an XML declaration with the corresponding ``standalone`` flag.

The ``doctype`` option allows passing in a plain string that will
be serialised before the XML tree.  Note that passing in non
well-formed content here will make the XML output non well-formed.
Also, an existing doctype in the document tree will not be removed
when serialising an ElementTree instance.

You can prevent the tail text of the element from being serialised
by passing the boolean ``with_tail`` option.  This has no impact
on the tail text of children, which will always be serialised.
```


## Modules intelkb imports from: public names

### `lxml`

- `etree` (module)
- `get_include()` (function): Returns a list of header include paths (for lxml itself, libxml2 and libxslt) needed to compile C code against lxml if it was built with statically linked libraries.

### `lxml.etree`

```text
The ``lxml.etree`` module implements the extended ElementTree API for XML.
```

- `AttributeBasedElementClassLookup` (class): AttributeBasedElementClassLookup(self, attribute_name, class_mapping, fallback=None) Checks an attribute of an Element and looks up the value in a class dictionary.
- `C14NError` (class): Error during C14N serialisation.
- `C14NWriterTarget` (class): Canonicalization writer target for the XMLParser.
- `CDATA` (class): CDATA(data)
- `Comment(text=None)` (function): Comment(text=None)
- `CommentBase` (class): All custom Comment classes must inherit from this one.
- `CustomElementClassLookup` (class): CustomElementClassLookup(self, fallback=None) Element class lookup based on a subclass method.
- `DEBUG` (int)
- `DTD` (class): DTD(self, file=None, external_id=None) A DTD validator.
- `DTDError` (class): Base class for DTD errors.
- `DTDParseError` (class): Error while parsing a DTD.
- `DTDValidateError` (class): Error while validating an XML document with a DTD.
- `DocumentInvalid` (class): Validation error.
- `ETCompatXMLParser` (class): ETCompatXMLParser(self, encoding=None, attribute_defaults=False,                  dtd_validation=False, load_dtd=False, no_network=True, decompress=False,                  ns_clean=False, recover=Fals
- `ETXPath` (class): ETXPath(self, path, extensions=None, regexp=True, smart_strings=True) Special XPath class that supports the ElementTree {uri} notation for namespaces.
- `Element` (class): Element(_tag, attrib=None, nsmap=None, **_extra)
- `ElementBase` (class): ElementBase(*children, attrib=None, nsmap=None, **_extra)
- `ElementClassLookup` (class): ElementClassLookup(self) Superclass of Element class lookups.
- `ElementDefaultClassLookup` (class): ElementDefaultClassLookup(self, element=None, comment=None, pi=None, entity=None) Element class lookup scheme that always returns the default Element class.
- `ElementNamespaceClassLookup` (class): ElementNamespaceClassLookup(self, fallback=None)
- `ElementTree` (class): Helper class that provides a standard way to create an ABC using inheritance.
- `Entity(name)` (function): Entity(name)
- `EntityBase` (class): All custom Entity classes must inherit from this one.
- `Error` (class): Common base class for all non-exit exceptions.
- `ErrorDomains` (class): Libxml2 error domains
- `ErrorLevels` (class): Libxml2 error levels
- `ErrorTypes` (class): Libxml2 error types
- `Extension(module, function_mapping=None, *, ns=None)` (function): Extension(module, function_mapping=None, ns=None)
- `FallbackElementClassLookup` (class): FallbackElementClassLookup(self, fallback=None)
- `FunctionNamespace(ns_uri)` (function): FunctionNamespace(ns_uri)
- `HTML(text, parser=None, *, base_url=None)` (function): HTML(text, parser=None, base_url=None)
- `HTMLParser` (class): HTMLParser(self, encoding=None, remove_blank_text=False,                    remove_comments=False, remove_pis=False,                    no_network=True, decompress=False, target=None, schema: XMLSchem
- `ICONV_COMPILED_VERSION` (tuple)
- `LIBXML_COMPILED_VERSION` (tuple)
- `LIBXML_FEATURES` (set)
- `LIBXML_VERSION` (tuple)
- `LIBXSLT_COMPILED_VERSION` (tuple)
- `LIBXSLT_VERSION` (tuple)
- `LXML_VERSION` (tuple)
- `LxmlError` (class): Main exception base class for lxml.  All other exceptions inherit from this one.
- `LxmlRegistryError` (class): Base class of lxml registry errors.
- `LxmlSyntaxError` (class): Base class for all syntax errors.
- `NamespaceRegistryError` (class): Error registering a namespace extension.
- `PI(target, text=None)` (function): ProcessingInstruction(target, text=None)
- `PIBase` (class): All custom Processing Instruction classes must inherit from this one.
- `ParseError` (class): Syntax error while parsing an XML document.
- `ParserBasedElementClassLookup` (class): ParserBasedElementClassLookup(self, fallback=None) Element class lookup based on the XML parser.
- `ParserError` (class): Internal lxml parser error.
- `ProcessingInstruction(target, text=None)` (function): ProcessingInstruction(target, text=None)
- `PyErrorLog` (class): PyErrorLog(self, logger_name=None, logger=None) A global error log that connects to the Python stdlib logging package.
- `PythonElementClassLookup` (class): PythonElementClassLookup(self, fallback=None) Element class lookup based on a subclass method.
- `QName` (class): QName(text_or_uri_or_element, tag=None)
- `RelaxNG` (class): RelaxNG(self, etree=None, file=None) Turn a document into a Relax NG validator.
- `RelaxNGError` (class): Base class for RelaxNG errors.
- `RelaxNGErrorTypes` (class): Libxml2 RelaxNG error types
- `RelaxNGParseError` (class): Error while parsing an XML document as RelaxNG.
- `RelaxNGValidateError` (class): Error while validating an XML document with a RelaxNG schema.
- `Resolver` (class): This is the base class of all resolvers.
- `Schematron` (class): Schematron(self, etree=None, file=None) A Schematron validator.
- `SchematronError` (class): Base class of all Schematron errors.
- `SchematronParseError` (class): Error while parsing an XML document as Schematron schema.
- `SchematronValidateError` (class): Error while validating an XML document with a Schematron schema.
- `SerialisationError` (class): A libxml2 error that occurred during serialisation.
- `SubElement(_parent, _tag, attrib=None, nsmap=None, **_extra)` (function): SubElement(_parent, _tag, attrib=None, nsmap=None, **_extra)
- `TreeBuilder` (class): TreeBuilder(self, element_factory=None, parser=None,                 comment_factory=None, pi_factory=None,                 insert_comments=True, insert_pis=True)
- `XInclude` (class): XInclude(self) XInclude processor.
- `XIncludeError` (class): Error during XInclude processing.
- `XML(text, parser=None, *, base_url=None)` (function): XML(text, parser=None, base_url=None)
- `XMLDTDID(text, parser=None, *, base_url=None)` (function): XMLDTDID(text, parser=None, base_url=None)
- `XMLID(text, parser=None, *, base_url=None)` (function): XMLID(text, parser=None, base_url=None)
- `XMLParser` (class): XMLParser(self, encoding=None, attribute_defaults=False, dtd_validation=False,                  load_dtd=False, no_network=True, decompress=False, ns_clean=False,                  recover=False, schem
- `XMLSchema` (class): XMLSchema(self, etree=None, file=None) Turn a document into an XML Schema validator.
- `XMLSchemaError` (class): Base class of all XML Schema errors
- `XMLSchemaParseError` (class): Error while parsing an XML document as XML Schema.
- `XMLSchemaValidateError` (class): Error while validating an XML document with an XML Schema.
- `XMLSyntaxError` (class): Syntax error while parsing an XML document.
- `XMLTreeBuilder` (class): ETCompatXMLParser(self, encoding=None, attribute_defaults=False,                  dtd_validation=False, load_dtd=False, no_network=True, decompress=False,                  ns_clean=False, recover=Fals
- `XPath` (class): XPath(self, path, namespaces=None, extensions=None, regexp=True, smart_strings=True) A compiled XPath expression that can be called on Elements and ElementTrees.
- `XPathDocumentEvaluator` (class): XPathDocumentEvaluator(self, etree, namespaces=None, extensions=None, regexp=True, smart_strings=True) Create an XPath evaluator for an ElementTree.
- `XPathError` (class): Base class of all XPath errors.
- `XPathEvalError` (class): Error during XPath evaluation.
- `XPathEvaluator(etree_or_element, *, namespaces=None, extensions=None, regexp=True, smart_strings=True)` (function): XPathEvaluator(etree_or_element, namespaces=None, extensions=None, regexp=True, smart_strings=True)
- `XPathFunctionError` (class): Internal error looking up an XPath extension function.
- `XPathResultError` (class): Error handling an XPath result.
- `XPathSyntaxError` (class): Base class for all syntax errors.
- `XSLT` (class): XSLT(self, xslt_input, extensions=None, regexp=True, access_control=None)
- `XSLTAccessControl` (class): XSLTAccessControl(self, read_file=True, write_file=True, create_dir=True, read_network=True, write_network=True)
- `XSLTApplyError` (class): Error running an XSL transformation.
- `XSLTError` (class): Base class of all XSLT errors.
- `XSLTExtension` (class): Base class of an XSLT extension element.
- `XSLTExtensionError` (class): Error registering an XSLT extension.
- `XSLTParseError` (class): Error parsing a stylesheet document.
- `XSLTSaveError` (class): Error serialising an XSLT result.
- `canonicalize(xml_data=None, *, out=None, from_file=None, **options)` (function): Convert XML to its C14N 2.0 serialised form.
- `cleanup_namespaces(tree_or_element, top_nsmap=None, keep_ns_prefixes=None)` (function): cleanup_namespaces(tree_or_element, top_nsmap=None, keep_ns_prefixes=None)
- `clear_error_log()` (function): clear_error_log()
- `dump(elem, *, pretty_print=True, with_tail=True)` (function): dump(elem, pretty_print=True, with_tail=True)
- `fromstring(text, parser=None, *, base_url=None)` (function): fromstring(text, parser=None, base_url=None)
- `fromstringlist(strings, parser=None)` (function): fromstringlist(strings, parser=None)
- `get_default_parser()` (function): get_default_parser()
- `iselement(element)` (function): iselement(element)
- `iterparse` (class): iterparse(self, source, events=("end",), tag=None,                   attribute_defaults=False, dtd_validation=False,                   load_dtd=False, no_network=True, remove_blank_text=False,        
- `iterwalk` (class): iterwalk(self, element_or_tree, events=("end",), tag=None)
- `parse(source, parser=None, *, base_url=None)` (function): parse(source, parser=None, base_url=None)
- `parseid(source, parser=None, *, base_url=None)` (function): parseid(source, parser=None)
- `register_namespace(prefix, uri)` (function): Registers a namespace prefix that newly created Elements in that namespace will use.  The registry is global, and any existing mapping for either the given prefix or the namespace URI will be removed.
- `set_default_parser(parser=None)` (function): set_default_parser(parser=None)
- `set_element_class_lookup(lookup=None)` (function): set_element_class_lookup(lookup = None)
- `strip_attributes(tree_or_element, *attribute_names)` (function): strip_attributes(tree_or_element, *attribute_names)
- `strip_elements(tree_or_element, *tag_names, with_tail=True)` (function): strip_elements(tree_or_element, *tag_names, with_tail=True)
- `strip_tags(tree_or_element, *tag_names)` (function): strip_tags(tree_or_element, *tag_names)
- `tostring(element_or_tree, *, encoding=None, method='xml', xml_declaration=None, pretty_print=False, with_tail=True, standalone=None, doctype=None, exclusive=False, inclusive_ns_prefixes=None, with_comments=True, strip_text=False)` (function): tostring(element_or_tree, encoding=None, method="xml",              xml_declaration=None, pretty_print=False, with_tail=True,              standalone=None, doctype=None,              exclusive=False, 
- `tostringlist(element_or_tree, *args, **kwargs)` (function): tostringlist(element_or_tree, *args, **kwargs)
- `tounicode(element_or_tree, *, method='xml', pretty_print=False, with_tail=True, doctype=None)` (function): tounicode(element_or_tree, method="xml", pretty_print=False,               with_tail=True, doctype=None)
- `use_global_python_log(log)` (function): use_global_python_log(log)

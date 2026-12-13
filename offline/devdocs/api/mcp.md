# mcp 2.3.0: API reference for intelkb

- Package: `mcp` version **2.3.0** (installed in the build venv; the bundle locks the same version)
- Import as: `mcp`
- Licence: MIT
- Summary: Model Context Protocol SDK
- Documentation: https://py.sdk.modelcontextprotocol.io/
- Homepage: https://modelcontextprotocol.io
- Issues: https://github.com/modelcontextprotocol/python-sdk/issues
- Repository: https://github.com/modelcontextprotocol/python-sdk

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/mcp/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `mcp.ClientSession` | intelkb/rag_client.py:46 |
| `mcp.client.sse.sse_client` | intelkb/rag_client.py:31 |
| `mcp.client.streamable_http.streamable_http_client` | intelkb/rag_client.py:34 |
| `mcp.client.streamable_http.streamablehttp_client` | intelkb/rag_client.py:36 |
| `mcp.server.fastmcp.Context` | intelkb/server.py:34 |
| `mcp.server.fastmcp.FastMCP` | intelkb/server.py:23 |
| `mcp.server.fastmcp.exceptions.ToolError` | intelkb/server.py:24 |
| `mcp.server.mcpserver.MCPServer` | intelkb/server.py:20 |
| `mcp.server.mcpserver.context.Context` | intelkb/server.py:32 |
| `mcp.server.mcpserver.exceptions.ToolError` | intelkb/server.py:21 |
| `mcp.shared._httpx_utils.create_mcp_http_client` | intelkb/rag_client.py:40 |
| `mcp.types.ToolAnnotations` | intelkb/server.py:26 |

Names the scan found but that do not exist in this version (or need an optional extra):

- `mcp.client.streamable_http.streamablehttp_client`
- `mcp.server.fastmcp.Context`
- `mcp.server.fastmcp.FastMCP`
- `mcp.server.fastmcp.exceptions.ToolError`

## Names intelkb uses

### `mcp.ClientSession` (class)

Defined as `mcp.client.session.ClientSession` in `mcp/client/session.py:388`.

Signature: `ClientSession(read_stream: 'ReadStream[SessionMessage | Exception] | None' = None, write_stream: 'WriteStream[SessionMessage] | None' = None, read_timeout_seconds: 'float | None' = None, sampling_callback: 'SamplingFnT | None' = None, elicitation_callback: 'ElicitationFnT | None' = None, list_roots_callback: 'ListRootsFnT | None' = None, logging_callback: 'LoggingFnT | None' = None, message_handler: 'MessageHandlerFnT | None' = None, client_info: 'types.Implementation | None' = None, *, log_level: 'types.LoggingLevel | None' = None, sampling_capabilities: 'types.SamplingCapability | None' = None, extensions: 'dict[str, dict[str, Any]] | None' = None, result_claims: 'Mapping[str, Sequence[ResultClaim[Any]]] | None' = None, notification_bindings: 'Sequence[NotificationBinding[Any]] | None' = None, dispatcher: 'Dispatcher[Any] | None' = None) -> 'None'`

```text
Client half of an MCP connection, running on a `Dispatcher`.

Construct it over a transport's stream pair (or pass a pre-built
`dispatcher=`), enter as an async context manager, then call
`initialize()`. The dispatcher owns the receive loop and request
correlation; this class owns the typed MCP layer and the constructor
callbacks. Transport `Exception` items reach `message_handler` on any
stream-backed dispatcher (`JSONRPCDispatcher`), whether built here from a
stream pair or supplied without a stream-exception hook of its own; an
in-process `DirectDispatcher` carries none.

Extension `result_claims` fold into tools/call parsing at `adopt()`;
`notification_bindings` observe vendor notifications via bounded FIFOs.
```

Public members:


#### `ClientSession.__init__(self, read_stream: 'ReadStream[SessionMessage | Exception] | None' = None, write_stream: 'WriteStream[SessionMessage] | None' = None, read_timeout_seconds: 'float | None' = None, sampling_callback: 'SamplingFnT | None' = None, elicitation_callback: 'ElicitationFnT | None' = None, list_roots_callback: 'ListRootsFnT | None' = None, logging_callback: 'LoggingFnT | None' = None, message_handler: 'MessageHandlerFnT | None' = None, client_info: 'types.Implementation | None' = None, *, log_level: 'types.LoggingLevel | None' = None, sampling_capabilities: 'types.SamplingCapability | None' = None, extensions: 'dict[str, dict[str, Any]] | None' = None, result_claims: 'Mapping[str, Sequence[ResultClaim[Any]]] | None' = None, notification_bindings: 'Sequence[NotificationBinding[Any]] | None' = None, dispatcher: 'Dispatcher[Any] | None' = None) -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ClientSession.adopt(self, result: 'types.InitializeResult | types.DiscoverResult') -> 'None'`

```text
Install negotiated state from a result the caller already holds (no wire traffic).

Clears the opposite slot, so at most one of `initialize_result` /
`discover_result` is ever non-None.

Raises:
    RuntimeError: `result` is a `DiscoverResult` whose `supported_versions`
        shares nothing with this client's `MODERN_PROTOCOL_VERSIONS`.
```

#### `ClientSession.call_tool(self, name: 'str', arguments: 'dict[str, Any] | None' = None, read_timeout_seconds: 'float | None' = None, progress_callback: 'ProgressFnT | None' = None, *, input_responses: 'types.InputResponses | None' = None, request_state: 'str | None' = None, meta: 'RequestParamsMeta | None' = None, allow_input_required: 'bool' = False, allow_claimed: 'bool' = False) -> 'types.CallToolResult | types.InputRequiredResult | types.Result'` (name used in intelkb)

```text
Send a tools/call request with optional progress callback support.

On a modern (2026-07-28) connection, arguments annotated with `x-mcp-header`
in the tool's input schema are mirrored into `Mcp-Param-*` request headers.
The annotations are read from the tool's last `list_tools` entry, so list
the tool before calling it to enable header emission.

Args:
    input_responses: Responses to a prior `InputRequiredResult.input_requests`.
    request_state: Opaque state echoed from a prior `InputRequiredResult`.
    allow_input_required: When ``False`` (default), an `InputRequiredResult`
        from the server raises `RuntimeError`; when ``True``, it is returned
        so the caller can resolve the requests and retry.
    allow_claimed: When `False` (default), a claimed extension result raises
        `UnexpectedClaimedResult`; when `True`, the parsed claim model is returned.

Raises:
    RuntimeError: If the server returns an `InputRequiredResult` and
        ``allow_input_required`` is ``False``.
    UnexpectedClaimedResult: Claimed result with `allow_claimed` False; carries the parsed value.
```

#### `ClientSession.complete(self, ref: 'types.ResourceTemplateReference | types.PromptReference', argument: 'dict[str, str]', context_arguments: 'dict[str, str] | None' = None) -> 'types.CompleteResult'`

```text
Send a completion/complete request.
```

#### `ClientSession.discover(self) -> 'types.DiscoverResult'`

```text
Probe `server/discover` and adopt the result.

Sends a single `server/discover` proposing the newest modern protocol
version. On `UNSUPPORTED_PROTOCOL_VERSION` (-32022) the server's
`supported` list is intersected with `MODERN_PROTOCOL_VERSIONS` and the
probe is retried once at the highest mutual version. Any other error —
including `METHOD_NOT_FOUND` (-32601) and `REQUEST_TIMEOUT` (-32001) —
propagates; the legacy `initialize()` fallback is the caller's policy.

Raises:
    MCPError: The server rejected `server/discover`, the probe timed
        out, or the -32022 retry found no mutual version / failed again.
    RuntimeError: `adopt()` found no mutual version in the returned
        `supported_versions`.
```
- `discover_result` property: The server's DiscoverResult. None unless `discover()` ran (or was adopted).

#### `ClientSession.dispatch_input_request(self, ctx: 'ClientRequestContext', request: 'types.InputRequest') -> 'types.InputResponse | types.ErrorData'`

```text
Route an input request through the client's callback table.

Shared by the legacy server→client RPC path (`_on_request`) and the
2026-07-28 multi-round-trip driver, which dispatches the embedded
`InputRequiredResult.input_requests` through the same callbacks.

Returns the callback's `InputResponse`, or `ErrorData` when the callback declines.
```

#### `ClientSession.get_prompt(self, name: 'str', arguments: 'dict[str, str] | None' = None, *, input_responses: 'types.InputResponses | None' = None, request_state: 'str | None' = None, meta: 'RequestParamsMeta | None' = None, allow_input_required: 'bool' = False) -> 'types.GetPromptResult | types.InputRequiredResult'`

```text
Send a prompts/get request.

Args:
    input_responses: Responses to a prior `InputRequiredResult.input_requests`.
    request_state: Opaque state echoed from a prior `InputRequiredResult`.
    allow_input_required: When `False` (default), an `InputRequiredResult`
        from the server raises `RuntimeError`; when `True`, it is returned
        so the caller can resolve the requests and retry.

Raises:
    RuntimeError: If the server returns an `InputRequiredResult` and
        `allow_input_required` is `False`.
```

#### `ClientSession.initialize(self) -> 'types.InitializeResult'` (name used in intelkb)

- `initialize_result` property: The server's InitializeResult. None unless `initialize()` ran (or was adopted).
- `instructions` property: Server-provided instructions text, if any.

#### `ClientSession.list_prompts(self, *, params: 'types.PaginatedRequestParams | None' = None) -> 'types.ListPromptsResult'`

```text
Send a prompts/list request.

Args:
    params: Full pagination parameters including cursor and any future fields
```

#### `ClientSession.list_resource_templates(self, *, params: 'types.PaginatedRequestParams | None' = None) -> 'types.ListResourceTemplatesResult'`

```text
Send a resources/templates/list request.

Args:
    params: Full pagination parameters including cursor and any future fields
```

#### `ClientSession.list_resources(self, *, params: 'types.PaginatedRequestParams | None' = None) -> 'types.ListResourcesResult'`

```text
Send a resources/list request.

Args:
    params: Full pagination parameters including cursor and any future fields
```

#### `ClientSession.list_tools(self, *, params: 'types.PaginatedRequestParams | None' = None) -> 'types.ListToolsResult'`

```text
Send a tools/list request.

Args:
    params: Full pagination parameters including cursor and any future fields
```
- `protocol_version` property: Negotiated protocol version. None until `initialize()`, `discover()`, or `adopt()`.

#### `ClientSession.read_resource(self, uri: 'str', *, input_responses: 'types.InputResponses | None' = None, request_state: 'str | None' = None, meta: 'RequestParamsMeta | None' = None, allow_input_required: 'bool' = False) -> 'types.ReadResourceResult | types.InputRequiredResult'`

```text
Send a resources/read request.

Args:
    input_responses: Responses to a prior `InputRequiredResult.input_requests`.
    request_state: Opaque state echoed from a prior `InputRequiredResult`.
    allow_input_required: When `False` (default), an `InputRequiredResult`
        from the server raises `RuntimeError`; when `True`, it is returned
        so the caller can resolve the requests and retry.

Raises:
    RuntimeError: If the server returns an `InputRequiredResult` and
        `allow_input_required` is `False`.
```

#### `ClientSession.send_discover(self, version: 'str') -> 'dict[str, Any]'`

```text
Send a single ``server/discover`` at ``version`` and return the raw result dict.

No retry, no ``adopt()``. The ``_meta`` envelope and the
``Mcp-Protocol-Version`` header are stamped at ``version`` so the
server-side era router sees a coherent probe. Used by ``discover()`` and
the connect-time auto-negotiation policy.

Raises:
    MCPError: The server returned a JSON-RPC error, or the transport
        bounced the request at its own layer (a bare HTTP 4xx is
        synthesized into a JSON-RPC error by the transport).
```

#### `ClientSession.send_notification(self, notification: 'types.ClientNotification') -> 'None'`

```text
Send a one-way notification. Usable before entering the context manager.

Fire-and-forget: after the connection has closed, the notification is
dropped with a debug log instead of raising.
```

#### `ClientSession.send_ping(self, *, meta: 'RequestParamsMeta | None' = None) -> 'types.EmptyResult'`

```text
Send a ping request.
```

#### `ClientSession.send_progress_notification(self, progress_token: 'str | int', progress: 'float', total: 'float | None' = None, message: 'str | None' = None, *, meta: 'RequestParamsMeta | None' = None) -> 'None'`

```text
Send a progress notification.
```

#### `ClientSession.send_request(self, request: 'types.ClientRequest | types.Request[Any, Any]', result_type: 'type[ReceiveResultT] | TypeAdapter[ReceiveResultT]', request_read_timeout_seconds: 'float | None' = None, metadata: 'ClientMessageMetadata | None' = None, progress_callback: 'ProgressFnT | None' = None) -> 'ReceiveResultT'`

```text
Send a request and wait for its typed result.

Args:
    metadata: Streamable HTTP resumption hints.

Raises:
    MCPError: Error response, read timeout, or connection closed.
    RuntimeError: Called before entering the context manager.
    ValueError: The request declares `name_param` but its params carry no string name.
    pydantic.ValidationError: The server returned a result that does not
        conform to the negotiated protocol version.
```

#### `ClientSession.send_roots_list_changed(self) -> 'None'`

```text
Send a roots/list_changed notification.
```
- `server_capabilities` property: Server capabilities. None until `initialize()`, `discover()`, or `adopt()`.
- `server_info` property: Server name/version. None until `initialize()`, `discover()`, or `adopt()`.

#### `ClientSession.set_logging_level(self, level: 'types.LoggingLevel', *, meta: 'RequestParamsMeta | None' = None) -> 'types.EmptyResult'`

```text
Send a logging/setLevel request.
```

#### `ClientSession.subscribe_resource(self, uri: 'str', *, meta: 'RequestParamsMeta | None' = None) -> 'types.EmptyResult'`

```text
Send a resources/subscribe request (2025-era servers only).
```

#### `ClientSession.unsubscribe_resource(self, uri: 'str', *, meta: 'RequestParamsMeta | None' = None) -> 'types.EmptyResult'`

```text
Send a resources/unsubscribe request (2025-era servers only).
```

#### `ClientSession.validate_tool_result(self, name: 'str', result: 'types.CallToolResult') -> 'None'`

```text
Revalidate a `CallToolResult` against the tool's declared output schema.

Raises:
    RuntimeError: Structured content is missing or does not conform to the schema, or the
        schema is invalid or has a `$ref` that does not resolve within the schema document.
```

### `mcp.client.sse.sse_client` (function)

Source: `contextlib.py:35`.

Signature: `sse_client(url: str, headers: dict[str, typing.Any] | None = None, timeout: float = 5.0, sse_read_timeout: float = 300.0, httpx_client_factory: mcp.shared._httpx_utils.McpHttpClientFactory = <function create_mcp_http_client at 0x00000263334B84A0>, auth: httpx2.Auth | None = None, on_session_created: collections.abc.Callable[[str], None] | None = None)`

```text
Client transport for SSE.

`sse_read_timeout` determines how long (in seconds) the client will wait for a new
event before disconnecting. All other HTTP operations are controlled by `timeout`.

Args:
    url: The SSE endpoint URL.
    headers: Optional headers to include in requests.
    timeout: HTTP timeout for regular operations (in seconds).
    sse_read_timeout: Timeout for SSE read operations (in seconds).
    httpx_client_factory: Factory function for creating the httpx2 client. Whichever client it
        returns, MCP requests follow a redirect only when it stays on the endpoint's origin
        (same scheme, host and port, or http to https on the same host with default ports) and
        keeps the request method (any status for the SSE GET, 307/308 for a message POST); any
        other redirect is not followed, so connecting fails with
        `httpx2.HTTPStatusError` for the redirect response. The client's `follow_redirects`
        setting is not consulted; the SDK's OAuth providers apply the same rule to the requests
        they make.
    auth: Optional httpx2 authentication handler.
    on_session_created: Optional callback invoked with the session ID when received.
```

### `mcp.client.streamable_http.streamable_http_client` (function)

Source: `contextlib.py:712`.

Signature: `streamable_http_client(url: 'str', *, http_client: 'httpx2.AsyncClient | None' = None, terminate_on_close: 'bool' = True, max_sse_event_size: 'int | None' = 1048576) -> 'AsyncGenerator[TransportStreams, None]'`

```text
Client transport for StreamableHTTP.

Args:
    url: The MCP server endpoint URL.
    http_client: Optional pre-configured httpx2.AsyncClient. If None, a default
        client with recommended MCP timeouts will be created. To configure headers,
        authentication, or other HTTP settings, create an httpx2.AsyncClient and pass it here.
        Whichever client is used, MCP requests follow a redirect only when it stays on the
        endpoint's origin (same scheme, host and port, or http to https on the same host with
        default ports) and keeps the request method (307/308 for a POST; any status for the GET
        stream); any other redirect is not followed and the message it answered fails with an
        error naming the location. The
        client's `follow_redirects` setting is not consulted; the SDK's OAuth providers apply the
        same rule to the requests they make.
    terminate_on_close: If True, send a DELETE request to terminate the session when the context exits.
    max_sse_event_size: Maximum bytes buffered for one SSE event. None disables the limit.
        JSON responses are not affected.

Yields:
    Tuple containing:
        - read_stream: Stream for reading messages from the server
        - write_stream: Stream for sending messages to the server

Example:
    See examples/snippets/clients/ for usage patterns.
```

### `mcp.server.mcpserver.MCPServer` (class)

Defined as `mcp.server.mcpserver.server.MCPServer` in `mcp/server/mcpserver/server.py:157`.

Signature: `MCPServer(name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, instructions: 'str | None' = None, website_url: 'str | None' = None, icons: 'list[Icon] | None' = None, version: 'str' = '', auth_server_provider: 'OAuthAuthorizationServerProvider[Any, Any, Any] | None' = None, token_verifier: 'TokenVerifier | None' = None, *, tools: 'list[Tool] | None' = None, resources: 'list[Resource] | None' = None, extensions: 'Sequence[Extension] | None' = None, debug: 'bool' = False, log_level: "Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']" = 'INFO', warn_on_duplicate_resources: 'bool' = True, warn_on_duplicate_tools: 'bool' = True, warn_on_duplicate_prompts: 'bool' = True, dependencies: 'list[str] | None' = None, lifespan: 'Callable[[MCPServer[LifespanResultT]], AbstractAsyncContextManager[LifespanResultT]] | None' = None, auth: 'AuthSettings | None' = None, resource_security: 'ResourceSecurity' = ResourceSecurity(reject_path_traversal=True, reject_absolute_paths=True, reject_null_bytes=True, exempt_params=frozenset()), request_state_security: 'RequestStateSecurity | None' = None, cache_hints: 'Mapping[CacheableMethod, CacheHint] | None' = None, subscriptions: 'SubscriptionBus | Literal[False] | None' = None, middleware: 'Sequence[ServerMiddleware[Any]] | None' = None)`

```text
Abstract base class for generic types.

On Python 3.12 and newer, generic classes implicitly inherit from
Generic when they declare a parameter list after the class's name::

    class Mapping[KT, VT]:
        def __getitem__(self, key: KT) -> VT:
            ...
        # Etc.

On older versions of Python, however, generic classes have to
explicitly inherit from Generic.

After a class has been declared to be generic, it can then be used as
follows::

    def lookup_name[KT, VT](mapping: Mapping[KT, VT], key: KT, default: VT) -> VT:
        try:
            return mapping[key]
        except KeyError:
            return default
```

Public members:


#### `MCPServer.__init__(self, name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, instructions: 'str | None' = None, website_url: 'str | None' = None, icons: 'list[Icon] | None' = None, version: 'str' = '', auth_server_provider: 'OAuthAuthorizationServerProvider[Any, Any, Any] | None' = None, token_verifier: 'TokenVerifier | None' = None, *, tools: 'list[Tool] | None' = None, resources: 'list[Resource] | None' = None, extensions: 'Sequence[Extension] | None' = None, debug: 'bool' = False, log_level: "Literal['DEBUG', 'INFO', 'WARNING', 'ERROR', 'CRITICAL']" = 'INFO', warn_on_duplicate_resources: 'bool' = True, warn_on_duplicate_tools: 'bool' = True, warn_on_duplicate_prompts: 'bool' = True, dependencies: 'list[str] | None' = None, lifespan: 'Callable[[MCPServer[LifespanResultT]], AbstractAsyncContextManager[LifespanResultT]] | None' = None, auth: 'AuthSettings | None' = None, resource_security: 'ResourceSecurity' = ResourceSecurity(reject_path_traversal=True, reject_absolute_paths=True, reject_null_bytes=True, exempt_params=frozenset()), request_state_security: 'RequestStateSecurity | None' = None, cache_hints: 'Mapping[CacheableMethod, CacheHint] | None' = None, subscriptions: 'SubscriptionBus | Literal[False] | None' = None, middleware: 'Sequence[ServerMiddleware[Any]] | None' = None)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `MCPServer.add_prompt(self, prompt: 'Prompt') -> 'None'`

```text
Add a prompt to the server.

Args:
    prompt: A Prompt instance to add
```

#### `MCPServer.add_resource(self, resource: 'Resource') -> 'None'`

```text
Add a resource to the server.

Args:
    resource: A Resource instance to add
```

#### `MCPServer.add_tool(self, fn: 'Callable[..., Any]', name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, annotations: 'ToolAnnotations | None' = None, icons: 'list[Icon] | None' = None, meta: 'dict[str, Any] | None' = None, structured_output: 'bool | None' = None) -> 'None'`

```text
Add a tool to the server.

The tool function can optionally request a Context object by adding a parameter
with the Context type annotation. See the @tool decorator for examples.

Args:
    fn: The function to register as a tool
    name: Optional name for the tool (defaults to function name)
    title: Optional human-readable title for the tool
    description: Optional description of what the tool does
    annotations: Optional ToolAnnotations providing additional tool information
    icons: Optional list of icons for the tool
    meta: Optional metadata dictionary for the tool
    structured_output: Controls whether the tool's output is structured or unstructured
        - If None, auto-detects based on the function's return type annotation
        - If True, creates a structured tool (return type annotation permitting)
        - If False, unconditionally creates an unstructured tool
```

#### `MCPServer.call_tool(self, name: 'str', arguments: 'dict[str, Any]', context: 'Context[LifespanResultT, Any] | None' = None) -> 'CallToolResult | InputRequiredResult'` (name used in intelkb)

```text
Call a tool by name with arguments.

Raises:
    ToolError: If the tool is unknown, the arguments fail validation, or the
        tool (or a resolver) raises `ToolError` or `ResourceError`.
    UnexpectedToolError: If the tool (or a resolver) raises anything else, or
        its return value fails output conversion. `__cause__` is the original
        exception (or, for a nested tool or resource crash, its wrapper).
    MCPError: Raised by the tool or a resolver; passed through unchanged.
```

#### `MCPServer.completion(self)`

```text
Decorator to register a completion handler.

The completion handler receives:
- ref: PromptReference or ResourceTemplateReference
- argument: CompletionArgument with name and partial value
- context: Optional CompletionContext with previously resolved arguments

Example:
    '''python
    @mcp.completion()
    async def handle_completion(ref, argument, context):
        if isinstance(ref, ResourceTemplateReference):
            # Return completions based on ref, argument, and context
            return Completion(values=["option1", "option2"])
        return None
    '''
```

#### `MCPServer.custom_route(self, path: 'str', methods: 'list[str]', name: 'str | None' = None, include_in_schema: 'bool' = True)`

```text
Decorator to register a custom HTTP route on the MCP server.

Allows adding arbitrary HTTP endpoints outside the standard MCP protocol,
which can be useful for OAuth callbacks, health checks, or admin APIs.
The handler function must be an async function that accepts a Starlette
Request and returns a Response.

Routes using this decorator will not require authorization. It is intended
for uses that are either a part of authorization flows or intended to be
public such as health check endpoints.

Args:
    path: URL path for the route (e.g., "/oauth/callback")
    methods: List of HTTP methods to support (e.g., ["GET", "POST"])
    name: Optional name for the route (to reference this route with
          Starlette's reverse URL lookup feature)
    include_in_schema: Whether to include in OpenAPI schema, defaults to True

Example:
    '''python
    @server.custom_route("/health", methods=["GET"])
    async def health_check(request: Request) -> Response:
        return JSONResponse({"status": "ok"})
    '''
```
- `description` property

#### `MCPServer.get_prompt(self, name: 'str', arguments: 'dict[str, Any] | None' = None, context: 'Context[LifespanResultT, Any] | None' = None) -> 'GetPromptResult | InputRequiredResult'`

```text
Get a prompt by name with arguments.

An `InputRequiredResult` returned by the prompt function is passed
through unchanged (the 2026-07-28 multi-round-trip flow); the retry's
answers arrive on `ctx.input_responses`, with `ctx.request_state`
carrying the echoed opaque state.
```
- `icons` property
- `instructions` property

#### `MCPServer.list_prompts(self) -> 'list[MCPPrompt]'`

```text
List all available prompts.
```

#### `MCPServer.list_resource_templates(self) -> 'list[MCPResourceTemplate]'`


#### `MCPServer.list_resources(self) -> 'list[MCPResource]'`

```text
List all available resources.
```

#### `MCPServer.list_tools(self) -> 'list[MCPTool]'`

```text
List all available tools.
```
- `middleware` property: The middleware chain wrapping every inbound message, outermost-first.
- `name` property (name used in intelkb)

#### `MCPServer.prompt(self, name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, icons: 'list[Icon] | None' = None) -> 'Callable[[_CallableT], _CallableT]'` (name used in intelkb)

```text
Decorator to register a prompt.

        The function returns the prompt messages (a string, content block, `Image`/`Audio`,
        `Message`, dict, or a sequence of these), or an `InputRequiredResult` to request
        client input first (the 2026-07-28 multi-round-trip flow — read
        `ctx.input_responses` on the retry).

        Args:
            name: Optional name for the prompt (defaults to function name)
            title: Optional human-readable title for the prompt
            description: Optional description of what the prompt does
            icons: Optional list of icons for the prompt

        Example:
            '''python
            @server.prompt()
            def analyze_table(table_name: str) -> list[Message]:
                schema = read_table_schema(table_name)
                return [
                    {
                        "role": "user",
                        "content": f"Analyze this schema:
{schema}"
                    }
                ]

            @server.prompt()
            async def analyze_file(path: str) -> list[Message]:
                content = await read_file(path)
                return [
                    {
                        "role": "user",
                        "content": {
                            "type": "resource",
                            "resource": {
                                "uri": f"file://{path}",
                                "text": content
                            }
... (docstring cut; full text in the package source or upstream/)
```

#### `MCPServer.read_resource(self, uri: 'AnyUrl | str', context: 'Context[LifespanResultT, Any] | None' = None) -> 'Iterable[ReadResourceContents] | InputRequiredResult'`

```text
Read a resource by URI.

An `InputRequiredResult` returned by a resource template function is
passed through unchanged (the 2026-07-28 multi-round-trip flow); the
retry's answers arrive on `ctx.input_responses`, with
`ctx.request_state` carrying the echoed opaque state.

Raises:
    ResourceNotFoundError: If no resource or template matches the URI.
    ResourceError: If the resource or template function raises `ResourceError`.
    UnexpectedResourceError: If reading the resource (or creating it from a
        template) raises anything other than `ResourceError` or `MCPError`.
        `__cause__` is the original exception.
    MCPError: Raised by the resource or template function; passed through unchanged.
```

#### `MCPServer.remove_prompt(self, name: 'str') -> 'None'`

```text
Remove a prompt from the server by name.

Args:
    name: The name of the prompt to remove

Raises:
    ValueError: If the prompt does not exist
```

#### `MCPServer.remove_tool(self, name: 'str') -> 'None'`

```text
Remove a tool from the server by name.

Args:
    name: The name of the tool to remove

Raises:
    ToolError: If the tool does not exist
```

#### `MCPServer.resource(self, uri: 'str', *, name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, mime_type: 'str | None' = None, icons: 'list[Icon] | None' = None, annotations: 'Annotations | None' = None, meta: 'dict[str, Any] | None' = None, security: 'ResourceSecurity | None' = None) -> 'Callable[[_CallableT], _CallableT]'`

```text
Decorator to register a function as a resource.

The function will be called when the resource is read to generate its content.
The function can return:
- str for text content
- bytes for binary content
- an InputRequiredResult (template resources only; passed through
  unchanged for the 2026-07-28 multi-round-trip flow — read
  `ctx.input_responses` on the retry)
- other types will be converted to JSON

If the URI contains parameters (e.g. "resource://{param}"), it is
registered as a template resource. Otherwise it is registered as a
static resource; function parameters on a static URI raise an error.

Args:
    uri: URI for the resource (e.g. "resource://my-resource" or "resource://{param}")
    name: Optional name for the resource
    title: Optional human-readable title for the resource
    description: Optional description of the resource
    mime_type: Optional MIME type for the resource
    icons: Optional list of icons for the resource
    annotations: Optional annotations for the resource
    meta: Optional metadata dictionary for the resource
    security: Path-safety policy for extracted template parameters.
        Defaults to the server's ``resource_security`` setting.
        Only applies to template resources.

Example:
    '''python
    @server.resource("resource://my-resource")
    def get_data() -> str:
        return "Hello, world!"

    @server.resource("resource://my-resource")
    async def get_data() -> str:
        data = await fetch_data()
        ret
... (docstring cut; full text in the package source or upstream/)
```

#### `MCPServer.run(self, transport: "Literal['stdio', 'sse', 'streamable-http']" = 'stdio', **kwargs: 'Any') -> 'None'` (name used in intelkb)

```text
Run the MCP server. Note this is a synchronous function.

Args:
    transport: Transport protocol to use ("stdio", "sse", or "streamable-http")
    **kwargs: Transport-specific options (see overloads for details)
```

#### `MCPServer.run_sse_async(self, *, host: 'str' = '127.0.0.1', port: 'int' = 8000, sse_path: 'str' = '/sse', message_path: 'str' = '/messages/', max_request_body_size: 'int' = 4194304, transport_security: 'TransportSecuritySettings | None' = None) -> 'None'`

```text
Run the server using SSE transport.
```

#### `MCPServer.run_stdio_async(self) -> 'None'`

```text
Run the server using stdio transport.
```

#### `MCPServer.run_streamable_http_async(self, *, host: 'str' = '127.0.0.1', port: 'int' = 8000, streamable_http_path: 'str' = '/mcp', json_response: 'bool' = False, stateless_http: 'bool' = False, event_store: 'EventStore | None' = None, retry_interval: 'int | None' = None, max_request_body_size: 'int' = 4194304, session_idle_timeout: 'float | None' = 1800, max_sessions: 'int | None' = 10000, transport_security: 'TransportSecuritySettings | None' = None) -> 'None'`

```text
Run the server using StreamableHTTP transport.
```
- `session_manager` property: Get the StreamableHTTP session manager.

#### `MCPServer.sse_app(self, *, sse_path: 'str' = '/sse', message_path: 'str' = '/messages/', max_request_body_size: 'int' = 4194304, transport_security: 'TransportSecuritySettings | None' = None, host: 'str' = '127.0.0.1') -> 'Starlette'` (name used in intelkb)

```text
Return an instance of the SSE server app.
```

#### `MCPServer.streamable_http_app(self, *, streamable_http_path: 'str' = '/mcp', json_response: 'bool' = False, stateless_http: 'bool' = False, event_store: 'EventStore | None' = None, retry_interval: 'int | None' = None, max_request_body_size: 'int' = 4194304, session_idle_timeout: 'float | None' = 1800, max_sessions: 'int | None' = 10000, transport_security: 'TransportSecuritySettings | None' = None, host: 'str' = '127.0.0.1') -> 'Starlette'` (name used in intelkb)

```text
Return an instance of the StreamableHTTP server app.
```
- `title` property (name used in intelkb)

#### `MCPServer.tool(self, name: 'str | None' = None, title: 'str | None' = None, description: 'str | None' = None, annotations: 'ToolAnnotations | None' = None, icons: 'list[Icon] | None' = None, meta: 'dict[str, Any] | None' = None, structured_output: 'bool | None' = None) -> 'Callable[[_CallableT], _CallableT]'` (name used in intelkb)

```text
Decorator to register a tool.

Tools can optionally request a Context object by adding a parameter with the
Context type annotation. The context provides access to MCP capabilities like
logging, progress reporting, and resource access.

Args:
    name: Optional name for the tool (defaults to function name)
    title: Optional human-readable title for the tool
    description: Optional description of what the tool does
    annotations: Optional ToolAnnotations providing additional tool information
    icons: Optional list of icons for the tool
    meta: Optional metadata dictionary for the tool
    structured_output: Controls whether the tool's output is structured or unstructured
        - If None, auto-detects based on the function's return type annotation
        - If True, creates a structured tool (return type annotation permitting)
        - If False, unconditionally creates an unstructured tool

Example:
    '''python
    @server.tool()
    def my_tool(x: int) -> str:
        return str(x)
    '''

    '''python
    @server.tool()
    async def tool_with_context(x: int, ctx: Context) -> str:
        await ctx.info(f"Processing {x}")
        return str(x)
    '''

    '''python
    @server.tool()
    async def async_tool(x: int, context: Context) -> str:
        await context.report_progress(50, 100)
        return str(x)
    '''
```
- `version` property (name used in intelkb)
- `website_url` property

### `mcp.server.mcpserver.context.Context` (class)

Source: `mcp/server/mcpserver/context.py:32`.

Signature: `Context(*, request_context: 'ServerRequestContext[LifespanContextT, RequestT] | None' = None, mcp_server: 'MCPServer | None' = None, input_params: 'InputResponseRequestParams | None' = None, subscriptions: 'SubscriptionBus | None' = None) -> None`

```text
Context object providing access to MCP capabilities.

This provides a cleaner interface to MCP's RequestContext functionality.
It gets injected into tool and resource functions that request it via type hints.

To use context in a tool function, add a parameter with the Context type annotation:

'''python
@server.tool()
async def my_tool(x: int, ctx: Context) -> str:
    # Log messages to the client
    await ctx.info(f"Processing {x}")
    await ctx.debug("Debug info")
    await ctx.warning("Warning message")
    await ctx.error("Error message")

    # Report progress
    await ctx.report_progress(50, 100)

    # Access resources
    data = await ctx.read_resource("resource://data")

    # Get request info
    request_id = ctx.request_id

    return str(x)
'''

The context parameter name can be anything as long as it's annotated with Context.
The context is optional - tools that don't need it can omit the parameter.
```

Public members:


#### `Context.__init__(self, *, request_context: 'ServerRequestContext[LifespanContextT, RequestT] | None' = None, mcp_server: 'MCPServer | None' = None, input_params: 'InputResponseRequestParams | None' = None, subscriptions: 'SubscriptionBus | None' = None, **kwargs: 'Any')` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```
- `client_capabilities` property: The client's declared capabilities for this connection.

#### `Context.close_sse_stream(self) -> 'None'`

```text
Close the SSE stream to trigger client reconnection.

This method closes the HTTP connection for the current request, triggering
client reconnection. Events continue to be stored in the event store and will
be replayed when the client reconnects with Last-Event-ID.

Use this to implement polling behavior during long-running operations -
the client will reconnect after the retry interval specified in the priming event.

Note:
    This is a no-op if not using StreamableHTTP transport with event_store.
    The callback is only available when event_store is configured.
```

#### `Context.close_standalone_sse_stream(self) -> 'None'`

```text
Close the standalone GET SSE stream to trigger client reconnection.

This method closes the HTTP connection for the standalone GET stream used
for unsolicited server-to-client notifications. The client SHOULD reconnect
with Last-Event-ID to resume receiving notifications.

Note:
    This is a no-op if not using StreamableHTTP transport with event_store.
    Currently, client reconnection for standalone GET streams is NOT
    implemented - this is a known gap.
```

#### `Context.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `Context.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `Context.debug(self, data: 'Any', *, logger_name: 'str | None' = None) -> 'None'`

```text
Send a debug log message.
```

#### `Context.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `Context.elicit(self, message: 'str', schema: 'type[ElicitSchemaModelT]') -> 'ElicitationResult[ElicitSchemaModelT]'`

```text
Elicit information from the client/user.

This method can be used to interactively ask for additional information from the
client within a tool's execution. The client might display the message to the
user and collect a response according to the provided schema. If the client
is an agent, it might decide how to handle the elicitation -- either by asking
the user or automatically generating a response.

Args:
    message: Message to present to the user
    schema: A Pydantic model class defining the expected response structure.
            According to the specification, only primitive types are allowed.

Returns:
    An ElicitationResult containing the action taken and the data if accepted

Note:
    Check the result.action to determine if the user accepted, declined, or cancelled.
    The result.data will only be populated if action is "accept" and validation succeeded.
```

#### `Context.elicit_url(self, message: 'str', url: 'str', elicitation_id: 'str') -> 'UrlElicitationResult'`

```text
Request URL mode elicitation from the client.

This directs the user to an external URL for out-of-band interactions
that must not pass through the MCP client. Use this for:
- Collecting sensitive credentials (API keys, passwords)
- OAuth authorization flows with third-party services
- Payment and subscription flows
- Any interaction where data should not pass through the LLM context

The response indicates whether the user consented to navigate to the URL.
The actual interaction happens out-of-band. When the elicitation completes,
call `ctx.session.send_elicit_complete(elicitation_id)` to notify the client.

Args:
    message: Human-readable explanation of why the interaction is needed
    url: The URL the user should navigate to
    elicitation_id: Unique identifier for tracking this elicitation

Returns:
    UrlElicitationResult indicating accept, decline, or cancel
```

#### `Context.error(self, data: 'Any', *, logger_name: 'str | None' = None) -> 'None'` (name used in intelkb)

```text
Send an error log message.
```

#### `Context.from_orm(obj: 'Any') -> 'Self'`

- `headers` property (name used in intelkb): Request headers carried by this message, when the transport has them.

#### `Context.info(self, data: 'Any', *, logger_name: 'str | None' = None) -> 'None'`

```text
Send an info log message.
```
- `input_responses` property: Client responses to a prior `InputRequiredResult.input_requests`.

#### `Context.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)


#### `Context.log(self, level: 'LoggingLevel', data: 'Any', *, logger_name: 'str | None' = None) -> 'None'` (name used in intelkb)

```text
Send a log message to the client.

Args:
    level: Log level (debug, info, notice, warning, error, critical,
        alert, emergency)
    data: The data to be logged. Any JSON serializable type is allowed
        (string, dict, list, number, bool, etc.) per the MCP specification.
    logger_name: Optional logger name
```
- `mcp_server` property: Access to the MCPServer instance.
- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `Context.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `Context.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `Context.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `Context.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `Context.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `Context.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `Context.model_post_init(self: 'BaseModel', context: 'Any', /) -> 'None'`

```text
This function is meant to behave like a BaseModel method to initialize private attributes.

It takes context as an argument since that's what pydantic-core passes when calling it.

Args:
    self: The BaseModel instance.
    context: The context.
```

#### `Context.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `Context.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `Context.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `Context.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `Context.notify_prompts_changed(self) -> 'None'`

```text
Publish a prompts list-changed event to `subscriptions/listen` subscribers.
```

#### `Context.notify_resource_updated(self, uri: 'str | AnyUrl') -> 'None'`

```text
Publish a resource-updated event for `uri` to `subscriptions/listen` subscribers.

The URI is matched as an exact string against each stream's filter.
Reaches `subscriptions/listen` streams only; clients on earlier
protocol versions that used `resources/subscribe` are notified via
`ctx.session.send_resource_updated(uri)` instead.
```

#### `Context.notify_resources_changed(self) -> 'None'`

```text
Publish a resources list-changed event to `subscriptions/listen` subscribers.
```

#### `Context.notify_tools_changed(self) -> 'None'`

```text
Publish a tools list-changed event to `subscriptions/listen` subscribers.
```

#### `Context.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `Context.parse_obj(obj: 'Any') -> 'Self'`


#### `Context.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`

- `protocol_version` property: The negotiated protocol version, or `None` outside of an active request.

#### `Context.read_resource(self, uri: 'str | AnyUrl') -> 'Iterable[ReadResourceContents]'`

```text
Read a resource by URI.

This is a content reader: an `InputRequiredResult` returned by a
resource template function (the 2026-07-28 multi-round-trip flow)
raises here, and the nested template never sees this request's
`input_responses`/`request_state` — those answer the outer handler's
own questions, so the template always behaves as round one. A handler
that wants to receive and forward an `InputRequiredResult` as its own
result calls `MCPServer.read_resource(uri, context)` instead — but
not from a tool whose dependencies elicit via `Resolve(...)`: the
resolver owns that tool's `request_state` channel, and a forwarded
result's state would clobber it.

Args:
    uri: Resource URI to read

Returns:
    The resource content as either text or bytes

Raises:
    ResourceNotFoundError: If no resource or template matches the URI, or the
        handler raised it.
    ResourceError: If the resource or template function raises `ResourceError`.
    UnexpectedResourceError: If the resource or template function raises anything
        else. `__cause__` is the original exception. Left uncaught in a tool, this
        is logged as the tool's crash, while the two above are not.
    RuntimeError: If the resource returned an `InputRequiredResult`.
```

#### `Context.report_progress(self, progress: 'float', total: 'float | None' = None, message: 'str | None' = None) -> 'None'`

```text
Report progress for the current operation.

Args:
    progress: Current progress value (e.g., 24)
    total: Optional total value (e.g., 100)
    message: Optional message (e.g., "Starting render...")
```
- `request_context` property (name used in intelkb): Access to the underlying request context.
- `request_id` property: Get the unique ID for this request.
- `request_state` property: Opaque state echoed from a prior `InputRequiredResult.request_state`.

#### `Context.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `Context.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`

- `session` property: Access to the underlying session for advanced usage.

#### `Context.update_forward_refs(**localns: 'Any') -> 'None'`


#### `Context.validate(value: 'Any') -> 'Self'` (name used in intelkb)


#### `Context.warning(self, data: 'Any', *, logger_name: 'str | None' = None) -> 'None'` (name used in intelkb)

```text
Send a warning log message.
```

### `mcp.server.mcpserver.exceptions.ToolError` (class)

Source: `mcp/server/mcpserver/exceptions.py:43`.

Signature: `ToolError(...)`

```text
A tool failure you anticipated.

Raise this from a tool (or a resolver) for a failure you saw coming: the
call returns `is_error=True` with your message in `content` for the model to
read, and the server logs it at INFO without a traceback. A `ResourceError`
that escapes the tool (say from `ctx.read_resource()`) counts the same. Any
other exception bar `MCPError` (a protocol error) is treated as a crash: the
model sees only `Error executing tool <name>`, and the server logs the
traceback at ERROR. Inside a pydantic validator, raise `ValueError` as pydantic
expects; it arrives as an argument-validation failure, which is anticipated too.

The SDK raises it too, for an unknown tool name and for arguments that fail
the input schema, and `UnexpectedToolError` subclasses it, so `except ToolError`
around `MCPServer.call_tool()` catches every tool failure, crash or not.
```

Public members:


#### `ToolError.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `ToolError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)

#### `ToolError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `mcp.shared._httpx_utils.create_mcp_http_client` (function)

Source: `mcp/shared/_httpx_utils.py:32`.

Signature: `create_mcp_http_client(headers: dict[str, str] | None = None, timeout: httpx2.Timeout | None = None, auth: httpx2.Auth | None = None) -> httpx2.AsyncClient`

```text
Create an httpx2 AsyncClient with the MCP transports' default timeouts.

The client uses a 30-second timeout for connect/write/pool and a 300-second
read timeout, because a server may hold a response stream open. Redirect
following is left at the httpx2 default (off): the MCP transports follow
redirects within the endpoint's origin themselves, see `stream_within_origin`.

Args:
    headers: Optional headers to include with all requests.
    timeout: Request timeout as httpx2.Timeout object. Defaults to 30s for
        connect/write/pool and 300s for read (for long-lived SSE streams).
    auth: Optional authentication handler.

Returns:
    Configured httpx2.AsyncClient instance.

Note:
    The returned AsyncClient must be used as a context manager to ensure
    proper cleanup of connections.
```

### `mcp.types.ToolAnnotations` (class)

Defined as `mcp_types._types.ToolAnnotations` in `mcp_types/_types.py:1365`.

Signature: `ToolAnnotations(*, title: str | None = None, readOnlyHint: bool | None = None, destructiveHint: bool | None = None, idempotentHint: bool | None = None, openWorldHint: bool | None = None) -> None`

```text
Additional properties describing a Tool to clients.

NOTE: all properties in ToolAnnotations are **hints**.
They are not guaranteed to provide a faithful description of
tool behavior (including descriptive properties like `title`).

Clients should never make tool use decisions based on ToolAnnotations
received from untrusted servers.
```

Public members:


#### `ToolAnnotations.__init__(self, /, **data: 'Any') -> 'None'` (name used in intelkb)

```text
Create a new model by parsing and validating input data from keyword arguments.

Raises [`ValidationError`][pydantic_core.ValidationError] if the input data cannot be
validated to form a valid model.

`self` is explicitly positional-only to allow `self` as a field name.
```

#### `ToolAnnotations.construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`


#### `ToolAnnotations.copy(self, *, include: 'AbstractSetIntStr | MappingIntStrAny | None' = None, exclude: 'AbstractSetIntStr | MappingIntStrAny | None' = None, update: 'Dict[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
Returns a copy of the model.

!!! warning "Deprecated"
    This method is now deprecated; use `model_copy` instead.

If you need `include` or `exclude`, use:

'''python {test="skip" lint="skip"}
data = self.model_dump(include=include, exclude=exclude, round_trip=True)
data = {**data, **(update or {})}
copied = self.model_validate(data)
'''

Args:
    include: Optional set or mapping specifying which fields to include in the copied model.
    exclude: Optional set or mapping specifying which fields to exclude in the copied model.
    update: Optional dictionary of field-value pairs to override field values in the copied model.
    deep: If True, the values of fields that are Pydantic models will be deep-copied.

Returns:
    A copy of the model with included, excluded and updated fields as specified.
```

#### `ToolAnnotations.dict(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False) -> 'Dict[str, Any]'`


#### `ToolAnnotations.from_orm(obj: 'Any') -> 'Self'`


#### `ToolAnnotations.json(self, *, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, by_alias: 'bool' = False, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, encoder: 'Callable[[Any], Any] | None' = PydanticUndefined, models_as_dict: 'bool' = PydanticUndefined, **dumps_kwargs: 'Any') -> 'str'` (name used in intelkb)

- `model_computed_fields` = deprecated_instance_property
- `model_config` = dict

#### `ToolAnnotations.model_construct(_fields_set: 'set[str] | None' = None, **values: 'Any') -> 'Self'`

```text
Creates a new instance of the `Model` class with validated data.

Creates a new model setting `__dict__` and `__pydantic_fields_set__` from trusted or pre-validated data.
Default values are respected, but no other validation is performed.

!!! note
    `model_construct()` generally respects the `model_config.extra` setting on the provided model.
    That is, if `model_config.extra == 'allow'`, then all extra passed values are added to the model instance's `__dict__`
    and `__pydantic_extra__` fields. If `model_config.extra == 'ignore'` (the default), then all extra passed values are ignored.
    Because no validation is performed with a call to `model_construct()`, having `model_config.extra == 'forbid'` does not result in
    an error if extra values are passed, but they will be ignored.

Args:
    _fields_set: A set of field names that were originally explicitly set during instantiation. If provided,
        this is directly used for the [`model_fields_set`][pydantic.BaseModel.model_fields_set] attribute.
        Otherwise, the field names from the `values` argument will be used.
    values: Trusted or pre-validated data dictionary.

Returns:
    A new instance of the `Model` class with validated data.
```

#### `ToolAnnotations.model_copy(self, *, update: 'Mapping[str, Any] | None' = None, deep: 'bool' = False) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [`model_copy`](../concepts/models.md#model-copy)

Returns a copy of the model.

!!! note
    The underlying instance's [`__dict__`][object.__dict__] attribute is copied. This
    might have unexpected side effects if you store anything in it, on top of the model
    fields (e.g. the value of [cached properties][functools.cached_property]).

Args:
    update: A mapping of values to update the copied model. Updates are *not*
        applied recursively, and no validation is performed on updated values.
        Only the known fields are updated (if unknown keys are being passed and
        the model has [`extra`][pydantic.ConfigDict.extra] set to `'allow'`, they
        are added as extra data).
    deep: Whether a [deep copy][copy.deepcopy] of the model should be performed.

Returns:
    New model instance.
```

#### `ToolAnnotations.model_dump(self, *, mode: "Literal['json', 'python'] | str" = 'python', include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'Dict[str, Any]'`

```text
!!! abstract "Usage Documentation"
    [`model_dump`](../concepts/serialization.md#python-mode)

Generate a dictionary representation of the model, optionally specifying which fields to include or exclude.

Args:
    mode: The mode in which `to_python` should run.
        If mode is 'json', the output will only contain JSON serializable types.
        If mode is 'python', the output may contain non-JSON-serializable Python objects.
    include: A set of fields to include in the output.
    exclude: A set of fields to exclude from the output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to use the field's alias in the dictionary key if defined.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is enco
... (docstring cut; full text in the package source or upstream/)
```

#### `ToolAnnotations.model_dump_json(self, *, indent: 'int | None' = None, ensure_ascii: 'bool' = False, include: 'IncEx | None' = None, exclude: 'IncEx | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, exclude_unset: 'bool' = False, exclude_defaults: 'bool' = False, exclude_none: 'bool' = False, exclude_computed_fields: 'bool' = False, round_trip: 'bool' = False, warnings: "bool | Literal['none', 'warn', 'error']" = True, fallback: 'Callable[[Any], Any] | None' = None, serialize_as_any: 'bool' = False, polymorphic_serialization: 'bool | None' = None) -> 'str'`

```text
!!! abstract "Usage Documentation"
    [`model_dump_json`](../concepts/serialization.md#json-mode)

Generates a JSON representation of the model using Pydantic's `to_json` method.

Args:
    indent: Indentation to use in the JSON output. If None is passed, the output will be compact.
    ensure_ascii: If `True`, the output is guaranteed to have all incoming non-ASCII characters escaped.
        If `False` (the default), these characters will be output as-is.
    include: Field(s) to include in the JSON output.
    exclude: Field(s) to exclude from the JSON output.
    context: Additional context to pass to the serializer.
    by_alias: Whether to serialize using field aliases.
    exclude_unset: Whether to exclude fields that have not been explicitly set.
    exclude_defaults: Whether to exclude fields that are set to their default value.
    exclude_none: Whether to exclude fields that have a value of `None`.
    exclude_computed_fields: Whether to exclude computed fields.
        While this can be useful for round-tripping, it is usually recommended to use the dedicated
        `round_trip` parameter instead.
    round_trip: If True, dumped values should be valid as input for non-idempotent types such as Json[T].
    warnings: How to handle serialization errors. False/"none" ignores them, True/"warn" logs errors,
        "error" raises a [`PydanticSerializationError`][pydantic_core.PydanticSerializationError].
    fallback: A function to call when an unknown value is encoun
... (docstring cut; full text in the package source or upstream/)
```
- `model_extra` property: Get extra fields set during validation.
- `model_fields` = deprecated_instance_property
- `model_fields_set` property: Returns the set of fields that have been explicitly set on this model instance.

#### `ToolAnnotations.model_json_schema(by_alias: 'bool | None' = None, ref_template: 'str' = '#/$defs/{model}', schema_generator: 'type[GenerateJsonSchema]' = <class 'pydantic.json_schema.GenerateJsonSchema'>, mode: 'JsonSchemaMode' = 'validation', *, union_format: "Literal['any_of', 'primitive_type_array']" = 'any_of') -> 'Dict[str, Any]'`

```text
Generates a JSON schema for a model class.

Args:
    by_alias: Whether to use field aliases as keys in the generated JSON Schema. If `None` (the default),
        aliases are used unless disabled by the configuration (i.e. `validate_by_alias=False` for validation
        schemas). An explicit value takes precedence over the configuration.
    ref_template: The reference template.
    union_format: The format to use when combining schemas from unions together. Can be one of:

        - `'any_of'`: Use the [`anyOf`](https://json-schema.org/understanding-json-schema/reference/combining#anyOf)
        keyword to combine schemas (the default).
        - `'primitive_type_array'`: Use the [`type`](https://json-schema.org/understanding-json-schema/reference/type)
        keyword as an array of strings, containing each type of the combination. If any of the schemas is not a primitive
        type (`string`, `boolean`, `null`, `integer` or `number`) or contains constraints/metadata, falls back to
        `any_of`.
    schema_generator: To override the logic used to generate the JSON schema, as a subclass of
        `GenerateJsonSchema` with your desired modifications
    mode: The mode in which to generate the schema.

Returns:
    The JSON schema for the given model class.
```

#### `ToolAnnotations.model_parametrized_name(params: 'tuple[TypeForm[Any], ...]') -> 'str'`

```text
Compute the class name for parametrizations of generic classes.

This method can be overridden to achieve a custom naming scheme for generic BaseModels.

Args:
    params: Tuple of types of the class. Given a generic class
        `Model` with 2 type variables and a concrete model `Model[str, int]`,
        the value `(str, int)` would be passed to `params`.

Returns:
    String representing the new class where `params` are passed to `cls` as type variables.

Raises:
    TypeError: Raised when trying to generate concrete names for non-generic models.
```

#### `ToolAnnotations.model_post_init(self, context: 'Any', /) -> 'None'`

```text
Override this method to perform additional initialization after `__init__` and `model_construct`.
This is useful if you want to do some validation that requires the entire model to be initialized.
```

#### `ToolAnnotations.model_rebuild(*, force: 'bool' = False, raise_errors: 'bool' = True, _parent_namespace_depth: 'int' = 2, _types_namespace: 'MappingNamespace | None' = None) -> 'bool | None'`

```text
Try to rebuild the pydantic-core schema for the model.

This may be necessary when one of the annotations is a ForwardRef which could not be resolved during
the initial attempt to build the schema, and automatic rebuilding fails.

Args:
    force: Whether to force the rebuilding of the model schema, defaults to `False`.
    raise_errors: Whether to raise errors, defaults to `True`.
    _parent_namespace_depth: The depth level of the parent namespace, defaults to 2.
    _types_namespace: The types namespace, defaults to `None`.

Returns:
    Returns `None` if the schema is already "complete" and rebuilding was not required.
    If rebuilding _was_ required, returns `True` if rebuilding was successful, otherwise `False`.
```

#### `ToolAnnotations.model_validate(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, from_attributes: 'bool | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate a pydantic model instance.

If validation fails, the resulting [`ValidationError`][pydantic_core.ValidationError] reports the
rejected locations and values. [Logfire](../integrations/logfire.md) can retain the complete validation
input and surrounding trace context for production debugging (see
[Troubleshooting validation errors](../errors/troubleshooting.md)).

Args:
    obj: The object to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    from_attributes: Whether to extract data from object attributes.
    context: Additional context to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Raises:
    ValidationError: If the object could not be validated.

Returns:
    The validated model instance.
```

#### `ToolAnnotations.model_validate_json(json_data: 'str | bytes | bytearray', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
!!! abstract "Usage Documentation"
    [JSON Parsing](../concepts/json.md#json-parsing)

Validate the given JSON data against the Pydantic model.

A [`ValidationError`][pydantic_core.ValidationError] raised here reports the rejected locations and
values, but may not retain the complete source document. Recording validations with
[Logfire](../integrations/logfire.md) keeps the complete JSON input alongside the error — see
[Troubleshooting validation errors](../errors/troubleshooting.md).

Args:
    json_data: The JSON data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.

Raises:
    ValidationError: If `json_data` is not a JSON string or the object could not be validated.
```

#### `ToolAnnotations.model_validate_strings(obj: 'Any', *, strict: 'bool | None' = None, extra: 'ExtraValues | None' = None, context: 'Any | None' = None, by_alias: 'bool | None' = None, by_name: 'bool | None' = None) -> 'Self'`

```text
Validate the given object with string data against the Pydantic model.

Args:
    obj: The object containing string data to validate.
    strict: Whether to enforce types strictly.
    extra: Whether to ignore, allow, or forbid extra data during model validation.
        See the [`extra` configuration value][pydantic.ConfigDict.extra] for details.
    context: Extra variables to pass to the validator.
    by_alias: Whether to use the field's alias when validating against the provided input data.
    by_name: Whether to use the field's name when validating against the provided input data.

Returns:
    The validated Pydantic model.
```

#### `ToolAnnotations.parse_file(path: 'str | Path', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'` (name used in intelkb)


#### `ToolAnnotations.parse_obj(obj: 'Any') -> 'Self'`


#### `ToolAnnotations.parse_raw(b: 'str | bytes', *, content_type: 'str | None' = None, encoding: 'str' = 'utf8', proto: 'DeprecatedParseProtocol | None' = None, allow_pickle: 'bool' = False) -> 'Self'`


#### `ToolAnnotations.schema(by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}') -> 'Dict[str, Any]'` (name used in intelkb)


#### `ToolAnnotations.schema_json(*, by_alias: 'bool' = True, ref_template: 'str' = '#/$defs/{model}', **dumps_kwargs: 'Any') -> 'str'`


#### `ToolAnnotations.update_forward_refs(**localns: 'Any') -> 'None'`


#### `ToolAnnotations.validate(value: 'Any') -> 'Self'` (name used in intelkb)



## Related classes (returned by the names above)

### `mcp.server.lowlevel.helper_types.ReadResourceContents` (class)

Source: `mcp/server/lowlevel/helper_types.py:5`.

Signature: `ReadResourceContents(content: str | bytes, mime_type: str | None = None, meta: dict[str, typing.Any] | None = None) -> None`

```text
Contents returned from a read_resource call.
```

Public members:


#### `ReadResourceContents.__init__(self, content: str | bytes, mime_type: str | None = None, meta: dict[str, typing.Any] | None = None) -> None` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `meta` = NoneType (name used in intelkb)
- `mime_type` = NoneType


## Modules intelkb imports from: public names

### `mcp`

- `CallToolRequest` (class): Used by the client to invoke a tool provided by the server.
- `Client` (class): A high-level MCP client for connecting to MCP servers.
- `ClientCapabilities` (class): Capabilities a client may support.
- `ClientNotification` (UnionType)
- `ClientRequest` (UnionType)
- `ClientResult` (UnionType)
- `ClientSession` (class): Client half of an MCP connection, running on a `Dispatcher`.
- `ClientSessionGroup` (class): Client for managing connections to multiple MCP servers.
- `CompleteRequest` (class): A request from the client to the server, to ask for completion options.
- `CreateMessageRequest` (class): A request from the server to sample an LLM via the client.
- `CreateMessageResult` (class): The client's response to a sampling/createMessage request from the server.
- `CreateMessageResultWithTools` (class): The client's response to a sampling/createMessage request when tools were provided.
- `ErrorData` (class): Error information for JSON-RPC error responses.
- `GetPromptRequest` (class): Used by the client to get a prompt provided by the server.
- `GetPromptResult` (class): The server's response to a prompts/get request from the client.
- `Implementation` (class): Describes the name and version of an MCP implementation (`clientInfo` / `serverInfo`).
- `IncludeContext(*args, **kwargs)` (function)
- `InitializeRequest` (class): This request is sent from the client to the server when it first connects, asking it to begin initialization.
- `InitializeResult` (class): After receiving an initialize request from the client, the server sends this response.
- `InitializedNotification` (class): This notification is sent from the client to the server after initialization has finished.
- `InputRequiredRoundsExceededError` (class): The server kept returning `InputRequiredResult` past the configured `max_rounds`.
- `InvalidUriTemplate` (class): Raised when a URI template string is malformed or unsupported.
- `JSONRPCError` (class): A response to a request that indicates an error occurred.
- `JSONRPCRequest` (class): A JSON-RPC request that expects a response.
- `JSONRPCResponse` (class): A successful (non-error) response to a request.
- `ListPromptsRequest` (class): Sent from the client to request a list of prompts and prompt templates the server has.
- `ListPromptsResult` (class): The server's response to a prompts/list request from the client.
- `ListResourcesRequest` (class): Sent from the client to request a list of resources the server has.
- `ListResourcesResult` (class): The server's response to a resources/list request from the client.
- `ListToolsResult` (class): The server's response to a tools/list request from the client.
- `LoggingLevel(*args, **kwargs)` (function)
- `LoggingMessageNotification` (class): Notification of a log message passed from server to client.
- `MCPDeprecationWarning` (class): A custom deprecation warning for the MCP SDK.
- `MCPError` (class): Exception type raised when an error arrives over an MCP connection.
- `Notification` (class): Base class for JSON-RPC notifications.
- `PingRequest` (class): A ping, issued by either the server or the client, to check that the other party is still alive. The receiver must promptly respond, or else may be disconnected.
- `ProgressNotification` (class): An out-of-band notification used to inform the receiver of a progress update for a long-running request.
- `PromptsCapability` (class): Capability for prompts operations.
- `ReadResourceRequest` (class): Sent from the client to the server, to read a specific resource URI.
- `ReadResourceResult` (class): The server's response to a resources/read request from the client.
- `Resource` (class): A known resource that the server is capable of reading.
- `ResourceUpdatedNotification` (class): A notification from the server to the client, informing it that a resource has changed and may need to be read again.
- `ResourcesCapability` (class): Capability for resources operations.
- `RootsCapability` (class): Capability for root operations.
- `SamplingCapability` (class): Sampling capability structure. Deprecated in 2026-07-28 (SEP-2577); shape unchanged.
- `SamplingContent` (UnionType)
- `SamplingContextCapability` (class): Capability for context inclusion during sampling.
- `SamplingMessage` (class): Describes a message issued to or received from an LLM API.
- `SamplingMessageContentBlock` (UnionType)
- `SamplingRole(*args, **kwargs)` (function)
- `SamplingToolsCapability` (class): Capability indicating support for tool calling during sampling.
- `ServerCapabilities` (class): Capabilities that a server may support. Not a closed set.
- `ServerNotification` (UnionType)
- `ServerRequest` (UnionType)
- `ServerResult` (UnionType)
- `ServerSession` (class): Per-request proxy for server-to-client requests and notifications.
- `SetLevelRequest` (class): A request from the client to the server, to enable or adjust logging.
- `StdioServerParameters` (class): !!! abstract "Usage Documentation"     [Models](../concepts/models.md)
- `StopReason(*args, **kwargs)` (function)
- `SubscribeRequest` (class): Sent from the client to request resources/updated notifications from the server whenever a particular resource changes.
- `Tool` (class): Definition for a tool the client can call.
- `ToolChoice` (class): Controls tool selection behavior for sampling requests (2025-11-25+).
- `ToolResultContent` (class): The result of a tool use, provided by the user back to the assistant (2025-11-25+).
- `ToolUseContent` (class): An assistant's request to invoke a tool during sampling (2025-11-25+).
- `ToolsCapability` (class): Capability for tools operations.
- `UnsubscribeRequest` (class): Sent from the client to request cancellation of resources/updated notifications from the server. This should follow a previous resources/subscribe request.
- `UriTemplate` (class): A parsed RFC 6570 URI template.
- `UrlElicitationRequiredError` (class): Specialized error for when a tool requires URL mode elicitation(s) before proceeding.
- `stdio_client(server: mcp.client.stdio.StdioServerParameters, errlog: <class 'TextIO'> = <_io.TextIOWrapper name='<stderr>' mode='w' encoding='utf-8'>) -> collections.abc.AsyncGenerator[tuple[mcp.shared._stream_protocols.ReadStream[mcp.shared.message.SessionMessage | Exception], mcp.shared._stream_protocols.WriteStream[mcp.shared.message.SessionMessage]], None]` (function): Spawns an MCP server subprocess and connects to it over stdin/stdout.
- `stdio_server(stdin: Optional[anyio.AsyncFile[str]] = None, stdout: Optional[anyio.AsyncFile[str]] = None)` (function): Serve MCP over the process's stdin and stdout.

### `mcp.client.sse`

- `McpHttpClientFactory` (class): Base class for protocol classes.
- `SessionMessage` (class): A message with specific metadata for transport-specific features.
- `create_context_streams` (class): Create context-aware memory object streams.
- `create_mcp_http_client(headers: dict[str, str] | None = None, timeout: httpx2.Timeout | None = None, auth: httpx2.Auth | None = None) -> httpx2.AsyncClient` (function): Create an httpx2 AsyncClient with the MCP transports' default timeouts.
- `logger` (Logger)
- `remove_request_params(url: str) -> str` (function)
- `request_within_origin(client: httpx2.AsyncClient, method: str, url: httpx2.URL | str, **kwargs: Any) -> httpx2.Response` (function): `client.request(...)` with the redirect handling of `stream_within_origin`.
- `resync_tracer() -> None` (function): Resync coverage tracing after a cancelled task-group join.
- `sse_client(url: str, headers: dict[str, typing.Any] | None = None, timeout: float = 5.0, sse_read_timeout: float = 300.0, httpx_client_factory: mcp.shared._httpx_utils.McpHttpClientFactory = <function create_mcp_http_client at 0x00000263334B84A0>, auth: httpx2.Auth | None = None, on_session_created: collections.abc.Callable[[str], None] | None = None)` (function): Client transport for SSE.
- `sse_within_origin(client: httpx2.AsyncClient, url: httpx2.URL | str, *, headers: dict[str, str] | None = None, max_event_size: int | None = 1048576) -> collections.abc.AsyncGenerator[httpx2.EventSource]` (function): `client.sse(url)` with the redirect handling of `stream_within_origin`.
- `types` (module)

### `mcp.client.streamable_http`

```text
Implements StreamableHTTP transport for MCP clients.
```

- `CONNECTION_CLOSED` (int)
- `ClientMessageMetadata` (class): Metadata specific to client messages.
- `ContextReceiveStream` (class): Receive-side wrapper that yields ``T`` and stores the sender's context in ``last_context``.
- `ContextSendStream` (class): Send-side wrapper that snapshots ``contextvars.copy_context()`` on every ``send()``.
- `DEFAULT_MAX_SSE_EVENT_SIZE` (int)
- `DEFAULT_RECONNECTION_DELAY_MS` (int)
- `ErrorData` (class): Error information for JSON-RPC error responses.
- `INTERNAL_ERROR` (int)
- `INVALID_REQUEST` (int)
- `JSONRPCError` (class): A response to a request that indicates an error occurred.
- `JSONRPCMessage` (UnionType)
- `JSONRPCNotification` (class): A JSON-RPC notification which does not expect a response.
- `JSONRPCRequest` (class): A JSON-RPC request that expects a response.
- `JSONRPCResponse` (class): A successful (non-error) response to a request.
- `LAST_EVENT_ID` (str)
- `MAX_RECONNECTION_ATTEMPTS` (int)
- `MCP_PROTOCOL_VERSION_HEADER` (str)
- `MCP_SESSION_ID` (str)
- `METHOD_NOT_FOUND` (int)
- `MODERN_PROTOCOL_VERSIONS` (tuple)
- `PARSE_ERROR` (int)
- `RequestContext` (class): Context for a request operation.
- `RequestId(*args, **kwargs)` (function)
- `ResumptionError` (class): Raised when resumption request is invalid.
- `SessionMessage` (class): A message with specific metadata for transport-specific features.
- `SessionMessageOrError` (UnionType)
- `StreamReader(*args, **kwargs)` (function)
- `StreamWriter(*args, **kwargs)` (function)
- `StreamableHTTPError` (class): Base exception for StreamableHTTP transport errors.
- `StreamableHTTPTransport` (class): StreamableHTTP client transport implementation.
- `TransportStreams(*args, **kwargs)` (function): Built-in immutable sequence.
- `cancelled_request_id_from_params(params: 'Mapping[str, Any] | None') -> 'RequestId | None'` (function): Read `params.requestId` from a `notifications/cancelled` (`as_request_id` shape rules).
- `create_context_streams` (class): Create context-aware memory object streams.
- `create_mcp_http_client(headers: dict[str, str] | None = None, timeout: httpx2.Timeout | None = None, auth: httpx2.Auth | None = None) -> httpx2.AsyncClient` (function): Create an httpx2 AsyncClient with the MCP transports' default timeouts.
- `jsonrpc_message_adapter` (TypeAdapter)
- `logger` (Logger)
- `redirect_location(response: httpx2.Response) -> httpx2.URL | None` (function): Where `response` redirects to, for use in a message: without userinfo, query or fragment, which can carry state that does not belong in an error or a log line. None if not a redirect.
- `request_within_origin(client: httpx2.AsyncClient, method: str, url: httpx2.URL | str, **kwargs: Any) -> httpx2.Response` (function): `client.request(...)` with the redirect handling of `stream_within_origin`.
- `resync_tracer() -> None` (function): Resync coverage tracing after a cancelled task-group join.
- `sse_within_origin(client: httpx2.AsyncClient, url: httpx2.URL | str, *, headers: dict[str, str] | None = None, max_event_size: int | None = 1048576) -> collections.abc.AsyncGenerator[httpx2.EventSource]` (function): `client.sse(url)` with the redirect handling of `stream_within_origin`.
- `stream_within_origin(client: httpx2.AsyncClient, method: str, url: httpx2.URL | str, **kwargs: Any) -> collections.abc.AsyncGenerator[httpx2.Response]` (function): `client.stream(...)`, following redirects only while they stay within the request's origin.
- `streamable_http_client(url: 'str', *, http_client: 'httpx2.AsyncClient | None' = None, terminate_on_close: 'bool' = True, max_sse_event_size: 'int | None' = 1048576) -> 'AsyncGenerator[TransportStreams, None]'` (function): Client transport for StreamableHTTP.

### `mcp.server.mcpserver`

```text
MCPServer - A more ergonomic interface for MCP servers.
```

- `AESGCMRequestStateCodec` (class): Built-in codec: AES-256-GCM under key(s) derived with HKDF-SHA256.
- `AcceptedElicitation` (class): Result when user accepts the elicitation.
- `AssistantMessage` (class): A message from the assistant.
- `Audio` (class): Helper class for returning audio from tools.
- `CancelledElicitation` (class): Result when user cancels the elicitation.
- `Context` (class): Context object providing access to MCP capabilities.
- `DEFAULT_RESOURCE_SECURITY` (ResourceSecurity)
- `DeclinedElicitation` (class): Result when user declines the elicitation.
- `Elicit` (class): A resolver's request to ask the client.
- `ElicitationResult()` (function): Create named, parameterized type aliases.
- `Extension` (class): Base class for an opt-in MCP extension. Override only the methods you need.
- `Icon` (class): An optionally-sized icon for display in a user interface (2025-11-25+).
- `Image` (class): Helper class for returning images from tools.
- `InvalidRequestState` (class): A sealed `requestState` token failed verification.
- `ListRoots` (class): A resolver's request for the client's roots via `roots/list`; the framework injects the `ListRootsResult`.
- `MCPServer` (class): Abstract base class for generic types.
- `Message` (class): Base class for all prompt messages.
- `MethodBinding` (class): A new request method an extension serves, e.g. `tasks/get`.
- `RequestStateBoundary` (class): Server middleware sealing/unsealing `requestState` at the wire boundary.
- `RequestStateCodec` (class): Authenticated crypto over the framework's request-state envelope.
- `RequestStateSecurity` (class): Policy for protecting `requestState`: codec, TTL, principal, audience.
- `Resolve` (class): Marker for `Annotated[T, Resolve(fn)]`: fill the parameter by running `fn`.
- `ResourceBinding` (class): A pre-built resource an extension contributes.
- `ResourceSecurity` (class): Security policy applied to extracted resource template parameters.
- `Sample` (class): A resolver's request to sample the client's LLM via `sampling/createMessage`.
- `ToolBinding` (class): A tool an extension contributes, plus the `_meta` to stamp on it.
- `UserMessage` (class): A message from the user.
- `authenticated_principal(ctx: 'ServerRequestContext[Any, Any]') -> 'str | None'` (function): Default principal binding: the authenticated (client, issuer, subject) identity.
- `require_client_extension(ctx: 'ServerRequestContext[Any, Any]', identifier: 'str') -> 'None'` (function): Assert the connected client declared support for `identifier`.

### `mcp.server.mcpserver.context`

- `ClientCapabilities` (class): Capabilities a client may support.
- `Context` (class): Context object providing access to MCP capabilities.
- `ElicitSchemaModelT` (TypeVar)
- `ElicitationResult()` (function): Create named, parameterized type aliases.
- `InputRequiredResult` (class): The server needs additional input before the original request can complete (2026-07-28).
- `InputResponseRequestParams` (class): Base params for client requests that can carry responses to a server's input requests (2026-07-28 multi-round-trip flow).
- `InputResponses(*args, **kwargs)` (function): dict() -> new empty dictionary dict(mapping) -> new dictionary initialized from a mapping object's     (key, value) pairs dict(iterable) -> new dictionary initialized as if via:     d = {}     for k, 
- `LifespanContextT` (TypeVar)
- `LoggingLevel(*args, **kwargs)` (function)
- `MCPDeprecationWarning` (class): A custom deprecation warning for the MCP SDK.
- `PromptsListChanged` (class): The server's prompt list changed.
- `ReadResourceContents` (class): Contents returned from a read_resource call.
- `RequestT` (TypeVar)
- `ResourceUpdated` (class): The resource at `uri` changed and may need to be read again.
- `ResourcesListChanged` (class): The server's resource list changed.
- `Self(*args, **kwds)` (function): Used to spell the type of "self" in classes.
- `ServerRequestContext` (class): Per-request context handed to lowlevel request and notification handlers.
- `SubscriptionBus` (class): Fan-out seam between event publishers and open listen streams.
- `TYPE_CHECKING` (bool)
- `ToolsListChanged` (class): The server's tool list changed.
- `UrlElicitationResult` (UnionType)
- `annotations` (_Feature)
- `elicit_url(session: 'ServerSession', message: 'str', url: 'str', elicitation_id: 'str', related_request_id: 'RequestId | None' = None) -> 'UrlElicitationResult'` (function): Elicit information from the user via out-of-band URL navigation (URL mode).
- `elicit_with_validation(session: 'ServerSession', message: 'str', schema: 'type[ElicitSchemaModelT]', related_request_id: 'RequestId | None' = None) -> 'ElicitationResult[ElicitSchemaModelT]'` (function): Elicit information from the client/user with schema validation (form mode).

### `mcp.server.mcpserver.exceptions`

```text
Custom exceptions for MCPServer.
```

- `InvalidSignature` (class): Invalid signature for use with MCPServer.
- `MCPServerError` (class): Base error for MCPServer.
- `ResourceError` (class): A resource failure you anticipated.
- `ResourceNotFoundError` (class): Resource does not exist.
- `ToolError` (class): A tool failure you anticipated.
- `UnexpectedResourceError` (class): A resource read failed with something other than `ResourceError` or `MCPError`.
- `UnexpectedToolError` (class): A tool call failed with something other than `ToolError`, `ResourceError`, or `MCPError`.

### `mcp.shared._httpx_utils`

```text
Utilities for creating and using httpx2 AsyncClient instances in the MCP transports.
```

- `MCP_DEFAULT_SSE_READ_TIMEOUT` (float)
- `MCP_DEFAULT_TIMEOUT` (float)
- `create_mcp_http_client(headers: dict[str, str] | None = None, timeout: httpx2.Timeout | None = None, auth: httpx2.Auth | None = None) -> httpx2.AsyncClient` (function): Create an httpx2 AsyncClient with the MCP transports' default timeouts.

### `mcp.types`

```text
The MCP protocol wire types, as the `mcp.types` namespace.

This module mirrors the standalone `mcp_types` package exactly (every name is the
same object), so SDK users can keep the familiar v1 spelling:

    import mcp.types as types

    types.TextContent(type="text", text="hi")

The `mcp.types.jsonrpc`, `mcp.types.methods`, and `mcp.types.version`
submodules mirror `mcp_types.jsonrpc`, `mcp_types.methods`, and
`mcp_types.version` the same way, so every supported `mcp_types` import has
an `mcp.types` spelling.

Depend on and import `mcp_types` directly instead when you only need to
(de)serialize MCP traffic and don't want the SDK's transport stack: its only
runtime dependencies are `pydantic` and `typing-extensions`.
```

- `Annotations` (class): Optional annotations the client can use to inform how objects are used or displayed.
- `AudioContent` (class): Audio provided to or from an LLM.
- `BaseMetadata` (class): Base class for entities with a programmatic name and an optional display title.
- `BlobResourceContents` (class): Binary contents of a resource.
- `CLIENT_CAPABILITIES_META_KEY` (str)
- `CLIENT_INFO_META_KEY` (str)
- `CONNECTION_CLOSED` (int)
- `CORE_RESULT_TYPES` (frozenset)
- `CacheableResult` (class): Base class for results that carry client-side caching directives (2026-07-28).
- `CallToolRequest` (class): Used by the client to invoke a tool provided by the server.
- `CallToolRequestParams` (class): Base params for client requests that can carry responses to a server's input requests (2026-07-28 multi-round-trip flow).
- `CallToolResult` (class): The server's response to a tool call.
- `CancelTaskRequest` (class): A request to cancel a task (2025-11-25 only).
- `CancelTaskRequestParams` (class): Base class for all MCP protocol types.
- `CancelTaskResult` (class): The response to a tasks/cancel request (2025-11-25 only).
- `CancelledNotification` (class): This notification can be sent by either side to indicate that it is canceling a previously-issued request.
- `CancelledNotificationParams` (class): Base class for all MCP protocol types.
- `ClientCapabilities` (class): Capabilities a client may support.
- `ClientNotification` (UnionType)
- `ClientRequest` (UnionType)
- `ClientResult` (UnionType)
- `ClientTasksCapability` (class): Capability for client tasks operations (2025-11-25 only).
- `ClientTasksRequestsCapability` (class): Specifies which request types the client can augment with tasks (2025-11-25 only).
- `CompleteRequest` (class): A request from the client to the server, to ask for completion options.
- `CompleteRequestParams` (class): Base class for all MCP protocol types.
- `CompleteResult` (class): The server's response to a completion/complete request.
- `Completion` (class): Completion information.
- `CompletionArgument` (class): The argument's information for completion requests.
- `CompletionContext` (class): Additional, optional context for completions.
- `CompletionsCapability` (class): Capability for completions operations.
- `ContentBlock` (UnionType)
- `CreateMessageRequest` (class): A request from the server to sample an LLM via the client.
- `CreateMessageRequestParams` (class): Base class for all MCP protocol types.
- `CreateMessageResult` (class): The client's response to a sampling/createMessage request from the server.
- `CreateMessageResultWithTools` (class): The client's response to a sampling/createMessage request when tools were provided.
- `CreateTaskResult` (class): A response to a task-augmented request (2025-11-25 only).
- `DEFAULT_NEGOTIATED_VERSION` (str)
- `DiscoverRequest` (class): Asks the server to advertise its supported protocol versions, capabilities, and other metadata (2026-07-28).
- `DiscoverResult` (class): The result returned by the server for a `server/discover` request (2026-07-28).
- `ElicitCompleteNotification` (class): A notification from the server to the client, informing it that a URL mode elicitation has been completed.
- `ElicitCompleteNotificationParams` (class): Parameters for elicitation completion notifications.
- `ElicitRequest` (class): A request from the server to elicit additional information from the user via the client.
- `ElicitRequestFormParams` (class): Parameters for form mode elicitation requests.
- `ElicitRequestParams` (UnionType)
- `ElicitRequestURLParams` (class): Parameters for URL mode elicitation requests.
- `ElicitRequestedSchema(*args, **kwargs)` (function): dict() -> new empty dictionary dict(mapping) -> new dictionary initialized from a mapping object's     (key, value) pairs dict(iterable) -> new dictionary initialized as if via:     d = {}     for k, 
- `ElicitResult` (class): The client's response to an elicitation request.
- `ElicitationCapability` (class): Capability for elicitation operations.
- `ElicitationRequiredErrorData` (class): Error data for the -32042 URL-elicitation-required error.
- `EmbeddedResource` (class): The contents of a resource, embedded into a prompt or tool call result.
- `EmptyResult` (class): A result that indicates success but carries no data.
- `ErrorData` (class): Error information for JSON-RPC error responses.
- `FormElicitationCapability` (class): Capability for form mode elicitation.
- `GetPromptRequest` (class): Used by the client to get a prompt provided by the server.
- `GetPromptRequestParams` (class): Base params for client requests that can carry responses to a server's input requests (2026-07-28 multi-round-trip flow).
- `GetPromptResult` (class): The server's response to a prompts/get request from the client.
- `GetTaskPayloadRequest` (class): A request to retrieve the result of a completed task (2025-11-25 only).
- `GetTaskPayloadRequestParams` (class): Parameters for a tasks/result request.
- `GetTaskPayloadResult` (class): The response to a tasks/result request (2025-11-25 only).
- `GetTaskRequest` (class): A request to retrieve the state of a task (2025-11-25 only).
- `GetTaskRequestParams` (class): Base class for all MCP protocol types.
- `GetTaskResult` (class): The response to a tasks/get request (2025-11-25 only).
- `HEADER_MISMATCH` (int)
- `INTERNAL_ERROR` (int)
- `INVALID_PARAMS` (int)
- `INVALID_REQUEST` (int)
- `Icon` (class): An optionally-sized icon for display in a user interface (2025-11-25+).
- `IconTheme(*args, **kwargs)` (function)
- `ImageContent` (class): An image provided to or from an LLM.
- `Implementation` (class): Describes the name and version of an MCP implementation (`clientInfo` / `serverInfo`).
- `IncludeContext(*args, **kwargs)` (function)
- `InitializeRequest` (class): This request is sent from the client to the server when it first connects, asking it to begin initialization.
- `InitializeRequestParams` (class): Parameters for the `initialize` request.
- `InitializeResult` (class): After receiving an initialize request from the client, the server sends this response.
- `InitializedNotification` (class): This notification is sent from the client to the server after initialization has finished.
- `InputRequest` (UnionType)
- `InputRequests(*args, **kwargs)` (function): dict() -> new empty dictionary dict(mapping) -> new dictionary initialized from a mapping object's     (key, value) pairs dict(iterable) -> new dictionary initialized as if via:     d = {}     for k, 
- `InputRequiredResult` (class): The server needs additional input before the original request can complete (2026-07-28).
- `InputResponse` (UnionType)
- `InputResponseRequestParams` (class): Base params for client requests that can carry responses to a server's input requests (2026-07-28 multi-round-trip flow).
- `InputResponses(*args, **kwargs)` (function): dict() -> new empty dictionary dict(mapping) -> new dictionary initialized from a mapping object's     (key, value) pairs dict(iterable) -> new dictionary initialized as if via:     d = {}     for k, 
- `JSONRPCError` (class): A response to a request that indicates an error occurred.
- `JSONRPCMessage` (UnionType)
- `JSONRPCNotification` (class): A JSON-RPC notification which does not expect a response.
- `JSONRPCRequest` (class): A JSON-RPC request that expects a response.
- `JSONRPCResponse` (class): A successful (non-error) response to a request.
- `JSONRPC_VERSION` (str)
- `LATEST_PROTOCOL_VERSION` (str)
- `LOG_LEVEL_META_KEY` (str)
- `ListPromptsRequest` (class): Sent from the client to request a list of prompts and prompt templates the server has.
- `ListPromptsResult` (class): The server's response to a prompts/list request from the client.
- `ListResourceTemplatesRequest` (class): Sent from the client to request a list of resource templates the server has.
- `ListResourceTemplatesResult` (class): The server's response to a resources/templates/list request from the client.
- `ListResourcesRequest` (class): Sent from the client to request a list of resources the server has.
- `ListResourcesResult` (class): The server's response to a resources/list request from the client.
- `ListRootsRequest` (class): Sent from the server to request a list of root URIs from the client. Roots allow servers to ask for specific directories or files to operate on. A common example for roots is providing a set of reposi
- `ListRootsResult` (class): The client's response to a roots/list request from the server.
- `ListTasksRequest` (class): A request to retrieve a list of tasks (2025-11-25 only).
- `ListTasksResult` (class): The response to a tasks/list request (2025-11-25 only).
- `ListToolsRequest` (class): Sent from the client to request a list of tools the server has.
- `ListToolsResult` (class): The server's response to a tools/list request from the client.
- `LoggingCapability` (class): Capability for logging operations.
- `LoggingLevel(*args, **kwargs)` (function)
- `LoggingMessageNotification` (class): Notification of a log message passed from server to client.
- `LoggingMessageNotificationParams` (class): Base class for all MCP protocol types.
- `METHOD_NOT_FOUND` (int)
- `MISSING_REQUIRED_CLIENT_CAPABILITY` (int)
- `MissingRequiredClientCapabilityErrorData` (class): Error data for the -32021 missing-required-client-capability error (2026-07-28).
- `ModelHint` (class): Hints to use for model selection.
- `ModelPreferences` (class): The server's preferences for model selection, requested of the client during sampling.
- `Notification` (class): Base class for JSON-RPC notifications.
- `NotificationParams` (class): Base class for all MCP protocol types.
- `PARSE_ERROR` (int)
- `PROTOCOL_VERSION_META_KEY` (str)
- `PaginatedRequest` (class): Base class for paginated requests, matching the schema's PaginatedRequest interface.
- `PaginatedRequestParams` (class): Base class for all MCP protocol types.
- `PaginatedResult` (class): Base class for JSON-RPC results.
- `PingRequest` (class): A ping, issued by either the server or the client, to check that the other party is still alive. The receiver must promptly respond, or else may be disconnected.
- `ProgressNotification` (class): An out-of-band notification used to inform the receiver of a progress update for a long-running request.
- `ProgressNotificationParams` (class): Parameters for progress notifications.
- `ProgressToken` (UnionType)
- `Prompt` (class): A prompt or prompt template that the server offers.
- `PromptArgument` (class): Describes an argument that a prompt can accept.
- `PromptListChangedNotification` (class): An optional notification from the server to the client, informing it that the list of prompts it offers has changed.
- `PromptMessage` (class): Describes a message returned as part of a prompt.
- `PromptReference` (class): Identifies a prompt.
- `PromptsCapability` (class): Capability for prompts operations.
- `REQUEST_TIMEOUT` (int)
- `ReadResourceRequest` (class): Sent from the client to the server, to read a specific resource URI.
- `ReadResourceRequestParams` (class): Base params for client requests that can carry responses to a server's input requests (2026-07-28 multi-round-trip flow).
- `ReadResourceResult` (class): The server's response to a resources/read request from the client.
- `RelatedTaskMetadata` (class): Associates a message with a task, via `_meta["io.modelcontextprotocol/related-task"]` (2025-11-25 only).
- `Request` (class): Base class for JSON-RPC requests.
- `RequestId(*args, **kwargs)` (function)
- `RequestParams` (class): Base class for all MCP protocol types.
- `RequestParamsMeta` (class): The `_meta` object on request params (schema name: `RequestMetaObject`).
- `Resource` (class): A known resource that the server is capable of reading.
- `ResourceContents` (class): The contents of a specific resource or sub-resource.
- `ResourceLink` (class): A resource that the server is capable of reading, included in a prompt or tool call result.
- `ResourceListChangedNotification` (class): An optional notification from the server to the client, informing it that the list of resources it can read from has changed.
- `ResourceTemplate` (class): A template description for resources available on the server.
- `ResourceTemplateReference` (class): A reference to a resource or resource template definition.
- `ResourceUpdatedNotification` (class): A notification from the server to the client, informing it that a resource has changed and may need to be read again.
- `ResourceUpdatedNotificationParams` (class): Base class for all MCP protocol types.
- `ResourcesCapability` (class): Capability for resources operations.
- `Result` (class): Base class for JSON-RPC results.
- `ResultType(*args, **kwargs)` (function)
- `Role(*args, **kwargs)` (function)
- `Root` (class): Represents a root directory or file that the server can operate on.
- `RootsCapability` (class): Capability for root operations.
- `RootsListChangedNotification` (class): A notification from the client to the server, informing it that the list of roots has changed.
- `SERVER_INFO_META_KEY` (str)
- `SamplingCapability` (class): Sampling capability structure. Deprecated in 2026-07-28 (SEP-2577); shape unchanged.
- `SamplingContent` (UnionType)
- `SamplingContextCapability` (class): Capability for context inclusion during sampling.
- `SamplingMessage` (class): Describes a message issued to or received from an LLM API.
- `SamplingMessageContentBlock` (UnionType)
- `SamplingToolsCapability` (class): Capability indicating support for tool calling during sampling.
- `ServerCapabilities` (class): Capabilities that a server may support. Not a closed set.
- `ServerNotification` (UnionType)
- `ServerRequest` (UnionType)
- `ServerResult` (UnionType)
- `ServerTasksCapability` (class): Capability for server tasks operations (2025-11-25 only).
- `ServerTasksRequestsCapability` (class): Specifies which request types the server can augment with tasks (2025-11-25 only).
- `SetLevelRequest` (class): A request from the client to the server, to enable or adjust logging.
- `SetLevelRequestParams` (class): Parameters for setting the logging level.
- `StopReason(*args, **kwargs)` (function)
- `SubscribeRequest` (class): Sent from the client to request resources/updated notifications from the server whenever a particular resource changes.
- `SubscribeRequestParams` (class): Parameters for subscribing to a resource.
- `SubscriptionFilter` (class): The set of notification types a client opts in to via `subscriptions/listen` (2026-07-28).
- `SubscriptionsAcknowledgedNotification` (class): First message on a `subscriptions/listen` stream: acknowledges the subscription and reports which notification types the server will honor (2026-07-28).
- `SubscriptionsAcknowledgedNotificationParams` (class): Base class for all MCP protocol types.
- `SubscriptionsListenRequest` (class): Opens a long-lived channel for receiving notifications outside the context of a specific request (2026-07-28).
- `SubscriptionsListenRequestParams` (class): Base class for all MCP protocol types.
- `SubscriptionsListenResult` (class): Signals that a `subscriptions/listen` stream has ended gracefully (2026-07-28).
- `Task` (class): Data associated with a task (2025-11-25 only).
- `TaskMetadata` (class): Metadata for augmenting a request with task execution (the `task` params field; 2025-11-25 only).
- `TaskStatus(*args, **kwargs)` (function)
- `TaskStatusNotification` (class): An optional notification informing the requestor that a task's status has changed (2025-11-25 only).
- `TaskStatusNotificationParams` (class): Parameters for a `notifications/tasks/status` notification.
- `TasksCallCapability` (class): Capability for task-augmented tools/call requests (2025-11-25 only).
- `TasksCancelCapability` (class): Capability for tasks cancel operations (2025-11-25 only).
- `TasksCreateElicitationCapability` (class): Capability for task-augmented elicitation/create requests (2025-11-25 only).
- `TasksCreateMessageCapability` (class): Capability for task-augmented sampling/createMessage requests (2025-11-25 only).
- `TasksElicitationCapability` (class): Capability for task-augmented elicitation operations (2025-11-25 only).
- `TasksListCapability` (class): Capability for tasks listing operations (2025-11-25 only).
- `TasksSamplingCapability` (class): Capability for task-augmented sampling operations (2025-11-25 only).
- `TasksToolsCapability` (class): Capability for task-augmented tool operations (2025-11-25 only).
- `TextContent` (class): Text provided to or from an LLM.
- `TextResourceContents` (class): Text contents of a resource.
- `Tool` (class): Definition for a tool the client can call.
- `ToolAnnotations` (class): Additional properties describing a Tool to clients.
- `ToolChoice` (class): Controls tool selection behavior for sampling requests (2025-11-25+).
- `ToolExecution` (class): Execution-related properties for a tool (2025-11-25 only).
- `ToolListChangedNotification` (class): An optional notification from the server to the client, informing it that the list of tools it offers has changed.
- `ToolResultContent` (class): The result of a tool use, provided by the user back to the assistant (2025-11-25+).
- `ToolUseContent` (class): An assistant's request to invoke a tool during sampling (2025-11-25+).
- `ToolsCapability` (class): Capability for tools operations.
- `UNSUPPORTED_PROTOCOL_VERSION` (int)
- `URL_ELICITATION_REQUIRED` (int)
- `UnsubscribeRequest` (class): Sent from the client to request cancellation of resources/updated notifications from the server. This should follow a previous resources/subscribe request.
- `UnsubscribeRequestParams` (class): Parameters for a resources/unsubscribe request.
- `UnsupportedProtocolVersionErrorData` (class): Error data for the -32022 unsupported-protocol-version error (2026-07-28).
- `UrlElicitationCapability` (class): Capability for URL mode elicitation (2025-11-25+).
- `client_notification_adapter` (TypeAdapter)
- `client_request_adapter` (TypeAdapter)
- `client_result_adapter` (TypeAdapter)
- `jsonrpc_message_adapter` (TypeAdapter)
- `server_notification_adapter` (TypeAdapter)
- `server_request_adapter` (TypeAdapter)
- `server_result_adapter` (TypeAdapter)

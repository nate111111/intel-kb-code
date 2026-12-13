# httpx 0.29.0: API reference for intelkb

- Package: `httpx` version **0.29.0** (installed in the build venv; the bundle locks the same version)
- Import as: `httpx`
- Licence: BSD-3-Clause
- Summary: The next generation HTTP client.
- Changelog: https://github.com/encode/httpx/blob/master/CHANGELOG.md
- Documentation: https://www.python-httpx.org
- Homepage: https://github.com/encode/httpx
- Source: https://github.com/encode/httpx

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/httpx/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `httpx` | intelkb/confluence.py:15, intelkb/doctor.py:7, intelkb/embed.py:22, intelkb/gitops.py:17, intelkb/llm.py:11, intelkb/ocr.py:12, intelkb/tracing.py:36, intelkb/watchdog.py:102 |
| `httpx.BaseTransport` | intelkb/tracing.py:75, intelkb/tracing.py:89 |
| `httpx.Client` | intelkb/tracing.py:79, intelkb/tracing.py:225 |
| `httpx.HTTPError` | intelkb/llm.py:361 |
| `httpx.HTTPStatusError` | intelkb/confluence.py:101, intelkb/tracing.py:228 |
| `httpx.NetworkError` | intelkb/confluence.py:63 |
| `httpx.RemoteProtocolError` | intelkb/confluence.py:63 |
| `httpx.Response` | intelkb/confluence.py:39, intelkb/confluence.py:54 |
| `httpx.TimeoutException` | intelkb/confluence.py:63 |
| `httpx.get` | intelkb/confluence.py:60, intelkb/doctor.py:18, intelkb/gitops.py:306, intelkb/gitops.py:315, intelkb/gitops.py:321, intelkb/gitops.py:327, intelkb/tracing.py:381, intelkb/watchdog.py:103 |
| `httpx.patch` | intelkb/gitops.py:366, intelkb/gitops.py:379 |
| `httpx.post` | intelkb/embed.py:105, intelkb/gitops.py:276, intelkb/gitops.py:283, intelkb/gitops.py:290, intelkb/gitops.py:296, intelkb/gitops.py:375, intelkb/llm.py:329, intelkb/llm.py:332, intelkb/ocr.py:39, intelkb/ocr.py:88 |
| `httpx.put` | intelkb/gitops.py:361, intelkb/gitops.py:372 |

## Names intelkb uses

### `httpx.BaseTransport` (class)


Signature: `BaseTransport()`

Public members:


#### `BaseTransport.__init__(self, /, *args, **kwargs)` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `BaseTransport.close(self) -> 'None'` (name used in intelkb)


#### `BaseTransport.handle_request(self, request: 'Request') -> 'Response'`

```text
Send a single HTTP request and return a response.

Developers shouldn't typically ever need to call into this API directly,
since the Client class provides all the higher level user-facing API
niceties.

In order to properly release any network resources, the response
stream should *either* be consumed immediately, with a call to
`response.stream.read()`, or else the `handle_request` call should
be followed with a try/finally block to ensuring the stream is
always closed.

Example usage:

    with httpx.HTTPTransport() as transport:
        req = httpx.Request(
            method=b"GET",
            url=(b"https", b"www.example.com", 443, b"/"),
            headers=[(b"Host", b"www.example.com")],
        )
        resp = transport.handle_request(req)
        body = resp.stream.read()
        print(resp.status_code, resp.headers, body)


Takes a `Request` instance as the only argument.

Returns a `Response` instance.
```

### `httpx.Client` (class)


Signature: `Client(*, auth: 'AuthTypes | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, verify: 'ssl.SSLContext | str | bool' = True, cert: 'CertTypes | None' = None, trust_env: 'bool' = True, http1: 'bool' = True, http2: 'bool' = False, proxy: 'ProxyTypes | None' = None, mounts: 'None | typing.Mapping[str, BaseTransport | None]' = None, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), follow_redirects: 'bool' = False, limits: 'Limits' = Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=5.0), max_redirects: 'int' = 20, event_hooks: 'None | typing.Mapping[str, list[EventHook]]' = None, base_url: 'URL | str' = '', transport: 'BaseTransport | None' = None, default_encoding: 'str | typing.Callable[[bytes], str]' = 'utf-8') -> 'None'`

```text
An HTTP client, with connection pooling, HTTP/2, redirects, cookie persistence, etc.

It can be shared between threads.

Usage:

'''python
>>> client = httpx.Client()
>>> response = client.get('https://example.org')
'''

**Parameters:**

* **auth** - *(optional)* An authentication class to use when sending
requests.
* **params** - *(optional)* Query parameters to include in request URLs, as
a string, dictionary, or sequence of two-tuples.
* **headers** - *(optional)* Dictionary of HTTP headers to include when
sending requests.
* **cookies** - *(optional)* Dictionary of Cookie items to include when
sending requests.
* **verify** - *(optional)* Either `True` to use an SSL context with the
default CA bundle, `False` to disable verification, or an instance of
`ssl.SSLContext` to use a custom context.
* **http2** - *(optional)* A boolean indicating if HTTP/2 support should be
enabled. Defaults to `False`.
* **proxy** - *(optional)* A proxy URL where all the traffic should be routed.
* **timeout** - *(optional)* The timeout configuration to use when sending
requests.
* **limits** - *(optional)* The limits configuration to use.
* **max_redirects** - *(optional)* The maximum number of redirect responses
that should be followed.
* **base_url** - *(optional)* A URL to use as the base when building
request URLs.
* **transport** - *(optional)* A transport class to use for sending requests
over the network.
* **trust_env** - *(optional)* Enables or disables usage of environment
variables for configuration.
* **default_encoding** - *(optional)* The default encoding to use for decoding
response text, if no charset information is included in a response Content-Type
header. Set to a callable for automatic character set detection. Default: "utf-8".
```

Public members:


#### `Client.__init__(self, *, auth: 'AuthTypes | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, verify: 'ssl.SSLContext | str | bool' = True, cert: 'CertTypes | None' = None, trust_env: 'bool' = True, http1: 'bool' = True, http2: 'bool' = False, proxy: 'ProxyTypes | None' = None, mounts: 'None | typing.Mapping[str, BaseTransport | None]' = None, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), follow_redirects: 'bool' = False, limits: 'Limits' = Limits(max_connections=100, max_keepalive_connections=20, keepalive_expiry=5.0), max_redirects: 'int' = 20, event_hooks: 'None | typing.Mapping[str, list[EventHook]]' = None, base_url: 'URL | str' = '', transport: 'BaseTransport | None' = None, default_encoding: 'str | typing.Callable[[bytes], str]' = 'utf-8') -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```
- `auth` property (name used in intelkb): Authentication class used when none is passed at the request-level.
- `base_url` property (name used in intelkb): Base URL to use when sending requests with relative URLs.

#### `Client.build_request(self, method: 'str', url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Request'`

```text
Build and return a request instance.

* The `params`, `headers` and `cookies` arguments
are merged with any values set on the client.
* The `url` argument is merged with any `base_url` set on the client.

See also: [Request instances][0]

[0]: /advanced/clients/#request-instances
```

#### `Client.close(self) -> 'None'` (name used in intelkb)

```text
Close transport and proxies.
```
- `cookies` property: Cookie values to include when sending requests.

#### `Client.delete(self, url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Send a `DELETE` request.

**Parameters**: See `httpx.request`.
```
- `event_hooks` property

#### `Client.get(self, url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault | None' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Send a `GET` request.

**Parameters**: See `httpx.request`.
```

#### `Client.head(self, url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'`

```text
Send a `HEAD` request.

**Parameters**: See `httpx.request`.
```
- `headers` property (name used in intelkb): HTTP headers to include when sending requests.
- `is_closed` property: Check if the client being closed

#### `Client.options(self, url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'`

```text
Send an `OPTIONS` request.

**Parameters**: See `httpx.request`.
```
- `params` property: Query parameters to include in the URL when sending requests.

#### `Client.patch(self, url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Send a `PATCH` request.

**Parameters**: See `httpx.request`.
```

#### `Client.post(self, url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Send a `POST` request.

**Parameters**: See `httpx.request`.
```

#### `Client.put(self, url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Send a `PUT` request.

**Parameters**: See `httpx.request`.
```

#### `Client.request(self, method: 'str', url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault | None' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'Response'` (name used in intelkb)

```text
Build and send a request.

Equivalent to:

'''python
request = client.build_request(...)
response = client.send(request, ...)
'''

See `Client.build_request()`, `Client.send()` and
[Merging of configuration][0] for how the various parameters
are merged with client-level configuration.

[0]: /advanced/clients/#merging-of-configuration
```

#### `Client.send(self, request: 'Request', *, stream: 'bool' = False, auth: 'AuthTypes | UseClientDefault | None' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>) -> 'Response'` (name used in intelkb)

```text
Send a request.

The request is sent as-is, unmodified.

Typically you'll want to build one with `Client.build_request()`
so that any client-level configuration is merged into the request,
but passing an explicit `httpx.Request()` is supported as well.

See also: [Request instances][0]

[0]: /advanced/clients/#request-instances
```

#### `Client.stream(self, method: 'str', url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | UseClientDefault | None' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, follow_redirects: 'bool | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, timeout: 'TimeoutTypes | UseClientDefault' = <httpx._client.UseClientDefault object at 0x00000174AB7C6AE0>, extensions: 'RequestExtensions | None' = None) -> 'typing.Iterator[Response]'`

```text
Alternative to `httpx.request()` that streams the response body
instead of loading it into memory at once.

**Parameters**: See `httpx.request`.

See also: [Streaming Responses][0]

[0]: /quickstart#streaming-responses
```
- `timeout` property (name used in intelkb)
- `trust_env` property

### `httpx.HTTPError` (class)


Signature: `HTTPError(message: 'str') -> 'None'`

```text
Base class for `RequestError` and `HTTPStatusError`.

Useful for `try...except` blocks when issuing a request,
and then calling `.raise_for_status()`.

For example:

'''
try:
    response = httpx.get("https://www.example.com")
    response.raise_for_status()
except httpx.HTTPError as exc:
    print(f"HTTP Exception for {exc.request.url} - {exc}")
'''
```

Public members:


#### `HTTPError.__init__(self, message: 'str') -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `HTTPError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `request` property (name used in intelkb)

#### `HTTPError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `httpx.HTTPStatusError` (class)


Signature: `HTTPStatusError(message: 'str', *, request: 'Request', response: 'Response') -> 'None'`

```text
The response had an error HTTP status of 4xx or 5xx.

May be raised when calling `response.raise_for_status()`
```

Public members:


#### `HTTPStatusError.__init__(self, message: 'str', *, request: 'Request', response: 'Response') -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `HTTPStatusError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `request` property (name used in intelkb)

#### `HTTPStatusError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `httpx.NetworkError` (class)


Signature: `NetworkError(message: 'str', *, request: 'Request | None' = None) -> 'None'`

```text
The base class for network-related errors.

An error occurred while interacting with the network.
```

Public members:


#### `NetworkError.__init__(self, message: 'str', *, request: 'Request | None' = None) -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `NetworkError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `request` property (name used in intelkb)

#### `NetworkError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `httpx.RemoteProtocolError` (class)


Signature: `RemoteProtocolError(message: 'str', *, request: 'Request | None' = None) -> 'None'`

```text
The protocol was violated by the server.

For example, returning malformed HTTP.
```

Public members:


#### `RemoteProtocolError.__init__(self, message: 'str', *, request: 'Request | None' = None) -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `RemoteProtocolError.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `request` property (name used in intelkb)

#### `RemoteProtocolError.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `httpx.Response` (class)


Signature: `Response(status_code: 'int', *, headers: 'HeaderTypes | None' = None, content: 'ResponseContent | None' = None, text: 'str | None' = None, html: 'str | None' = None, json: 'typing.Any' = None, stream: 'SyncByteStream | AsyncByteStream | None' = None, request: 'Request | None' = None, extensions: 'ResponseExtensions | None' = None, history: 'list[Response] | None' = None, default_encoding: 'str | typing.Callable[[bytes], str]' = 'utf-8') -> 'None'`

Public members:


#### `Response.__init__(self, status_code: 'int', *, headers: 'HeaderTypes | None' = None, content: 'ResponseContent | None' = None, text: 'str | None' = None, html: 'str | None' = None, json: 'typing.Any' = None, stream: 'SyncByteStream | AsyncByteStream | None' = None, request: 'Request | None' = None, extensions: 'ResponseExtensions | None' = None, history: 'list[Response] | None' = None, default_encoding: 'str | typing.Callable[[bytes], str]' = 'utf-8') -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `Response.aclose(self) -> 'None'`

```text
Close the response and release the connection.
Automatically called if the response body is read to completion.
```

#### `Response.aiter_bytes(self, chunk_size: 'int | None' = None) -> 'typing.AsyncIterator[bytes]'`

```text
A byte-iterator over the decoded response content.
This allows us to handle gzip, deflate, brotli, and zstd encoded responses.
```

#### `Response.aiter_lines(self) -> 'typing.AsyncIterator[str]'`


#### `Response.aiter_raw(self, chunk_size: 'int | None' = None) -> 'typing.AsyncIterator[bytes]'`

```text
A byte-iterator over the raw response content.
```

#### `Response.aiter_text(self, chunk_size: 'int | None' = None) -> 'typing.AsyncIterator[str]'`

```text
A str-iterator over the decoded response content
that handles both gzip, deflate, etc but also detects the content's
string encoding.
```

#### `Response.aread(self) -> 'bytes'`

```text
Read and return the response content.
```
- `charset_encoding` property: Return the encoding, as specified by the Content-Type header.

#### `Response.close(self) -> 'None'` (name used in intelkb)

```text
Close the response and release the connection.
Automatically called if the response body is read to completion.
```
- `content` property (name used in intelkb)
- `cookies` property
- `elapsed` property: Returns the time taken for the complete request/response cycle to complete.
- `encoding` property (name used in intelkb): Return an encoding to use for decoding the byte content into text. The priority for determining this is given by...
- `has_redirect_location` property: Returns True for 3xx responses with a properly formed URL redirection, `False` otherwise.
- `http_version` property
- `is_client_error` property: A property which is `True` for 4xx status codes, `False` otherwise.
- `is_error` property: A property which is `True` for 4xx and 5xx status codes, `False` otherwise.
- `is_informational` property: A property which is `True` for 1xx status codes, `False` otherwise.
- `is_redirect` property: A property which is `True` for 3xx status codes, `False` otherwise.
- `is_server_error` property: A property which is `True` for 5xx status codes, `False` otherwise.
- `is_success` property: A property which is `True` for 2xx status codes, `False` otherwise.

#### `Response.iter_bytes(self, chunk_size: 'int | None' = None) -> 'typing.Iterator[bytes]'`

```text
A byte-iterator over the decoded response content.
This allows us to handle gzip, deflate, brotli, and zstd encoded responses.
```

#### `Response.iter_lines(self) -> 'typing.Iterator[str]'`


#### `Response.iter_raw(self, chunk_size: 'int | None' = None) -> 'typing.Iterator[bytes]'`

```text
A byte-iterator over the raw response content.
```

#### `Response.iter_text(self, chunk_size: 'int | None' = None) -> 'typing.Iterator[str]'`

```text
A str-iterator over the decoded response content
that handles both gzip, deflate, etc but also detects the content's
string encoding.
```

#### `Response.json(self, **kwargs: 'typing.Any') -> 'typing.Any'` (name used in intelkb)

- `links` property: Returns the parsed header links of the response, if any
- `num_bytes_downloaded` property

#### `Response.raise_for_status(self) -> 'Response'` (name used in intelkb)

```text
Raise the `HTTPStatusError` if one occurred.
```

#### `Response.read(self) -> 'bytes'` (name used in intelkb)

```text
Read and return the response content.
```
- `reason_phrase` property
- `request` property (name used in intelkb): Returns the request instance associated to the current response.
- `text` property (name used in intelkb)
- `url` property (name used in intelkb): Returns the URL for which the request was made.

### `httpx.TimeoutException` (class)


Signature: `TimeoutException(message: 'str', *, request: 'Request | None' = None) -> 'None'`

```text
The base class for timeout errors.

An operation has timed out.
```

Public members:


#### `TimeoutException.__init__(self, message: 'str', *, request: 'Request | None' = None) -> 'None'` (name used in intelkb)

```text
Initialize self.  See help(type(self)) for accurate signature.
```

#### `TimeoutException.add_note(...)`

```text
Exception.add_note(note) --
add a note to the exception
```
- `args` = getset_descriptor (name used in intelkb)
- `request` property (name used in intelkb)

#### `TimeoutException.with_traceback(...)`

```text
Exception.with_traceback(tb) --
set self.__traceback__ to tb and return self.
```

### `httpx.get` (function)

Source: `httpx/_api.py:174`.

Signature: `get(url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'`

```text
Sends a `GET` request.

**Parameters**: See `httpx.request`.

Note that the `data`, `files`, `json` and `content` parameters are not available
on this function, as `GET` requests should not include a request body.
```

### `httpx.patch` (function)

Source: `httpx/_api.py:364`.

Signature: `patch(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'`

```text
Sends a `PATCH` request.

**Parameters**: See `httpx.request`.
```

### `httpx.post` (function)

Source: `httpx/_api.py:282`.

Signature: `post(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'`

```text
Sends a `POST` request.

**Parameters**: See `httpx.request`.
```

### `httpx.put` (function)

Source: `httpx/_api.py:323`.

Signature: `put(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'`

```text
Sends a `PUT` request.

**Parameters**: See `httpx.request`.
```


## Modules intelkb imports from: public names

### `httpx`

- `ASGITransport` (class): A custom AsyncTransport that handles sending requests directly to an ASGI app.
- `AsyncBaseTransport` (class)
- `AsyncByteStream` (class)
- `AsyncClient` (class): An asynchronous HTTP client, with connection pooling, HTTP/2, redirects, cookie persistence, etc.
- `AsyncHTTPTransport` (class)
- `Auth` (class): Base class for all authentication schemes.
- `BaseTransport` (class)
- `BasicAuth` (class): Allows the 'auth' argument to be passed as a (username, password) pair, and uses HTTP Basic authentication.
- `ByteStream` (class)
- `Client` (class): An HTTP client, with connection pooling, HTTP/2, redirects, cookie persistence, etc.
- `CloseError` (class): Failed to close a connection.
- `ConnectError` (class): Failed to establish a connection.
- `ConnectTimeout` (class): Timed out while connecting to the host.
- `CookieConflict` (class): Attempted to lookup a cookie by name, but multiple cookies existed.
- `Cookies` (class): HTTP Cookies, as a mutable mapping.
- `DecodingError` (class): Decoding of the response failed, due to a malformed encoding.
- `DigestAuth` (class): Base class for all authentication schemes.
- `FunctionAuth` (class): Allows the 'auth' argument to be passed as a simple callable function, that takes the request, and returns a new, modified request.
- `HTTPError` (class): Base class for `RequestError` and `HTTPStatusError`.
- `HTTPStatusError` (class): The response had an error HTTP status of 4xx or 5xx.
- `HTTPTransport` (class)
- `Headers` (class): HTTP headers, as a case-insensitive multi-dict.
- `InvalidURL` (class): URL is improperly formed or cannot be parsed.
- `Limits` (class): Configuration for limits to various client behaviors.
- `LocalProtocolError` (class): A protocol was violated by the client.
- `MockTransport` (class)
- `NetRCAuth` (class): Use a 'netrc' file to lookup basic auth credentials based on the url host.
- `NetworkError` (class): The base class for network-related errors.
- `PoolTimeout` (class): Timed out waiting to acquire a connection from the pool.
- `ProtocolError` (class): The protocol was violated.
- `Proxy` (class)
- `ProxyError` (class): An error occurred while establishing a proxy connection.
- `QueryParams` (class): URL query parameters, as a multi-dict.
- `ReadError` (class): Failed to receive data from the network.
- `ReadTimeout` (class): Timed out while receiving data from the host.
- `RemoteProtocolError` (class): The protocol was violated by the server.
- `Request` (class)
- `RequestError` (class): Base class for all exceptions that may occur when issuing a `.request()`.
- `RequestNotRead` (class): Attempted to access streaming request content, without having called `read()`.
- `Response` (class)
- `ResponseNotRead` (class): Attempted to access streaming response content, without having called `read()`.
- `StreamClosed` (class): Attempted to read or stream response content, but the request has been closed.
- `StreamConsumed` (class): Attempted to read or stream content, but the content has already been streamed.
- `StreamError` (class): The base class for stream exceptions.
- `SyncByteStream` (class)
- `Timeout` (class): Timeout configuration.
- `TimeoutException` (class): The base class for timeout errors.
- `TooManyRedirects` (class): Too many redirects.
- `TransportError` (class): Base class for all exceptions that occur at the level of the Transport API.
- `URL` (class): url = httpx.URL("HTTPS://jo%40email.com:a%20secret@müller.de:1234/pa%20th?search=ab#anchorlink")
- `USE_CLIENT_DEFAULT` (UseClientDefault)
- `UnsupportedProtocol` (class): Attempted to make a request to an unsupported protocol.
- `WSGITransport` (class): A custom transport that handles sending requests directly to an WSGI app. The simplest way to use this functionality is to use the `app` argument.
- `WriteError` (class): Failed to send data through the network.
- `WriteTimeout` (class): Timed out while sending data to the host.
- `codes` (class): HTTP status codes and reason phrases
- `create_ssl_context(verify: 'ssl.SSLContext | str | bool' = True, cert: 'CertTypes | None' = None, trust_env: 'bool' = True) -> 'ssl.SSLContext'` (function)
- `delete(url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), verify: 'ssl.SSLContext | str | bool' = True, trust_env: 'bool' = True) -> 'Response'` (function): Sends a `DELETE` request.
- `get(url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends a `GET` request.
- `head(url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends a `HEAD` request.
- `main(*args: 't.Any', **kwargs: 't.Any') -> 't.Any'` (function): An HTTP command line client. Sends a request and displays the response.
- `options(url: 'URL | str', *, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends an `OPTIONS` request.
- `patch(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends a `PATCH` request.
- `post(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends a `POST` request.
- `put(url: 'URL | str', *, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, params: 'QueryParamTypes | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), trust_env: 'bool' = True) -> 'Response'` (function): Sends a `PUT` request.
- `request(method: 'str', url: 'URL | str', *, params: 'QueryParamTypes | None' = None, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, trust_env: 'bool' = True) -> 'Response'` (function): Sends an HTTP request.
- `stream(method: 'str', url: 'URL | str', *, params: 'QueryParamTypes | None' = None, content: 'RequestContent | None' = None, data: 'RequestData | None' = None, files: 'RequestFiles | None' = None, json: 'typing.Any | None' = None, headers: 'HeaderTypes | None' = None, cookies: 'CookieTypes | None' = None, auth: 'AuthTypes | None' = None, proxy: 'ProxyTypes | None' = None, timeout: 'TimeoutTypes' = Timeout(timeout=5.0), follow_redirects: 'bool' = False, verify: 'ssl.SSLContext | str | bool' = True, trust_env: 'bool' = True) -> 'typing.Iterator[Response]'` (function): Alternative to `httpx.request()` that streams the response body instead of loading it into memory at once.

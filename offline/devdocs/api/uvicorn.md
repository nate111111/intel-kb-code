# uvicorn 0.55.0: API reference for intelkb

- Package: `uvicorn` version **0.55.0** (installed in the build venv; the bundle locks the same version)
- Import as: `uvicorn`
- Licence: BSD-3-Clause
- Summary: The lightning-fast ASGI server.
- Changelog: https://github.com/Kludex/uvicorn/releases
- Funding: https://github.com/sponsors/Kludex
- Homepage: https://uvicorn.dev/
- Source: https://github.com/Kludex/uvicorn

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/uvicorn/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `uvicorn` | intelkb/server.py:886 |
| `uvicorn.run` | intelkb/server.py:893 |

## Names intelkb uses

### `uvicorn.run` (function)

Defined as `uvicorn.main.run` in `uvicorn/main.py:514`.

Signature: `run(app: 'ASGIApplication | Callable[..., Any] | str', *, host: 'str' = '127.0.0.1', port: 'int' = 8000, uds: 'str | None' = None, fd: 'int | None' = None, loop: 'LoopFactoryType | str' = 'auto', http: 'type[asyncio.Protocol] | HTTPProtocolType | str' = 'auto', http2: 'bool' = False, ws: 'type[asyncio.Protocol] | WSProtocolType | str' = 'auto', ws_max_size: 'int' = 16777216, ws_max_queue: 'int' = 32, ws_ping_interval: 'float | None' = 20.0, ws_ping_timeout: 'float | None' = 20.0, ws_per_message_deflate: 'bool' = True, lifespan: 'LifespanType' = 'auto', interface: 'InterfaceType' = 'auto', reload: 'bool' = False, reload_dirs: 'list[str] | str | None' = None, reload_includes: 'list[str] | str | None' = None, reload_excludes: 'list[str] | str | None' = None, reload_delay: 'float' = 0.25, workers: 'int | None' = None, env_file: 'str | os.PathLike[str] | None' = None, log_config: 'dict[str, Any] | str | os.PathLike[str] | RawConfigParser | IO[Any] | None' = {'version': 1, 'disable_existing_loggers': False, 'formatters': {'default': {'()': 'uvicorn.logging.DefaultFormatter', 'fmt': '%(levelprefix)s %(message)s', 'use_colors': None}, 'access': {'()': 'uvicorn.logging.AccessFormatter', 'fmt': '%(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s'}}, 'handlers': {'default': {'formatter': 'default', 'class': 'logging.StreamHandler', 'stream': 'ext://sys.stderr'}, 'access': {'formatter': 'access', 'class': 'logging.StreamHandler', 'stream': 'ext://sys.stdout'}}, 'loggers': {'uvicorn': {'handlers': ['default'], 'level': 'INFO', 'propagate': False}, 'uvicorn.error': {'level': 'INFO'}, 'uvicorn.access': {'handlers': ['access'], 'level': 'INFO', 'propagate': False}}}, log_level: 'str | int | None' = None, access_log: 'bool' = True, proxy_headers: 'bool' = True, server_header: 'bool' = True, date_header: 'bool' = True, forwarded_allow_ips: 'list[str] | str | None' = None, root_path: 'str' = '', limit_concurrency: 'int | None' = None, backlog: 'int' = 2048, limit_max_requests: 'int | None' = None, limit_max_requests_jitter: 'int' = 0, timeout_keep_alive: 'int' = 5, timeout_graceful_shutdown: 'int | None' = None, timeout_worker_healthcheck: 'int' = 5, ssl_keyfile: 'str | os.PathLike[str] | None' = None, ssl_certfile: 'str | os.PathLike[str] | None' = None, ssl_keyfile_password: 'str | None' = None, ssl_version: 'int' = <_SSLMethod.PROTOCOL_TLS_SERVER: 17>, ssl_cert_reqs: 'int' = <VerifyMode.CERT_NONE: 0>, ssl_ca_certs: 'str | os.PathLike[str] | None' = None, ssl_ciphers: 'str | None' = None, ssl_context_factory: 'Callable[[Config, Callable[[], ssl.SSLContext]], ssl.SSLContext] | None' = None, headers: 'list[tuple[str, str]] | None' = None, use_colors: 'bool | None' = None, app_dir: 'str | None' = None, factory: 'bool' = False, h11_max_incomplete_event_size: 'int | None' = None, reset_contextvars: 'bool' = False) -> 'None'`


## Modules intelkb imports from: public names

### `uvicorn`

- `Config` (class)
- `Server` (class)
- `main(*args: 't.Any', **kwargs: 't.Any') -> 't.Any'` (function)
- `run(app: 'ASGIApplication | Callable[..., Any] | str', *, host: 'str' = '127.0.0.1', port: 'int' = 8000, uds: 'str | None' = None, fd: 'int | None' = None, loop: 'LoopFactoryType | str' = 'auto', http: 'type[asyncio.Protocol] | HTTPProtocolType | str' = 'auto', http2: 'bool' = False, ws: 'type[asyncio.Protocol] | WSProtocolType | str' = 'auto', ws_max_size: 'int' = 16777216, ws_max_queue: 'int' = 32, ws_ping_interval: 'float | None' = 20.0, ws_ping_timeout: 'float | None' = 20.0, ws_per_message_deflate: 'bool' = True, lifespan: 'LifespanType' = 'auto', interface: 'InterfaceType' = 'auto', reload: 'bool' = False, reload_dirs: 'list[str] | str | None' = None, reload_includes: 'list[str] | str | None' = None, reload_excludes: 'list[str] | str | None' = None, reload_delay: 'float' = 0.25, workers: 'int | None' = None, env_file: 'str | os.PathLike[str] | None' = None, log_config: 'dict[str, Any] | str | os.PathLike[str] | RawConfigParser | IO[Any] | None' = {'version': 1, 'disable_existing_loggers': False, 'formatters': {'default': {'()': 'uvicorn.logging.DefaultFormatter', 'fmt': '%(levelprefix)s %(message)s', 'use_colors': None}, 'access': {'()': 'uvicorn.logging.AccessFormatter', 'fmt': '%(levelprefix)s %(client_addr)s - "%(request_line)s" %(status_code)s'}}, 'handlers': {'default': {'formatter': 'default', 'class': 'logging.StreamHandler', 'stream': 'ext://sys.stderr'}, 'access': {'formatter': 'access', 'class': 'logging.StreamHandler', 'stream': 'ext://sys.stdout'}}, 'loggers': {'uvicorn': {'handlers': ['default'], 'level': 'INFO', 'propagate': False}, 'uvicorn.error': {'level': 'INFO'}, 'uvicorn.access': {'handlers': ['access'], 'level': 'INFO', 'propagate': False}}}, log_level: 'str | int | None' = None, access_log: 'bool' = True, proxy_headers: 'bool' = True, server_header: 'bool' = True, date_header: 'bool' = True, forwarded_allow_ips: 'list[str] | str | None' = None, root_path: 'str' = '', limit_concurrency: 'int | None' = None, backlog: 'int' = 2048, limit_max_requests: 'int | None' = None, limit_max_requests_jitter: 'int' = 0, timeout_keep_alive: 'int' = 5, timeout_graceful_shutdown: 'int | None' = None, timeout_worker_healthcheck: 'int' = 5, ssl_keyfile: 'str | os.PathLike[str] | None' = None, ssl_certfile: 'str | os.PathLike[str] | None' = None, ssl_keyfile_password: 'str | None' = None, ssl_version: 'int' = <_SSLMethod.PROTOCOL_TLS_SERVER: 17>, ssl_cert_reqs: 'int' = <VerifyMode.CERT_NONE: 0>, ssl_ca_certs: 'str | os.PathLike[str] | None' = None, ssl_ciphers: 'str | None' = None, ssl_context_factory: 'Callable[[Config, Callable[[], ssl.SSLContext]], ssl.SSLContext] | None' = None, headers: 'list[tuple[str, str]] | None' = None, use_colors: 'bool | None' = None, app_dir: 'str | None' = None, factory: 'bool' = False, h11_max_incomplete_event_size: 'int | None' = None, reset_contextvars: 'bool' = False) -> 'None'` (function)

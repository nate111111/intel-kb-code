# truststore 0.10.5: API reference for intelkb

- Package: `truststore` version **0.10.5** (installed in the build venv; the bundle locks the same version)
- Import as: `truststore`
- Licence: MIT
- Summary: Verify certificates using native system trust stores
- Documentation: https://truststore.readthedocs.io
- Source: https://github.com/sethmlarson/truststore

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/truststore/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `truststore` | intelkb/config.py:21 |
| `truststore.inject_into_ssl` | intelkb/config.py:22 |

## Names intelkb uses

### `truststore.inject_into_ssl` (function)

Defined as `truststore._api.inject_into_ssl` in `truststore/_api.py:32`.

Signature: `inject_into_ssl() -> None`

```text
Injects the :class:`truststore.SSLContext` into the ``ssl``
module by replacing :class:`ssl.SSLContext`.
```


## Modules intelkb imports from: public names

### `truststore`

```text
Verify certificates using native system trust stores
```

- `SSLContext` (class): SSLContext API that uses system certificates on all platforms
- `extract_from_ssl() -> None` (function): Restores the :class:`ssl.SSLContext` class to its original state
- `inject_into_ssl() -> None` (function): Injects the :class:`truststore.SSLContext` into the ``ssl`` module by replacing :class:`ssl.SSLContext`.

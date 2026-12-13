# keyring 25.7.0: API reference for intelkb

- Package: `keyring` version **25.7.0** (installed in the build venv; the bundle locks the same version)
- Import as: `keyring`
- Licence: MIT
- Summary: Store and access your passwords safely.
- Source: https://github.com/jaraco/keyring

Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses
are documented in full; the upstream docs for this version are in `../upstream/keyring/` if they could be fetched.

## Used by intelkb

| Name | Used at |
| --- | --- |
| `keyring` | intelkb/secrets.py:35 |

## Names intelkb uses

(none)

## Modules intelkb imports from: public names

### `keyring`

- `delete_password(service_name: 'str', username: 'str') -> 'None'` (function): Delete the password for the user in the specified service.
- `get_credential(service_name: 'str', username: 'str | None') -> 'credentials.Credential | None'` (function): Get a Credential for the specified service.
- `get_keyring() -> 'backend.KeyringBackend'` (function): Get current keyring backend.
- `get_password(service_name: 'str', username: 'str') -> 'str | None'` (function): Get password from the specified service.
- `set_keyring(keyring: 'backend.KeyringBackend') -> 'None'` (function): Set current keyring backend.
- `set_password(service_name: 'str', username: 'str', password: 'str') -> 'None'` (function): Set password for the user in the specified service.

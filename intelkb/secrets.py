"""Where secrets come from: environment variables (default) or Windows Credential Manager (research I7).

[secrets]
store = "env"                  # env | keyring | keyring_then_env
keyring_service = "intel-kb"   # Credential Manager entries are "<service>/<NAME>" generic credentials

Settings never hold a secret; they name it (e.g. llm.api_key_env = "INTELKB_LLM_KEY"). With
store = "env" the name is an environment variable (as before). With "keyring" the same name is looked
up in Windows Credential Manager through the `keyring` package, for the account the process runs as
(a service account has its own vault: store the secret while logged on as that account, or with
`runas /user:<account> ... intelkb secret set NAME`). "keyring_then_env" tries the vault, then the variable.

Environment variables are readable by every process of the same user; the vault is per user and
encrypted with DPAPI. `intelkb secret set|check|delete NAME` manages vault entries; values are never
printed or logged.
"""
from __future__ import annotations

import os

STORES = ("env", "keyring", "keyring_then_env")


def _store(s) -> str:
    v = str((s.get("secrets.store", "env") if s is not None else "env") or "env").lower()
    return v if v in STORES else "env"


def _service(s) -> str:
    return str((s.get("secrets.keyring_service", "intel-kb") if s is not None else "intel-kb") or "intel-kb")


def _keyring():
    try:
        import keyring          # optional: bundled for Windows (requirements.txt); absent = vault unavailable
        return keyring
    except Exception:           # noqa: BLE001
        return None


def from_vault(s, name: str) -> str | None:
    kr = _keyring()
    if kr is None or not name:
        return None
    try:
        v = kr.get_password(_service(s), name)
    except Exception:           # noqa: BLE001  no backend, locked vault, ...
        return None
    return v.strip() if v and v.strip() else None


def get(s, name: str | None) -> str | None:
    """The secret called `name` from the configured store, or None. Never raises."""
    if not name:
        return None
    mode = _store(s)
    if mode in ("keyring", "keyring_then_env"):
        v = from_vault(s, name)
        if v or mode == "keyring":
            return v
    v = os.environ.get(name)
    return v.strip() if v and v.strip() else None


def where(s, name: str) -> str:
    """'keyring', 'env' or 'missing' (for doctor and `intelkb secret check`; never the value)."""
    mode = _store(s)
    if mode in ("keyring", "keyring_then_env") and from_vault(s, name):
        return "keyring"
    if mode != "keyring" and (os.environ.get(name) or "").strip():
        return "env"
    return "missing"


def set_secret(s, name: str, value: str) -> None:
    kr = _keyring()
    if kr is None:
        raise RuntimeError("the keyring package is not installed (it is in the Windows bundle)")
    kr.set_password(_service(s), name, value)


def delete_secret(s, name: str) -> bool:
    kr = _keyring()
    if kr is None:
        raise RuntimeError("the keyring package is not installed (it is in the Windows bundle)")
    try:
        kr.delete_password(_service(s), name)
        return True
    except Exception:           # noqa: BLE001  not found
        return False


def backend(s=None) -> str:
    kr = _keyring()
    if kr is None:
        return "keyring not installed"
    try:
        return type(kr.get_keyring()).__name__
    except Exception as e:      # noqa: BLE001
        return f"keyring error: {e}"

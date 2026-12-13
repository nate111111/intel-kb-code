"""Settings: defaults come from config/settings.example.toml, overridden by settings.toml."""
from __future__ import annotations

import copy
import os
import tomllib
from dataclasses import dataclass
from pathlib import Path
from typing import Any

REPO_ROOT = Path(__file__).resolve().parents[1]
DEFAULTS_FILE = REPO_ROOT / "config" / "settings.example.toml"

# Set for this process only (nothing is written to the user's environment):
# - never download models at run time; the bundle ships them
# - use the bundled MinGit (tools\mingit) when the PC has no Git of its own
os.environ.setdefault("HF_HUB_OFFLINE", "1")
os.environ.setdefault("PYTHONUTF8", "1")
# Trust the operating system's certificate store (internal CAs on Windows), not only certifi.
try:
    import truststore as _ts
    _ts.inject_into_ssl()
except Exception:  # not installed or unsupported: fall back to certifi
    pass
_mingit = REPO_ROOT / "tools" / "mingit" / "cmd"
if _mingit.is_dir() and str(_mingit) not in os.environ.get("PATH", ""):
    import shutil as _sh
    if _sh.which("git") is None:
        os.environ["PATH"] = str(_mingit) + os.pathsep + os.environ.get("PATH", "")


def _merge(base: dict, over: dict) -> dict:
    out = copy.deepcopy(base)
    for k, v in over.items():
        if isinstance(v, dict) and isinstance(out.get(k), dict):
            out[k] = _merge(out[k], v)
        else:
            out[k] = v
    return out


@dataclass
class Settings:
    data: dict
    base_dir: Path
    source: Path | None = None        # the settings.toml read (doctor checks its keys; settings_check.py)

    def __getitem__(self, key: str) -> dict:
        return self.data[key]

    def get(self, dotted: str, default: Any = None) -> Any:
        cur: Any = self.data
        for part in dotted.split("."):
            if not isinstance(cur, dict) or part not in cur:
                return default
            cur = cur[part]
        return cur

    def resolve(self, p: str | Path) -> Path:
        p = Path(p)
        return p if p.is_absolute() else (self.base_dir / p).resolve()

    def secret(self, env_name_key: str) -> str | None:
        """The secret named by the setting `env_name_key`: an env var, or Windows Credential Manager
        when [secrets] store says so (secrets.py)."""
        from . import secrets
        return secrets.get(self, self.get(env_name_key))

    # ---- knowledge bases -------------------------------------------------
    def kb_names(self) -> list[str]:
        return [k["name"] for k in self.data.get("kb", [])]

    def kb(self, name: str | None = None) -> dict:
        kbs = self.data.get("kb", [])
        if not kbs:
            raise KeyError("No [[kb]] configured")
        if name is None:
            return kbs[0]
        for k in kbs:
            if k["name"] == name:
                return k
        raise KeyError(f"Unknown KB '{name}'. Known: {', '.join(self.kb_names())}")

    def kb_repo(self, name: str | None = None) -> Path:
        k = self.kb(name)
        return self.resolve(k["repo"]) if k.get("repo") else self.resolve(self["workspace"]["root"]) / k["name"] / "repo"

    def kb_index(self, name: str | None = None) -> Path:
        k = self.kb(name)
        return self.resolve(k["index"]) if k.get("index") else self.resolve(self["workspace"]["root"]) / k["name"] / "index"

    def kb_git(self, name: str | None = None) -> dict:
        return _merge(self.data.get("git", {}), self.kb(name).get("git", {}))


# ---- profiles ------------------------------------------------------------
# A profile switches groups of features on or off in one line ([kb_profile] name). It is applied
# on top of the defaults and BELOW the user's settings, so any value set explicitly in
# settings.toml still wins. See docs/PROFILES.md.
PROFILES: dict[str, dict] = {
    # Core only, for the first weeks inside: facts + review, topic wiki with summaries,
    # gap log, log.md, checks, eval, originals. Fewer moving parts, fewer LLM calls.
    "pilot": {
        "synthesis": {"concepts": False, "comparisons": False, "findings": False},
        "working_wiki": {"enabled": False},
        "search": {"multi_query": 1},
        "reprocess": {"auto": False},
        "langfuse": {"local_jsonl": True},     # traces on disk when no Langfuse server exists
        "language": {"output": "both"},     # write Hebrew and English to compare during the pilot
    },
    # Everything on.
    "full": {
        "synthesis": {"concepts": True, "comparisons": True, "findings": True},
        "working_wiki": {"enabled": True},
        "search": {"multi_query": 3},
    },
    # Nothing changed: only the defaults file and settings.toml count.
    "custom": {},
}

# Feature switches doctor reports (label, dotted key, default when the key is missing).
FEATURES = [
    ("concept pages", "synthesis.concepts", True),
    ("comparison pages", "synthesis.comparisons", True),
    ("findings (propose_finding)", "synthesis.findings", True),
    ("working wiki", "working_wiki.enabled", False),
    ("query rewrites", "search.multi_query", 0),
    ("automatic reprocessing", "reprocess.auto", False),
    ("local trace files (no Langfuse)", "langfuse.local_jsonl", False),
    ("writing language", "language.output", "he"),
    ("gap log", "gaps.enabled", True),
    ("log.md", "log.enabled", True),
    ("nightly checks", "checks.nightly", True),
    ("tradecraft (grading, independent originators, time, likelihood terms, review-by)", "tradecraft.enabled", True),
    ("AI source-grade proposals", "tradecraft.ai_grading", True),
    ("ACH tool for agents", "tradecraft.ach_mcp_tool", False),
]


def profile_name(defaults: dict, user: dict | None = None, overrides: dict | None = None) -> str:
    """Explicit setting (overrides, then settings.toml) > $INTELKB_PROFILE > default file."""
    for src in (overrides, user):
        name = ((src or {}).get("kb_profile") or {}).get("name")
        if name:
            return str(name)
    return os.environ.get("INTELKB_PROFILE") or (defaults.get("kb_profile") or {}).get("name") or "custom"


def load(path: str | Path | None = None, overrides: dict | None = None) -> Settings:
    with open(DEFAULTS_FILE, "rb") as f:
        data = tomllib.load(f)
    base_dir = REPO_ROOT / "config"
    if path is None:
        env = os.environ.get("INTELKB_SETTINGS")
        candidate = Path(env) if env else REPO_ROOT / "config" / "settings.toml"
        path = candidate if candidate.exists() else None
    user = None
    if path is not None:
        path = Path(path).resolve()
        with open(path, "rb") as f:
            user = tomllib.load(f)
        base_dir = path.parent
    name = profile_name(data, user, overrides)
    if name not in PROFILES:
        raise ValueError(f"Unknown [kb_profile] name '{name}'. Use one of: {', '.join(PROFILES)}")
    data = _merge(data, PROFILES[name])
    data.setdefault("kb_profile", {})["name"] = name
    # --- model tier ([llm] tier; routing.TIERS, docs/MODELS.md): below settings.toml, like profiles
    from .routing import TIERS, tier_name
    tier = tier_name(data, user, overrides)
    if tier:
        if tier not in TIERS:
            raise ValueError(f"Unknown [llm] tier '{tier}'. Use one of: {', '.join(TIERS)} (or \"\" for none)")
        data = _merge(data, TIERS[tier])
        data["llm"]["tier"] = tier
    if user is not None:
        if "kb" in user:          # a user's KB list replaces the example list entirely
            data["kb"] = []
        data = _merge(data, user)
    if overrides:
        if "kb" in overrides:
            data["kb"] = []
        data = _merge(data, overrides)
    data["kb_profile"]["name"] = name
    return Settings(data=data, base_dir=base_dir, source=path)


def feature_report(s: Settings) -> list[tuple[str, str]]:
    """(label, 'on'/'off'/value) for doctor."""
    out = []
    for label, key, default in FEATURES:
        v = s.get(key, default)
        if isinstance(v, bool):
            out.append((label, "on" if v else "off"))
        elif isinstance(v, (int, float)) and key == "search.multi_query":
            out.append((label, f"{v} per query" if v else "off"))
        else:
            out.append((label, str(v)))
    return out

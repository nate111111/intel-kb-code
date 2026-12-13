"""`intelkb version --check-update <path>`: what a new version changes, before updating (docs/UPDATING.md).

Reads the new code only as files (nothing of it is imported or run) and compares it with the code
that runs now and with this PC's settings and KB data:
  - data format: new migration steps, and which KBs will need `intelkb migrate`
  - settings: keys added or removed, defaults that changed, keys in settings.toml the new code ignores
  - search index: changed defaults or model files that make a new index generation
  - packages (requirements.txt), prompt versions (prompts.py: reprocess), commands, scripts
It ends with a list of steps. Nothing is changed.
"""
from __future__ import annotations

import ast
import hashlib
import json
import re
import tomllib
from pathlib import Path
from typing import Any

from .config import DEFAULTS_FILE, REPO_ROOT

INDEX_KEYS = ("embeddings.", "ingest.chunk_", "index.", "search.doc_context", "search.sparse_lane")


def _flatten(d: dict, pre: str = "") -> dict:
    out = {}
    for k, v in d.items():
        p = f"{pre}.{k}" if pre else str(k)
        if isinstance(v, dict):
            out.update(_flatten(v, p))
        else:
            out[p] = v
    return out


def _toml(p: Path) -> dict:
    try:
        with open(p, "rb") as f:
            return tomllib.load(f)
    except (OSError, tomllib.TOMLDecodeError):
        return {}


def migration_steps(root: Path) -> list[dict]:
    """Migration modules of a code tree, read as text (TO and SUMMARY)."""
    out = []
    d = Path(root) / "intelkb" / "migrations"
    for p in sorted(d.glob("m[0-9][0-9][0-9][0-9]_*.py")) if d.is_dir() else []:
        txt = p.read_text(encoding="utf-8", errors="replace")
        m = re.search(r"^TO\s*=\s*(\d+)", txt, re.M)
        sm = re.search(r'^SUMMARY\s*=\s*["\'](.*?)["\']\s*$', txt, re.M)
        if m:
            out.append({"step": p.stem, "to": int(m.group(1)), "summary": sm.group(1) if sm else ""})
    return sorted(out, key=lambda x: x["to"])


def _requirements(root: Path) -> dict:
    out = {}
    p = Path(root) / "requirements.txt"
    if not p.exists():
        return out
    for line in p.read_text(encoding="utf-8", errors="replace").splitlines():
        m = re.match(r"^\s*([A-Za-z0-9_.\-\[\]]+)\s*([=<>!~]=?[^;#\s]*)?", line)
        if m and not line.strip().startswith(("#", "-")):
            out[m.group(1).lower()] = (m.group(2) or "").strip()
    return out


def _prompt_versions(root: Path) -> dict:
    p = Path(root) / "intelkb" / "prompts.py"
    try:
        tree = ast.parse(p.read_text(encoding="utf-8"))
    except (OSError, SyntaxError):
        return {}
    for node in ast.walk(tree):
        if isinstance(node, (ast.Assign, ast.AnnAssign)):
            targets = node.targets if isinstance(node, ast.Assign) else [node.target]
            if any(isinstance(t, ast.Name) and t.id == "PROMPT_VERSIONS" for t in targets):
                try:
                    return dict(ast.literal_eval(node.value))
                except (ValueError, TypeError):
                    return {}
    return {}


def _commands(root: Path) -> set[str]:
    p = Path(root) / "intelkb" / "cli.py"
    try:
        txt = p.read_text(encoding="utf-8")
    except OSError:
        return set()
    return set(re.findall(r'(?:\bcmd|sub\.add_parser)\(\s*"([a-z][a-z0-9-]*)"', txt))


def _hash_files(root: Path, pattern: str) -> dict:
    r = Path(root)
    return {p.relative_to(r).as_posix(): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(r.glob(pattern)) if p.is_file() and "__pycache__" not in p.parts}


def _models_manifest(root: Path) -> dict:
    p = Path(root) / "offline" / "models" / "manifest.json"
    try:
        m = json.loads(p.read_text(encoding="utf-8-sig")).get("models", {})
    except (OSError, ValueError):
        return {}
    return {k: hashlib.sha256(json.dumps(v.get("files") or {}, sort_keys=True).encode()).hexdigest()[:12]
            for k, v in m.items() if isinstance(v, dict)}


def check(s, new_root: Path, old_root: Path = REPO_ROOT) -> dict:
    from . import migrations
    from .reportout import code_hash, git_describe
    from .settings_check import known_keys
    new_root = Path(new_root).resolve()
    res: dict[str, Any] = {"ok": True, "new": str(new_root), "problems": [], "steps": []}
    new_example = new_root / "config" / "settings.example.toml"
    if not (new_root / "intelkb").is_dir() or not new_example.exists():
        res["ok"] = False
        res["problems"].append("not an intel-kb code folder (needs intelkb\\ and config\\settings.example.toml)")
        return res

    def pkg_version(root: Path) -> str:
        try:
            m = re.search(r'^version\s*=\s*"([^"]+)"', (root / "pyproject.toml").read_text(encoding="utf-8"), re.M)
            return m.group(1) if m else "?"
        except OSError:
            return "?"
    res["versions"] = {"now": {"commit": git_describe(old_root), "package": pkg_version(old_root),
                               "code_sha256": code_hash(old_root)},
                       "new": {"commit": git_describe(new_root), "package": pkg_version(new_root),
                               "code_sha256": code_hash(new_root)}}
    if res["versions"]["now"]["code_sha256"] == res["versions"]["new"]["code_sha256"]:
        res["same_code"] = True

    # ---- data format
    steps = migration_steps(new_root)
    new_fmt = max((x["to"] for x in steps), default=0)
    fmt: dict[str, Any] = {"code_now": migrations.CURRENT_FORMAT, "code_new": new_fmt, "new_steps":
                           [x for x in steps if x["to"] > migrations.CURRENT_FORMAT], "kbs": {}}
    for name in s.kb_names():
        if not (s.kb_repo(name) / ".git").exists():
            fmt["kbs"][name] = {"error": "no KB repo on this PC yet"}
            continue
        try:
            have = migrations.repo_format(s.kb_repo(name))
        except Exception as e:                  # noqa: BLE001
            fmt["kbs"][name] = {"error": str(e)[:120]}
            continue
        todo = [x["step"] for x in steps if x["to"] > have]
        fmt["kbs"][name] = {"data": have, "needs_migrate": bool(todo), "steps": todo,
                            "newer_than_new_code": have > new_fmt}
        if have > new_fmt:
            res["ok"] = False
            res["problems"].append(f"KB '{name}' has data format {have}, the new code only knows {new_fmt}: "
                                   "the new code is OLDER than the data. Do not install it.")
    if new_fmt < migrations.CURRENT_FORMAT:
        res["problems"].append(f"the new code has data format {new_fmt}, lower than now ({migrations.CURRENT_FORMAT}): "
                               "it is older than what runs now")
    res["data_format"] = fmt

    # ---- settings
    old_known, new_known = known_keys(DEFAULTS_FILE), known_keys(new_example)
    old_def, new_def = _flatten(_toml(DEFAULTS_FILE)), _flatten(_toml(new_example))
    user_file = getattr(s, "source", None)
    user = _flatten(_toml(Path(user_file))) if user_file else {}
    changed = {k: {"now": old_def[k], "new": new_def[k]} for k in sorted(set(old_def) & set(new_def))
               if old_def[k] != new_def[k] and not k.startswith("kb")}
    res["settings"] = {
        "added": sorted(new_known - old_known),
        "removed": sorted(old_known - new_known),
        "default_changed": changed,
        "default_changed_you_override": sorted(k for k in changed if k in user),
        "your_keys_unknown_in_new": sorted(k for k in user if k.split(".")[0] != "kb" and k not in new_known
                                           and k in old_known),
    }
    # ---- index
    why = [k for k in changed if k.startswith(INDEX_KEYS) and k not in user]
    old_m, new_m = _models_manifest(old_root), _models_manifest(new_root)
    models_changed = sorted(k for k in set(old_m) | set(new_m) if old_m.get(k) != new_m.get(k)) if new_m else []
    res["index"] = {"rebuild_likely": bool(why or models_changed), "settings": why, "models_changed": models_changed,
                    "note": "a new index generation is built beside the old one, then switched; "
                            "`intelkb index --rollback` goes back"}
    # ---- packages, prompts, commands, scripts
    old_r, new_r = _requirements(old_root), _requirements(new_root)
    res["packages"] = {"added": {k: new_r[k] for k in sorted(set(new_r) - set(old_r))},
                       "removed": sorted(set(old_r) - set(new_r)),
                       "changed": {k: f"{old_r[k]} -> {new_r[k]}" for k in sorted(set(old_r) & set(new_r))
                                   if old_r[k] != new_r[k]}}
    old_p, new_p = _prompt_versions(old_root), _prompt_versions(new_root)
    res["prompts_changed"] = {k: f"{old_p.get(k)} -> {new_p.get(k)}" for k in sorted(set(old_p) | set(new_p))
                              if old_p.get(k) != new_p.get(k)}
    oc, nc = _commands(old_root), _commands(new_root)
    res["commands"] = {"added": sorted(nc - oc), "removed": sorted(oc - nc)}
    files = {}
    for pat in ("intelkb/**/*.py", "scripts/*.ps1", "scripts/*.py", "tests/*.py", "kb-template/**/*"):
        o, n = _hash_files(old_root, pat), _hash_files(new_root, pat)
        files[pat] = {"added": sorted(set(n) - set(o)), "removed": sorted(set(o) - set(n)),
                      "changed": sorted(k for k in set(o) & set(n) if o[k] != n[k])}
    res["files"] = files

    # ---- steps
    st = res["steps"]
    st.append("Keep your inside fixes on their own branch (inside/main) and merge the new version into it "
              "(docs/UPDATING.md).")
    if res["packages"]["added"] or res["packages"]["changed"] or res["packages"]["removed"]:
        st.append("Packages change: install the new bundle's wheels (install.ps1) before running the new code.")
    if res["settings"]["your_keys_unknown_in_new"]:
        st.append("Your settings.toml has keys the new code no longer knows: "
                  + ", ".join(res["settings"]["your_keys_unknown_in_new"]) + ". Look up their new names.")
    if res["settings"]["added"]:
        st.append(f"{len(res['settings']['added'])} new settings: read them in the new config\\settings.example.toml "
                  "and docs\\OPTIONS.md; defaults apply until you set them.")
    if changed:
        st.append(f"{len(changed)} defaults changed (listed above); "
                  + (f"you override {len(res['settings']['default_changed_you_override'])} of them. "
                     if res["settings"]["default_changed_you_override"] else "")
                  + "Check each against DECISIONS.md.")
    if any(v.get("needs_migrate") for v in fmt["kbs"].values() if isinstance(v, dict)):
        st.append("Data format changes: after the update run `intelkb migrate --all --dry-run`, then "
                  "`intelkb migrate --all` and merge each migration merge request.")
    if res["index"]["rebuild_likely"]:
        st.append("The search index will be rebuilt (new generation) on the next sync; allow time and twice the "
                  "index disk space. Rollback: `intelkb index --rollback`.")
    if res["prompts_changed"]:
        st.append("Prompts changed (" + ", ".join(res["prompts_changed"]) + "): `intelkb reprocess --job <job> "
                  "--dry-run` shows what would be redone.")
    if any(f.endswith(".ps1") for f in files["scripts/*.ps1"]["changed"] + files["scripts/*.ps1"]["added"]):
        st.append("PowerShell scripts changed: if register_tasks.ps1 or service.ps1 changed, ask Nate before "
                  "re-registering tasks or the service.")
    st.append("Run scripts\\check_change.ps1 (the pre-merge check) and `intelkb doctor --all` before switching over.")
    return res


def lines(res: dict) -> list[str]:
    L = [f"Update check: {res.get('new')}"]
    for p in res.get("problems") or []:
        L.append(f"PROBLEM: {p}")
    if "versions" not in res:
        return L
    v = res["versions"]
    L.append(f"code now: {v['now']['commit']} (package {v['now']['package']}, hash {v['now']['code_sha256']})")
    L.append(f"code new: {v['new']['commit']} (package {v['new']['package']}, hash {v['new']['code_sha256']})")
    if res.get("same_code"):
        L.append("The intelkb code is the same.")
    f = res["data_format"]
    L.append(f"data format: code now {f['code_now']}, new {f['code_new']}"
             + "".join(f"; new step {x['step']}: {x['summary']}" for x in f["new_steps"]))
    for k, x in f["kbs"].items():
        L.append(f"  KB {k}: " + (x.get("error") or f"data {x['data']}, "
                                  + ("needs intelkb migrate (" + ", ".join(x["steps"]) + ")" if x["needs_migrate"]
                                     else "no migration needed")))
    st = res["settings"]
    L.append(f"settings: {len(st['added'])} added, {len(st['removed'])} removed, {len(st['default_changed'])} "
             "defaults changed")
    for k in st["added"][:40]:
        L.append(f"  + {k}")
    for k in st["removed"][:40]:
        L.append(f"  - {k}")
    for k, x in list(st["default_changed"].items())[:40]:
        L.append(f"  ~ {k}: {x['now']!r} -> {x['new']!r}" + ("  (you set this)" if k in st["default_changed_you_override"]
                                                            else ""))
    for k in st["your_keys_unknown_in_new"]:
        L.append(f"  ! your key {k} is unknown in the new version")
    ix = res["index"]
    L.append("search index: " + ("rebuild likely (" + ", ".join(ix["settings"] + ix["models_changed"]) + ")"
                                 if ix["rebuild_likely"] else "no rebuild expected"))
    pk = res["packages"]
    L.append(f"packages: {len(pk['added'])} added, {len(pk['removed'])} removed, {len(pk['changed'])} changed"
             + "".join(f"; {k} {x}" for k, x in list(pk["changed"].items())[:15]))
    if res["prompts_changed"]:
        L.append("prompts: " + ", ".join(f"{k} {x}" for k, x in res["prompts_changed"].items()))
    c = res["commands"]
    if c["added"] or c["removed"]:
        L.append(f"commands: added {', '.join(c['added']) or '-'}; removed {', '.join(c['removed']) or '-'}")
    for pat, x in res["files"].items():
        if x["added"] or x["removed"] or x["changed"]:
            L.append(f"files {pat}: {len(x['added'])} added, {len(x['removed'])} removed, {len(x['changed'])} changed")
    L.append("")
    L.append("Steps:")
    L += [f"  {i + 1}. {x}" for i, x in enumerate(res["steps"])]
    return L


def version_lines(s, v: dict) -> list[str]:
    L = [f"intelkb {v.get('package_version')} code {v.get('code_commit')} (hash {v.get('code_sha256')})",
         f"data format (code) {v.get('data_format_code')}; Python {v.get('python')} on {v.get('os')}"]
    from . import migrations
    for name in s.kb_names():
        try:
            L.append(f"KB {name}: data format {migrations.repo_format(s.kb_repo(name))}")
        except Exception as e:                  # noqa: BLE001
            L.append(f"KB {name}: {e}")
    if v.get("bundle"):
        L.append("bundle: " + ", ".join(f"{k} {x}" for k, x in v["bundle"].items()))
    L.append("packages: " + ", ".join(f"{k} {x}" for k, x in (v.get("packages") or {}).items() if x != "not installed"))
    return L

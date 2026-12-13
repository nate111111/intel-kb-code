"""Data format versioning (docs/DATA_FORMAT.md).

Every KB repo carries `format.yaml` at its root:

    format: 1
    created_by: intelkb 0.1.0
    history:
      - {from: 0, to: 1, at: 2026-12-05, by: intelkb migrate, steps: [m0001_baseline]}

The local working data of a KB (data/<kb>/: usage.json, gaps.jsonl, review_pending.json, ...)
carries the same number in a sidecar, data/<kb>/format.json. The search index is disposable and
rebuilds itself when it does not match, so it has no format of its own here.

CURRENT_FORMAT is the format this code reads and writes. When it is higher than a KB's, the KB
must be migrated (`intelkb migrate`): writes are refused until then; reads are allowed when
`[format] allow_read_older = true` (the default). When a KB's format is higher than the code's
(an older bundle installed on newer data), writes and reads are both refused.

A migration step is a module mNNNN_<name>.py in this package with
    TO = N                       # the format the KB has after this step
    SUMMARY = "one line"
    def apply(kb, dry_run: bool) -> dict    # repo files; kb.repo_path is the migration worktree
    def apply_local(kb, dry_run: bool) -> dict   # optional: data/<kb>/ files
returning {"changed": [relative paths], "notes": [...]}. Steps must be idempotent: running one
twice changes nothing the second time.
"""
from __future__ import annotations

import datetime as dt
import importlib
import json
import pkgutil
from dataclasses import dataclass
from pathlib import Path

import yaml

FORMAT_FILE = "format.yaml"
LOCAL_FILE = "format.json"
CODE_VERSION = "intelkb 0.1.0"


class FormatError(RuntimeError):
    """The KB's data format does not match this code; the message says what to do."""


# ------------------------------------------------------------------ registry
def _discover() -> list:
    mods = []
    for info in pkgutil.iter_modules(__path__):              # type: ignore[name-defined]
        if info.name.startswith("m") and info.name[1:5].isdigit():
            mods.append(importlib.import_module(f"{__name__}.{info.name}"))
    return sorted(mods, key=lambda m: m.TO)


STEPS: list = _discover()
CURRENT_FORMAT: int = max((m.TO for m in STEPS), default=0)


def steps_between(start: int, end: int | None = None) -> list:
    end = CURRENT_FORMAT if end is None else end
    return [m for m in STEPS if start < m.TO <= end]


# ------------------------------------------------------------------ reading and stamping
def repo_format(repo: Path) -> int:
    """0 = a repo created before versioning (no format.yaml)."""
    p = Path(repo) / FORMAT_FILE
    if not p.exists():
        return 0
    try:
        return int((yaml.safe_load(p.read_text(encoding="utf-8")) or {}).get("format", 0))
    except (ValueError, TypeError, yaml.YAMLError):
        raise FormatError(f"{p} is not readable; restore it from Git history")


def stamp(repo: Path, fmt: int, steps: list[str] | None = None, frm: int | None = None,
          by: str = "intelkb migrate") -> Path:
    p = Path(repo) / FORMAT_FILE
    data = {}
    if p.exists():
        data = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    data.setdefault("created_by", CODE_VERSION)
    hist = list(data.get("history") or [])
    if frm is not None:
        hist.append({"from": frm, "to": fmt, "at": dt.date.today().isoformat(), "by": by,
                     "steps": list(steps or [])})
    out = {"format": fmt, "created_by": data["created_by"], "history": hist}
    p.write_text("# Data format of this knowledge base (docs/DATA_FORMAT.md). Changed only by `intelkb migrate`.\n"
                 + yaml.safe_dump(out, sort_keys=False, allow_unicode=True), encoding="utf-8", newline="\n")
    return p


def local_dir(kb) -> Path:
    return kb.s.kb_index(kb.name).parent


def local_format(kb) -> int | None:
    """None = no sidecar yet (stamped with the repo's format on first write)."""
    p = local_dir(kb) / LOCAL_FILE
    if not p.exists():
        return None
    try:
        return int(json.loads(p.read_text(encoding="utf-8")).get("format", 0))
    except (ValueError, TypeError, OSError):
        return 0


def stamp_local(kb, fmt: int) -> None:
    d = local_dir(kb)
    d.mkdir(parents=True, exist_ok=True)
    (d / LOCAL_FILE).write_text(json.dumps({"format": fmt, "at": dt.datetime.now().isoformat(timespec="seconds"),
                                            "by": CODE_VERSION}), encoding="utf-8")


# ------------------------------------------------------------------ status and guard
@dataclass
class Status:
    repo: int
    local: int | None
    code: int

    @property
    def state(self) -> str:
        if self.repo > self.code or (self.local or 0) > self.code:
            return "newer"           # data written by a newer bundle
        if self.repo < self.code or (self.local is not None and self.local < self.code):
            return "older"           # needs `intelkb migrate`
        return "ok"

    def message(self, name: str) -> str:
        if self.state == "newer":
            return (f"KB '{name}' has data format {max(self.repo, self.local or 0)}, but the installed "
                    f"bundle only knows format {self.code}: the installed bundle is older than the data. "
                    "Install the newer bundle (or restore the data backup that matches this one).")
        if self.state == "older":
            return (f"KB '{name}' has data format {self.repo} (local data {self.local}), this code writes "
                    f"format {self.code}: run `intelkb migrate --kb {name}` and merge its merge request.")
        return f"KB '{name}': data format {self.code} (current)"


def status(kb) -> Status:
    return Status(repo_format(kb.repo_path), local_format(kb), CURRENT_FORMAT)


def check(kb, mode: str = "write") -> Status:
    """Raise FormatError when `mode` ("write" or "read") is not safe on this KB's data.
    A missing local sidecar is stamped here when the repo is current."""
    st = status(kb)
    if st.state == "ok":
        if st.local is None and mode == "write":       # first write with this code: stamp local data
            try:
                stamp_local(kb, st.code)
                st.local = st.code
            except OSError:
                pass
        return st
    if st.state == "newer":
        raise FormatError(st.message(kb.name))
    if mode == "read" and bool(kb.s.get("format.allow_read_older", True)):
        return st
    raise FormatError(st.message(kb.name))


# ------------------------------------------------------------------ migrate
class _View:
    """The KB as seen by a migration step: same settings and name, repo_path = the worktree."""

    def __init__(self, kb, repo_path: Path):
        self.kb, self.name, self.s, self.repo_path = kb, kb.name, kb.s, Path(repo_path)

    def __getattr__(self, item):
        return getattr(self.kb, item)


def plan(kb) -> dict:
    st = status(kb)
    todo = steps_between(st.repo)
    return {"kb": kb.name, "from": st.repo, "to": CURRENT_FORMAT, "local": st.local, "state": st.state,
            "steps": [{"step": m.__name__.rsplit(".", 1)[-1], "to": m.TO, "summary": getattr(m, "SUMMARY", "")}
                      for m in todo]}


def run(kb, dry_run: bool = False, merge_local: bool = False, log=None) -> dict:
    """Bring a KB to CURRENT_FORMAT on a new branch migrate/<from>-<to>-<date> with a merge request.
    Never pushes to main. merge_local: for a KB with no remote, fast-forward local main afterwards.
    Local data (data/<kb>/) is migrated in place after the repo steps (kept in step with main only
    once the branch is merged; until then writes stay refused)."""
    res = plan(kb)
    res.update(dry_run=dry_run, branch=None, merge_request=None, changes={})
    if res["state"] == "newer":
        raise FormatError(status(kb).message(kb.name))
    todo = steps_between(res["from"])
    if not todo:
        if status(kb).local is None or (status(kb).local or 0) < CURRENT_FORMAT:
            if not dry_run:
                stamp_local(kb, CURRENT_FORMAT)
            res["changes"]["local"] = ["format.json"]
        return res
    if dry_run:
        for m in todo:
            name = m.__name__.rsplit(".", 1)[-1]
            rep = m.apply(_View(kb, kb.repo_path), True) or {}
            res["changes"][name] = {"files": len(rep.get("changed") or []), "notes": rep.get("notes") or []}
            if hasattr(m, "apply_local"):
                lrep = m.apply_local(kb, True) or {}
                res["changes"][name]["local_files"] = len(lrep.get("changed") or [])
        return res
    from .. import kblog, proposals
    from ..gitops import open_merge_request
    g = kb.git
    frm, to = res["from"], CURRENT_FORMAT
    branch = f"migrate/{frm}-{to}-{dt.date.today().isoformat()}"
    base_commit = g.rev(g.main)
    names = [m.__name__.rsplit(".", 1)[-1] for m in todo]
    with g.worktree(branch) as wt:
        view = _View(kb, wt.path)
        for m, name in zip(todo, names):
            rep = m.apply(view, False) or {}
            res["changes"][name] = {"files": len(rep.get("changed") or []), "notes": rep.get("notes") or []}
        stamp(wt.path, to, names, frm)
        if not wt.commit_all(f"Migrate data format {frm} -> {to}: {', '.join(names)}"):
            return res
        wt.push(branch)
        lines = [f"- `{n}` (to format {m.TO}): {getattr(m, 'SUMMARY', '')} "
                 f"({res['changes'][n]['files']} files)" for m, n in zip(todo, names)]
        body = (f"Brings this knowledge base from data format **{frm}** to **{to}**, so the installed "
                "bundle can write to it again. Review the changed files, then merge. Until it is merged, "
                "the nightly run and agent proposals are refused for this KB; search still works.\n\n"
                "## Steps\n\n" + "\n".join(lines)
                + proposals.footer(proposals.describe_base(g, base_commit, branch)))
        try:
            url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                     f"[{kb.name}] data format {frm} -> {to}", body)
        except Exception as e:
            url = None
            if log is not None:
                log.failed.append({"source": f"merge request {branch}", "error": str(e)})
    proposals.record_branch(kb, branch, "migrate", base_commit, f"data format {frm} -> {to}", url)
    for m, name in zip(todo, names):
        if hasattr(m, "apply_local"):
            lrep = m.apply_local(kb, False) or {}
            res["changes"][name]["local_files"] = len(lrep.get("changed") or [])
    stamp_local(kb, to)
    if merge_local and not g.has_remote:
        g.checkout_main()
        g.git("merge", "--ff-only", branch)
        res["merged_locally"] = True
    kblog.log_event(kb, "migrate", f"{branch}: format {frm} -> {to} ({', '.join(names)})"
                    + (" merged locally" if res.get("merged_locally") else " proposed for review"))
    res.update(branch=branch, merge_request=url)
    return res

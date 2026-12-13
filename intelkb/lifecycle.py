"""Deleting knowledge in two tiers, legal holds and retention classes (research I3).

Tier A, retract (`intelkb retract doc-... | f-...`): history is kept. A new branch + merge request
marks the source `status: retracted` in source.yaml (search stops showing it once merged), removes
its evidence from facts and retires facts left with no evidence. Undo = revert the merge.

Tier B, purge (`intelkb purge doc-...`): legal erasure of a source that is already retracted and
not on hold. Without --execute it only prints the plan. With --execute it deletes the local
original files, removes the source's files from main (sources/, cards/, candidates/, LFS
originals), drops it from the search index and cleans old index versions, and appends a line
without any content to the erasure register (governance/erasures.jsonl). Removing it from Git
HISTORY cannot be done safely by a script: the plan writes the exact commands (git filter-repo,
force push, server housekeeping, re-clone, backups) to data/<kb>/purge-<id>.txt for Nate to run.

Legal hold (governance/holds.yaml in the KB repo): sources on hold are never purged and never
expire by retention. `intelkb hold add|remove|list`.

Retention ([retention], off by default): each source gets a class (source.yaml retention_class,
else the first matching [[retention.rules]] path_glob, else default_class); a class keeps sources
N days after first ingest (0 = forever). `intelkb retention` lists what is due; with --propose (and
every night when enabled) it opens one retraction merge request for them. Nothing is deleted.
"""
from __future__ import annotations

import datetime as dt
import fnmatch
import json
from pathlib import Path

import yaml

from . import kblog, mdstore

HOLDS = "governance/holds.yaml"
ERASURES = "governance/erasures.jsonl"


# ---- legal holds -------------------------------------------------------------------------------
def holds_path(kb) -> Path:
    return kb.repo_path / HOLDS


def load_holds(kb) -> list[dict]:
    p = holds_path(kb)
    if not p.exists():
        return []
    d = yaml.safe_load(p.read_text(encoding="utf-8")) or {}
    return [h for h in d.get("holds") or [] if isinstance(h, dict)]


def _save_holds(kb, holds: list[dict]) -> None:
    p = holds_path(kb)
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("# Legal holds: sources listed here are never purged and never expire (intelkb hold).\n"
                 + yaml.safe_dump({"holds": holds}, allow_unicode=True, sort_keys=False), encoding="utf-8", newline="\n")


def held(kb, sid: str) -> dict | None:
    rec = kb.registry.record(sid) or {}
    origin = str((rec.get("origin") or {}).get("path") or (rec.get("origin") or {}).get("key") or "").replace("\\", "/")
    for h in load_holds(kb):
        if sid in (h.get("sources") or []):
            return h
        g = str(h.get("path_glob") or "")
        if g and origin and fnmatch.fnmatch(origin.lower(), g.replace("\\", "/").lower()):
            return h
    return None


def add_hold(kb, reason: str, by: str, sources: list[str] | None = None, path_glob: str = "") -> dict:
    if not reason.strip():
        raise ValueError("a hold needs a reason (case or request reference)")
    if not sources and not path_glob:
        raise ValueError("give --source doc-... (one or more) or --path-glob")
    holds = load_holds(kb)
    h = {"id": f"hold-{mdstore.sha(json.dumps([sources, path_glob, reason, dt.datetime.now().isoformat()]), 6)}",
         "sources": list(sources or []), "path_glob": path_glob, "reason": reason, "set_by": by,
         "set_at": dt.date.today().isoformat()}
    holds.append(h)
    _save_holds(kb, holds)
    kblog.log_event(kb, "hold", f"{h['id']} set by {by}: {reason[:120]}")
    _commit(kb, f"Legal hold {h['id']}: {reason[:60]}")
    return h


def remove_hold(kb, hid: str, by: str) -> bool:
    holds = load_holds(kb)
    keep = [h for h in holds if h.get("id") != hid]
    if len(keep) == len(holds):
        return False
    _save_holds(kb, keep)
    kblog.log_event(kb, "hold", f"{hid} lifted by {by}")
    _commit(kb, f"Legal hold {hid} lifted")
    return True


def _commit(kb, msg: str) -> None:
    try:
        if kb.git.commit_all(msg):
            kb.git.push_main()
    except Exception:            # noqa: BLE001  the file is written; the next run commits it
        pass


# ---- Tier A: retract ---------------------------------------------------------------------------------
def plan_retract(kb, items: list[str]) -> list[dict]:
    store, out = kb.store, []
    for item in items:
        if item.startswith("doc-"):
            rec = kb.registry.record(item)
            if rec is None:
                out.append({"item": item, "action": "skip", "why": "unknown source"})
                continue
            if rec.get("status") == "retracted":
                out.append({"item": item, "action": "skip", "why": "already retracted"})
                continue
            facts = []
            for e in store.all():
                for f in e.facts:
                    evs = f.get("evidence") or []
                    mine = [x for x in evs if str(x.get("cite", "")).split("@", 1)[0] == item]
                    if mine and f.get("status") != "retired":
                        facts.append({"fact": f["id"], "entity": e.id,
                                      "action": "retire" if len(mine) == len(evs) else "remove_evidence"})
            out.append({"item": item, "action": "retract_source", "title": rec.get("title"), "facts": facts})
        elif item.startswith("f-"):
            hit = store.find_fact(item)
            if not hit or hit[1].get("status") == "retired":
                out.append({"item": item, "action": "skip", "why": "unknown or already retired fact"})
            else:
                out.append({"item": item, "action": "retire_fact", "entity": hit[0].id})
        else:
            out.append({"item": item, "action": "skip", "why": "not a source (doc-...) or fact (f-...) id"})
    return out


def _apply_retract(repo: Path, p: dict, reason: str, by: str) -> None:
    from .entities import EntityStore
    from .sources import Registry
    store, today = EntityStore(repo), dt.date.today().isoformat()
    why = f"retracted: {reason}"
    if p["action"] == "retract_source":
        reg = Registry(repo)
        rec = reg.record(p["item"])
        rec.update(status="retracted", retracted_at=today, retracted_by=by, retracted_reason=reason)
        (reg.dir(p["item"]) / "source.yaml").write_text(yaml.safe_dump(rec, sort_keys=False, allow_unicode=True),
                                                       encoding="utf-8", newline="\n")
        for fx in p["facts"]:
            hit = store.find_fact(fx["fact"])
            if not hit:
                continue
            e, f = hit
            if fx["action"] == "retire":
                f.update(status="retired", retired_at=today, retired_reason=why, retired_by=by)
            else:
                f["evidence"] = [x for x in f.get("evidence") or [] if str(x.get("cite", "")).split("@", 1)[0] != p["item"]]
            store.upsert(e, by)
    elif p["action"] == "retire_fact":
        hit = store.find_fact(p["item"])
        if hit:
            e, f = hit
            f.update(status="retired", retired_at=today, retired_reason=why, retired_by=by)
            store.upsert(e, by)


def retract(kb, items: list[str], reason: str, by: str, dry_run: bool = False) -> dict:
    """Tier A: a branch + merge request; never on main. Returns {plan, branch, merge_request}."""
    if not reason.strip():
        raise ValueError("a retraction needs a reason")
    items_plan = plan_retract(kb, items)
    todo = [p for p in items_plan if p["action"] != "skip"]
    res = {"plan": items_plan, "changes": len(todo), "branch": None, "merge_request": None, "dry_run": dry_run}
    if dry_run or not todo:
        return res
    from . import proposals
    from .gitops import open_merge_request
    g = kb.git
    branch = f"retract/{dt.date.today().isoformat()}-{mdstore.sha(json.dumps([p['item'] for p in todo]), 6)}"
    base = g.rev(g.main)
    with g.worktree(branch) as wt:
        for p in todo:
            _apply_retract(wt.path, p, reason, by)
        if not wt.commit_all(f"Retract {len(todo)} item(s): {reason[:60]}"):
            return res
        wt.push(branch)
        lines = [f"- `{p['item']}`: {p['action'].replace('_', ' ')}"
                 + (f" ({len(p.get('facts', []))} facts affected)" if p["action"] == "retract_source" else "")
                 for p in todo]
        body = (f"Retraction requested by **{by}**: {reason}\n\nHistory is kept (Tier A). Sources are marked "
                "retracted and leave search once merged; facts lose their evidence from them and are retired "
                "when none is left.\n\n" + "\n".join(lines) + proposals.footer(proposals.describe_base(g, base, branch)))
        try:
            url = open_merge_request(kb.s.kb_git(kb.name), kb.s.secret("git.token_env"), branch,
                                     f"[{kb.name}] retract {len(todo)} item(s)", body)
        except Exception:        # noqa: BLE001
            url = None
    proposals.record_branch(kb, branch, "retract", base, f"retract: {len(todo)} item(s)", url)
    kblog.log_event(kb, "retract", f"{branch}: {len(todo)} item(s) by {by}: {reason[:100]}")
    from . import audit
    audit.admin_event(kb.s, "retract", {"kb": kb.name, "items": [p["item"] for p in todo], "by": by, "branch": branch})
    res.update(branch=branch, merge_request=url)
    return res


# ---- Tier B: purge -----------------------------------------------------------------------------------
def _repo_paths(kb, sid: str) -> list[str]:
    r = kb.repo_path
    out = []
    if (r / "sources" / sid).exists():
        out.append(f"sources/{sid}/")
    for d in ("cards", "candidates"):
        out += [f"{d}/{p.name}" for p in sorted((r / d).glob(f"{sid}*")) if p.is_file()] if (r / d).exists() else []
    return out


def _originals(kb, sid: str) -> tuple[list[Path], list[str]]:
    from .originals import local_dir
    rec = kb.registry.record(sid) or {}
    local, lfs = [], []
    for v in rec.get("versions") or []:
        name = v.get("original_file")
        if not name:
            continue
        if (local_dir(kb) / name).exists():
            local.append(local_dir(kb) / name)
        if (kb.repo_path / "originals" / name).exists():
            lfs.append(f"originals/{name}")
    return local, lfs


def _mentions(kb, sid: str, skip: list[str]) -> list[str]:
    out = []
    for p in kb.repo_path.rglob("*"):
        if ".git" in p.parts or not p.is_file() or p.suffix not in (".md", ".yaml", ".yml", ".jsonl", ".json"):
            continue
        rel = p.relative_to(kb.repo_path).as_posix()
        if any(rel.startswith(x.rstrip("/")) for x in skip) or rel in (ERASURES, HOLDS):
            continue
        try:
            if sid in p.read_text(encoding="utf-8", errors="replace"):
                out.append(rel)
        except OSError:
            continue
    return out[:200]


def plan_purge(kb, sid: str) -> dict:
    rec = kb.registry.record(sid)
    if rec is None:
        return {"ok": False, "source": sid, "problems": [f"unknown source {sid}"]}
    problems = []
    h = held(kb, sid)
    if h:
        problems.append(f"on legal hold {h.get('id')} ({h.get('reason')}): lift the hold first")
    if rec.get("status") != "retracted":
        problems.append("not retracted yet: run `intelkb retract` (Tier A) and merge it first")
    paths = _repo_paths(kb, sid)
    local, lfs = _originals(kb, sid)
    shas = sorted({v.get("content_sha") for v in rec.get("versions") or [] if v.get("content_sha")})
    remote = kb.s.kb(kb.name).get("git_remote") or "<git remote>"
    hist_paths = paths + lfs
    commands = [
        "# Run these yourself, in order, after reading docs/GOVERNANCE.md (purge). They rewrite history.",
        "# 1. Freeze: stop the server and the scheduled tasks; tell reviewers to merge nothing.",
        "# 2. Sealed backup of the repo mirror (kept apart, per your rules):",
        f"git clone --mirror {remote} purge-{sid}.git",
        "# 3. Rewrite history (git filter-repo >= 2.47, run inside the mirror):",
        f"cd purge-{sid}.git",
        "git filter-repo --sensitive-data-removal " + " ".join(f"--path {p}" for p in hist_paths) + " --invert-paths",
        "git push --force --mirror",
        "# 4. Git server: run housekeeping / remove blobs (GitLab: Settings > Repository > Remove blobs, then",
        "#    housekeeping); delete the LFS objects listed below on the server; close merge requests that show them.",
        "# 5. Re-clone the KB repo everywhere (data\\<kb>\\repo on the KB PC, reviewers' clones, Obsidian copies).",
        "# 6. Backups: older backup zips still hold the source; delete or age them out as your rules say.",
        "# 7. intelkb index --rebuild",
    ]
    return {"ok": not problems, "source": sid, "title": rec.get("title"), "problems": problems,
            "repo_paths": paths, "lfs_paths": lfs, "local_originals": [str(p) for p in local],
            "other_mentions": _mentions(kb, sid, paths), "content_sha256": shas,
            "history_commands": commands,
            "backups_dir": str(kb.s.resolve("../backups"))}


def purge(kb, sid: str, reason: str, by: str, execute: bool = False) -> dict:
    """Tier B. Without execute: the plan only. With execute: local deletion + register + command file."""
    plan = plan_purge(kb, sid)
    if not execute or not plan["ok"]:
        plan["executed"] = False
        return plan
    if not reason.strip():
        raise ValueError("a purge needs a reason (legal basis or request reference)")
    for p in plan["local_originals"]:
        Path(p).unlink(missing_ok=True)
    import shutil
    for rel in plan["repo_paths"] + plan["lfs_paths"]:
        p = kb.repo_path / rel.rstrip("/")
        if p.is_dir():
            shutil.rmtree(p)
        elif p.exists():
            p.unlink()
    reg = kb.repo_path / ERASURES
    reg.parent.mkdir(parents=True, exist_ok=True)
    entry = {"date": dt.date.today().isoformat(), "source": sid, "content_sha256": plan["content_sha256"],
             "reason": reason, "by": by, "history_rewrite": "pending"}
    with open(reg, "a", encoding="utf-8", newline="\n") as fh:
        fh.write(json.dumps(entry, ensure_ascii=False) + "\n")
    kblog.log_event(kb, "purge", f"{sid} removed from main by {by} (history rewrite pending)")
    _commit(kb, f"Purge {sid}: files removed from main (history rewrite pending)")
    cmd_file = kb.s.kb_index(kb.name).parent / f"purge-{sid}.txt"
    cmd_file.write_text("\n".join(plan["history_commands"]) + "\n\nLFS objects: " + ", ".join(plan["lfs_paths"] or ["none"])
                        + "\nOther files that mention it (check by hand): " + ", ".join(plan["other_mentions"] or ["none"])
                        + "\n", encoding="utf-8", newline="\n")
    index = {}
    try:
        kb.reload()
        index = kb.index.sync(kb.repo_path, kb.store)
        index["cleanup"] = kb.index.cleanup(0)
    except Exception as e:       # noqa: BLE001
        index = {"error": f"{type(e).__name__}: {e}; run intelkb index --rebuild"}
    from . import audit
    audit.admin_event(kb.s, "purge", {"kb": kb.name, "source": sid, "by": by})
    plan.update(executed=True, erasure_entry=entry, commands_file=str(cmd_file), index=index)
    return plan


# ---- retention ---------------------------------------------------------------------------------------
def retention_class(kb, rec: dict) -> str:
    if rec.get("retention_class"):
        return str(rec["retention_class"])
    origin = str((rec.get("origin") or {}).get("path") or (rec.get("origin") or {}).get("key") or "").replace("\\", "/")
    for r in kb.s.get("retention.rules", []) or []:
        g = str(r.get("path_glob") or "").replace("\\", "/")
        if g and fnmatch.fnmatch(origin.lower(), g.lower()):
            return str(r.get("class") or "")
    return str(kb.s.get("retention.default_class", "") or "")


def due(kb, today: dt.date | None = None) -> list[dict]:
    classes = kb.s.get("retention.classes", {}) or {}
    today = today or dt.date.today()
    out = []
    for sid in kb.registry.all_ids():
        rec = kb.registry.record(sid) or {}
        if rec.get("status") == "retracted":
            continue
        cls = retention_class(kb, rec)
        days = int(classes.get(cls, 0) or 0) if cls else 0
        if days <= 0:
            continue
        first = str(((rec.get("versions") or [{}])[0]).get("ingested_at") or "")[:10]
        try:
            expires = dt.date.fromisoformat(first) + dt.timedelta(days=days)
        except ValueError:
            continue
        if today >= expires:
            h = held(kb, sid)
            out.append({"source": sid, "title": rec.get("title"), "class": cls, "expired": expires.isoformat(),
                        "hold": h.get("id") if h else None})
    return out


def run_retention(kb, propose: bool = False, by: str = "retention") -> dict:
    rows = due(kb)
    todo = [r["source"] for r in rows if not r["hold"]]
    res = {"due": rows, "proposed": None}
    if propose and todo:
        res["proposed"] = retract(kb, todo, "retention period ended", by)
    return res

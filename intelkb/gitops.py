"""Git working clones + merge requests on the existing Git server.

The KB PC keeps a working clone per KB. Raw layers (sources, cards, candidates) are pushed to
main directly ([git] raw_layers = direct) or via a merge request. Changes to the verified layer
and the wiki always go through a merge request: the merge is the human approval.
Providers: gitlab | gitea | github | bitbucket_server | azure_devops | none
"""
from __future__ import annotations

import os
import shutil
import subprocess
from contextlib import contextmanager
from pathlib import Path
from urllib.parse import quote

import httpx


class GitError(RuntimeError):
    pass


# Snapshots and entity files are quoted byte for byte; Git for Windows defaults to
# core.autocrlf=true, which would rewrite line endings on checkout. Long paths: KB file
# names plus worktree folders can exceed Windows' 260-character limit.
GIT_OPTS = ("-c", "core.autocrlf=false", "-c", "core.longpaths=true")
# Windows: trust the same certificates as Windows itself (internal CAs), not Git's own bundle.
if os.name == "nt":
    GIT_OPTS += ("-c", "http.sslBackend=schannel")


def _rmtree(path: Path) -> None:
    """shutil.rmtree that also removes read-only files (Git objects on Windows)."""
    def onerr(func, p, _exc):
        try:
            os.chmod(p, 0o700); func(p)
        except OSError:
            pass
    if not path.exists():
        return
    try:
        shutil.rmtree(path, onexc=onerr)          # Python 3.12+
    except TypeError:
        shutil.rmtree(path, onerror=onerr)


class Repo:
    def __init__(self, path: Path, cfg: dict, remote: str = ""):
        self.path = Path(path)
        self.cfg = cfg
        self.remote = remote
        self.main = cfg.get("main_branch", "main")

    def git(self, *args: str, check: bool = True) -> str:
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        env.setdefault("GIT_AUTHOR_NAME", self.cfg.get("author_name", "intelkb-bot"))
        env.setdefault("GIT_AUTHOR_EMAIL", self.cfg.get("author_email", "intelkb-bot@internal"))
        env.setdefault("GIT_COMMITTER_NAME", env["GIT_AUTHOR_NAME"])
        env.setdefault("GIT_COMMITTER_EMAIL", env["GIT_AUTHOR_EMAIL"])
        r = subprocess.run(["git", *GIT_OPTS, *args], cwd=self.path, capture_output=True, text=True, env=env,
                           encoding="utf-8", errors="replace")
        if check and r.returncode != 0:
            raise GitError(f"git {' '.join(args)}: {r.stderr.strip() or r.stdout.strip()}")
        return r.stdout.strip()

    @property
    def has_remote(self) -> bool:
        return bool(self.remote) and "origin" in self.git("remote", check=False).split()

    def ensure(self, template: Path | None = None) -> None:
        """Clone the KB repo, or create it from the template when the remote is empty/absent."""
        if (self.path / ".git").exists():
            return
        self.path.parent.mkdir(parents=True, exist_ok=True)
        if self.remote:
            r = subprocess.run(["git", *GIT_OPTS, "clone", self.remote, str(self.path)], capture_output=True, text=True, encoding="utf-8", errors="replace")
            if r.returncode == 0 and any(p.name != ".git" for p in self.path.iterdir()):
                return
        self.path.mkdir(parents=True, exist_ok=True)
        if not (self.path / ".git").exists():
            self.git("init")
        self.git("symbolic-ref", "HEAD", f"refs/heads/{self.main}")     # empty clone or new repo
        if template and template.exists():
            shutil.copytree(template, self.path, dirs_exist_ok=True)
        if self.remote and "origin" not in self.git("remote", check=False).split():
            self.git("remote", "add", "origin", self.remote)
        self.commit_all("Initialise knowledge base from template")
        if self.has_remote:
            self.git("push", "-u", "origin", self.main, check=False)

    def current(self) -> str:
        return self.git("rev-parse", "--abbrev-ref", "HEAD")

    def checkout_main(self) -> None:
        self.git("checkout", self.main)

    def pull(self) -> bool:
        if not self.has_remote:
            return False
        before = self.git("rev-parse", "HEAD")
        self.checkout_main()
        self.git("pull", "--ff-only", "origin", self.main)
        return before != self.git("rev-parse", "HEAD")

    def dirty(self) -> bool:
        return bool(self.git("status", "--porcelain"))

    def commit_all(self, message: str, paths: list[str] | None = None) -> bool:
        self.git("add", "-A", *(paths or []))
        if not self.git("diff", "--cached", "--name-only"):
            return False
        self.git("commit", "-m", message)
        return True

    def push(self, branch: str | None = None) -> None:
        if self.has_remote:
            self.git("push", "-u", "origin", branch or self.current())

    def new_branch(self, name: str) -> None:
        self.git("checkout", "-B", name, self.main)

    @contextmanager
    def worktree(self, branch: str):
        """A separate working directory for a branch, so the main checkout (read by the
        MCP server) never changes under readers."""
        wt = self.path.parent / "worktrees" / branch.replace("/", "_")
        if wt.exists():
            self.git("worktree", "remove", "--force", str(wt), check=False)
            _rmtree(wt)
        self.git("worktree", "prune", check=False)
        self.git("worktree", "add", "-B", branch, str(wt), self.main)
        try:
            yield Repo(wt, self.cfg, self.remote)
        finally:
            self.git("worktree", "remove", "--force", str(wt), check=False)
            _rmtree(wt)

    def head_marker(self) -> float:
        p = self.path / ".git" / "index"
        return p.stat().st_mtime if p.exists() else 0.0

    def merged_branches(self) -> list[str]:
        out = self.git("branch", "--merged", self.main, check=False)
        return [b.strip(" *") for b in out.splitlines() if b.strip(" *") != self.main]

    # ---- concurrency helpers (see docs/OPERATIONS.md)
    def run(self, *args: str) -> subprocess.CompletedProcess:
        """Like git() but returns the CompletedProcess and never raises."""
        env = dict(os.environ, GIT_TERMINAL_PROMPT="0")
        env.setdefault("GIT_AUTHOR_NAME", self.cfg.get("author_name", "intelkb-bot"))
        env.setdefault("GIT_AUTHOR_EMAIL", self.cfg.get("author_email", "intelkb-bot@internal"))
        env.setdefault("GIT_COMMITTER_NAME", env["GIT_AUTHOR_NAME"])
        env.setdefault("GIT_COMMITTER_EMAIL", env["GIT_AUTHOR_EMAIL"])
        return subprocess.run(["git", *GIT_OPTS, *args], cwd=self.path, capture_output=True, text=True, env=env,
                              encoding="utf-8", errors="replace")

    def rev(self, ref: str) -> str | None:
        r = self.run("rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}")
        return r.stdout.strip() or None

    def blob(self, ref: str, path: str) -> str | None:
        """Blob hash of path at ref, or None if the file does not exist there."""
        r = self.run("rev-parse", "--verify", "--quiet", f"{ref}:{path}")
        return r.stdout.strip() or None

    def changed_files(self, a: str, b: str) -> list[str]:
        out = self.git("diff", "--name-only", a, b, check=False)
        return [x for x in out.splitlines() if x.strip()]

    def is_ancestor(self, a: str, b: str) -> bool:
        return self.run("merge-base", "--is-ancestor", a, b).returncode == 0

    def remote_head(self, branch: str) -> str | None:
        """Head of a branch on the remote (None if it no longer exists there)."""
        if not self.has_remote:
            return self.rev(branch)
        r = self.run("ls-remote", "--heads", "origin", branch)
        line = r.stdout.strip().splitlines()
        return line[0].split()[0] if r.returncode == 0 and line else None

    def fetch(self) -> None:
        if self.has_remote:
            self.git("fetch", "origin", check=False)

    def force_push_branch(self, branch: str) -> None:
        """Only for bot-owned proposal branches; main is never force-pushed."""
        if branch == self.main:
            raise GitError("refusing to force-push the main branch")
        if self.has_remote:
            self.git("push", "--force", "origin", f"{branch}:{branch}")

    def delete_branch(self, branch: str) -> None:
        if branch == self.main:
            raise GitError("refusing to delete the main branch")
        if self.has_remote:
            self.git("push", "origin", "--delete", branch, check=False)
        self.git("branch", "-D", branch, check=False)

    def push_main(self, reapply=None, attempts: int = 3) -> bool:
        """Push main without ever overwriting someone else's work.

        If the server's main moved on (a merge happened meanwhile): fetch, put our local
        commits on top of the new main (rebase), and push again. If that rebase conflicts and
        `reapply` is given, start from the server's main and call reapply() to redo the change
        (it must commit). Never force-pushes main. Returns False when there is no remote."""
        if not self.has_remote:
            return False
        last = ""
        for _ in range(max(1, attempts)):
            r = self.run("push", "origin", f"{self.main}:{self.main}")
            if r.returncode == 0:
                return True
            last = (r.stderr or r.stdout).strip()
            self.git("fetch", "origin", self.main)
            rb = self.run("rebase", "--autostash", f"origin/{self.main}")
            if rb.returncode == 0:
                continue
            self.run("rebase", "--abort")
            if reapply is None:
                raise GitError(f"push of {self.main} rejected and rebase conflicted: {rb.stderr.strip()[:300]}")
            keep = _local_log_lines(self.path, f"origin/{self.main}", self)
            self.git("reset", "--hard", f"origin/{self.main}")
            _restore_log_lines(self.path, keep)
            reapply()
        raise GitError(f"push of {self.main} rejected {attempts} times: {last[:300]}")

    @contextmanager
    def existing_worktree(self, branch: str):
        """A worktree on an existing branch (for a textual rebase of a branch we cannot re-apply)."""
        wt = self.path.parent / "worktrees" / ("x_" + branch.replace("/", "_"))
        if wt.exists():
            self.git("worktree", "remove", "--force", str(wt), check=False)
            _rmtree(wt)
        self.git("worktree", "prune", check=False)
        self.git("worktree", "add", str(wt), branch)
        try:
            yield Repo(wt, self.cfg, self.remote)
        finally:
            self.git("worktree", "remove", "--force", str(wt), check=False)
            _rmtree(wt)


def _local_log_lines(repo: Path, upstream: str, r: "Repo") -> list[str]:
    """log.md lines we have locally but the server's main does not (kept across a reset)."""
    p = Path(repo) / "log.md"
    if not p.exists():
        return []
    theirs = r.run("show", f"{upstream}:log.md").stdout.splitlines()
    have = set(theirs)
    return [x for x in p.read_text(encoding="utf-8").splitlines() if x.startswith("## [") and x not in have]


def _restore_log_lines(repo: Path, lines: list[str]) -> None:
    if not lines:
        return
    p = Path(repo) / "log.md"
    cur = set(p.read_text(encoding="utf-8").splitlines()) if p.exists() else set()
    add = [x for x in lines if x not in cur]
    if add:
        with open(p, "a", encoding="utf-8", newline="\n") as fh:
            if not cur:
                fh.write("# Log\n\n")
            fh.write("\n".join(add) + "\n")


def open_merge_request(cfg: dict, token: str | None, branch: str, title: str, body: str) -> str | None:
    """Open a merge/pull request; returns its web URL (or None for provider 'none')."""
    prov = cfg.get("provider", "none")
    if prov == "none":
        return None
    api, project, main = cfg["api_url"].rstrip("/"), cfg["project"], cfg.get("main_branch", "main")
    h = {}
    if prov == "gitlab":
        h["PRIVATE-TOKEN"] = token or ""
        r = httpx.post(f"{api}/projects/{quote(project, safe='')}/merge_requests", headers=h, timeout=60,
                       json={"source_branch": branch, "target_branch": main, "title": title, "description": body,
                             "remove_source_branch": True})
        r.raise_for_status(); return r.json().get("web_url")
    if prov in ("gitea", "github"):
        h["Authorization"] = f"token {token}"
        owner, repo = project.split("/", 1)
        r = httpx.post(f"{api}/repos/{owner}/{repo}/pulls", headers=h, timeout=60,
                       json={"head": branch, "base": main, "title": title, "body": body})
        r.raise_for_status(); return r.json().get("html_url")
    if prov == "bitbucket_server":
        h["Authorization"] = f"Bearer {token}"
        proj, repo = project.split("/", 1)
        ref = lambda b: {"id": f"refs/heads/{b}", "repository": {"slug": repo, "project": {"key": proj}}}
        r = httpx.post(f"{api}/projects/{proj}/repos/{repo}/pull-requests", headers=h, timeout=60,
                       json={"title": title, "description": body, "fromRef": ref(branch), "toRef": ref(main)})
        r.raise_for_status(); return ((r.json().get("links") or {}).get("self") or [{}])[0].get("href")
    if prov == "azure_devops":
        import base64
        h["Authorization"] = "Basic " + base64.b64encode(f":{token}".encode()).decode()
        r = httpx.post(f"{api}/{project}/pullrequests?api-version=7.0", headers=h, timeout=60,
                       json={"sourceRefName": f"refs/heads/{branch}", "targetRefName": f"refs/heads/{main}",
                             "title": title, "description": body[:4000]})
        r.raise_for_status(); return r.json().get("url")
    raise GitError(f"unknown git provider '{prov}'")


# ---- merge request updates (best effort; used when a proposal branch is rebuilt or dropped)
def _find_mr(prov: str, api: str, project: str, h: dict, branch: str) -> dict | None:
    if prov == "gitlab":
        r = httpx.get(f"{api}/projects/{quote(project, safe='')}/merge_requests", headers=h, timeout=60,
                      params={"source_branch": branch, "state": "opened"})
        r.raise_for_status(); js = r.json()
        return {"id": js[0]["iid"], "body": js[0].get("description") or ""} if js else None
    if prov in ("gitea", "github"):
        owner, repo = project.split("/", 1)
        params = {"state": "open"}
        if prov == "github":
            params["head"] = f"{owner}:{branch}"
        r = httpx.get(f"{api}/repos/{owner}/{repo}/pulls", headers=h, timeout=60, params=params)
        r.raise_for_status()
        js = [p for p in r.json() if (p.get("head") or {}).get("ref") == branch]
        return {"id": js[0]["number"], "body": js[0].get("body") or ""} if js else None
    if prov == "bitbucket_server":
        proj, repo = project.split("/", 1)
        r = httpx.get(f"{api}/projects/{proj}/repos/{repo}/pull-requests", headers=h, timeout=60,
                      params={"at": f"refs/heads/{branch}", "direction": "OUTGOING", "state": "OPEN"})
        r.raise_for_status(); js = r.json().get("values") or []
        return {"id": js[0]["id"], "version": js[0].get("version", 0), "body": js[0].get("description") or ""} \
            if js else None
    if prov == "azure_devops":
        r = httpx.get(f"{api}/{project}/pullrequests", headers=h, timeout=60,
                      params={"searchCriteria.sourceRefName": f"refs/heads/{branch}",
                              "searchCriteria.status": "active", "api-version": "7.0"})
        r.raise_for_status(); js = r.json().get("value") or []
        return {"id": js[0]["pullRequestId"], "body": js[0].get("description") or ""} if js else None
    return None


def _headers(prov: str, token: str | None) -> dict:
    if prov == "gitlab":
        return {"PRIVATE-TOKEN": token or ""}
    if prov in ("gitea", "github"):
        return {"Authorization": f"token {token}"}
    if prov == "bitbucket_server":
        return {"Authorization": f"Bearer {token}"}
    if prov == "azure_devops":
        import base64
        return {"Authorization": "Basic " + base64.b64encode(f":{token}".encode()).decode()}
    return {}


def update_merge_request(cfg: dict, token: str | None, branch: str, body: str | None = None,
                         close: bool = False) -> bool:
    """Replace the description of the open MR for `branch`, and/or close it. Returns True if done."""
    prov = cfg.get("provider", "none")
    if prov == "none":
        return False
    api, project = cfg["api_url"].rstrip("/"), cfg["project"]
    h = _headers(prov, token)
    mr = _find_mr(prov, api, project, h, branch)
    if not mr:
        return False
    if prov == "gitlab":
        js = {**({"description": body} if body is not None else {}), **({"state_event": "close"} if close else {})}
        httpx.put(f"{api}/projects/{quote(project, safe='')}/merge_requests/{mr['id']}", headers=h, json=js,
                  timeout=60).raise_for_status()
    elif prov in ("gitea", "github"):
        owner, repo = project.split("/", 1)
        js = {**({"body": body} if body is not None else {}), **({"state": "closed"} if close else {})}
        httpx.patch(f"{api}/repos/{owner}/{repo}/pulls/{mr['id']}", headers=h, json=js,
                    timeout=60).raise_for_status()
    elif prov == "bitbucket_server":
        proj, repo = project.split("/", 1)
        base = f"{api}/projects/{proj}/repos/{repo}/pull-requests/{mr['id']}"
        if body is not None:
            r = httpx.put(base, headers=h, timeout=60, json={"version": mr["version"], "description": body})
            r.raise_for_status(); mr["version"] = r.json().get("version", mr["version"])
        if close:
            httpx.post(f"{base}/decline", headers=h, timeout=60,
                       params={"version": mr["version"]}).raise_for_status()
    elif prov == "azure_devops":
        js = {**({"description": body[:4000]} if body is not None else {}), **({"status": "abandoned"} if close else {})}
        httpx.patch(f"{api}/{project}/pullrequests/{mr['id']}", headers=h, json=js, timeout=60,
                    params={"api-version": "7.0"}).raise_for_status()
    return True

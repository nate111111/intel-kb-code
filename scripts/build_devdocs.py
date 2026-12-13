"""Offline library documentation for coding agents inside the closed network (docs/DEVDOCS.md).

Run on the internet-connected build PC, with the build venv's Python (build_offline.ps1 step 7c,
skip with -SkipDevDocs). Every part only warns on failure; the script exits 0 unless it is used wrongly.

    python scripts/build_devdocs.py offline/devdocs [--only lancedb,pyarrow] [--no-upstream] [--no-python-docs]

Writes into the output folder:
  api/<dist>.md        (a) API reference generated OFFLINE from the installed packages: version, licence,
                       every library name intelkb uses with "used by intelkb at file:line", and the
                       signatures and docstrings of those names, their classes' public methods, the
                       classes their return annotations name, and a one-line list of each module used.
  api/usage.json       the same usage scan as data: library name -> [intelkb/file.py:line, ...]
  upstream/<dist>/     (b) the project's own docs at the installed version: docs/ folders, README,
                       CHANGELOG, migration guides, licence, from the PyPI sdist, or the GitHub source
                       archive when the sdist has no docs folder. Text files only, size-capped.
  python/              (c) the official Python docs (plain text archive) for the Python version used.
  manifest.json        what is here: per package version, licence, source URL and SHA-256 of each
                       download, every upstream file with its size and SHA-256, and any warnings.
  README.md            (d) the index, and how to search: python scripts/devdocs_search.py "<query>"

Only the Python standard library is needed (plus the packages being documented). HTTP goes through the
system proxy settings; on Windows the system certificate store is used when truststore is installed.
Downloaded archives are never unpacked whole: only selected text files are copied out, with checked names.
"""
from __future__ import annotations

import argparse
import ast
import datetime as dt
import hashlib
import importlib
import importlib.metadata as md
import inspect
import io
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tarfile
import tempfile
import textwrap
import time
import urllib.parse
import urllib.request
import zipfile
from pathlib import Path, PurePosixPath

ROOT = Path(__file__).resolve().parents[1]
USER_AGENT = "intel-kb-devdocs/1.0 (offline documentation bundle; python urllib)"
FORMAT = 1

# (distribution name, import names, fetch upstream docs). Keep in step with requirements.txt.
PACKAGES: list[tuple[str, list[str], bool]] = [
    ("lancedb", ["lancedb"], True),
    ("pyarrow", ["pyarrow"], True),
    ("docling", ["docling"], True),
    ("docling-core", ["docling_core"], True),
    ("markitdown", ["markitdown"], True),
    ("python-docx", ["docx"], True),
    ("python-pptx", ["pptx"], True),
    ("openpyxl", ["openpyxl"], True),
    ("pypdf", ["pypdf"], True),
    ("transformers", ["transformers"], True),
    ("tokenizers", ["tokenizers"], True),
    ("onnxruntime", ["onnxruntime"], True),
    ("fastembed", ["fastembed"], True),
    ("mcp", ["mcp"], True),
    ("httpx", ["httpx"], True),
    ("uvicorn", ["uvicorn"], True),
    ("starlette", ["starlette"], True),
    ("rdflib", ["rdflib"], True),
    ("pyshacl", ["pyshacl"], True),
    ("rapidfuzz", ["rapidfuzz"], True),
    ("keyring", ["keyring"], True),
    ("psutil", ["psutil"], True),
    ("truststore", ["truststore"], True),
    ("PyYAML", ["yaml"], True),
    ("concurrent-log-handler", ["concurrent_log_handler"], True),
    # Also imported by intelkb; API reference only for the big ones (their source archives are huge).
    ("numpy", ["numpy"], True),
    ("lxml", ["lxml"], True),
    ("safetensors", ["safetensors"], True),
    ("huggingface-hub", ["huggingface_hub"], True),
    ("torch", ["torch"], False),
]

# What to copy out of a source archive.
DOC_DIRS = {"docs", "doc", "documentation"}
TOP_NAMES = re.compile(r"^(readme|changelog|changes|history|news|release|releases|release_notes|migration|migrating|"
                       r"upgrading|upgrade|license|licence|copying|notice|security|authors)([._-].*)?$", re.I)
TEXT_EXT = {".md", ".markdown", ".rst", ".txt", ".mdx"}
SKIP_PARTS = {"_build", "locale", "locales", "translations", "_static", "_templates", "node_modules", ".github",
              "tests", "test", "images", "img", "assets", "requirements", "third_party", "third-party", "subprojects",
              "extern", "external", "benchmarks"}
LANG_DIRS = {"ar", "bn", "de", "es", "fa", "fr", "he", "hi", "it", "ja", "ko", "ms", "pl", "pt", "pt-br", "ru", "te",
             "th", "tr", "uk", "vi", "zh", "zh-cn", "zh-hans", "zh-hant", "zh_cn", "zh-tw"}
MAX_FILE_BYTES = 2 * 1024 * 1024
MAX_REL_PATH = 150        # Windows paths stay under 260 characters below C:\...\offline\devdocs\upstream\<dist>\
WIN_RESERVED = {"con", "prn", "aux", "nul"} | {f"com{i}" for i in range(1, 10)} | {f"lpt{i}" for i in range(1, 10)}

DOC_CHARS = 6000          # longest docstring kept for a name intelkb uses
METHOD_DOC_CHARS = 1500   # longest docstring kept for a method
MAX_METHODS = 80
MAX_RELATED = 25          # classes added through return annotations, per package
MAX_MODULE_LIST = 250


def log(msg: str) -> None:
    print(msg, flush=True)


def warn(msg: str, warnings: list[str] | None = None) -> None:
    print("WARNING: " + msg, flush=True)
    if warnings is not None:
        warnings.append(msg)


def sha256_bytes(b: bytes) -> str:
    return hashlib.sha256(b).hexdigest()


# --------------------------------------------------------------------------------------------- (a) usage scan

def scan_usage(src: Path, modules: set[str], base: Path | None = None) -> dict[str, list[str]]:
    """Library names intelkb uses -> sorted 'path:line' list. Finds imports (any scope) and attribute
    chains on imported names, e.g. `import pyarrow as pa` + `pa.table(...)` -> pyarrow.table."""
    base = base or src.parent
    uses: dict[str, set[str]] = {}

    def add(name: str, rel: str, line: int) -> None:
        uses.setdefault(name, set()).add(f"{rel}:{line}")

    for f in sorted(src.rglob("*.py")):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"), filename=str(f))
        except (SyntaxError, UnicodeDecodeError, OSError):
            continue
        rel = f.relative_to(base).as_posix()
        aliases: dict[str, str] = {}
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for a in node.names:
                    if a.name.split(".")[0] in modules:
                        if a.asname:
                            aliases[a.asname] = a.name
                        else:
                            aliases[a.name.split(".")[0]] = a.name.split(".")[0]
                        add(a.name, rel, node.lineno)
            elif isinstance(node, ast.ImportFrom) and node.level == 0 and node.module:
                if node.module.split(".")[0] in modules:
                    for a in node.names:
                        if a.name == "*":
                            add(node.module, rel, node.lineno)
                            continue
                        full = f"{node.module}.{a.name}"
                        aliases[a.asname or a.name] = full
                        add(full, rel, node.lineno)
        if not aliases:
            continue
        parents: dict[int, ast.AST] = {}
        for node in ast.walk(tree):
            for child in ast.iter_child_nodes(node):
                parents[id(child)] = node
        for node in ast.walk(tree):
            if not isinstance(node, ast.Attribute) or isinstance(parents.get(id(node)), ast.Attribute):
                continue
            chain, cur = [], node
            while isinstance(cur, ast.Attribute):
                chain.append(cur.attr)
                cur = cur.value
            if isinstance(cur, ast.Name) and cur.id in aliases:
                add(".".join([aliases[cur.id]] + chain[::-1]), rel, node.lineno)
    return {k: sorted(v, key=_loc_key) for k, v in sorted(uses.items())}


def _loc_key(loc: str):
    p, _, n = loc.rpartition(":")
    return (p, int(n) if n.isdigit() else 0)


def attribute_names(src: Path) -> set[str]:
    """Every `x.name` attribute name in the code: marks methods intelkb probably calls."""
    out: set[str] = set()
    for f in src.rglob("*.py"):
        try:
            tree = ast.parse(f.read_text(encoding="utf-8"))
        except (SyntaxError, UnicodeDecodeError, OSError):
            continue
        out.update(n.attr for n in ast.walk(tree) if isinstance(n, ast.Attribute))
    return out


# --------------------------------------------------------------------------------------------- (a) API reference

def dist_info(dist: str) -> dict:
    try:
        meta = md.metadata(dist)
    except md.PackageNotFoundError:
        return {}
    lic = meta.get("License-Expression") or ""
    if not lic:
        raw = (meta.get("License") or "").strip()
        lic = raw if raw and len(raw) < 80 and "\n" not in raw else ""
    if not lic:
        cls = [c.split("::")[-1].strip() for c in (meta.get_all("Classifier") or []) if c.startswith("License ::")]
        lic = "; ".join(cls)
    urls = {}
    for u in meta.get_all("Project-URL") or []:
        k, _, v = u.partition(",")
        urls[k.strip()] = v.strip()
    if meta.get("Home-page"):
        urls.setdefault("Homepage", meta.get("Home-page"))
    return {"version": meta.get("Version") or md.version(dist), "licence": lic or "unknown",
            "summary": meta.get("Summary") or "", "project_urls": urls}


def resolve(name: str):
    """Import the longest module prefix of a dotted name and walk the rest as attributes."""
    parts = name.split(".")
    for i in range(len(parts), 0, -1):
        try:
            obj = importlib.import_module(".".join(parts[:i]))
        except Exception:
            continue
        try:
            for p in parts[i:]:
                obj = getattr(obj, p)
            return obj
        except Exception:
            return None
    return None


def signature(obj) -> str:
    try:
        return str(inspect.signature(obj))
    except (TypeError, ValueError):
        ts = getattr(obj, "__text_signature__", None)
        if ts:
            return ts.replace("$self, ", "").replace("$self", "").replace("$module, ", "")
        return "(...)"


def docstring(obj, limit: int) -> str:
    try:
        d = inspect.getdoc(obj) or ""
    except Exception:
        d = ""
    d = d.strip()
    if len(d) > limit:
        d = d[:limit].rstrip() + "\n... (docstring cut; full text in the package source or upstream/)"
    return d


def first_line(obj) -> str:
    d = docstring(obj, 400)
    return d.split("\n\n")[0].replace("\n", " ")[:200] if d else ""


def kind(obj) -> str:
    if inspect.ismodule(obj):
        return "module"
    if inspect.isclass(obj):
        return "class"
    if callable(obj):
        return "function"
    return type(obj).__name__


def defined_where(obj) -> str:
    mod = getattr(obj, "__module__", None) or ""
    qn = getattr(obj, "__qualname__", None) or getattr(obj, "__name__", "")
    return f"{mod}.{qn}" if mod and qn else ""


def source_loc(obj) -> str:
    try:
        f = inspect.getsourcefile(obj)
        _, line = inspect.getsourcelines(obj)
    except Exception:
        return ""
    if not f:
        return ""
    p = Path(f)
    for i, part in enumerate(p.parts):
        if part == "site-packages":
            return "/".join(p.parts[i + 1:]) + f":{line}"
    return f"{p.name}:{line}"


def fence(text: str) -> str:
    return "```text\n" + text.replace("```", "'''") + "\n```"


def related_classes(obj, top: str) -> list[type]:
    """Classes of the same package named in a function's (or methods') return annotation."""
    out = []
    funcs = [obj]
    if inspect.isclass(obj):
        funcs = [m for n, m in vars(obj).items() if not n.startswith("_") and callable(m)]
    for f in funcs:
        try:
            ann = inspect.signature(f).return_annotation
        except (TypeError, ValueError):
            continue
        if ann is inspect.Signature.empty:
            continue
        text = ann if isinstance(ann, str) else getattr(ann, "__name__", None) or str(ann)
        g = getattr(f, "__globals__", {}) or {}
        mod = sys.modules.get(getattr(f, "__module__", "") or "")
        for ident in set(re.findall(r"[A-Za-z_][A-Za-z0-9_]*", text)):
            cand = g.get(ident) or (getattr(mod, ident, None) if mod else None)
            if inspect.isclass(cand) and (getattr(cand, "__module__", "") or "").split(".")[0] == top:
                out.append(cand)
    return out


def class_section(cls, used_attrs: set[str], used_methods_here: set[str]) -> list[str]:
    lines = []
    names = []
    for n in sorted(dir(cls)):
        if n.startswith("_") and n != "__init__":
            continue
        try:
            m = inspect.getattr_static(cls, n)
        except AttributeError:
            continue
        names.append((n, m))
    shown = 0
    for n, m in names:
        if shown >= MAX_METHODS:
            lines.append(f"- ... {len(names) - shown} more public members (see the source)")
            break
        mark = " (used by intelkb)" if n in used_methods_here else (" (name used in intelkb)" if n in used_attrs else "")
        if isinstance(m, property):
            lines.append(f"- `{n}` property{mark}" + (f": {first_line(m)}" if first_line(m) else ""))
        elif isinstance(m, (staticmethod, classmethod)) or callable(m):
            fn = getattr(cls, n, m)
            lines.append(f"\n#### `{cls.__name__}.{n}{signature(fn)}`{mark}\n")
            d = docstring(fn, METHOD_DOC_CHARS)
            if d and not (n == "__init__" and d == docstring(cls, METHOD_DOC_CHARS)):
                lines.append(fence(d))
        else:
            lines.append(f"- `{n}` = {type(m).__name__}{mark}")
        shown += 1
    return lines


def module_listing(mod, top: str) -> list[str]:
    names = getattr(mod, "__all__", None)
    if not isinstance(names, (list, tuple)):
        names = [n for n in dir(mod) if not n.startswith("_")]
    rows = []
    for n in sorted(set(map(str, names))):
        if n.startswith("_"):
            continue
        try:
            o = getattr(mod, n)
        except Exception:
            continue
        if inspect.ismodule(o):
            if not (o.__name__ or "").startswith(top):
                continue
            rows.append(f"- `{n}` (module)")
            continue
        om = (getattr(o, "__module__", "") or "")
        if (inspect.isclass(o) or inspect.isfunction(o) or inspect.isbuiltin(o)) and om and not om.startswith(top):
            continue
        fl = first_line(o) if (inspect.isclass(o) or callable(o)) else ""
        sig = signature(o) if callable(o) and not inspect.isclass(o) else ""
        rows.append(f"- `{n}{sig}` ({kind(o)})" + (f": {fl}" if fl else ""))
        if len(rows) >= MAX_MODULE_LIST:
            rows.append("- ... (list cut)")
            break
    return rows


def api_markdown(dist: str, import_names: list[str], usage: dict[str, list[str]], used_attrs: set[str]) -> str:
    info = dist_info(dist)
    top = import_names[0]
    mine = {k: v for k, v in usage.items() if k.split(".")[0] in import_names}
    out = [f"# {dist} {info.get('version', '?')}: API reference for intelkb", "",
           f"- Package: `{dist}` version **{info.get('version', '?')}** (installed in the build venv; the bundle locks the same version)",
           f"- Import as: {', '.join('`' + n + '`' for n in import_names)}",
           f"- Licence: {info.get('licence', 'unknown')}",
           f"- Summary: {info.get('summary', '')}"]
    for k, v in sorted(info.get("project_urls", {}).items()):
        out.append(f"- {k}: {v}")
    out += ["", "Generated offline from the installed package by scripts/build_devdocs.py. Only the names intelkb uses",
            "are documented in full; the upstream docs for this version are in `../upstream/" + dist + "/` if they could be fetched.",
            "", "## Used by intelkb", "",
            "| Name | Used at |", "| --- | --- |"]
    for name, locs in mine.items():
        shown = ", ".join(locs[:12]) + (f", ... ({len(locs)} places)" if len(locs) > 12 else "")
        out.append(f"| `{name}` | {shown} |")
    if not mine:
        out.append("| (none found by the scan) | |")
    out.append("")

    # Objects to document: every used name; modules that names are imported from get a listing,
    # and so do the top-level modules (also when intelkb uses the package only indirectly).
    documented: dict[int, str] = {}
    modules: dict[str, object] = {}
    for n in import_names:
        m = resolve(n)
        if inspect.ismodule(m):
            modules[m.__name__] = m
    sections: list[str] = []
    related: list[type] = []
    unresolved = []
    for name in mine:
        obj = resolve(name)
        if obj is None:
            unresolved.append(name)
            continue
        parent = resolve(name.rsplit(".", 1)[0]) if "." in name else None
        if inspect.ismodule(obj):
            modules.setdefault(obj.__name__, obj)
            continue
        if inspect.ismodule(parent):
            modules.setdefault(parent.__name__, parent)
        if id(obj) in documented:
            continue
        documented[id(obj)] = name
        sections += _object_section(name, obj, used_attrs, mine)
        related += related_classes(obj, top)
    extra = []
    seen_rel = set()
    while related and len(extra) < MAX_RELATED:
        c = related.pop(0)
        if id(c) in documented or id(c) in seen_rel:
            continue
        seen_rel.add(id(c))
        extra.append(c)
        related += related_classes(c, top)
    if unresolved:
        out += ["Names the scan found but that do not exist in this version (or need an optional extra):", ""]
        out += [f"- `{n}`" for n in unresolved] + [""]
    out += ["## Names intelkb uses", ""] + (sections or ["(none)"]) + [""]
    if extra:
        out += ["## Related classes (returned by the names above)", ""]
        for c in extra:
            documented[id(c)] = defined_where(c)
            out += _object_section(defined_where(c), c, used_attrs, mine)
        out.append("")
    if modules:
        out += ["## Modules intelkb imports from: public names", ""]
        for mname, mod in sorted(modules.items()):
            out += [f"### `{mname}`", ""]
            d = docstring(mod, 1500)
            if d:
                out += [fence(d), ""]
            out += module_listing(mod, top) + [""]
    return "\n".join(out).rstrip() + "\n"


def _object_section(name: str, obj, used_attrs: set[str], mine: dict[str, list[str]]) -> list[str]:
    k = kind(obj)
    where = defined_where(obj)
    loc = source_loc(obj)
    lines = [f"### `{name}` ({k})", ""]
    if where and where != name:
        lines.append(f"Defined as `{where}`" + (f" in `{loc}`" if loc else "") + ".")
    elif loc:
        lines.append(f"Source: `{loc}`.")
    if callable(obj):
        lines += ["", f"Signature: `{name.rsplit('.', 1)[-1]}{signature(obj)}`"]
    d = docstring(obj, DOC_CHARS)
    if d:
        lines += ["", fence(d)]
    elif not inspect.isclass(obj) and not callable(obj):
        r = repr(obj)
        lines += ["", f"Value: `{r[:300]}`"]
    if inspect.isclass(obj):
        prefix = name + "."
        here = {n[len(prefix):].split(".")[0] for n in mine if n.startswith(prefix)}
        lines += ["", "Public members:", ""] + class_section(obj, used_attrs, here)
    lines.append("")
    return lines


def build_api_one(dist: str, import_names: list[str], usage_file: Path, out_file: Path, attrs_file: Path) -> int:
    usage = json.loads(usage_file.read_text(encoding="utf-8"))
    attrs = set(json.loads(attrs_file.read_text(encoding="utf-8")))
    text = api_markdown(dist, import_names, usage, attrs)
    out_file.write_text(text, encoding="utf-8", newline="\n")
    return 0


def build_api(out: Path, packages, src: Path, timeout: int, manifest: dict) -> None:
    api = out / "api"
    api.mkdir(parents=True, exist_ok=True)
    mods = {m for _, names, _ in PACKAGES + list(packages) for m in names}   # usage.json always covers every package
    usage = scan_usage(src, mods, src.parent)
    (api / "usage.json").write_text(json.dumps(usage, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    attrs_file = Path(tempfile.mkdtemp(prefix="devdocs-")) / "attrs.json"
    attrs_file.write_text(json.dumps(sorted(attribute_names(src))), encoding="utf-8")
    try:
        for dist, names, _ in packages:
            entry = manifest["packages"].setdefault(dist, {})
            info = dist_info(dist)
            entry.update({"import_names": names, "version": info.get("version", ""), "licence": info.get("licence", "")})
            n_used = sum(1 for k in usage if k.split(".")[0] in names)
            if not info:
                entry["api"] = {"status": "not installed"}
                warn(f"{dist}: not installed in this Python; no API reference", manifest["warnings"])
                continue
            f = api / f"{dist}.md"
            t0 = time.time()
            # One process per package: a crash or hang while importing one library cannot stop the rest.
            cmd = [sys.executable, str(Path(__file__).resolve()), "--api-one", dist, "--import-names", ",".join(names),
                   "--usage", str(api / "usage.json"), "--attrs", str(attrs_file), "--api-out", str(f)]
            try:
                r = subprocess.run(cmd, capture_output=True, text=True, encoding="utf-8", errors="replace", timeout=timeout)
                ok, err = r.returncode == 0 and f.is_file(), (r.stderr or "").strip()[-800:]
            except subprocess.TimeoutExpired:
                ok, err = False, f"timed out after {timeout} s"
            if ok:
                entry["api"] = {"status": "ok", "file": f"api/{dist}.md", "used_names": n_used, "bytes": f.stat().st_size}
                log(f"  api  {dist} {info['version']}: {n_used} names used, {f.stat().st_size // 1024} KB ({time.time() - t0:.0f} s)")
            else:
                entry["api"] = {"status": "failed", "error": err}
                warn(f"{dist}: API reference failed: {err.splitlines()[-1] if err else 'unknown error'}", manifest["warnings"])
    finally:
        shutil.rmtree(attrs_file.parent, ignore_errors=True)


# --------------------------------------------------------------------------------------------- downloads

_SSL_CTX = None


def _ssl_context():
    global _SSL_CTX
    if _SSL_CTX is None:
        import ssl
        _SSL_CTX = ssl.create_default_context()
        if sys.platform == "win32":
            try:   # company proxies with their own CA: use the Windows certificate store
                import truststore
                _SSL_CTX = truststore.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            except Exception:
                pass
    return _SSL_CTX


def http_get(url: str, max_bytes: int, timeout: int = 60, tries: int = 3) -> bytes:
    """GET with retries; refuses (ValueError) a body larger than max_bytes without reading all of it."""
    last = None
    for attempt in range(1, tries + 1):
        try:
            req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT})
            with urllib.request.urlopen(req, timeout=timeout, context=_ssl_context()) as r:
                size = r.headers.get("Content-Length")
                if size and size.isdigit() and int(size) > max_bytes:
                    raise ValueError(f"{int(size) // (1024 * 1024)} MB is over the download limit of {max_bytes // (1024 * 1024)} MB")
                buf = io.BytesIO()
                while True:
                    chunk = r.read(1 << 20)
                    if not chunk:
                        break
                    buf.write(chunk)
                    if buf.tell() > max_bytes:
                        raise ValueError(f"over the download limit of {max_bytes // (1024 * 1024)} MB")
                return buf.getvalue()
        except ValueError:
            raise
        except urllib.error.HTTPError as e:
            if e.code in (403, 404, 410):
                raise
            last = e
        except Exception as e:  # network errors: retry
            last = e
        if attempt < tries:
            time.sleep(2 * attempt)
    raise last  # type: ignore[misc]


def pypi_release(dist: str, version: str, index: str) -> dict:
    url = f"{index.rstrip('/')}/{urllib.parse.quote(dist)}/{urllib.parse.quote(version)}/json"
    return json.loads(http_get(url, 20 * 1024 * 1024).decode("utf-8"))


def pypi_licence(info: dict) -> str:
    lic = info.get("license_expression") or ""
    if not lic:
        raw = (info.get("license") or "").strip()
        lic = raw if raw and len(raw) < 80 and "\n" not in raw else ""
    if not lic:
        lic = "; ".join(c.split("::")[-1].strip() for c in info.get("classifiers") or [] if c.startswith("License ::"))
    return lic or "unknown"


def github_repo(urls: dict) -> tuple[str, str] | None:
    for k in sorted(urls, key=lambda k: (0 if k.lower() in ("source", "source code", "repository", "code", "github") else 1, k)):
        m = re.match(r"https?://(?:www\.)?github\.com/([^/\s]+)/([^/\s#?]+)", urls[k] or "")
        if m:
            return m.group(1), m.group(2).removesuffix(".git")
    return None


# --------------------------------------------------------------------------------------------- (b) archive extraction

def archive_members(data: bytes, name: str):
    """(relative posix path without the top folder, size, reader) for regular files in a tar or zip."""
    if name.endswith(".zip"):
        z = zipfile.ZipFile(io.BytesIO(data))
        for i in z.infolist():
            if i.is_dir():
                continue
            yield i.filename, i.file_size, (lambda i=i: z.read(i))
    else:
        t = tarfile.open(fileobj=io.BytesIO(data), mode="r:*")
        for m in t:
            if not m.isreg():          # no links, devices or folders
                continue
            yield m.name, m.size, (lambda m=m: t.extractfile(m).read())


def safe_rel(path: str) -> str | None:
    """Archive path -> safe relative path with the top folder removed, or None."""
    p = path.replace("\\", "/")
    if p.startswith("/") or re.match(r"^[A-Za-z]:", p):
        return None
    parts = [x for x in PurePosixPath(p).parts if x not in ("", ".")]
    if len(parts) < 2 or any(x == ".." for x in parts):
        return None
    parts = parts[1:]
    for x in parts:
        if re.search(r'[<>:"|?*\x00-\x1f]', x) or x.endswith((" ", ".")) or x.split(".")[0].lower() in WIN_RESERVED:
            return None
    rel = "/".join(parts)
    return rel if len(rel) <= MAX_REL_PATH else None


def wanted(rel: str) -> int | None:
    """Priority for a file to keep (lower first), or None to skip it."""
    parts = rel.split("/")
    name = parts[-1]
    ext = os.path.splitext(name)[1].lower()
    if len(parts) == 1:
        if TOP_NAMES.match(name) and (ext in TEXT_EXT or ext == ""):
            return 0
        return None
    lowered = [p.lower() for p in parts[:-1]]
    if any(p in SKIP_PARTS or p.startswith(("vendor", "_vendor")) for p in lowered):
        return None
    doc_at = next((i for i, p in enumerate(lowered) if p in DOC_DIRS), None)
    if doc_at is None or doc_at > 2:
        # a package's own README/CHANGELOG one level down (monorepos: bindings/python/README.md)
        return 3 if len(parts) <= 3 and TOP_NAMES.match(name) and ext in TEXT_EXT else None
    if any(p in LANG_DIRS for p in lowered[doc_at + 1:]):
        return None
    if ext not in TEXT_EXT:
        return None
    if re.search(r"(changelog|changes|history|migrat|upgrad|release)", rel, re.I):
        return 1
    return 2


def extract_docs(data: bytes, archive_name: str, dest: Path, cap: int, have: set[str]) -> tuple[list[dict], bool]:
    """Copy the wanted text files from an archive into dest (at most cap bytes). Returns (files, truncated)."""
    cands = []
    for path, size, reader in archive_members(data, archive_name):
        rel = safe_rel(path)
        if rel is None or size > MAX_FILE_BYTES:
            continue
        pr = wanted(rel)
        if pr is None or rel.lower() in have:
            continue
        cands.append((pr, rel.count("/"), rel, size, reader))
    cands.sort(key=lambda c: c[:3])
    files, total, truncated = [], sum(_existing_sizes(dest)), False
    for pr, _, rel, size, reader in cands:
        if total + size > cap:
            truncated = True
            continue
        body = reader()
        target = dest.joinpath(*rel.split("/"))
        target.parent.mkdir(parents=True, exist_ok=True)
        target.write_bytes(body)
        have.add(rel.lower())
        total += len(body)
        files.append({"path": rel, "bytes": len(body), "sha256": sha256_bytes(body)})
    return files, truncated


def _existing_sizes(dest: Path):
    if dest.is_dir():
        for f in dest.rglob("*"):
            if f.is_file():
                yield f.stat().st_size


def fetch_upstream(dist: str, version: str, out: Path, per_cap: int, max_download: int, budget: int,
                   index: str, use_github: bool) -> dict:
    """Upstream docs for one package. Never raises: returns the manifest entry."""
    dest = out / "upstream" / dist
    if dest.exists():
        shutil.rmtree(dest)
    entry: dict = {"status": "failed", "version": version, "sources": [], "files": [], "bytes": 0, "truncated": False,
                   "warnings": []}
    cap = min(per_cap, budget)
    if cap <= 0:
        entry.update(status="skipped", warnings=["total size limit reached"])
        return entry
    have: set[str] = set()
    try:
        rel = pypi_release(dist, version, index)
    except Exception as e:
        entry["warnings"].append(f"PyPI metadata: {e}")
        rel = {}
    info = rel.get("info") or {}
    if info:
        entry["licence"] = pypi_licence(info)
    sdists = [u for u in rel.get("urls") or [] if u.get("packagetype") == "sdist"]
    has_docs_dir = False
    if sdists:
        u = sdists[0]
        try:
            if u.get("size") and u["size"] > max_download:
                raise ValueError(f"sdist is {u['size'] // (1024 * 1024)} MB, over the download limit")
            data = http_get(u["url"], max_download)
            digest = sha256_bytes(data)
            want = (u.get("digests") or {}).get("sha256")
            if want and want != digest:
                raise ValueError(f"SHA-256 {digest} does not match PyPI's {want}")
            files, trunc = extract_docs(data, u["filename"], dest, cap, have)
            entry["sources"].append({"kind": "pypi-sdist", "url": u["url"], "sha256": digest, "bytes": len(data),
                                     "files": len(files)})
            entry["files"] += files
            entry["truncated"] |= trunc
            has_docs_dir = any("/" in f["path"] for f in files)
        except Exception as e:
            entry["warnings"].append(f"sdist: {e}")
    else:
        entry["warnings"].append("no sdist on PyPI for this version")
    if use_github and not has_docs_dir and not entry["truncated"]:
        repo = github_repo({**(info.get("project_urls") or {}), "Homepage": info.get("home_page") or ""})
        if repo:
            owner, name = repo
            got = False
            errs = []
            for tag in (f"v{version}", version, f"{dist}-{version}", f"{dist}-v{version}", f"{name}-{version}"):
                url = f"https://github.com/{owner}/{name}/archive/refs/tags/{urllib.parse.quote(tag)}.tar.gz"
                try:
                    data = http_get(url, max_download, tries=1)
                except urllib.error.HTTPError as e:
                    errs.append(f"{tag}: HTTP {e.code}")
                    if e.code == 404:
                        continue
                    break
                except Exception as e:
                    errs.append(f"{tag}: {e}")
                    break
                files, trunc = extract_docs(data, url, dest, cap, have)
                entry["sources"].append({"kind": "github-archive", "url": url, "ref": tag, "sha256": sha256_bytes(data),
                                         "bytes": len(data), "files": len(files)})
                entry["files"] += files
                entry["truncated"] |= trunc
                got = True
                break
            if not got:
                entry["warnings"].append(f"GitHub archive {owner}/{name}: " + "; ".join(errs[-3:]))
        else:
            entry["warnings"].append("no GitHub repository in the project URLs")
    entry["bytes"] = sum(f["bytes"] for f in entry["files"])
    entry["status"] = "ok" if entry["files"] else "failed"
    if not entry["files"] and dest.exists():
        shutil.rmtree(dest)
    return entry


def build_upstream(out: Path, packages, manifest: dict, old: dict, per_cap: int, total_cap: int, max_download: int,
                   index: str, use_github: bool) -> None:
    used = int((manifest.get("python_docs") or {}).get("bytes") or 0)   # (c) runs first and counts too
    for dist, _, upstream in packages:
        entry = manifest["packages"].setdefault(dist, {})
        version = entry.get("version") or (dist_info(dist).get("version") or "")
        if not upstream:
            entry["upstream"] = {"status": "skipped", "warnings": ["not fetched by design (source archive too large); see api/"]}
            continue
        if not version:
            entry["upstream"] = {"status": "skipped", "warnings": ["package not installed"]}
            continue
        prev = ((old.get("packages") or {}).get(dist) or {}).get("upstream") or {}
        dest = out / "upstream" / dist
        if (prev.get("status") == "ok" and prev.get("version") == version and dest.is_dir()
                and sum(_existing_sizes(dest)) == prev.get("bytes")):
            entry["upstream"] = prev
            used += prev.get("bytes", 0)
            log(f"  docs {dist} {version}: kept from the last build ({prev.get('bytes', 0) // 1024} KB)")
            continue
        t0 = time.time()
        e = fetch_upstream(dist, version, out, per_cap, max_download, total_cap - used, index, use_github)
        entry["upstream"] = e
        if e.get("licence") and not entry.get("licence"):
            entry["licence"] = e["licence"]
        used += e.get("bytes", 0)
        if e["status"] == "ok":
            src = ", ".join(s["kind"] for s in e["sources"])
            log(f"  docs {dist} {version}: {len(e['files'])} files, {e['bytes'] // 1024} KB from {src}"
                + (" (cut at the size limit)" if e["truncated"] else "") + f" ({time.time() - t0:.0f} s)")
        for w in e.get("warnings") or []:
            warn(f"{dist}: {w}", manifest["warnings"] if e["status"] != "ok" else None)


# --------------------------------------------------------------------------------------------- (c) Python docs

def python_docs(out: Path, version: str, page_url: str, manifest_old: dict, max_download: int) -> dict:
    dest = out / "python"
    prev = manifest_old.get("python_docs") or {}
    if prev.get("status") == "ok" and prev.get("version") == version and dest.is_dir() and any(dest.rglob("*.txt")):
        log(f"  python docs {version}: kept from the last build")
        return prev
    entry: dict = {"status": "failed", "version": version, "licence": "PSF-2.0 (documentation: PSF licence)", "warnings": []}
    base = page_url.rsplit("/", 1)[0] + "/"
    cands = []
    try:
        page = http_get(page_url, 5 * 1024 * 1024).decode("utf-8", "replace")
        for href in re.findall(r'href="([^"]*docs-text\.(?:zip|tar\.bz2))"', page):
            cands.append(urllib.parse.urljoin(page_url, href))
    except Exception as e:
        entry["warnings"].append(f"download page {page_url}: {e}")
    cands += [f"{base}archives/python-{version}-docs-text.zip", f"{base}archives/python-{version}-docs-text.tar.bz2"]
    seen = set()
    for url in [c for c in cands if not (c in seen or seen.add(c))]:
        try:
            data = http_get(url, max_download)
        except Exception as e:
            entry["warnings"].append(f"{url}: {e}")
            continue
        if dest.exists():
            shutil.rmtree(dest)
        n, total = 0, 0
        for path, size, reader in archive_members(data, url):
            rel = safe_rel(path)
            if rel is None or not rel.endswith(".txt"):
                continue
            body = reader()
            t = dest.joinpath(*rel.split("/"))
            t.parent.mkdir(parents=True, exist_ok=True)
            t.write_bytes(body)
            n += 1
            total += len(body)
        entry.update(status="ok" if n else "failed", source_url=url, sha256=sha256_bytes(data), files=n, bytes=total)
        if n:
            break
    return entry


# --------------------------------------------------------------------------------------------- (d) README

def write_readme(out: Path, manifest: dict) -> None:
    pk = manifest["packages"]
    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    lines = ["# Offline library documentation (devdocs)", "",
             "For coding agents and people fixing intelkb inside the closed network, where nothing can be looked up",
             "online. Built on the internet PC by `scripts/build_devdocs.py` (build_offline.ps1 step 7c) on "
             + manifest["generated"][:10] + f", for Python {manifest['python']}. About {total // (1024 * 1024)} MB.",
             "Background and how to rebuild: `docs/DEVDOCS.md` in the repo.", "",
             "## How to search", "",
             "From the repo folder (no internet, standard library only):", "",
             "```powershell",
             ".\\.venv\\Scripts\\python.exe scripts\\devdocs_search.py \"open_table\"",
             ".\\.venv\\Scripts\\python.exe scripts\\devdocs_search.py \"merge_insert when_matched\" --package lancedb",
             ".\\.venv\\Scripts\\python.exe scripts\\devdocs_search.py \"streamable http\" --package mcp --context 3",
             ".\\.venv\\Scripts\\python.exe scripts\\devdocs_search.py \"subprocess.run timeout\" --package python",
             "```", "",
             "Without Python: `Select-String -Path offline\\devdocs\\api\\*.md -Pattern \"open_table\"` (PowerShell), or",
             "`findstr /s /i /n \"open_table\" offline\\devdocs\\*.md`.", "",
             "Where to look first:", "",
             "1. `api/<package>.md`: the installed version, every name intelkb uses with the file and line that",
             "   uses it, and its signature and docstring. Generated from the exact installed code, so it is right for",
             "   this version even where the upstream docs describe a newer one.",
             "2. `upstream/<package>/`: the project's own docs, README and CHANGELOG at the installed version",
             "   (CHANGELOG and migration notes tell what changed between versions).",
             "3. `python/`: the Python standard library and language docs (plain text).",
             "4. The installed source itself: `.venv\\Lib\\site-packages\\<package>\\` is always the final word.",
             "",
             "`api/usage.json` lists every library name intelkb uses with its places; `manifest.json` records versions,",
             "licences, source URLs and SHA-256 of every download and file.", "",
             "## Packages", "",
             "| Package | Version | Licence | API reference | Upstream docs |", "| --- | --- | --- | --- | --- |"]
    for dist in sorted(pk, key=str.lower):
        e = pk[dist]
        api = e.get("api") or {}
        up = e.get("upstream") or {}
        a = f"[api/{dist}.md](api/{dist}.md) ({api.get('used_names', 0)} names)" if api.get("status") == "ok" else api.get("status", "-")
        if up.get("status") == "ok":
            u = f"[upstream/{dist}/](upstream/{dist}/) ({len(up.get('files') or [])} files, {up.get('bytes', 0) // 1024} KB" \
                + (", cut at the size limit" if up.get("truncated") else "") + ")"
        else:
            u = up.get("status", "-")
        lic = (e.get("licence") or "").replace("|", "/")
        lines.append(f"| {dist} | {e.get('version', '')} | {lic} | {a} | {u} |")
    pd = manifest.get("python_docs") or {}
    lines += ["", "## Python standard library", "",
              (f"`python/`: Python {pd.get('version')} documentation, plain text, {pd.get('files', 0)} files, from {pd.get('source_url')}."
               if pd.get("status") == "ok" else f"Not included ({pd.get('status', 'not built')}). Use `help()` and"
               " `python -m pydoc <module>` in the venv instead: the docstrings are installed.")]
    if manifest.get("warnings"):
        lines += ["", "## What is missing", ""] + [f"- {w}" for w in manifest["warnings"]]
    lines += ["", "Licences: each package's docs keep their own licence (column above, and the LICENSE file under",
              "`upstream/<package>/` where the archive had one). They are bundled unchanged for internal reference.", ""]
    (out / "README.md").write_text("\n".join(lines), encoding="utf-8", newline="\n")


# --------------------------------------------------------------------------------------------- main

def main(argv: list[str] | None = None) -> int:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("out", nargs="?", help="output folder, e.g. offline/devdocs")
    ap.add_argument("--src", default=str(ROOT / "intelkb"), help="code to scan for library use (default: intelkb/)")
    ap.add_argument("--only", default="", help="comma-separated distribution names (default: all)")
    ap.add_argument("--no-api", action="store_true", help="skip (a), the API reference")
    ap.add_argument("--no-upstream", action="store_true", help="skip (b), the upstream docs")
    ap.add_argument("--no-github", action="store_true", help="(b) from PyPI sdists only")
    ap.add_argument("--no-python-docs", action="store_true", help="skip (c), the Python docs")
    ap.add_argument("--python-version", default=f"{sys.version_info[0]}.{sys.version_info[1]}")
    ap.add_argument("--python-docs-page", default="", help="default https://docs.python.org/<version>/download.html")
    ap.add_argument("--per-package-mb", type=float, default=15)
    ap.add_argument("--total-mb", type=float, default=150, help="limit for (b) and (c) together")
    ap.add_argument("--max-download-mb", type=float, default=200, help="largest archive downloaded")
    ap.add_argument("--pypi", default="https://pypi.org/pypi", help="PyPI JSON API base")
    ap.add_argument("--timeout", type=int, default=600, help="seconds per package for (a)")
    # internal: one package's API reference in its own process
    ap.add_argument("--api-one", help=argparse.SUPPRESS)
    ap.add_argument("--import-names", help=argparse.SUPPRESS)
    ap.add_argument("--usage", help=argparse.SUPPRESS)
    ap.add_argument("--attrs", help=argparse.SUPPRESS)
    ap.add_argument("--api-out", help=argparse.SUPPRESS)
    a = ap.parse_args(argv)
    if a.api_one:
        return build_api_one(a.api_one, a.import_names.split(","), Path(a.usage), Path(a.api_out), Path(a.attrs))
    if not a.out:
        ap.error("give the output folder, e.g. offline/devdocs")
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    only = {x.strip().lower() for x in a.only.split(",") if x.strip()}
    packages = [p for p in PACKAGES if not only or p[0].lower() in only]
    if only and not packages:
        ap.error(f"--only matched nothing; known: {', '.join(p[0] for p in PACKAGES)}")
    old = {}
    mf = out / "manifest.json"
    if mf.is_file():
        try:
            old = json.loads(mf.read_text(encoding="utf-8"))
        except Exception:
            old = {}
    commit = ""
    try:
        commit = subprocess.run(["git", "-C", str(ROOT), "describe", "--always", "--dirty"], capture_output=True,
                                text=True, timeout=20).stdout.strip()
    except Exception:
        pass
    manifest: dict = {"format": FORMAT, "generated": dt.datetime.now(dt.timezone.utc).replace(microsecond=0).isoformat(),
                      "python": platform.python_version(), "platform": f"{sys.platform} {platform.machine()}",
                      "intelkb_commit": commit,
                      "limits": {"per_package_mb": a.per_package_mb, "total_mb": a.total_mb, "max_download_mb": a.max_download_mb},
                      "packages": {}, "python_docs": {}, "warnings": []}
    if only:   # a partial run keeps the other packages' entries
        manifest["packages"] = {k: v for k, v in (old.get("packages") or {}).items()}
        manifest["python_docs"] = old.get("python_docs") or {}
    mb = 1024 * 1024
    t0 = time.time()
    if not a.no_api:
        log("(a) API reference from the installed packages ...")
        try:
            build_api(out, packages, Path(a.src), a.timeout, manifest)
        except Exception as e:
            warn(f"API reference: {e}", manifest["warnings"])
    else:
        for dist, names, _ in packages:
            prev = (old.get("packages") or {}).get(dist) or {}
            info = dist_info(dist)
            manifest["packages"][dist] = {"import_names": names, "version": info.get("version", ""),
                                          "licence": info.get("licence", ""), "api": prev.get("api") or {"status": "skipped"}}
    if not a.no_python_docs:
        log(f"(c) Python {a.python_version} documentation ...")
        page = a.python_docs_page or f"https://docs.python.org/{a.python_version}/download.html"
        try:
            manifest["python_docs"] = python_docs(out, a.python_version, page, old, int(a.max_download_mb * mb))
        except Exception as e:
            manifest["python_docs"] = {"status": "failed", "warnings": [str(e)]}
        pd = manifest["python_docs"]
        if pd.get("status") == "ok":
            log(f"  python docs: {pd.get('files')} files, {pd.get('bytes', 0) // 1024} KB")
        else:
            warn("Python docs not included: " + "; ".join((pd.get("warnings") or ["unknown"])[-2:]), manifest["warnings"])
    elif not only:
        manifest["python_docs"] = old.get("python_docs") or {"status": "skipped"}
    if not a.no_upstream:
        log("(b) Upstream docs at the installed versions ...")
        try:
            build_upstream(out, packages, manifest, old, int(a.per_package_mb * mb), int(a.total_mb * mb),
                           int(a.max_download_mb * mb), a.pypi, not a.no_github)
        except Exception as e:
            warn(f"upstream docs: {e}", manifest["warnings"])
    else:
        for dist, _, _ in packages:
            prev = ((old.get("packages") or {}).get(dist) or {}).get("upstream")
            manifest["packages"].setdefault(dist, {})["upstream"] = prev or {"status": "skipped"}
    mf.write_text(json.dumps(manifest, indent=1, ensure_ascii=False) + "\n", encoding="utf-8", newline="\n")
    write_readme(out, manifest)
    total = sum(f.stat().st_size for f in out.rglob("*") if f.is_file())
    log(f"devdocs: {total / mb:.1f} MB in {out} ({time.time() - t0:.0f} s), {len(manifest['warnings'])} warnings")
    return 0


if __name__ == "__main__":
    sys.exit(main())

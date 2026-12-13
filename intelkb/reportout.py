"""`intelkb report-out`: a status report that may leave the closed network (docs/MAINTAINING.md).

Nate photographs or retypes it to get help from outside. It must never carry document text,
quotes, entity names, internal host names or people's data. The design is an ALLOW-LIST:

1. Only known fields are collected: versions, settings that differ from the defaults (values only
   when they are numbers, booleans or values documented in config/settings.example.toml), doctor
   rows, error types and counts, document/fact/queue counts, run timings, eval and audit numbers,
   stress and self-test results. Nothing else is read into the report.
2. Every free text (error messages, doctor details, check names) goes through `scrub()`:
   e-mails, URLs, host names, IP addresses, paths, file names, quoted text, long numbers and any
   non-Latin script are masked, and then every remaining word that is not in the code's own
   vocabulary (words that appear in intelkb's code and messages, plus common error words) is masked.
   Words of document text, entity names and people's names are therefore masked even when the
   message itself is unknown.
3. Known sensitive values (secrets from the environment, values from settings.toml such as hosts and
   paths, KB names, user name, computer name, home folder) are replaced wherever they appear.
4. A last pass over the whole report replaces every non-ASCII character and re-masks any e-mail,
   URL or path that slipped through.

tests/test_report_out.py plants document text, host names, e-mails, paths and secrets in logs,
run records, quarantine and settings and proves none of them reaches the output.
"""
from __future__ import annotations

import ast
import contextlib
import datetime as dt
import functools
import getpass
import hashlib
import io
import json
import os
import platform
import re
import shutil
import socket
import subprocess
import sys
import tomllib
from pathlib import Path
from typing import Any

from .config import DEFAULTS_FILE, REPO_ROOT

PKG = Path(__file__).resolve().parent

# ------------------------------------------------------------------ vocabulary (allow-list of words)
# Words common in error messages of Python, Git, HTTP and the libraries intelkb uses.
COMMON_WORDS = """
a an the of to in on at by for from with without and or not no is are was were be been being has have had
do does did can could cannot may might must should would will shall this that these those it its there here
what which when where who why how all any some none each every one two three more most less least than then
too very only also just still yet already again after before during while until since over under into out up
down off about above below between through per via as if else but so because error errors failed failure fail
fails failing warning warn warnings info debug critical exception exceptions traceback most recent call last
file files line lines module modules function method class object attribute attributes value values key keys
index indexes table tables column columns row rows type types name names argument arguments parameter missing
found unknown invalid valid expected unexpected got returned return returns raise raised timeout timed time
times connection connect connected refused reset closed close aborted broken pipe host hosts address port ports
resolve resolved resolution network unreachable permission permissions denied access allowed forbidden
unauthorized authentication authorization token tokens certificate certificates verify verification ssl tls
handshake protocol request requests response responses status code codes server servers client service
unavailable gateway bad internal too many rate limit limits limited retry retries retrying later exceeded
quota memory out disk space left device full no such directory directories exist exists exists already
read write writes reading writing open opened opening locked lock locks busy used another process processes
being cannot remove removed delete deleted rename renamed create created creating copy copied size empty
large small long short encoding decode decoding encode utf charmap codec byte bytes position invalid
continuation start end unicode ascii json yaml toml xml html csv pdf docx pptx xlsx parse parser parsing
parsed syntax unterminated string literal character characters list dict tuple int float str none true false
null object objects instance instances iterable subscriptable callable len range keyerror valueerror typeerror
attributeerror oserror ioerror runtimeerror permissionerror filenotfounderror fileexistserror timeouterror
connectionerror connectionrefusederror connectionreseterror brokenpipeerror memoryerror recursionerror
indexerror importerror modulenotfounderror notimplementederror assertionerror zerodivisionerror overflowerror
unicodedecodeerror unicodeencodeerror unicodeerror lookuperror stopiteration keyboardinterrupt systemexit
calledprocesserror timeoutexpired httperror httpstatuserror connecterror readtimeout connecttimeout
remoteprotocolerror decodeerror jsondecodeerror yamlerror scannererror parsererror badzipfile zipfile
command commands exit exited status returned non zero nonzero signal killed terminated stopped crashed
fatal remote repository repositories branch branches commit commits merge merged conflict conflicts rebase
push pushed pull pulled fetch fetched clone cloned ref refs head upstream origin main master rejected
updates update updated tip behind ahead hint hints fast forward forward working tree clean dirty unmerged
lfs object objects pointer pointers smudge filter filters credential credentials helper prompt terminal
model models embedding embeddings vector vectors schema schemas reply replies content choices message messages
completion completions chat tokens context length maximum exceeds exceed exceeded too long truncated
api endpoint endpoints key unauthorized quota billing overloaded capacity please try again
page pages document documents source sources fact facts entity entities quote quotes card cards wiki
ocr image images scan scanned text layer layers encrypted password protected corrupt corrupted damaged
unsupported format formats version versions newer older current migrate migration migrations
""".split()


@functools.lru_cache(maxsize=1)
def vocabulary() -> frozenset[str]:
    """Lower-case words the code itself can print: identifiers and string constants of intelkb
    (docstrings and comments excluded), plus COMMON_WORDS. Built once per process."""
    words: set[str] = set(w.lower() for w in COMMON_WORDS)
    tok = re.compile(r"[A-Za-z][A-Za-z0-9]*")
    for p in sorted(PKG.rglob("*.py")):
        try:
            tree = ast.parse(p.read_text(encoding="utf-8"))
        except (OSError, SyntaxError, ValueError):
            continue
        docs: set[int] = set()
        for node in ast.walk(tree):
            # word lists ("a b c".split()) hold names and terms, not messages: skip them
            if isinstance(node, ast.Attribute) and node.attr == "split" and isinstance(node.value, ast.Constant):
                docs.add(id(node.value))
            if isinstance(node, (ast.Module, ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                body = getattr(node, "body", [])
                if body and isinstance(body[0], ast.Expr) and isinstance(getattr(body[0], "value", None), ast.Constant) \
                        and isinstance(body[0].value.value, str):
                    docs.add(id(body[0].value))
        for node in ast.walk(tree):
            if isinstance(node, ast.Constant) and isinstance(node.value, str) and id(node) not in docs:
                if len(node.value) > 400 or len(node.value.split()) > 30:   # prompts, templates, word lists
                    continue
                text = node.value
            elif isinstance(node, ast.Name):
                text = node.id
            elif isinstance(node, ast.Attribute):
                text = node.attr
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)):
                text = node.name
            elif isinstance(node, ast.arg):
                text = node.arg
            else:
                continue
            for part in re.split(r"[_\W]+", text):
                for w in tok.findall(part):
                    # split camelCase so class names add their words too
                    for sub in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", w) or [w]:
                        words.add(sub.lower())
                    words.add(w.lower())
    import builtins
    for name in dir(builtins):
        words.add(name.lower())
    words -= DENY_WORDS
    try:                                          # common given and family names never pass as words
        from .names import _COMMON_RAW
        words -= {w.lower() for w in _COMMON_RAW}
    except Exception:                             # noqa: BLE001
        pass
    return frozenset(w for w in words if len(w) >= 1)


# Words that may occur in the code (comments of examples, test names) but name people or places.
DENY_WORDS = {"nate", "exampleuser", "ipl", "mprox", "kimi"}

# ------------------------------------------------------------------ the scrubber
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+(\.[\w-]+)+")
_URL = re.compile(r"\b[a-zA-Z][a-zA-Z0-9+.-]{1,15}://[^\s'\"<>)\]]+")
_UNC = re.compile(r"\\\\[^\s'\"<>|]+")
_WINPATH = re.compile(r"\b[A-Za-z]:[\\/][^\s'\"<>|,;]*")
_POSIXPATH = re.compile(r"(?<![\w<])(?:~|\.{1,2})?(?:/[\w.@%+=:~-]+){2,}/?")
_RELPATH = re.compile(r"\b[\w.-]+(?:[\\/][\w.-]+)+")
_IPV4 = re.compile(r"\b\d{1,3}(?:\.\d{1,3}){3}(?::\d+)?\b")
_IPV6 = re.compile(r"\b(?:[0-9a-fA-F]{1,4}:){3,7}[0-9a-fA-F]{1,4}\b")
_DOTTED = re.compile(r"\b[A-Za-z0-9_-]+(?:\.[A-Za-z0-9_-]+)+\b")
_QUOTED = re.compile(r"'([^'\n]{0,300})'|\"([^\"\n]{0,300})\"|“([^”\n]{0,300})”|‘([^’\n]{0,300})’|«([^»\n]{0,300})»")
_NONASCII_RUN = re.compile(r"[^\x00-\x7f]+(?:[\s\-'\".,]*[^\x00-\x7f]+)*")
_WORD = re.compile(r"(?<![<\w])[A-Za-z][A-Za-z0-9]*(?:'[a-z]+)?(?![\w>])")
_LONGNUM = re.compile(r"\b\d{6,}\b")
_MASKS = re.compile(r"(<w>)(?:[\s,.;:-]*<w>)+")

CODE_EXT = {"py", "pyc", "json", "jsonl", "toml", "yaml", "yml", "md", "txt", "log", "lock", "ps1", "cfg", "ini",
            "onnx", "whl", "ttl", "csv", "tsv", "html", "db", "lance", "arrow", "parquet", "manifest", "tmp", "sh",
            "exe", "dll", "zip", "xml", "bin", "safetensors", "model", "so", "pyd"}
DOC_EXT = {"pdf", "docx", "doc", "pptx", "ppt", "xlsx", "xls", "xlsm", "msg", "eml", "rtf", "odt", "png", "jpg",
           "jpeg", "tif", "tiff", "gif", "bmp", "htm", "mht", "vsdx", "one", "epub"}
CODE_PREFIXES = ("intelkb.", "lancedb.", "pyarrow.", "httpx.", "httpcore.", "onnxruntime.", "transformers.",
                 "tokenizers.", "fastembed.", "docling.", "pypdf.", "markitdown.", "mcp.", "yaml.", "json.",
                 "urllib3.", "requests.", "concurrent_log_handler.", "multiprocessing.", "subprocess.", "os.",
                 "asyncio.", "uvicorn.", "starlette.", "anyio.", "rdflib.", "openpyxl.",
                 "zipfile.", "ssl.", "socket.", "tomllib.", "concurrent.", "stress.", "bench.", "scripts.", "tests.")
_VERSION = re.compile(r"^v?\d+(?:\.\d+)+[a-z0-9.+-]*$")


def _dotted(m: re.Match) -> str:
    tok = m.group(0)
    low = tok.lower()
    if _VERSION.match(tok):
        return tok                                           # a version number or a decimal
    if re.match(r"\d", tok.rsplit(".", 1)[-1]) and re.fullmatch(r"[A-Za-z0-9-]+\.\d[\w-]*", tok):
        return tok                                           # a model name like glm-4.5-flash (no TLD)
    ext = low.rsplit(".", 1)[-1]
    stem = low.rsplit(".", 1)[0]
    if ext in DOC_EXT:
        return f"<file.{ext}>"                               # a document's file name: keep only its type
    vocab = vocabulary()
    if ext in CODE_EXT:
        parts = re.split(r"[._-]+", stem)
        return tok if all(p.isdigit() or p in vocab for p in parts if p) else f"<file.{ext}>"
    if low.startswith(CODE_PREFIXES) and all(p in vocab or p.isdigit() for p in re.split(r"[._-]+", low) if p):
        return tok                                           # a Python module or attribute path
    return "<host>"


def _quoted(m: re.Match) -> str:
    inner = next((g for g in m.groups() if g is not None), "")
    q = m.group(0)[0]
    close = {"“": "”", "‘": "’", "«": "»"}.get(q, q)
    vocab = vocabulary()
    words = re.findall(r"[A-Za-z0-9_.-]+", inner)
    # keep a short quoted code word (a setting key, a field name); mask anything that reads like text
    if re.fullmatch(r"kb\d{1,3}", inner):                  # a KB alias from the redactor
        return f"{q}{inner}{close}"
    if inner and len(inner) <= 40 and re.fullmatch(r"[A-Za-z0-9_.:/-]+", inner) and \
            all(p in vocab or p.isdigit() for w in words for p in re.split(r"[_.:/-]+", w.lower()) if p):
        return f"{q}{inner}{close}"
    return f"{q}<text>{close}" if q in "'\"" else "'<text>'"


def _word(m: re.Match) -> str:
    w = m.group(0)
    if re.fullmatch(r"kb\d{1,3}", w):                         # a KB alias from the redactor
        return w
    return w if w.lower() in vocabulary() or w.lower().rstrip("s") in vocabulary() else "<w>"


def scrub(text: Any, redact: "Redactor | None" = None, limit: int = 240) -> str:
    """Mask everything in a free text that could be data: see the module docstring."""
    if text is None:
        return ""
    t = str(text)[:4000]
    if redact is not None:
        t = redact(t)
    t = _EMAIL.sub("<email>", t)
    t = _URL.sub("<url>", t)
    t = _UNC.sub("<path>", t)
    t = _WINPATH.sub("<path>", t)
    t = _POSIXPATH.sub("<path>", t)
    t = _IPV6.sub("<ip>", t)
    t = _IPV4.sub("<ip>", t)
    t = _QUOTED.sub(_quoted, t)
    t = _NONASCII_RUN.sub("<text>", t)
    t = _RELPATH.sub(lambda m: m.group(0) if all(p in vocabulary() or p.isdigit()
                                                 for p in re.split(r"[\\/._-]+", m.group(0).lower()) if p)
                     else "<path>", t)
    t = _DOTTED.sub(_dotted, t)
    t = _LONGNUM.sub("<n>", t)
    words = _WORD.findall(t)
    t = _WORD.sub(_word, t)
    masked = t.count("<w>")
    if masked >= 3 and masked > 0.4 * max(len(words), 1):
        # mostly unknown words: it reads like text, not like a code message; keep only its shape
        head = re.match(r"^\s*([A-Za-z_][\w.]*(?:Error|Exception))\b", t)
        return (head.group(1) + ": " if head else "") + f"<text, {len(words)} words>"
    t = _MASKS.sub("<w>", t)
    t = re.sub(r"\s+", " ", t).strip()
    return t[:limit] + ("..." if len(t) > limit else "")


def safe_token(v: Any, maxlen: int = 40) -> str:
    """A short code-like token (status, kind, config name) or '<masked>'."""
    t = str(v)
    if re.fullmatch(r"[A-Za-z0-9_.:+-]{1,%d}" % maxlen, t) and \
            all(p in vocabulary() or p.isdigit() for p in re.split(r"[_.:+-]+", t.lower()) if p):
        return t
    return "<masked>"


class Redactor:
    """Replaces known sensitive values (secrets, hosts, paths, KB names, user and computer names)."""

    def __init__(self) -> None:
        self.values: dict[str, str] = {}

    def add(self, value: Any, label: str) -> None:
        v = str(value or "").strip()
        if len(v) < 3 or v.lower() in ("true", "false", "none", "off", "local", "main", "fake", "both"):
            return
        self.values.setdefault(v, label)
        if "\\" in v:
            self.values.setdefault(v.replace("\\", "/"), label)
        if "/" in v:
            self.values.setdefault(v.replace("/", "\\"), label)
        m = re.match(r"^[a-zA-Z][a-zA-Z0-9+.-]*://([^/:@\s]+@)?([^/:\s]+)", v)
        if m and len(m.group(2)) >= 3:                       # the host inside a URL
            self.values.setdefault(m.group(2), "<host>")

    def __call__(self, text: str) -> str:
        for v in sorted(self.values, key=len, reverse=True):
            if v in text:
                if re.fullmatch(r"\w+", v):              # a plain word (a user name): whole words only
                    text = re.sub(r"(?<![\w])" + re.escape(v) + r"(?![\w])", self.values[v], text)
                else:
                    text = text.replace(v, self.values[v])
        return text


# ------------------------------------------------------------------ settings that differ from the defaults
SENSITIVE_KEY = re.compile(r"(url|host|path|dir|file|remote|project|owner|user|email|token|secret|password|passwd|"
                           r"header|query|expect|glob|root|inbox|repo|author|committer|reviewer|people|person|"
                           r"_by$|^by$|name|label|space|title|domain|org|group|account|cert|ca_bundle|prefix|"
                           r"pattern|regex|template|text|words|terms|seed|question)", re.I)
SHOWN_NAME_KEYS = {"kb_profile.name", "llm.tier", "embeddings.local_model", "llm.model", "embeddings.model",
                   "vision.model", "ocr.model", "service.name"}


@functools.lru_cache(maxsize=1)
def _documented_values() -> frozenset[str]:
    """Every quoted literal in settings.example.toml (set values and alternatives in comments)."""
    try:
        text = DEFAULTS_FILE.read_text(encoding="utf-8")
    except OSError:
        return frozenset()
    # quoted values, and every word of the file (alternatives in comments: "gitlab | gitea | ...")
    return frozenset(re.findall(r'"([^"\n]{1,60})"', text)) | frozenset(re.findall(r"[A-Za-z0-9_.:-]{1,40}", text))


def _leaf(key: str, v: Any) -> Any:
    last = key.rsplit(".", 1)[-1]
    if isinstance(v, bool) or isinstance(v, (int, float)):
        return v
    if v is None:
        return None
    if isinstance(v, (dt.date, dt.datetime, dt.time)):
        return "<date>"
    if isinstance(v, list):
        if v and all(isinstance(x, dict) for x in v):
            return [_table(key, x) for x in v]
        return [_leaf(key, x) for x in v]
    if isinstance(v, dict):
        return _table(key, v)
    t = str(v)
    if last.endswith("_env"):                     # the NAME of an environment variable, never its value
        return t if re.fullmatch(r"[A-Z][A-Z0-9_]{0,60}", t) else "<masked>"
    if key in SHOWN_NAME_KEYS or last == "model" or last.endswith("_model"):
        if re.fullmatch(r"[A-Za-z0-9_.:-]{1,60}", t) and _dotted_ok(t):
            return t
        return "<custom>"
    if SENSITIVE_KEY.search(last):
        return "<set>" if t else ""
    if t == "" or t in _documented_values():
        return t
    if re.fullmatch(r"\d{1,2}:\d{2}-\d{1,2}:\d{2}", t):        # a time window like 01:00-06:00
        return t
    return "<custom>"


def _dotted_ok(t: str) -> bool:
    """A model name like glm-4.5-flash is fine; a host name like llm.corp.local is not."""
    return _DOTTED.sub(_dotted, t) == t if "." in t else True


def _table(key: str, d: dict) -> dict:
    from .settings_check import DATA_TABLES, known_keys
    known = known_keys()
    out = {}
    for k, v in d.items():
        full = f"{key}.{k}"
        if key in DATA_TABLES or any(key.startswith(t + ".") for t in DATA_TABLES):
            name = safe_token(k)
        elif full in known or isinstance(v, dict):
            name = str(k) if re.fullmatch(r"[A-Za-z0-9_]{1,40}", str(k)) else "<masked>"
        else:
            name = scrub_key(k)
        out[name] = _leaf(full, v)
    return out


def _flatten(d: dict, pre: str = "") -> dict:
    out = {}
    for k, v in d.items():
        p = f"{pre}.{k}" if pre else str(k)
        if isinstance(v, dict):
            from .settings_check import DATA_TABLES
            if p in DATA_TABLES:
                out[p] = v
            else:
                out.update(_flatten(v, p))
        else:
            out[p] = v
    return out


def scrub_key(key: str) -> str:
    """A settings key typed by a person (often a typo): lower-case identifier parts kept, others masked."""
    return ".".join(p if re.fullmatch(r"[a-z][a-z0-9_]{0,40}", p) else "<w>" for p in str(key).split("."))


def settings_diff(s, redact: Redactor) -> dict:
    """Keys whose value in settings.toml differs from config/settings.example.toml, values masked."""
    from .settings_check import known_keys
    out: dict[str, Any] = {"profile": safe_token(s.get("kb_profile.name", "")),
                           "tier": safe_token(s.get("llm.tier", "") or "none"),
                           "settings_file": "present" if getattr(s, "source", None) else "none (defaults only)",
                           "changed": {}, "unknown_keys": [], "env": {}}
    for var in ("INTELKB_PROFILE", "INTELKB_LANGUAGE"):
        if os.environ.get(var):
            out["env"][var] = safe_token(os.environ[var])
    src = getattr(s, "source", None)
    if not src or not Path(src).exists():
        return out
    try:
        user = tomllib.loads(Path(src).read_text(encoding="utf-8"))
        with open(DEFAULTS_FILE, "rb") as f:
            defaults = tomllib.load(f)
    except Exception as e:                       # noqa: BLE001
        out["error"] = f"{type(e).__name__}: {scrub(e, redact)}"
        return out
    known = known_keys()
    flat_user, flat_def = _flatten(user), _flatten(defaults)
    for key in sorted(flat_user):
        val = flat_user[key]
        if key == "kb":
            continue
        if key not in known and not any(key.startswith(t + ".") for t in ("review.kinds", "llm.jobs", "llm.temperature",
                                                                         "eval.plan", "confluence.rag_result_fields",
                                                                         "confluence.rag_headers")):
            out["unknown_keys"].append(scrub_key(key))
            continue
        if key in flat_def and flat_def[key] == val:
            continue
        out["changed"][key] = _leaf(key, val)
    kbs = user.get("kb") or []
    out["kbs"] = [{"name": f"kb{i + 1}", **{k: ("<set>" if v not in ("", None) else "")
                                            for k, v in kb.items() if k != "name" and isinstance(v, str)
                                            and re.fullmatch(r"[a-z_]{1,30}", k)}}
                  for i, kb in enumerate(kbs) if isinstance(kb, dict)]
    return out


def _collect_redactions(s, redact: Redactor) -> None:
    """Known sensitive values: secrets named by *_env settings, string values of settings.toml,
    KB names, user and computer names, home folder, the install folder."""
    for i, name in enumerate(s.kb_names()):
        redact.values.setdefault(f"KB '{name}'", f"KB 'kb{i + 1}'")
        redact.values.setdefault(f"'{name}'", f"'kb{i + 1}'")
        if len(name) >= 3:
            redact.add(name, f"kb{i + 1}")
    try:
        from . import secrets as _sec
    except Exception:                            # noqa: BLE001
        _sec = None

    def walk(d, pre=""):
        if isinstance(d, dict):
            for k, v in d.items():
                yield from walk(v, f"{pre}.{k}" if pre else str(k))
        elif isinstance(d, list):
            for x in d:
                yield from walk(x, pre)
        else:
            yield pre, d
    for key, v in walk(s.data):
        if not isinstance(v, str):
            continue
        last = key.rsplit(".", 1)[-1]
        if last.endswith("_env") and re.fullmatch(r"[A-Z][A-Z0-9_]{0,60}", v):
            val = os.environ.get(v)
            if not val and _sec is not None:
                with contextlib.suppress(Exception):
                    val = _sec.get(s, v) if str(s.get("secrets.store", "env")) != "env" else None
            if val:
                redact.add(val, "<secret>")
            continue
        if SENSITIVE_KEY.search(last) and key not in SHOWN_NAME_KEYS and v not in _documented_values():
            redact.add(v, "<setting>")
            with contextlib.suppress(Exception):
                if ("dir" in last or "path" in last or "root" in last or last == "repo") and v:
                    redact.add(str(s.resolve(v)), "<path>")
    for var in ("USERNAME", "USER", "LOGNAME", "COMPUTERNAME", "USERDOMAIN", "USERPROFILE", "HOME", "HOMEPATH"):
        if os.environ.get(var):
            redact.add(os.environ[var], "<user>" if "PATH" not in var and var not in ("HOME", "USERPROFILE") else "<path>")
    with contextlib.suppress(Exception):
        redact.add(getpass.getuser(), "<user>")
    with contextlib.suppress(Exception):
        redact.add(socket.gethostname(), "<host>")
    redact.add(str(Path.home()), "<path>")
    redact.add(str(REPO_ROOT), "<install>")
    with contextlib.suppress(Exception):
        redact.add(str(s.resolve(s.get("workspace.root", "../data"))), "<data>")


# ------------------------------------------------------------------ versions
KEY_PACKAGES = ["lancedb", "pyarrow", "onnxruntime", "tokenizers", "transformers", "fastembed", "docling",
                "pypdf", "markitdown", "python-docx", "python-pptx", "openpyxl", "httpx", "mcp", "PyYAML",
                "rdflib", "pyshacl", "huggingface-hub", "concurrent-log-handler", "truststore", "keyring", "numpy",
                "torch"]


def code_hash(root: Path = REPO_ROOT) -> str:
    """Same hash as build_offline.ps1 writes (intelkb\\*.py), so the two can be compared."""
    h = hashlib.sha256()
    r = Path(root) / "intelkb"
    for p in sorted(r.rglob("*.py")):
        h.update(p.relative_to(r).as_posix().encode() + b"\0" + p.read_bytes())
    return h.hexdigest()[:16]


def git_describe(root: Path = REPO_ROOT) -> str:
    if not (Path(root) / ".git").exists():
        return "no .git (copied files)"
    try:
        r = subprocess.run(["git", "describe", "--always", "--dirty"], cwd=root, capture_output=True, text=True,
                           timeout=20, encoding="utf-8", errors="replace")
        b = subprocess.run(["git", "rev-parse", "--abbrev-ref", "HEAD"], cwd=root, capture_output=True, text=True,
                           timeout=20, encoding="utf-8", errors="replace")
        d = r.stdout.strip() if r.returncode == 0 else "unknown"
        return f"{d} on {b.stdout.strip()}" if b.returncode == 0 and b.stdout.strip() else d
    except Exception:                            # noqa: BLE001
        return "unknown"


def versions(s=None, root: Path = REPO_ROOT) -> dict:
    from importlib import metadata
    from . import migrations
    out: dict[str, Any] = {"code_commit": safe_commit(git_describe(root)), "code_sha256": code_hash(root),
                           "data_format_code": migrations.CURRENT_FORMAT,
                           "migration_steps": [m.__name__.rsplit(".", 1)[-1] for m in migrations.STEPS],
                           "python": platform.python_version(),
                           "os": f"{platform.system()} {platform.release()} {platform.machine()}"}
    try:
        txt = (Path(root) / "pyproject.toml").read_text(encoding="utf-8")
        m = re.search(r'^version\s*=\s*"([^"]+)"', txt, re.M)
        out["package_version"] = m.group(1) if m else "?"
    except OSError:
        out["package_version"] = "?"
    pk = {}
    for name in KEY_PACKAGES:
        try:
            pk[name] = metadata.version(name)
        except Exception:                        # noqa: BLE001
            pk[name] = "not installed"
    out["packages"] = pk
    bundle = Path(root) / "offline" / "manifest.json"
    if bundle.exists():
        try:
            b = json.loads(bundle.read_text(encoding="utf-8-sig"))
            out["bundle"] = {k: (safe_commit(str(b.get(k))) if k == "git_commit" else
                                 str(b.get(k)) if re.fullmatch(r"[\w .:()+-]{0,80}", str(b.get(k, ""))) else "<masked>")
                             for k in ("build_date", "git_commit", "code_sha256", "python", "wheels", "mingit")
                             if k in b}
        except Exception as e:                   # noqa: BLE001
            out["bundle"] = {"error": type(e).__name__}
    if s is not None:
        try:
            from . import models
            man = models.manifest(s)
            mm = {}
            for name, m in man.items():
                if name.startswith("_"):
                    mm[safe_token(name)] = "manifest broken"
                    continue
                files = m.get("files") or {}
                repo = str(m.get("repo", ""))
                h = hashlib.sha256(json.dumps(files, sort_keys=True).encode()).hexdigest()[:12]
                mm[safe_token(name)] = {"repo": repo if re.fullmatch(r"[\w.-]{1,60}/[\w.-]{1,80}", repo) else "<masked>",
                                        "files": len(files),
                                        "mb": round(sum(int(v.get("size") or 0) for v in files.values()) / 2**20),
                                        "manifest_hash": h}
            out["models"] = mm or "no models manifest (not an offline bundle)"
        except Exception as e:                   # noqa: BLE001
            out["models"] = {"error": type(e).__name__}
    return out


def safe_commit(d: str) -> str:
    m = re.fullmatch(r"([\w.-]{1,60}?)(-dirty)?(?: on ([\w./-]{1,60}))?", d.strip())
    if not m:
        return "<masked>"
    branch = m.group(3)
    if branch and not all(p in vocabulary() or p.isdigit() for p in re.split(r"[./_-]+", branch.lower()) if p):
        branch = "<branch>"
    return m.group(1) + (m.group(2) or "") + (f" on {branch}" if branch else "")


# ------------------------------------------------------------------ doctor
_DOCTOR_ROW = re.compile(r"^\[(OK  |FAIL|skip|WARN)\] (.*?)(?:  - (.*))?$")


def doctor_rows(s, redact: Redactor) -> dict:
    from . import doctor
    from .kb import KB, Shared
    buf = io.StringIO()
    ok = None
    err = None
    try:
        shared = Shared(s)
        kbs = [KB(n, shared) for n in s.kb_names()]
        with contextlib.redirect_stdout(buf):
            ok = doctor.run(s, kbs)
    except Exception as e:                       # noqa: BLE001
        err = f"{type(e).__name__}: {scrub(e, redact)}"
    rows = []
    for line in buf.getvalue().splitlines():
        m = _DOCTOR_ROW.match(line)
        if not m:
            continue
        rows.append({"state": m.group(1).strip().upper(), "check": scrub(m.group(2), redact, 120),
                     "detail": scrub(m.group(3) or "", redact, 200)})
    out = {"all_required_passed": ok, "rows": rows}
    if err:
        out["error"] = err
    return out


# ------------------------------------------------------------------ logs: errors and tracebacks
_ASCTIME = re.compile(r"^(\d{4}-\d{2}-\d{2}[ T]\d{2}:\d{2}:\d{2})(?:[,.]\d+)? (\d+) ([\w.]+) "
                      r"(DEBUG|INFO|WARNING|ERROR|CRITICAL) (.*)$")
_HEADER = re.compile(r"^=== (\d{4}-\d{2}-\d{2}T\d{2}:\d{2}:\d{2}) pid \d+ intelkb ?(.*)$")
_EXIT = re.compile(r"^=== exit (-?\d+)")
_FRAME = re.compile(r'^\s+File "(.+)", line (\d+), in (.+)$')
_EXC_LINE = re.compile(r"^([A-Za-z_][\w.]*(?:Error|Exception|Exit|Interrupt|Warning|Failed|Damaged|Timeout|Expired|"
                       r"Refused|Reset|Full|Busy|Exceeded|Fault))(?::\s?(.*))?$")


def frame_where(path: str, line: str, func: str) -> str:
    p = path.replace("\\", "/")
    if "site-packages/" in p:
        p = "/site-packages/" + p.rsplit("site-packages/", 1)[1]
    for marker in ("/intelkb/", "/stress/", "/bench/", "/scripts/", "/tests/"):
        if marker in p:
            rel = marker.strip("/") + "/" + p.rsplit(marker, 1)[1]
            break
    else:
        if "/site-packages/" in p:
            rel = p.rsplit("/site-packages/", 1)[1]
        elif "/lib/python" in p.lower() or "/Lib/" in p:
            rel = "stdlib/" + p.rsplit("/", 1)[-1]
        else:
            rel = "<file>"
    if not re.fullmatch(r"[\w./-]{1,120}", rel):
        rel = "<file>"
    fn = func.strip() if re.fullmatch(r"[\w<>.]{1,60}", func.strip()) else "<func>"
    return f"{rel}:{line} in {fn}"


def _since_ok(at: str | None, since: dt.datetime) -> bool:
    if not at:
        return True
    try:
        return dt.datetime.fromisoformat(at.replace(" ", "T")[:19]) >= since
    except ValueError:
        return True


def log_files(logs: Path) -> list[Path]:
    if not logs.is_dir():
        return []
    return sorted(p for p in logs.iterdir() if p.is_file() and re.search(r"\.log(\.\d+)?$", p.name))


def scan_logs(logs: Path, since: dt.datetime, redact: Redactor, max_bytes: int = 30 << 20) -> dict:
    """Exception types and scrubbed messages from tracebacks, ERROR/WARNING lines and exit codes."""
    errors: dict[tuple, dict] = {}
    lines_by: dict[tuple, dict] = {}
    exits: list[dict] = []

    def add_err(kind: str, msg: str, where: str, at: str | None, source: str) -> None:
        key = (kind, msg, where)
        e = errors.setdefault(key, {"type": kind, "message": msg, "where": where, "count": 0, "last": None,
                                    "log": source})
        e["count"] += 1
        if at and (e["last"] is None or at > e["last"]):
            e["last"] = at

    for p in log_files(logs):
        try:
            size = p.stat().st_size
            with open(p, "rb") as f:
                if size > max_bytes:
                    f.seek(size - max_bytes)
                raw = f.read()
        except OSError:
            continue
        text = raw.decode("utf-8", errors="replace")
        src = re.sub(r"(\.\d+)?\.log(\.\d+)?$", ".log", p.name)
        src = src if re.fullmatch(r"[A-Za-z_-]{1,30}\.log", src) and safe_token(src.rsplit(".", 1)[0]) != "<masked>" \
            else "<log>"
        cur_at: str | None = None
        cur_cmd = ""
        lines = text.splitlines()
        i = 0
        while i < len(lines):
            ln = lines[i]
            m = _HEADER.match(ln)
            if m:
                cur_at, cur_cmd = m.group(1), m.group(2).split()[0] if m.group(2).split() else ""
                i += 1
                continue
            m = _EXIT.match(ln)
            if m:
                if _since_ok(cur_at, since):
                    exits.append({"at": cur_at, "command": safe_token(cur_cmd) if cur_cmd else "?",
                                  "exit": int(m.group(1)), "log": src})
                i += 1
                continue
            m = _ASCTIME.match(ln)
            if m:
                cur_at = m.group(1).replace(" ", "T")
                if m.group(4) in ("WARNING", "ERROR", "CRITICAL") and _since_ok(cur_at, since):
                    logger = m.group(3) if re.fullmatch(r"[a-z_.]{1,60}", m.group(3)) and \
                        safe_token(m.group(3), 60) != "<masked>" else "<logger>"
                    key = (m.group(4), logger, scrub(m.group(5), redact))
                    e = lines_by.setdefault(key, {"level": key[0], "logger": key[1], "message": key[2], "count": 0,
                                                  "last": None, "log": src})
                    e["count"] += 1
                    e["last"] = cur_at
                i += 1
                continue
            if ln.startswith("Traceback (most recent call last)"):
                frames: list[tuple[str, str, str]] = []
                j = i + 1
                while j < len(lines):
                    fm = _FRAME.match(lines[j])
                    if fm:
                        frames.append(fm.groups())
                        j += 1
                        continue
                    if lines[j].startswith((" ", "\t")) or lines[j].strip() in ("", "^", "~"):
                        j += 1                               # source lines and carets: skipped
                        continue
                    break
                exc = lines[j] if j < len(lines) else ""
                em = _EXC_LINE.match(exc.strip())
                kind = em.group(1).rsplit(".", 1)[-1] if em else "UnknownException"
                kind = kind if re.fullmatch(r"[A-Za-z_]\w{0,60}", kind) else "<type>"
                msg = scrub(em.group(2) if em else exc, redact)
                own = [f for f in frames if re.search(r"[\\/](intelkb|stress|bench|scripts)[\\/]", f[0])
                       and "site-packages" not in f[0]]
                where = frame_where(*(own[-1] if own else frames[-1])) if frames else ""
                if _since_ok(cur_at, since):
                    add_err(kind, msg, where, cur_at, src)
                i = j + 1
                continue
            if ln.startswith("intelkb: ") and _since_ok(cur_at, since):
                add_err("intelkb", scrub(ln[len("intelkb: "):], redact), "", cur_at, src)
            i += 1
    errs = sorted(errors.values(), key=lambda e: (-e["count"], e["type"]))
    lns = sorted(lines_by.values(), key=lambda e: (e["level"] != "ERROR", -e["count"]))
    return {"logs_dir": "logs", "files": len(log_files(logs)), "tracebacks": errs[:40], "log_lines": lns[:40],
            "exit_codes": exits[-40:]}


# ------------------------------------------------------------------ per-KB counts, runs, eval, audit
def _read_json(p: Path, default):
    try:
        return json.loads(p.read_text(encoding="utf-8"))
    except Exception:                            # noqa: BLE001
        return default


def _num(v):
    return v if isinstance(v, (int, float)) and not isinstance(v, bool) else None


def kb_counts(s, name: str, alias: str, redact: Redactor) -> dict:
    from . import migrations
    from .entities import EntityStore
    from .sources import Registry
    repo = s.kb_repo(name)
    data = s.kb_index(name).parent
    out: dict[str, Any] = {"kb": alias, "repo_present": (repo / ".git").exists()}
    try:
        out["documents"] = len(Registry(repo).all_ids())
    except Exception as e:                       # noqa: BLE001
        out["documents"] = f"error {type(e).__name__}"
    try:
        ents = EntityStore(repo).all()
        st: dict[str, int] = {}
        for e in ents:
            for f in e.facts:
                k = safe_token(f.get("status", "?"))
                st[k] = st.get(k, 0) + 1
        out["entities"] = len(ents)
        out["facts_by_status"] = st
        out["facts"] = sum(st.values())
    except Exception as e:                       # noqa: BLE001
        out["facts"] = f"error {type(e).__name__}"
    try:
        out["data_format"] = {"repo": migrations.repo_format(repo),
                              "local": _read_json(data / migrations.LOCAL_FILE, {}).get("format")}
    except Exception as e:                       # noqa: BLE001
        out["data_format"] = f"error {type(e).__name__}"
    q = _read_json(data / "quarantine.json", {})
    if isinstance(q, dict):
        mx = int(s.get("ingest.parse_max_attempts", 3))
        by_ext: dict[str, int] = {}
        by_err: dict[str, int] = {}
        for e in q.values():
            if not isinstance(e, dict):
                continue
            ext = Path(str(e.get("path", ""))).suffix.lower().lstrip(".")
            ext = ext if re.fullmatch(r"[a-z0-9]{1,6}", ext) else "?"
            by_ext[ext] = by_ext.get(ext, 0) + 1
            m = re.match(r"\s*([A-Za-z_]\w{0,60})", str(e.get("error", "")))
            kind = m.group(1) if m and safe_token(m.group(1)) != "<masked>" else "other"
            by_err[kind] = by_err.get(kind, 0) + 1
        out["quarantine"] = {"files": len(q), "skipped_for_good": sum(1 for e in q.values() if isinstance(e, dict)
                                                                      and int(e.get("attempts", 0) or 0) >= mx),
                             "by_type": by_ext, "by_error": by_err}
    pend = _read_json(data / "review_pending.json", {})
    kinds: dict[str, int] = {}
    if isinstance(pend, dict):
        for it in pend.values():
            k = safe_token((it or {}).get("kind", "unknown") if isinstance(it, dict) else "unknown")
            kinds[k] = kinds.get(k, 0) + 1
    out["review_queue"] = {"waiting_for_a_person": sum(kinds.values()), "by_kind": kinds}
    pdir = s.kb_index(name) / "pending"
    out["open_branches"] = len(list(pdir.glob("*.json"))) if pdir.is_dir() else 0
    qdir = s.kb_index(name) / "queue"
    out["queued_agent_proposals"] = len(list(qdir.glob("*.json"))) if qdir.is_dir() else 0
    try:
        from . import indexgen as gen
        root = s.kb_index(name)
        cur = gen.read_pointer(root)
        d = gen.gen_dir(root, cur) if cur else None
        fs = gen.folder_stats(d) if d is not None and d.exists() else {}
        out["index"] = {"generation": safe_token(cur or "none", 80), "generations": len(gen.generations(root)),
                        "files": fs.get("files"), "mb": round((fs.get("bytes") or 0) / 2**20, 1),
                        "table_versions": {safe_token(k): _num(v) for k, v in (fs.get("versions") or {}).items()}}
    except Exception as e:                       # noqa: BLE001
        out["index"] = {"error": type(e).__name__}
    try:
        od = data / "originals"
        if od.is_dir():
            files = [p for p in od.rglob("*") if p.is_file()]
            out["originals"] = {"files": len(files), "mb": round(sum(p.stat().st_size for p in files) / 2**20, 1)}
    except OSError:
        pass
    try:
        du = shutil.disk_usage(data if data.exists() else REPO_ROOT)
        out["disk_free_gb"] = round(du.free / 2**30, 1)
        out["disk_used_pct"] = round(100 * (du.total - du.free) / du.total, 1) if du.total else None
    except OSError:
        pass
    marks = _read_json(data / "last_success.json", {})
    if isinstance(marks, dict):
        out["last_success"] = {safe_token(k): str((v or {}).get("at", ""))[:19] for k, v in marks.items()
                               if isinstance(v, dict)}
    return out


RUN_COUNT_FIELDS = ("ingested", "failed", "flagged_cards", "auto_merged", "merge_requests", "disputes",
                    "wiki_pages", "ai_approved", "ai_rejected", "to_person", "supersessions", "working_pages",
                    "branches", "suspicious", "agent_jobs", "reprocessed")
RUN_NUM_FIELDS = ("unchanged", "candidates", "rejected_quotes", "stamped", "llm_calls")


def runs(s, name: str, since: dt.datetime, redact: Redactor) -> dict:
    d = s.kb_index(name) / "runs"
    out: list[dict] = []
    errs: dict[str, int] = {}
    for p in sorted(d.glob("*.json")) if d.is_dir() else []:
        r = _read_json(p, None)
        if not isinstance(r, dict) or not _since_ok(str(r.get("started", "")), since):
            continue
        row: dict[str, Any] = {"started": str(r.get("started", ""))[:19], "finished": str(r.get("finished", ""))[:19]}
        try:
            row["minutes"] = round((dt.datetime.fromisoformat(row["finished"]) -
                                    dt.datetime.fromisoformat(row["started"])).total_seconds() / 60, 1)
        except ValueError:
            row["minutes"] = None
        for k in RUN_COUNT_FIELDS:
            v = r.get(k)
            if isinstance(v, (list, dict)):
                row[k] = len(v)
        for k in RUN_NUM_FIELDS:
            if _num(r.get(k)) is not None:
                row[k] = r[k]
        if isinstance(r.get("checks"), dict):
            row["checks"] = {safe_token(k): _num(v) for k, v in r["checks"].items() if _num(v) is not None}
        for k in ("stopped_early", "fault", "not_started"):
            if r.get(k):
                row[k] = scrub(r[k], redact, 120)
        if isinstance(r.get("index_stats"), dict):
            row["index"] = {safe_token(k): _num(v) for k, v in r["index_stats"].items() if _num(v) is not None}
        for f in r.get("failed") or []:
            if isinstance(f, dict):
                e = scrub(f.get("error", ""), redact, 160)
                errs[e] = errs.get(e, 0) + 1
        out.append(row)
    return {"runs": out[-20:], "failed_step_errors": [{"error": k, "count": v} for k, v in
                                                       sorted(errs.items(), key=lambda x: -x[1])[:25]]}


def llm_quarantine(s, since: dt.datetime, redact: Redactor) -> dict:
    """AI replies that failed the schema twice (<workspace>/_quarantine/llm-<date>.jsonl): counts by job
    and the problem messages, never the replies."""
    d = s.resolve(s.get("workspace.root", "../data")) / "_quarantine"
    by_task: dict[str, int] = {}
    probs: dict[str, int] = {}
    for p in sorted(d.glob("llm-*.jsonl")) if d.is_dir() else []:
        try:
            lines = p.read_text(encoding="utf-8", errors="replace").splitlines()
        except OSError:
            continue
        for line in lines:
            try:
                r = json.loads(line)
            except ValueError:
                continue
            if not isinstance(r, dict) or not _since_ok(str(r.get("at", "")), since):
                continue
            t = safe_token(r.get("task", "?"))
            by_task[t] = by_task.get(t, 0) + 1
            for pr in (r.get("problems") or [])[:3]:
                k = scrub(pr, redact, 100)
                probs[k] = probs.get(k, 0) + 1
    return {"replies": sum(by_task.values()), "by_job": by_task,
            "problems": [{"problem": k, "count": v} for k, v in sorted(probs.items(), key=lambda x: -x[1])[:15]]}


EVAL_FIELDS = ("questions", "scored", "mean_latency_ms", "hit@1_rate", "hit@5_rate", "hit@10_rate", "mrr", "recall",
               "citation_resolution", "uncited_sentences", "correctness", "judged")


def eval_results(s, since: dt.datetime) -> list[dict]:
    base = s.resolve(s.get("eval.results_dir", "../eval/results"))
    files = sorted(base.glob("*/results.json"), key=lambda p: p.stat().st_mtime) if base.is_dir() else []
    out = []
    for p in files[-3:]:
        r = _read_json(p, None)
        if not isinstance(r, dict):
            continue
        summ = {}
        for cfg, agg in (r.get("summary") or {}).items():
            if isinstance(agg, dict):
                summ[safe_token(cfg)] = {k: agg[k] for k in EVAL_FIELDS if _num(agg.get(k)) is not None}
        out.append({"at": str(r.get("at", ""))[:19], "label": safe_token(r.get("label") or "none"),
                    "k": _num(r.get("k")), "questions": _num(r.get("questions")),
                    "target_hit_at_10": _num(r.get("target_hit_at_10")), "summary": summ,
                    "recent": _since_ok(str(r.get("at", "")), since)})
    return out


AUDIT_FIELDS = ("items", "ai", "human", "auto", "escalated", "shadow", "audited_pairs", "agreement", "kappa",
                "false_approve_rate", "false_reject", "pi", "ac1", "double_reviewed", "people_agree",
                "changed_after_ai")


def audit_numbers(s, name: str) -> dict:
    from .evaluate import review_audit
    from .kb import KB, Shared
    try:
        a = review_audit(KB(name, Shared(s)))
    except Exception as e:                       # noqa: BLE001
        return {"error": type(e).__name__}
    out = {"decisions": _num(a.get("decisions")), "kinds": {}}
    for kind, k in (a.get("kinds") or {}).items():
        row = {f: k[f] for f in AUDIT_FIELDS if _num(k.get(f)) is not None}
        rec = k.get("recommendation")
        if isinstance(rec, str):
            row["recommendation"] = scrub(rec, None, 120)
        out["kinds"][safe_token(kind)] = row
    return out


# ------------------------------------------------------------------ stress and self-test results
def find_result_dirs(root: Path) -> dict:
    out: dict[str, list[Path]] = {"selftest": [], "stress": []}
    for p in sorted(Path(root).glob("*/selftest_results.json")):
        out["selftest"].append(p.parent)
    for p in sorted(Path(root).glob("*/baseline.json")):
        if (p.parent / "corpus.json").exists() or (p.parent / "report.md").exists():
            out["stress"].append(p.parent)
    return out


def selftest_numbers(d: Path, redact: Redactor) -> dict:
    r = _read_json(Path(d) / "selftest_results.json", {})
    res = [x for x in (r.get("results") or []) if isinstance(x, dict)]
    fails = [x for x in res if x.get("status") == "FAIL"]
    return {"folder": safe_token(Path(d).name), "when": str((r.get("meta") or {}).get("when", ""))[:19],
            "passed": len(res) - len(fails), "failed": len(fails),
            "failed_steps": [f"{scrub(x.get('phase'), redact, 40)} / {scrub(x.get('step'), redact, 100)}"
                             for x in fails[:30]]}


def stress_numbers(d: Path, redact: Redactor) -> dict:
    out: dict[str, Any] = {"folder": safe_token(Path(d).name), "phases": {}}
    for ph in ("corpus", "baseline", "invariants", "balanced", "http", "faults", "load", "soak", "restore", "final"):
        r = _read_json(Path(d) / f"{ph}.json", None)
        if not isinstance(r, dict):
            continue
        row: dict[str, Any] = {"status": safe_token(r.get("status", "?")), "seconds": _num(r.get("seconds"))}
        res = [x for x in (r.get("results") or []) if isinstance(x, dict)]
        if res:
            row["checks_passed"] = sum(1 for x in res if x.get("status") == "PASS")
            row["checks_failed"] = [scrub(x.get("name"), redact, 80) for x in res if x.get("status") == "FAIL"][:20]
            row["checks_warn"] = [scrub(x.get("name"), redact, 80) for x in res if x.get("status") == "WARN"][:20]
        if isinstance(r.get("degraded"), list):
            row["degraded"] = [scrub(x, redact, 80) for x in r["degraded"][:20]]
        out["phases"][ph] = row
    return out


# ------------------------------------------------------------------ assembling and writing
def parse_since(v: str | None, now: dt.datetime | None = None) -> dt.datetime:
    now = now or dt.datetime.now()
    if not v:
        return now - dt.timedelta(days=7)
    m = re.fullmatch(r"(\d+(?:\.\d+)?)\s*([dh])", v.strip().lower())
    if m:
        n = float(m.group(1))
        return now - (dt.timedelta(days=n) if m.group(2) == "d" else dt.timedelta(hours=n))
    return dt.datetime.fromisoformat(v.strip())


def build(s, kb: str | None = None, since: dt.datetime | None = None, doctor: bool = True,
          root: Path = REPO_ROOT, extra_dirs: list[Path] | None = None) -> dict:
    since = since or parse_since(None)
    redact = Redactor()
    _collect_redactions(s, redact)
    names = s.kb_names()
    aliases = {n: f"kb{i + 1}" for i, n in enumerate(names)}
    chosen = [kb] if kb else names
    for n in chosen:
        if n not in aliases:
            raise KeyError(f"unknown KB (known: {len(names)} KBs)")
    rep: dict[str, Any] = {
        "report": "intelkb report-out",
        "made": dt.datetime.now().isoformat(timespec="seconds"),
        "since": since.isoformat(timespec="seconds"),
        "rules": "No document text, quotes, entity names, host names, paths or people's data. Values not on the "
                 "allow-list are shown as <masked>, <set>, <custom>, <w>, <text>, <host>, <path>, <email>, <url>.",
        "versions": versions(s, root),
        "settings": settings_diff(s, redact),
        "kbs": {},
    }
    if doctor:
        rep["doctor"] = doctor_rows(s, redact)
    rep["errors"] = scan_logs(s.resolve(s.get("log.file_dir", "../logs") or "../logs"), since, redact)
    for n in chosen:
        a = aliases[n]
        entry: dict[str, Any] = {}
        for label, fn in (("counts", lambda: kb_counts(s, n, a, redact)),
                          ("nightly", lambda: runs(s, n, since, redact)),
                          ("review_audit", lambda: audit_numbers(s, n))):
            try:
                entry[label] = fn()
            except Exception as e:               # noqa: BLE001 - a report never crashes on one section
                entry[label] = {"error": f"{type(e).__name__}: {scrub(e, redact)}"}
        rep["kbs"][a] = entry
    rep["llm_quarantine"] = llm_quarantine(s, since, redact)
    try:
        rep["eval"] = eval_results(s, since)
    except Exception as e:                       # noqa: BLE001
        rep["eval"] = {"error": type(e).__name__}
    wd = _read_json(s.resolve(s.get("log.file_dir", "../logs") or "../logs") / "watchdog.json", None)
    if isinstance(wd, dict) and isinstance(wd.get("checks") or wd.get("rows"), list):
        rep["watchdog"] = [{"state": safe_token(r.get("state")), "check": scrub(r.get("check"), redact, 80),
                            "detail": scrub(r.get("detail"), redact, 120)}
                           for r in (wd.get("checks") or wd.get("rows")) if isinstance(r, dict)][:30]
    dirs = find_result_dirs(root)
    for d in extra_dirs or []:
        d = Path(d)
        if (d / "selftest_results.json").exists():
            dirs["selftest"].append(d)
        if (d / "baseline.json").exists() or (d / "final.json").exists():
            dirs["stress"].append(d)
    rep["selftest"] = [selftest_numbers(d, redact) for d in dirs["selftest"][-3:]]
    rep["stress"] = [stress_numbers(d, redact) for d in dirs["stress"][-3:]]
    return final_clean(rep, redact)


_LAST_PASS = [(_EMAIL, "<email>"), (_URL, "<url>"), (_UNC, "<path>"), (_WINPATH, "<path>"), (_IPV4, "<ip>")]


def final_clean(obj: Any, redact: Redactor | None = None) -> Any:
    """Last pass over every string of the report: known values, e-mails, URLs, paths, non-ASCII."""
    if isinstance(obj, dict):
        # keys that are settings or field names are code, not data (a user named "root" must not
        # turn workspace.root into workspace.<user>)
        return {(re.sub(r"[^\x20-\x7e]", "?", k) if isinstance(k, str) and re.fullmatch(r"[A-Za-z0-9_.@<>:-]{1,80}", k)
                 else final_clean(k, redact)): final_clean(v, redact) for k, v in obj.items()}
    if isinstance(obj, list):
        return [final_clean(x, redact) for x in obj]
    if isinstance(obj, str):
        t = redact(obj) if redact is not None else obj
        for rx, rep in _LAST_PASS:
            t = rx.sub(rep, t)
        t = _POSIXPATH.sub("<path>", t)
        return re.sub(r"[^\x20-\x7e]", "?", t)
    return obj


def _md_table(rows: list[dict], cols: list[str]) -> list[str]:
    if not rows:
        return ["(none)"]
    out = ["| " + " | ".join(cols) + " |", "|" + " --- |" * len(cols)]
    for r in rows:
        out.append("| " + " | ".join(str(r.get(c, "")).replace("|", "/") for c in cols) + " |")
    return out


def to_markdown(rep: dict) -> str:
    v = rep.get("versions", {})
    L = [f"# intelkb report-out {rep.get('made', '')[:10]}", "",
         f"Made {rep.get('made')}; errors since {rep.get('since')}.", "",
         f"_{rep.get('rules')}_", "", "Read it once before it leaves the network.", "",
         "## Versions", "",
         f"- code: {v.get('code_commit')} (package {v.get('package_version')}, code hash {v.get('code_sha256')})",
         f"- data format (code): {v.get('data_format_code')}; steps: {', '.join(v.get('migration_steps') or [])}",
         f"- Python {v.get('python')}, {v.get('os')}"]
    if v.get("bundle"):
        L.append("- bundle: " + ", ".join(f"{k} {x}" for k, x in v["bundle"].items()))
    L.append("- packages: " + ", ".join(f"{k} {x}" for k, x in (v.get("packages") or {}).items()
                                         if x != "not installed"))
    if isinstance(v.get("models"), dict):
        L.append("- models: " + "; ".join(f"{k}: {m.get('repo')}, {m.get('files')} files, {m.get('mb')} MB, "
                                         f"manifest {m.get('manifest_hash')}" if isinstance(m, dict) else f"{k}: {m}"
                                         for k, m in v["models"].items()))
    elif v.get("models"):
        L.append(f"- models: {v.get('models')}")
    st = rep.get("settings", {})
    L += ["", "## Settings that differ from the defaults", "",
          f"profile {st.get('profile')}, tier {st.get('tier')}, settings file {st.get('settings_file')}"
          + (f", env {st.get('env')}" if st.get("env") else ""), ""]
    for k, x in (st.get("changed") or {}).items():
        L.append(f"- `{k}` = {json.dumps(x, ensure_ascii=True)}")
    if st.get("unknown_keys"):
        L.append(f"- unknown keys (do nothing): {', '.join(st['unknown_keys'])}")
    if st.get("kbs"):
        L.append(f"- KBs: {len(st['kbs'])}")
    if "doctor" in rep:
        d = rep["doctor"]
        L += ["", "## Doctor", "", f"All required checks passed: {d.get('all_required_passed')}", ""]
        rows = [r for r in d.get("rows", []) if r["state"] in ("FAIL", "WARN")]
        L += _md_table(rows, ["state", "check", "detail"])
        L.append(f"\n{sum(1 for r in d.get('rows', []) if r['state'] == 'OK')} OK rows, "
                 f"{sum(1 for r in d.get('rows', []) if r['state'] == 'SKIP')} skipped (in the .json).")
        if d.get("error"):
            L.append(f"\nDoctor crashed: {d['error']}")
    e = rep.get("errors", {})
    L += ["", "## Errors in logs", "", f"{e.get('files')} log files read.", "", "### Tracebacks and intelkb errors", ""]
    L += _md_table(e.get("tracebacks") or [], ["count", "type", "message", "where", "last", "log"])
    L += ["", "### WARNING / ERROR lines", ""]
    L += _md_table(e.get("log_lines") or [], ["count", "level", "logger", "message", "last"])
    bad = [x for x in e.get("exit_codes") or [] if x.get("exit")]
    L += ["", f"### Exit codes: {len(e.get('exit_codes') or [])} runs, {len(bad)} not 0", ""]
    L += _md_table(bad[-15:], ["at", "command", "exit", "log"])
    for a, k in (rep.get("kbs") or {}).items():
        c = k.get("counts", {})
        L += ["", f"## {a}", "",
              f"- documents {c.get('documents')}, entities {c.get('entities')}, facts {c.get('facts')} "
              f"{c.get('facts_by_status')}",
              f"- review queue {c.get('review_queue')}, open branches {c.get('open_branches')}, "
              f"queued agent proposals {c.get('queued_agent_proposals')}",
              f"- quarantine {c.get('quarantine')}",
              f"- data format {c.get('data_format')}, index {c.get('index')}",
              f"- originals {c.get('originals')}, disk free {c.get('disk_free_gb')} GB ({c.get('disk_used_pct')}% used)",
              f"- last success {c.get('last_success')}"]
        n = k.get("nightly", {})
        if isinstance(n, dict) and n.get("runs") is not None:
            L += ["", "Nightly runs:", ""]
            L += _md_table(n["runs"], ["started", "minutes", "ingested", "failed", "unchanged", "candidates",
                                       "llm_calls", "stopped_early", "fault", "checks"])
            if n.get("failed_step_errors"):
                L += ["", "Failed documents and steps (errors only):", ""]
                L += _md_table(n["failed_step_errors"], ["count", "error"])
        au = k.get("review_audit", {})
        if isinstance(au, dict) and au.get("kinds"):
            L += ["", f"Review audit ({au.get('decisions')} decisions):", ""]
            L += _md_table([{"kind": kk, **vv} for kk, vv in au["kinds"].items()],
                           ["kind", "items", "audited_pairs", "agreement", "ac1", "false_approve_rate",
                            "false_reject", "recommendation"])
    lq = rep.get("llm_quarantine") or {}
    if lq.get("replies"):
        L += ["", f"## AI replies quarantined: {lq['replies']}", "", f"by job: {lq.get('by_job')}", ""]
        L += _md_table(lq.get("problems") or [], ["count", "problem"])
    if rep.get("eval"):
        L += ["", "## Eval (latest runs)", ""]
        for r in rep["eval"] if isinstance(rep["eval"], list) else []:
            L.append(f"- {r.get('at')} label {r.get('label')}, {r.get('questions')} questions, k {r.get('k')}, "
                     f"target hit@10 {r.get('target_hit_at_10')}")
            for cfg, agg in (r.get("summary") or {}).items():
                L.append(f"  - {cfg}: " + ", ".join(f"{x} {y}" for x, y in agg.items()))
    if rep.get("watchdog"):
        L += ["", "## Watchdog", ""] + _md_table(rep["watchdog"], ["state", "check", "detail"])
    for t in rep.get("selftest") or []:
        L += ["", f"## Self-test {t.get('folder')} ({t.get('when')})", "",
              f"{t.get('passed')} passed, {t.get('failed')} failed."] + [f"- FAIL {x}" for x in t.get("failed_steps", [])]
    for t in rep.get("stress") or []:
        L += ["", f"## Stress test {t.get('folder')}", ""]
        for ph, row in (t.get("phases") or {}).items():
            L.append(f"- {ph}: {row.get('status')} ({row.get('seconds')} s)"
                     + (f", checks passed {row.get('checks_passed')}" if "checks_passed" in row else "")
                     + (f", FAIL {row.get('checks_failed')}" if row.get("checks_failed") else "")
                     + (f", WARN {row.get('checks_warn')}" if row.get("checks_warn") else "")
                     + (f", degraded {row.get('degraded')}" if row.get("degraded") else ""))
    L.append("")
    return "\n".join(L)


def write(rep: dict, out_dir: Path) -> tuple[Path, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    day = rep.get("made", dt.date.today().isoformat())[:10]
    md, js = out_dir / f"report-out-{day}.md", out_dir / f"report-out-{day}.json"
    md.write_text(to_markdown(rep), encoding="utf-8", newline="\n")
    js.write_text(json.dumps(rep, indent=1, ensure_ascii=True, default=str), encoding="utf-8", newline="\n")
    return md, js


if __name__ == "__main__":                        # pragma: no cover - debugging aid
    print(scrub(" ".join(sys.argv[1:])))

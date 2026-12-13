"""End-to-end self-test of the real intelkb CLI on this machine (Windows or Linux).

Not a pytest module: run it directly from the repo root with the venv's python:

    python tests/windows_selftest.py --out selftest-out [--phase fake|local|all] [--model-cache PATH]

Phase "fake":  fake LLM + fake embeddings, git provider none, a local bare repo as remote.
               Real .docx/.pptx/.md/.xlsx samples in a folder whose name has a space and a
               non-ASCII character. Drives init, doctor, nightly, search, cite, a human merge,
               poll (approver stamp), check, export.
Phase "local": the same flow with embeddings.mode = local from --model-cache, with
               HF_HUB_OFFLINE=1 and a dead proxy so any network use fails.

Writes <out>/selftest_results.json and <out>/selftest_summary.md. Exit code 0 only if every
step passed.
"""
from __future__ import annotations

import argparse
import datetime as dt
import json
import os
import platform
import shutil
import subprocess
import sys
import time
import traceback
from pathlib import Path

REPO = Path(__file__).resolve().parents[1]
APPROVER = "Nate Müller"          # non-ASCII on purpose: git log output decoding on Windows
RESULTS: list[dict] = []


def _tail(text: str, n: int = 40) -> str:
    return "\n".join((text or "").splitlines()[-n:])


def record(phase: str, name: str, ok: bool, secs: float, code=None, out: str = "", err: str = "", note: str = ""):
    RESULTS.append({"phase": phase, "step": name, "status": "PASS" if ok else "FAIL", "seconds": round(secs, 1),
                    "exit_code": code, "note": note, "stdout_tail": _tail(out), "stderr_tail": _tail(err)})
    print(f"[{'PASS' if ok else 'FAIL'}] {phase}: {name} ({secs:.1f}s){'  - ' + note if note else ''}", flush=True)
    if not ok:
        for line in _tail(err or out, 15).splitlines():
            print("        " + line, flush=True)


def step(phase: str, name: str, fn):
    """Run fn() -> (ok, note) ; exceptions are failures. Never raises."""
    t = time.time()
    try:
        ok, note = fn()
        record(phase, name, bool(ok), time.time() - t, note=note or "")
        return ok
    except Exception as e:
        record(phase, name, False, time.time() - t, err=traceback.format_exc(), note=f"{type(e).__name__}: {e}"[:300])
        return False


def run(args: list[str], cwd: Path, env: dict, timeout: int = 1800) -> subprocess.CompletedProcess:
    return subprocess.run(args, cwd=str(cwd), env=env, capture_output=True, text=True, encoding="utf-8",
                          errors="replace", timeout=timeout)


class Ctx:
    def __init__(self, phase: str, work: Path, env: dict):
        self.phase, self.work, self.env = phase, work, env
        self.settings = work / "settings.toml"
        self.remote = work / "remote.git"
        self.docs = work / "Prüfung docs"
        self.data = work / "data"
        self.last_json: dict | list | None = None

    def cli(self, name: str, *argv: str, expect_code: int | None = 0, check=None, timeout: int = 1800):
        """Run `python -m intelkb.cli --settings ... <argv>` as one recorded step."""
        t = time.time()
        cmd = [sys.executable, "-m", "intelkb.cli", "--settings", str(self.settings), *argv]
        try:
            r = run(cmd, REPO, self.env, timeout)
        except Exception as e:
            record(self.phase, name, False, time.time() - t, note=f"{type(e).__name__}: {e}"[:300])
            return None
        ok, note = (expect_code is None or r.returncode == expect_code), ""
        data = None
        try:
            start = min([i for i in (r.stdout.find("{"), r.stdout.find("[")) if i >= 0] or [-1])
            if start >= 0:
                data = json.JSONDecoder().raw_decode(r.stdout[start:])[0]
        except Exception:
            data = None
        self.last_json = data
        if ok and check:
            try:
                ok, note = check(r, data)
            except Exception as e:
                ok, note = False, f"check raised {type(e).__name__}: {e}"[:300]
        elif not ok:
            note = f"exit code {r.returncode}, expected {expect_code}"
        record(self.phase, name, ok, time.time() - t, r.returncode, r.stdout, r.stderr, note)
        return data if ok else None

    def git(self, *a: str, cwd: Path, env_extra: dict | None = None) -> subprocess.CompletedProcess:
        r = run(["git", *a], cwd, {**self.env, **(env_extra or {})}, 300)
        if r.returncode != 0:
            raise RuntimeError(f"git {' '.join(a)} failed: {r.stderr.strip()[:300]}")
        return r


# ------------------------------------------------------------------ setup
def make_samples(docs: Path) -> tuple[bool, str]:
    docs.mkdir(parents=True, exist_ok=True)
    made = []
    (docs / "notes.md").write_text(
        "# Core Banking\n\nCore Banking is owned by Finance IT.\n\n## Links\n\n"
        "Payments Gateway depends on Core Banking.\n", encoding="utf-8")
    made.append("notes.md")
    missing = []
    try:
        from docx import Document
        d = Document()
        d.add_heading("Payments", 1)
        d.add_paragraph("Payments Gateway depends on Core Banking.")
        d.add_heading("Ownership", 2)
        d.add_paragraph("Core Banking is owned by Treasury.")       # contradiction -> dispute
        d.add_paragraph("Der Zahlungsdienst läuft in Zürich.")      # non-ASCII text
        d.save(docs / "review öffentlich.docx")
        made.append("review öffentlich.docx")
    except ImportError as e:
        missing.append(f"python-docx ({e})")
    try:
        from pptx import Presentation
        p = Presentation()
        for title, body in (("Architecture", "Payments Gateway depends on Core Banking."),
                            ("Owners", "Ledger Service is owned by Finance IT.")):
            sl = p.slides.add_slide(p.slide_layouts[1])
            sl.shapes.title.text = title
            sl.placeholders[1].text = body
        p.save(docs / "deck.pptx")
        made.append("deck.pptx")
    except ImportError as e:
        missing.append(f"python-pptx ({e})")
    try:
        from openpyxl import Workbook
        wb = Workbook(); ws = wb.active; ws.title = "Systems"
        ws.append(["System", "Owner"]); ws.append(["Ledger Service", "Finance IT"])
        wb.save(docs / "systems.xlsx")
        made.append("systems.xlsx")
    except ImportError as e:
        missing.append(f"openpyxl ({e})")
    made += make_multilingual(docs, missing)
    return not missing, f"made {', '.join(made)}" + (f"; MISSING {', '.join(missing)}" if missing else "")


# Hebrew / Arabic / Persian samples: prefixes, niqqud, acronyms with gershayim, Arabic vs
# Persian yeh/kaf, right-to-left quotes (textnorm.py, docs/research/05-multilingual.md)
HE_DOCX_TEXT = "מערכת התשלומים בירושלים שייכת לאגף הכספים של צה״ל."
HE_NIQQUD = "הַמִּבְצָע הִתְחִיל בְּשָׁלוֹם."
AR_TEXT = "وقال الرئيس إن المدرسة الجديدة في القدس."
FA_TEXT = "كتابخانه ملي در تهران توسط علي اداره مي‌شود."          # Arabic kaf/yeh on purpose


def make_multilingual(docs: Path, missing: list) -> list:
    made = []
    (docs / "סיכום ישיבה.md").write_text(f"# סיכום ישיבה\n\n{HE_NIQQUD}\n\n## החלטות\n\nהוחלט להעביר את הדוח לראש האגף.\n",
                                         encoding="utf-8")
    made.append("סיכום ישיבה.md")
    (docs / "تقرير.md").write_text(f"# تقرير\n\n{AR_TEXT}\n", encoding="utf-8")
    made.append("تقرير.md")
    (docs / "گزارش.md").write_text(f"# گزارش\n\n{FA_TEXT}\n", encoding="utf-8")
    made.append("گزارش.md")
    try:
        from docx import Document
        d = Document()
        d.add_heading("בעלות על מערכות", 1)
        d.add_paragraph(HE_DOCX_TEXT)
        d.save(docs / "בעלות.docx")
        made.append("בעלות.docx")
    except ImportError as e:
        missing.append(f"python-docx ({e})")
    return made


def write_settings(c: Ctx, embeddings: str) -> tuple[bool, str]:
    c.settings.write_text(f'''[workspace]
root = "{c.data.as_posix()}"
inbox = "{(c.work / 'inbox').as_posix()}"
[[kb]]
name = "t"
git_remote = "{c.remote.as_posix()}"
web_file_url = "https://git/x/{{path}}#{{anchor}}"
[git]
provider = "none"
author_name = "intelkb-bot"
[llm]
provider = "fake"
{embeddings}
[ocr]
mode = "none"
[vision]
mode = "off"
[confluence]
mode = "off"
[search]
sources = ["kb"]
multi_query = 0
[schedule]
priority = "normal"
[review]
preset = "strict"     # this test checks the merge-request flow; the review policy has its own tests
[facts]
change_handling = "dispute"
''', encoding="utf-8")
    return True, str(c.settings)


def entity_files(c: Ctx) -> list[Path]:
    return sorted((c.data / "t" / "repo" / "entities").rglob("*.md"))


# ------------------------------------------------------------------ flow
def flow(c: Ctx, local: bool) -> None:
    P = c.phase
    ok = step(P, "bare git remote", lambda: (c.git("init", "-q", "--bare", str(c.remote), cwd=c.work).returncode == 0,
                                              str(c.remote)))
    if not ok:
        return
    step(P, "sample files (docx, pptx, md, xlsx; Hebrew, Arabic, Persian)", lambda: make_samples(c.docs))
    emb = 'mode = "fake"'
    if local:
        cache = Path(c.env["_MODEL_CACHE"])
        if (cache / "bge-m3" / "tokenizer.json").exists():         # the bundle's default model
            emb = f'mode = "local"\nlocal_model = "bge-m3"\nlocal_path = "{(cache / "bge-m3").as_posix()}"'
        else:
            emb = (f'mode = "local"\nlocal_model = "sentence-transformers/paraphrase-multilingual-MiniLM-L12-v2"\n'
                   f'local_cache = "{cache.as_posix()}"')
    step(P, "settings.toml", lambda: write_settings(c, "[embeddings]\n" + emb))

    if c.cli("intelkb init", "init", "--all") is None:
        return
    repo = c.data / "t" / "repo"
    step(P, "watchlist sources.yaml", lambda: (
        (repo / "sources.yaml").write_text(f'folders:\n  - path: "{c.docs.as_posix()}"\n', encoding="utf-8") > 0,
        c.docs.as_posix()))

    def doctor_check(r, _):
        out = r.stdout
        if local and "local embedding model" not in out:
            return False, "doctor did not report the local embedding model"
        if local and "[OK  ] local embedding model" not in out:
            return False, "local embedding model not OK"
        return True, " | ".join(l for l in out.splitlines() if "embedding" in l) or "all OK"
    c.cli("intelkb doctor", "doctor", "--all", check=doctor_check)

    def nightly_check(r, d):
        if not isinstance(d, dict):
            return False, "no JSON output"
        if d.get("failed"):
            return False, f"{d['failed']} sources failed"
        if d.get("ingested", 0) < 4:
            return False, f"only {d.get('ingested')} sources ingested (expected 4)"
        if not d.get("merge_requests"):
            return False, "no merge request branch proposed"
        digest = Path(d.get("digest", ""))
        return True, f"ingested {d['ingested']}, MRs {len(d['merge_requests'])}, digest exists: {digest.exists()}"
    nd = c.cli("intelkb nightly --ignore-window", "nightly", "--all", "--ignore-window", check=nightly_check)

    def dispute_check():
        txt = "\n".join(p.read_text(encoding="utf-8") for p in (repo / "candidates").rglob("*") if p.is_file())
        txt += "\n".join(p.read_text(encoding="utf-8") for p in (repo / "digests").rglob("*.md"))
        return ("disput" in txt.lower()), "dispute (Finance IT vs Treasury) found" if "disput" in txt.lower() else \
            "no dispute recorded in candidates/ or digests/"
    step(P, "dispute detected", dispute_check)

    def search_check(r, d):
        res = (d or {}).get("results") or []
        return bool(res), f"{len(res)} hits; top layer {res[0].get('layer') if res else None}"
    c.cli("intelkb search", "search", "Payments Gateway depends", "--no-external", check=search_check)
    c.cli("intelkb search (non-ASCII)", "search", "Zahlungsdienst Zürich", "--no-external", check=search_check)
    multilingual_steps(c)
    if local:
        c.cli("intelkb search (cross-lingual: Hebrew question, English text)", "search",
              "מה תלוי במערכת הבנקאות המרכזית", "--no-external", check=search_check)
        c.cli("intelkb search (semantic, paraphrase)", "search", "which platform does the payment system rely on",
              "--no-external", check=search_check)

    c.cli("intelkb cite (exact)", "cite", "Payments Gateway depends on Core Banking.",
          check=lambda r, d: ((d or {}).get("ok") is True, (d or {}).get("key", "")))
    c.cli("intelkb cite (non-ASCII)", "cite", "Der Zahlungsdienst läuft in Zürich.",
          check=lambda r, d: ((d or {}).get("ok") is True, (d or {}).get("key", "")))
    c.cli("intelkb cite (misquote refused)", "cite", "Payments Gateway is owned by Marketing.",
          check=lambda r, d: ((d or {}).get("ok") is False, (d or {}).get("reason", "")))

    # human review: merge the first proposal branch as a person, push, then poll
    branch = ((nd or {}).get("merge_requests") or [{}])[0].get("branch")
    human = c.work / "human clone"
    pers = {"GIT_AUTHOR_NAME": APPROVER, "GIT_COMMITTER_NAME": APPROVER,
            "GIT_AUTHOR_EMAIL": "nate@example.org", "GIT_COMMITTER_EMAIL": "nate@example.org"}

    def merge():
        if not branch:
            return False, "no branch to merge (nightly failed)"
        c.git("clone", "-q", str(c.remote), str(human), cwd=c.work)
        c.git("checkout", "-q", "main", cwd=human)
        c.git("merge", "-q", "--no-ff", f"origin/{branch}", "-m", "approve", cwd=human, env_extra=pers)
        c.git("push", "-q", "origin", "main", cwd=human)
        return True, f"merged {branch} as {APPROVER}"
    merged = step(P, "human merge of proposal", merge)

    if merged:
        c.cli("intelkb poll", "poll", "--all",
              check=lambda r, d: (bool((d or {}).get("t", {}).get("changed")) and (d["t"].get("stamped", 0) > 0),
                                  json.dumps((d or {}).get("t", {}))[:200]))

        def stamp_check():
            txt = "\n".join(p.read_text(encoding="utf-8") for p in entity_files(c))
            if f"verified_by: {APPROVER}" in txt:
                return True, f"approver stamped as {APPROVER}"
            got = sorted({l.strip() for l in txt.splitlines() if "verified_by" in l})
            return False, f"expected verified_by: {APPROVER}; found {got[:5]} (mojibake means git output decoded with the wrong code page)"
        step(P, "approver stamped from merge commit", stamp_check)

    c.cli("intelkb check", "check", expect_code=None,
          check=lambda r, d: ((d or {}).get("ok") is True and r.returncode == 0,
                              f"{len((d or {}).get('issues', []))} issues"))
    out_ttl = c.work / "export" / "kb.ttl"
    out_ttl.parent.mkdir(parents=True, exist_ok=True)   # export does not create the folder itself
    c.cli("intelkb export", "export", str(out_ttl),
          check=lambda r, d: (out_ttl.exists() and out_ttl.stat().st_size > 0, f"{out_ttl.stat().st_size if out_ttl.exists() else 0} bytes"))
    c.cli("intelkb index --rebuild", "index", "--all", "--rebuild")
    # restore drill: backup -> restore into a scratch folder -> verify (intelkb/backup.py)
    c.cli("restore drill (backup, restore, verify)", "restore-test", "--all", expect_code=None,
          check=lambda r, d: (r.returncode == 0 and "PASS restore drill" in r.stdout,
                              (r.stdout.strip().splitlines() or ["no output"])[-1][:200]))


def multilingual_steps(c: Ctx) -> None:
    """Hebrew prefixes and niqqud, Arabic article, Persian letter variants, RTL quotes."""
    def finds(fragment: str):
        def check(r, d):
            res = (d or {}).get("results") or []
            hit = [x for x in res if fragment in (x.get("text") or "")]
            return bool(hit), (f"found at rank {res.index(hit[0]) + 1} ({hit[0].get('layer')})" if hit
                               else f"{len(res)} hits, none containing {fragment!r}")
        return check
    c.cli("search Hebrew without prefix (ירושלים -> בירושלים)", "search", "ירושלים", "--no-external",
          check=finds("בירושלים"))
    c.cli("search Hebrew plain query, niqqud in text", "search", "המבצע התחיל בשלום", "--no-external",
          check=finds("הַמִּבְצָע"))
    c.cli("search Hebrew acronym with ASCII quote (צה\"ל)", "search", 'צה"ל', "--no-external",
          check=finds("צה״ל"))
    c.cli("search Arabic without article (رئيس -> والرئيس)", "search", "رئيس المدرسة", "--no-external",
          check=finds("الرئيس"))
    c.cli("search Persian letters vs Arabic letters (کتابخانه علی)", "search", "کتابخانه ملی علی", "--no-external",
          check=finds("كتابخانه"))

    def rtl_cite(r, d):
        d = d or {}
        if d.get("ok") is not True:
            return False, d.get("reason", "not ok")
        return d.get("quote") == "שייכת לאגף הכספים של צה״ל", f"key {d.get('key')}, quote returned: {d.get('quote')}"
    c.cli("cite Hebrew quote (RTL, gershayim typed as ASCII)", "cite", 'שייכת לאגף הכספים של צה"ל', check=rtl_cite)
    c.cli("cite Persian quote typed with Persian letters", "cite", "کتابخانه ملی در تهران",
          check=lambda r, d: ((d or {}).get("ok") is True, (d or {}).get("quote", (d or {}).get("reason", ""))))


# ------------------------------------------------------------------ main
def base_env() -> dict:
    env = dict(os.environ)
    env.update({"GIT_AUTHOR_NAME": "intelkb-bot", "GIT_AUTHOR_EMAIL": "bot@example.org",
                "GIT_COMMITTER_NAME": "intelkb-bot", "GIT_COMMITTER_EMAIL": "bot@example.org",
                "GIT_TERMINAL_PROMPT": "0", "PYTHONIOENCODING": "utf-8"})
    env.pop("INTELKB_SETTINGS", None)
    return env


def summary(out: Path, meta: dict) -> int:
    fails = [r for r in RESULTS if r["status"] == "FAIL"]
    (out / "selftest_results.json").write_text(json.dumps({"meta": meta, "results": RESULTS}, indent=1, ensure_ascii=False),
                                              encoding="utf-8")
    L = [f"# intelkb self-test, {meta['when']}", "",
         f"Machine: {meta['host']}, {meta['os']}, Python {meta['python']}", "",
         f"**{len(RESULTS) - len(fails)} passed, {len(fails)} failed.**", "",
         "| Phase | Step | Result | s | Note |", "| --- | --- | --- | --- | --- |"]
    for r in RESULTS:
        note = r["note"].replace("|", "/").replace("\n", " ")[:160]
        L.append(f"| {r['phase']} | {r['step']} | {r['status']} | {r['seconds']} | {note} |")
    for r in fails:
        L += ["", f"## FAIL: {r['phase']} / {r['step']}", "", "```", r["stderr_tail"] or r["stdout_tail"], "```"]
    (out / "selftest_summary.md").write_text("\n".join(L) + "\n", encoding="utf-8")
    print(f"\n{len(RESULTS) - len(fails)} passed, {len(fails)} failed. Summary: {out / 'selftest_summary.md'}")
    return 0 if not fails and RESULTS else 1


def main(argv=None) -> int:
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("--out", required=True)
    ap.add_argument("--phase", choices=["fake", "local", "all"], default="all")
    ap.add_argument("--model-cache", default=str(REPO / "offline" / "models"))
    a = ap.parse_args(argv)
    try:
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    except Exception:
        pass
    out = Path(a.out).resolve(); out.mkdir(parents=True, exist_ok=True)
    meta = {"when": dt.datetime.now().isoformat(timespec="seconds"), "host": platform.node(),
            "os": platform.platform(), "python": platform.python_version(), "repo": str(REPO),
            "argv": sys.argv[1:], "git": shutil.which("git")}
    if not shutil.which("git"):
        record("setup", "git on PATH", False, 0, note="git not found")
        return summary(out, meta)
    for phase in (["fake", "local"] if a.phase == "all" else [a.phase]):
        work = out / f"work {phase}"
        if work.exists():
            shutil.rmtree(work, ignore_errors=True)
        work = out / f"work {phase} {dt.datetime.now().strftime('%H%M%S')}" if work.exists() else work
        work.mkdir(parents=True)
        env = base_env()
        if phase == "local":
            env.update({"HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                        "HTTP_PROXY": "http://127.0.0.1:9", "HTTPS_PROXY": "http://127.0.0.1:9",
                        "http_proxy": "http://127.0.0.1:9", "https_proxy": "http://127.0.0.1:9",
                        "NO_PROXY": "", "no_proxy": "", "_MODEL_CACHE": str(Path(a.model_cache).resolve())})
            if not step(phase, "model cache present", lambda: (Path(a.model_cache).is_dir() and any(Path(a.model_cache).rglob("*.onnx")),
                                                                 str(Path(a.model_cache).resolve()))):
                continue
        try:
            flow(Ctx(phase, work, env), local=(phase == "local"))
        except Exception as e:
            record(phase, "flow aborted", False, 0, err=traceback.format_exc(), note=str(e)[:300])
    return summary(out, meta)


if __name__ == "__main__":
    sys.exit(main())

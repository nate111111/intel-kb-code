"""`intelkb report-out` (reportout.py) and `intelkb version --check-update` (updatecheck.py).

The report leaves the closed network. These tests plant document text, quotes, entity and people's
names, host names, e-mails, paths and a secret in every place the report reads (logs, tracebacks,
run records, quarantine, review queue, eval and self-test results, settings) and prove that none of
them appears in the .md or .json, while the useful parts (error types, counts) do.
"""
from __future__ import annotations

import datetime as dt
import json
import shutil
from pathlib import Path

import pytest

from intelkb import config, reportout, updatecheck
from test_core import env  # noqa: F401  (shared fixture: KB with two markdown docs, fake LLM/embeddings)

DOC = "Colonel Zevulun Hadrami met the Qassem liaison near Tyre harbour"
HEB = "שייכת לאגף הכספים של צה״ל"
ARA = "اجتماع سري في صور"
ENTITY = "Zarqawi Brigade"
PERSON = "Dana Katzenelson"
EMAIL = "dana.katz@unit8200.example"
HOST = "llm.secrethost.example"
HOST2 = "gitlab.intra.corp"
WINPATH = r"C:\Users\exampleuser\Secret Folder\Operation Bluefin.docx"
POSIX = "/srv/share/classified/bluefin-notes.pdf"
IP = "10.20.30.40"
SECRET = "sk-PLANTEDSECRET9876"
PLANTED = [DOC, HEB, ARA, ENTITY, PERSON, EMAIL, HOST, HOST2, WINPATH, POSIX, IP, SECRET,
           "Zevulun", "Hadrami", "Qassem", "Tyre", "harbour", "Zarqawi", "Katzenelson", "unit8200", "secrethost",
           "intra.corp", "exampleuser", "Bluefin", "bluefin", "classified", "PLANTEDSECRET", "Dana"]


def _assert_clean(text: str) -> None:
    for p in PLANTED:
        assert p not in text, f"planted {p!r} leaked into the report"
        assert p.lower() not in text.lower(), f"planted {p!r} leaked (case-insensitive)"
    assert all(ord(c) < 128 for c in text), "non-ASCII text in the report"


# ------------------------------------------------------------------ the scrubber alone
@pytest.mark.parametrize("msg", [
    f"Quote not found: '{DOC}' in doc-5d991d2f10",
    f"ValueError: {DOC}",
    f"OSError: [Errno 13] Permission denied: '{WINPATH}'",
    f"failed to parse {WINPATH}: PdfReadError",
    f"failed to parse {POSIX}",
    f"httpx.ConnectError: [Errno -2] Name or service not known for https://{HOST}:8443/v1/chat",
    f"fatal: unable to access 'https://{HOST2}/kb/x.git/': Could not resolve host: {HOST2}",
    f"Could not resolve host: {HOST2}",
    f"mail {EMAIL} about {PERSON} at {IP}",
    f"entity {ENTITY} has conflicting values",
    f"KeyError: {HEB} {ARA}",
    f"{PERSON} approved it",
])
def test_scrub_masks_planted_data(msg):
    out = reportout.scrub(msg)
    _assert_clean(out)


def test_scrub_keeps_code_messages():
    assert reportout.scrub("OSError: [Errno 28] No space left on device") == "OSError: [Errno 28] No space left on device"
    assert reportout.scrub("KeyError: 'llm'") == "KeyError: 'llm'"
    assert "IndexDamaged" in reportout.scrub("intelkb.index.IndexDamaged: search index damaged")
    out = reportout.scrub("read timed out after 300 s; see settings.toml and quarantine.json, version 5.24.1")
    assert "settings.toml" in out and "quarantine.json" in out and "5.24.1" in out and "300" in out
    assert reportout.scrub("failed: x.pdf") .endswith("<file.pdf>")


def test_vocabulary_excludes_people_names():
    v = reportout.vocabulary()
    for w in ("nate", "john", "smith", "cohen", "mohammed", "zevulun", "hadrami", "tyre", "zarqawi"):
        assert w not in v


def test_redactor_replaces_known_values():
    r = reportout.Redactor()
    r.add(f"https://{HOST}/v1", "<setting>")
    r.add(SECRET, "<secret>")
    out = reportout.scrub(f"call to {HOST} with key {SECRET} failed", r)
    _assert_clean(out)


def test_settings_values_masked_by_allow_list(tmp_path, monkeypatch):
    st = tmp_path / "settings.toml"
    st.write_text(f'''[llm]
base_url = "https://{HOST}/v1"
model = "glm-4.5-flash"
api_key_env = "INTELKB_OTHER_KEY"
max_calls_per_second = 7
[review]
preset = "balanced"
[git]
provider = "gitea"
api_url = "https://{HOST2}/api/v4"
project = "intel/{ENTITY}"
author_name = "{PERSON}"
[watchdog]
nightly_max_age_h = 30
[[watchdog.canary]]
kb = "t"
query = "{DOC}"
expect = "{ENTITY}"
[search]
synonyms_file = "{WINPATH.replace(chr(92), '/')}"
translate_to = ["he", "ar"]
[schedule]
window = "02:00-05:30"
[ingest]
mystery_key = "{PERSON}"
[[kb]]
name = "{ENTITY}"
git_remote = "https://{HOST2}/x.git"
''', encoding="utf-8")
    monkeypatch.setenv("INTELKB_OTHER_KEY", SECRET)
    s = config.load(st)
    r = reportout.Redactor()
    reportout._collect_redactions(s, r)
    d = reportout.settings_diff(s, r)
    ch = d["changed"]
    assert ch["llm.base_url"] == "<set>" and ch["git.api_url"] == "<set>" and ch["git.project"] == "<set>"
    assert ch["llm.model"] == "glm-4.5-flash" and ch["llm.max_calls_per_second"] == 7
    assert ch["review.preset"] == "balanced" and ch["git.provider"] == "gitea"
    assert ch["schedule.window"] == "02:00-05:30" and ch["search.translate_to"] == ["he", "ar"]
    assert ch["llm.api_key_env"] == "INTELKB_OTHER_KEY"
    assert d["unknown_keys"] == ["ingest.mystery_key"] and d["kbs"] == [{"name": "kb1", "git_remote": "<set>"}]
    _assert_clean(json.dumps(reportout.final_clean(d, r), ensure_ascii=True))


# ------------------------------------------------------------------ end to end through the CLI
def _plant(tmp: Path, s, kb) -> Path:
    logs = s.resolve(s.get("log.file_dir", "../logs"))
    logs.mkdir(parents=True, exist_ok=True)
    now = dt.datetime.now().replace(microsecond=0)
    t = now.isoformat()
    (logs / "nightly.log").write_text(
        f"\n=== {t} pid 4242 intelkb nightly --all\n"
        "Traceback (most recent call last):\n"
        f'  File "C:\\Users\\exampleuser\\dev\\intelkb\\intelkb\\pipeline.py", line 812, in nightly\n'
        f"    raise ValueError(text)\n"
        f'  File "C:\\Users\\exampleuser\\dev\\intelkb\\.venv\\Lib\\site-packages\\lancedb\\table.py", line 99, in add\n'
        f"ValueError: Quote not found: '{DOC}' in {WINPATH}\n"
        "Traceback (most recent call last):\n"
        f'  File "/home/exampleuser/intelkb/intelkb/gitops.py", line 55, in push\n'
        f"subprocess.CalledProcessError: fatal: unable to access 'https://{HOST2}/kb.git/': "
        f"Could not resolve host: {HOST2}\n"
        f"intelkb: KB '{kb.name}' search index damaged at {POSIX}; run: intelkb index --rebuild\n"
        "Traceback (most recent call last):\n"
        f'  File "C:\\x\\intelkb\\isolate.py", line 10, in parse_file\n'
        "OSError: [Errno 28] No space left on device\n"
        f"=== exit 4\n", encoding="utf-8")
    (logs / "intelkb.log").write_text(
        f"{now.strftime('%Y-%m-%d %H:%M:%S')},123 4242 intelkb.llm WARNING HTTP 429 from {HOST} for {EMAIL}; "
        f"key {SECRET}\n"
        f"{now.strftime('%Y-%m-%d %H:%M:%S')},456 4242 intelkb.facts ERROR could not verify {HEB} by {PERSON}\n"
        f"{now.strftime('%Y-%m-%d %H:%M:%S')},789 4242 intelkb.pipeline INFO ingest {DOC}\n", encoding="utf-8")
    (logs / "watchdog.json").write_text(json.dumps({"checks": [
        {"state": "FAIL", "check": f"{kb.name} server", "detail": f"http://{HOST}:8765/health refused ({IP})"}]}),
        encoding="utf-8")
    data = s.kb_index(kb.name).parent
    data.mkdir(parents=True, exist_ok=True)
    (data / "quarantine.json").write_text(json.dumps({f"file:{WINPATH}": {
        "sha": "abc", "path": WINPATH, "attempts": 3, "error": f"ParseFailed: timeout on {DOC}"}}), encoding="utf-8")
    (data / "review_pending.json").write_text(json.dumps({"f-1": {"kind": "new_fact", "since": t,
                                                                  "title": DOC}}), encoding="utf-8")
    runs = s.kb_index(kb.name) / "runs"
    runs.mkdir(parents=True, exist_ok=True)
    (runs / "run.json").write_text(json.dumps({
        "kb": kb.name, "started": (now - dt.timedelta(minutes=95)).isoformat(), "finished": t,
        "ingested": [{"source": "doc-1", "title": DOC}], "failed": [{"source": ENTITY, "error": f"KeyError: {DOC}"},
                                                                   {"source": PERSON, "error": "OSError: disk full"}],
        "candidates": 12, "llm_calls": 40, "stopped_early": f"time window ended near {HOST}",
        "checks": {"orphan_pages": 2}, "wiki_pages": [ENTITY]}), encoding="utf-8")
    ev = s.resolve(s.get("eval.results_dir", "../eval/results")) / "2026-12-06-x"
    ev.mkdir(parents=True, exist_ok=True)
    (ev / "results.json").write_text(json.dumps({
        "at": t, "label": PERSON, "k": 10, "questions": 2, "target_hit_at_10": 0.8,
        "summary": {"fused": {"questions": 2, "hit@10_rate": 0.5, "mrr": 0.4, "note": DOC}},
        "per_question": {"fused": [{"q": DOC}]}}), encoding="utf-8")
    lq = s.resolve(s.get("workspace.root")) / "_quarantine"
    lq.mkdir(parents=True, exist_ok=True)
    (lq / f"llm-{now.date().isoformat()}.jsonl").write_text(json.dumps({
        "at": t, "task": "facts", "model": "m", "problems": [f"missing field quote near '{DOC}'"],
        "reply": f'{{"quote": "{DOC}", "entity": "{ENTITY}", "by": "{PERSON}"}}'}) + "\n", encoding="utf-8")
    st_dir = tmp / "selftest-inside"
    st_dir.mkdir(exist_ok=True)
    (st_dir / "selftest_results.json").write_text(json.dumps({"meta": {"when": t, "host": HOST2}, "results": [
        {"phase": "B", "step": "doctor", "status": "PASS", "note": DOC},
        {"phase": "E", "step": f"ingest {ENTITY}", "status": "FAIL", "note": DOC, "stderr_tail": WINPATH}]}),
        encoding="utf-8")
    sr = tmp / "stress-out"
    sr.mkdir(exist_ok=True)
    (sr / "corpus.json").write_text(json.dumps({"status": "PASS", "seconds": 3, "files": 10}), encoding="utf-8")
    (sr / "baseline.json").write_text(json.dumps({"status": "PASS", "seconds": 60}), encoding="utf-8")
    (sr / "invariants.json").write_text(json.dumps({"status": "FAIL", "results": [
        {"name": "quotes verify", "status": "PASS"},
        {"name": f"fact about {ENTITY}", "status": "FAIL", "examples": [DOC]}]}), encoding="utf-8")
    return st_dir


@pytest.mark.parametrize("doctor", [False, True])
def test_report_out_never_leaks_planted_data(env, tmp_path, monkeypatch, doctor):  # noqa: F811
    from intelkb.cli import main
    s, kb, tmp = env
    st = s.source
    st.write_text(st.read_text(encoding="utf-8") + f'''
[langfuse]
host = ""
[eval]
results_dir = "{(tmp / 'evalres').as_posix()}"
''', encoding="utf-8")
    txt = st.read_text(encoding="utf-8").replace("[llm]\nprovider = \"fake\"",
                                                 f"[llm]\nprovider = \"fake\"\nbase_url = \"https://{HOST}/v1\"")
    txt = txt.replace('web_file_url = "https://git/x/{path}#{anchor}"',
                      f'web_file_url = "https://{HOST2}/x/{{path}}#{{anchor}}"')
    st.write_text(txt, encoding="utf-8")
    monkeypatch.setenv("INTELKB_LLM_KEY", SECRET)
    s = config.load(st)
    st_dir = _plant(tmp, s, kb)
    out = tmp / "out"
    args = ["--settings", str(st), "report-out", "--out", str(out), "--since", "2d", "--results", str(tmp / "stress-out")]
    if not doctor:
        args.append("--no-doctor")
    assert main(args) == 0
    mds = list(out.glob("report-out-*.md"))
    jss = list(out.glob("report-out-*.json"))
    assert len(mds) == 1 and len(jss) == 1
    md, js = mds[0].read_text(encoding="utf-8"), jss[0].read_text(encoding="utf-8")
    _assert_clean(md)
    _assert_clean(js)
    rep = json.loads(js)
    # the useful parts are there
    types = {e["type"] for e in rep["errors"]["tracebacks"]}
    assert {"ValueError", "CalledProcessError", "OSError", "intelkb"} <= types
    where = {e["where"] for e in rep["errors"]["tracebacks"]}
    assert "intelkb/pipeline.py:812 in nightly" in where
    assert any("No space left on device" in e["message"] for e in rep["errors"]["tracebacks"])
    assert any(x["exit"] == 4 for x in rep["errors"]["exit_codes"])
    assert {x["level"] for x in rep["errors"]["log_lines"]} == {"WARNING", "ERROR"}
    k = rep["kbs"]["kb1"]
    assert k["counts"]["documents"] == 0 and k["counts"]["quarantine"]["files"] == 1
    assert k["counts"]["quarantine"]["by_type"] == {"docx": 1} and k["counts"]["review_queue"]["waiting_for_a_person"] == 1
    run = k["nightly"]["runs"][0]
    assert run["minutes"] == 95.0 and run["failed"] == 2 and run["candidates"] == 12 and run["checks"] == {"orphan_pages": 2}
    assert rep["eval"][0]["summary"]["fused"] == {"questions": 2, "hit@10_rate": 0.5, "mrr": 0.4}
    assert rep["llm_quarantine"]["replies"] == 1 and rep["llm_quarantine"]["by_job"] == {"facts": 1}
    assert rep["versions"]["data_format_code"] >= 1 and rep["versions"]["python"]
    assert rep["settings"]["changed"]["llm.base_url"] == "<set>"
    assert rep["stress"] and rep["stress"][0]["phases"]["invariants"]["checks_passed"] == 1
    assert rep["selftest"] == [] or rep["selftest"][0]["failed"] == 1      # found only at the repo root
    if doctor:
        assert rep["doctor"]["rows"]
    assert st_dir.exists()


def test_report_out_selftest_folder_and_kb_option(env, tmp_path):  # noqa: F811
    s, kb, tmp = env
    st_dir = _plant(tmp, s, kb)
    rep = reportout.build(s, kb=kb.name, doctor=False, extra_dirs=[st_dir])
    assert rep["selftest"][0]["passed"] == 1 and rep["selftest"][0]["failed"] == 1
    text = json.dumps(rep, ensure_ascii=True) + reportout.to_markdown(rep)
    _assert_clean(text)
    with pytest.raises(KeyError):
        reportout.build(s, kb="nope", doctor=False)


def test_parse_since():
    now = dt.datetime(2026, 12, 6, 12, 0)
    assert reportout.parse_since("2d", now) == dt.datetime(2026, 12, 4, 12, 0)
    assert reportout.parse_since("6h", now) == dt.datetime(2026, 12, 6, 6, 0)
    assert reportout.parse_since("2026-12-01", now) == dt.datetime(2026, 12, 1)
    assert reportout.parse_since(None, now) == dt.datetime(2026, 11, 29, 12, 0)


# ------------------------------------------------------------------ version --check-update
def _new_code(tmp: Path) -> Path:
    root = Path(config.REPO_ROOT)
    new = tmp / "newcode"
    shutil.copytree(root / "intelkb", new / "intelkb", ignore=shutil.ignore_patterns("__pycache__"))
    (new / "config").mkdir(parents=True)
    ex = (root / "config" / "settings.example.toml").read_text(encoding="utf-8")
    ex = ex.replace("[index]", "[index]\nbrand_new_knob = 3          # a new option", 1)
    (new / "config" / "settings.example.toml").write_text(ex, encoding="utf-8")
    req = (root / "requirements.txt").read_text(encoding="utf-8") + "\nnewpkg==1.0\n"
    (new / "requirements.txt").write_text(req, encoding="utf-8")
    shutil.copy(root / "pyproject.toml", new / "pyproject.toml")
    (new / "intelkb" / "migrations" / "m0002_example.py").write_text(
        'TO = 2\nSUMMARY = "example step"\n\ndef apply(kb, dry_run):\n    return {}\n', encoding="utf-8")
    return new


def test_check_update_lists_changes(env, tmp_path):  # noqa: F811
    s, kb, tmp = env
    new = _new_code(tmp_path)
    res = updatecheck.check(s, new)
    assert res["ok"]
    assert "index.brand_new_knob" in res["settings"]["added"]
    assert res["data_format"]["code_new"] == 2 and res["data_format"]["kbs"]["t"]["needs_migrate"]
    assert res["data_format"]["kbs"]["t"]["steps"] == ["m0002_example"]
    assert "newpkg" in res["packages"]["added"]
    assert "intelkb/migrations/m0002_example.py" in res["files"]["intelkb/**/*.py"]["added"]
    text = "\n".join(updatecheck.lines(res))
    assert "intelkb migrate" in text and "check_change.ps1" in text and "brand_new_knob" in text
    # a default that changes the index makes a rebuild likely
    ex = (new / "config" / "settings.example.toml").read_text(encoding="utf-8")
    import re
    ex2 = re.sub(r"(?m)^chunk_chars = (\d+)", lambda m: f"chunk_chars = {int(m.group(1)) + 100}", ex, count=1)
    assert ex2 != ex
    (new / "config" / "settings.example.toml").write_text(ex2, encoding="utf-8")
    res = updatecheck.check(s, new)
    assert res["index"]["rebuild_likely"] and "ingest.chunk_chars" in res["index"]["settings"]


def test_check_update_refuses_older_code_and_bad_folder(env, tmp_path):  # noqa: F811
    s, kb, tmp = env
    assert not updatecheck.check(s, tmp_path / "missing")["ok"]
    new = _new_code(tmp_path)
    for p in (new / "intelkb" / "migrations").glob("m*.py"):
        p.unlink()
    res = updatecheck.check(s, new)                    # new code knows format 0, the KB has 1
    assert not res["ok"] and any("OLDER" in p for p in res["problems"])


def test_version_cli(env, capsys):  # noqa: F811
    from intelkb.cli import main
    s, kb, tmp = env
    assert main(["--settings", str(s.source), "version"]) == 0
    out = capsys.readouterr().out
    assert "data format" in out and "KB t: data format 1" in out

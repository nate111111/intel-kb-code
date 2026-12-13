"""Fault follow-ups: a damaged search index gives one clear error (not a traceback), nightly
exit codes say what happened, Confluence requests retry with backoff and failed pages are
retried by id on the next run."""
from __future__ import annotations

import datetime as dt
import errno

import httpx
import pytest

from intelkb import config, pipeline
from test_core import env  # noqa: F401  (shared fixture: KB with two markdown docs, fake LLM/embeddings)


# ---------------------------------------------------------------- Confluence retries
def _cf(monkeypatch, responses, **conf):
    from intelkb import confluence
    s = config.load(overrides={"confluence": {"base_url": "https://cf.test", "token_env": "NO_SUCH_ENV_X", **conf}})
    calls = []

    def fake_get(url, **kw):
        calls.append(url)
        r = responses.pop(0)
        if isinstance(r, Exception):
            raise r
        code, headers, body = r
        return httpx.Response(code, headers=headers, json=body, request=httpx.Request("GET", url))

    monkeypatch.setattr(confluence.httpx, "get", fake_get)
    cf = confluence.Confluence(s)
    waits = []
    cf.sleep = waits.append
    return cf, calls, waits


def test_confluence_retries_429_5xx_and_timeouts_then_succeeds(monkeypatch):
    cf, calls, waits = _cf(monkeypatch, [(503, {}, {}), (429, {"Retry-After": "3"}, {}),
                                         httpx.ReadTimeout("slow"), (200, {}, {"ok": 1})])
    assert cf._get("https://cf.test/rest/api/x") == {"ok": 1}
    assert len(calls) == 4 and len(waits) == 3
    assert waits[1] == 3.0                                  # Retry-After wins
    assert 1.0 <= waits[0] <= 2.0 and 4.0 <= waits[2] <= 8.0  # 2 s, then doubling, with jitter


def test_confluence_gives_up_after_retries_and_does_not_retry_404(monkeypatch):
    cf, calls, waits = _cf(monkeypatch, [(500, {}, {})] * 3, retries=2)
    with pytest.raises(httpx.HTTPStatusError):
        cf._get("https://cf.test/rest/api/x")
    assert len(calls) == 3 and len(waits) == 2
    cf, calls, waits = _cf(monkeypatch, [(404, {}, {})])
    assert cf.page("123", "SP") is None                     # deleted page: no retry, no error
    assert len(calls) == 1 and not waits
    cf, calls, waits = _cf(monkeypatch, [(401, {}, {})])
    with pytest.raises(httpx.HTTPStatusError):
        cf._get("https://cf.test/rest/api/x")
    assert len(calls) == 1


def test_confluence_retries_off_and_backoff_cap(monkeypatch):
    cf, calls, waits = _cf(monkeypatch, [httpx.ConnectError("down")], retries=0)
    with pytest.raises(httpx.ConnectError):
        cf._get("https://cf.test/rest/api/x")
    assert len(calls) == 1 and not waits
    cf, _, _ = _cf(monkeypatch, [], retry_backoff_s=10, retry_max_s=15)
    assert all(cf._wait(5, None) <= 15 for _ in range(20))
    r = httpx.Response(503, headers={"Retry-After": "3600"})
    assert cf._wait(0, r) == 15                             # a huge Retry-After is capped


class _FakeClient:
    def __init__(self, pages, by_id=None):
        self._pages, self.by_id = pages, by_id or {}

    def pages(self, space, since):
        yield from self._pages

    def page(self, pid, space):
        return self.by_id.get(pid)

    def attachments(self, pid):
        return iter(())


def _page(pid, html="<p>Core Banking is owned by Finance IT.</p>"):
    return {"page_id": pid, "title": f"Page {pid}", "version": 1, "updated": None, "space": "SP",
            "url": f"https://cf.test/p/{pid}", "html": html}


def test_failed_confluence_page_is_retried_by_id_next_run(env, monkeypatch):  # noqa: F811
    s, kb, _ = env
    done = []

    def proc(kb_, origin, parsed, sha, title, log, extra, original):
        if origin["page_id"] == "A" and not done:
            raise RuntimeError("LLM down")
        done.append(origin["page_id"])

    monkeypatch.setattr(pipeline, "_process", proc)
    monkeypatch.setattr(pipeline, "_keep_original", lambda *a: None)
    log = pipeline.RunLog("t")
    failed = pipeline.ingest_confluence(kb, "SP", None, log, None, client=_FakeClient([_page("A"), _page("B")]))
    assert failed == ["A"] and done == ["B"]
    assert log.failed[0]["source"] == "confluence:A" and log.failed[0]["scope"] == "document"
    assert pipeline.exit_code(log, s) == 0                  # one page failing is not a failed run
    done.append("x")                                        # A works now
    log2 = pipeline.RunLog("t")
    failed2 = pipeline.ingest_confluence(kb, "SP", "2026-12-01 01:00", log2, None, retry=["A", "GONE"],
                                         client=_FakeClient([], {"A": _page("A")}))
    assert failed2 == [] and "A" in done                    # fetched by id although not "changed"
    log3 = pipeline.RunLog("t")                             # time window over: retries stay pending
    past = dt.datetime.now() - dt.timedelta(minutes=1)
    assert pipeline.ingest_confluence(kb, "SP", None, log3, past, retry=["A"],
                                      client=_FakeClient([], {"A": _page("A")})) == ["A"]


# ---------------------------------------------------------------- nightly exit codes
def _log(**kw):
    log = pipeline.RunLog("t")
    for k, v in kw.items():
        setattr(log, k, v)
    return log


def test_exit_code_table():
    s = config.load(overrides={"schedule": {"fail_on_document_errors": False}})
    doc = [{"source": "/x.pdf", "scope": "document", "error": "parse failed"}]
    assert pipeline.exit_code(_log(), s) == 0
    assert pipeline.exit_code(_log(stopped_early="time window ended"), s) == 0
    assert pipeline.exit_code(_log(failed=doc), s) == 0
    assert pipeline.exit_code(_log(failed=[{"source": "git push", "error": "rejected"}]), s) == 1
    assert pipeline.exit_code(_log(not_started="lock"), s) == 2
    assert pipeline.exit_code(_log(not_started="format"), s) == 3
    assert pipeline.exit_code(_log(fault="disk full"), s) == 4
    s2 = config.load(overrides={"schedule": {"fail_on_document_errors": True}})
    assert pipeline.exit_code(_log(failed=doc), s2) == 1


def test_fault_classification():
    from intelkb.index import IndexDamaged
    assert pipeline._fault(OSError(errno.ENOSPC, "No space left on device"))
    assert pipeline._fault(IndexDamaged("t", "x")) == "search index damaged"
    assert pipeline._fault(OSError(errno.ENOENT, "missing")) is None
    assert pipeline._fault(ValueError("bad reply")) is None


def test_nightly_not_started_codes(env, monkeypatch):  # noqa: F811
    from intelkb.locks import LockBusy
    from intelkb.migrations import FormatError
    s, kb, _ = env

    def busy(*a, **k):
        raise LockBusy("nightly runs since 01:00")
    monkeypatch.setattr(pipeline, "kb_write_lock", busy)
    assert pipeline.exit_code(pipeline.nightly(kb), s) == 2

    def newer(*a, **k):
        raise FormatError("data format 9 is newer than this program (3)")
    monkeypatch.setattr(pipeline, "kb_write_lock", newer)
    assert pipeline.exit_code(pipeline.nightly(kb), s) == 3

    def full(*a, **k):
        raise OSError(errno.ENOSPC, "No space left on device")
    monkeypatch.setattr(pipeline, "kb_write_lock", full)
    assert pipeline.exit_code(pipeline.nightly(kb), s) == 4


def test_cli_nightly_returns_the_highest_code(env, monkeypatch, capsys):  # noqa: F811
    from intelkb import cli
    s, kb, tmp = env
    st = str(tmp / "settings.toml")
    assert cli.main(["--settings", st, "nightly", "--ignore-window"]) == 0
    assert '"exit_code": 0' in capsys.readouterr().out
    monkeypatch.setattr(pipeline, "nightly", lambda k, *a: _log(failed=[{"source": "git push", "error": "rejected"}]))
    assert cli.main(["--settings", st, "nightly"]) == 1
    err = capsys.readouterr().err
    assert "exit 1" in err and "git push: rejected" in err


# ---------------------------------------------------------------- damaged index
def _truncate_index(kb):
    files = sorted((p for p in kb.s.kb_index(kb.name).rglob("*") if p.is_file() and p.suffix == ".lance"
                    and "/data/" in p.as_posix()), key=lambda p: -p.stat().st_size)
    assert files
    for f in files:
        with open(f, "r+b") as h:
            h.truncate(max(1, f.stat().st_size // 3))


def test_damaged_index_gives_one_clear_line(env, capsys):  # noqa: F811
    from intelkb import cli
    from intelkb.index import IndexDamaged
    s, kb, tmp = env
    st = str(tmp / "settings.toml")
    assert cli.main(["--settings", st, "nightly", "--ignore-window"]) == 0
    capsys.readouterr()
    _truncate_index(kb)
    code = cli.main(["--settings", st, "search", "Core Banking", "--no-external"])
    err = capsys.readouterr().err
    assert code == 4, err
    assert "search index damaged" in err and "intelkb index --kb t --rebuild" in err
    assert "Traceback" not in err
    with pytest.raises(IndexDamaged):
        kb.reload()
        kb.searcher().search("Core Banking", 5, include_external=False)
    assert cli.main(["--settings", st, "index", "--rebuild"]) == 0
    capsys.readouterr()
    assert cli.main(["--settings", st, "search", "Core Banking", "--no-external"]) == 0
    assert "Core Banking" in capsys.readouterr().out


def test_index_damage_detection_is_narrow():
    from intelkb.index import _is_damage
    assert _is_damage(OSError(errno.EIO, "LanceError(IO): failed to fill whole buffer"))
    assert not _is_damage(OSError(errno.ENOSPC, "No space left on device"))
    assert not _is_damage(ValueError("Cannot perform full text search unless an INVERTED index has been created"))
    assert not _is_damage(ValueError("syntax error in filter"))


def test_failed_ai_step_is_not_a_failed_run():
    """Stress finding: a quarantined grade_source reply gave exit 1. A model failure in an AI step is
    retried next run (scope llm); a crash in a step is still exit 1."""
    s = config.load(overrides={"schedule": {"fail_on_document_errors": False}})
    llm_fail = [{"source": "grade_source doc-1", "scope": "llm", "error": "LLMQuarantined: $.grades: missing"}]
    assert pipeline.exit_code(_log(failed=llm_fail), s) == 0
    log = _log()
    from intelkb.llm import LLMError, LLMQuarantined

    def bad_reply():
        raise LLMQuarantined("working: reply quarantined after one repair")

    def crash():
        raise ValueError("bug")
    assert pipeline._step(log, "working wiki", bad_reply) is None        # listed, the night goes on
    assert log.failed[-1]["scope"] == "llm" and pipeline.exit_code(log, s) == 0
    pipeline._step(log, "wiki", lambda: (_ for _ in ()).throw(LLMError("HTTP 503")))
    assert pipeline.exit_code(log, s) == 0
    pipeline._step(log, "proposals", crash)
    assert log.failed[-1]["scope"] == "run" and pipeline.exit_code(log, s) == 1
    with pytest.raises(OSError):                                          # a system fault still stops the run
        pipeline._step(log, "wiki", lambda: (_ for _ in ()).throw(OSError(errno.ENOSPC, "No space left")))

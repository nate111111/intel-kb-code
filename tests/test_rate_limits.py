"""LLM rate limits per endpoint: token bucket, shared limits across threads, HTTP 429, a second
endpoint for small jobs. Run: python -m pytest -q tests/test_rate_limits.py (no network)."""
from __future__ import annotations

import threading
import time

import pytest

from intelkb import config, llm as llm_mod, routing
from intelkb.llm import LLM, TokenBucket, limiter_for, retry_after_seconds


class FakeClock:
    def __init__(self):
        self.t = 100.0
        self.slept: list[float] = []

    def __call__(self):
        return self.t

    def sleep(self, s):
        self.slept.append(round(s, 6))
        self.t += s


def test_bucket_timing_with_fake_clock():
    clk = FakeClock()
    b = TokenBucket(15, clock=clk, sleep=clk.sleep)          # GLM: 15 calls per second
    for _ in range(15):                                      # a full bucket: the first 15 go at once
        assert b.acquire() == 0.0
    w = b.acquire()                                          # the 16th waits 1/15 s
    assert abs(w - 1 / 15) < 1e-9
    start = clk.t
    for _ in range(30):
        b.acquire()
    assert abs((clk.t - start) - 2.0) < 1e-6                 # 30 more calls take 2 s at 15/s
    clk.t += 10                                              # idle: refills up to capacity only
    for _ in range(15):
        assert b.acquire() == 0.0
    assert b.acquire() > 0


def test_bucket_pause_after_429_holds_everyone():
    clk = FakeClock()
    b = TokenBucket(100, clock=clk, sleep=clk.sleep)
    b.pause(3.0)
    w = b.acquire()
    assert w >= 3.0 and clk.t >= 103.0


def test_zero_rate_means_no_limit():
    b = TokenBucket(0)
    assert all(b.acquire() == 0.0 for _ in range(1000))


def test_shared_limit_across_threads_and_clients():
    key = f"http://shared-test/v1|K{time.time()}"
    a = limiter_for(key, 40, 2)
    b = limiter_for(key, 40, 2)                              # a second client of the same endpoint and key
    assert a is b
    stamps: list[float] = []
    inflight, peak = [0], [0]
    lock = threading.Lock()

    def work():
        for _ in range(5):
            with a:
                with lock:
                    stamps.append(time.monotonic())
                    inflight[0] += 1
                    peak[0] = max(peak[0], inflight[0])
                time.sleep(0.002)
                with lock:
                    inflight[0] -= 1
    ts = [threading.Thread(target=work) for _ in range(6)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert len(stamps) == 30
    assert peak[0] <= 2                                      # max_concurrent holds across threads
    # a stricter limit for the same key lowers it
    c = limiter_for(key, 10)
    assert c.bucket.rate == 10


def test_shared_rate_across_threads_is_enforced():
    key = f"http://rate-test/v1|K{time.time()}"
    lim = limiter_for(key, 50)
    lim.bucket.tokens = 0.0                                  # start empty: every call waits its turn
    lim.bucket.last = time.monotonic()
    t0 = time.monotonic()

    def work():
        for _ in range(5):
            with lim:
                pass
    ts = [threading.Thread(target=work) for _ in range(4)]
    [t.start() for t in ts]
    [t.join() for t in ts]
    assert time.monotonic() - t0 >= 20 / 50 * 0.9            # 20 calls at 50/s, shared by 4 threads


class _Resp:
    def __init__(self, code, headers=None, content='{"ok": 1}'):
        self.status_code, self.headers, self.text = code, headers or {}, ""
        self._content = content

    def json(self):
        return {"choices": [{"message": {"content": self._content}}]}

    def raise_for_status(self):
        if self.status_code >= 400:
            import httpx
            raise httpx.HTTPStatusError("x", request=None, response=None)


def _client(monkeypatch, **llm):
    s = config.load(overrides={"llm": {"provider": "openai_compatible", "base_url": f"http://t{time.time()}/v1",
                                       "model": "m", "max_calls_per_second": 0, **llm}})
    return LLM(s)


def test_429_waits_retry_after_and_does_not_use_attempts(monkeypatch):
    c = _client(monkeypatch)
    replies = [_Resp(429, {"Retry-After": "2"}), _Resp(429, {"Retry-After": "1"}), _Resp(429), _Resp(200)]
    slept: list[float] = []
    monkeypatch.setattr(llm_mod.httpx, "post", lambda *a, **k: replies.pop(0))
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: slept.append(s))
    assert c.chat("s", "u") == '{"ok": 1}'
    assert slept[:2] == [2.0, 1.0] and slept[2] == 4.0       # 3rd: no header -> backoff 2^(n-1)
    assert c.rate_limited == 3


def test_429_gives_up_after_retries(monkeypatch):
    c = _client(monkeypatch, rate_limit_retries=2, max_retry_after_s=5)
    monkeypatch.setattr(llm_mod.httpx, "post", lambda *a, **k: _Resp(429, {"Retry-After": "120"}))
    slept: list[float] = []
    monkeypatch.setattr(llm_mod.time, "sleep", lambda s: slept.append(s))
    with pytest.raises(llm_mod.LLMError):
        c.chat("s", "u")
    assert slept[:2] == [5.0, 5.0]                          # Retry-After capped by max_retry_after_s


def test_retry_after_parsing():
    assert retry_after_seconds("3", 1) == 3.0
    assert retry_after_seconds(None, 1.5) == 1.5
    assert retry_after_seconds("garbage", 2) == 2
    assert retry_after_seconds("Wed, 21 Oct 2015 07:28:00 GMT", 7) == 0.0      # in the past


def test_429_with_a_rate_limit_pauses_the_shared_bucket(monkeypatch):
    c = _client(monkeypatch, max_calls_per_second=15)
    clk = FakeClock()
    c.limiter.bucket = TokenBucket(15, clock=clk, sleep=clk.sleep)
    replies = [_Resp(429, {"Retry-After": "2"}), _Resp(200)]
    monkeypatch.setattr(llm_mod.httpx, "post", lambda *a, **k: replies.pop(0))
    assert c.chat("s", "u") == '{"ok": 1}'
    assert clk.t >= 102.0                                   # the bucket held the next request 2 s


def test_small_endpoint_has_its_own_key_and_limit_and_gets_cheap_jobs(monkeypatch):
    monkeypatch.setenv("INTELKB_SMALL_KEY", "dummy-for-test")
    jobs = {"default": ["api:main"], "query_translate": ["api:small", "api:main"],
            "card_question_check": ["api:small", "api:main"], "grade_source": ["api:small", "api:main"],
            "fact_decision": ["api:small", "api:main"], "review_sample": ["api:small", "api:main"],
            "name_decision": ["api:small", "api:main"]}
    s = config.load(overrides={"llm": {
        "provider": "openai_compatible", "base_url": "http://glm.test/v1", "model": "glm", "max_calls_per_second": 15,
        "endpoints": [{"name": "small", "base_url": "http://glm.test/v1", "model": "glm-small",
                       "api_key_env": "INTELKB_SMALL_KEY", "max_calls_per_second": 50, "max_concurrent": 8}],
        "jobs": jobs}})
    eps = routing.endpoints(s)
    assert eps["main"].max_calls_per_second == 15 and eps["small"].max_calls_per_second == 50
    small = routing.EndpointLLM(s, eps["small"])
    main = routing.EndpointLLM(s, eps["main"])
    assert small.key == "dummy-for-test"
    assert small.limiter is not main.limiter                 # same URL, other key: its own bucket
    assert small.limiter.bucket.rate == 50 and main.limiter.bucket.rate == 15
    assert small.limiter.concurrent == 8
    assert not routing.problems(s)

    class C:
        def __init__(self, n):
            self.n, self.calls, self.budget, self.quarantined = n, 0, None, []

        def json(self, task, system, user, schema=None):
            self.calls += 1
            return {"by": self.n}
    r = routing.Router(s, clients={"main": C("main"), "small": C("small")})
    assert r.json("translate", "s", "u") == {"by": "small"}          # query_translate (A5)
    assert r.json("card_questions", "s", "u") == {"by": "small"}     # card question check
    assert r.json("grade_source", "s", "u") == {"by": "small"}
    assert r.json("fact_decision", "s", "u") == {"by": "small"}      # D4
    assert r.json("facts", "s", "u") == {"by": "main"}
    # review samples 2..k go to the small endpoint, the first sample to the reviewer's chain
    from intelkb import review
    sc = review.sample_client(r)
    assert sc.json("review", "s", "u") == {"by": "small"}
    assert r.json("review", "s", "u") == {"by": "main"}
    # without review_sample set, samples follow the reviewer
    s.data["llm"]["jobs"].pop("review_sample")
    assert review.sample_client(r) is r
    # the small endpoint not defined: its jobs fall back to main
    s2 = config.load(overrides={"llm": {"provider": "openai_compatible", "base_url": "http://glm.test/v1",
                                        "model": "glm", "jobs": {"query_translate": ["api:small", "api:main"]}}})
    r2 = routing.Router(s2, clients={"main": C("main")})
    assert r2.json("translate", "s", "u") == {"by": "main"}


def test_lower_concurrency_applies_to_threads_already_inside():
    """A stricter max_concurrent for the same key is enforced on the one limiter in place: callers that
    entered under the old limit still count, so no more than the new limit run after they leave."""
    key = f"http://conc-test/v1|K{time.time()}"
    lim = limiter_for(key, 0, 4)
    inside, peak, lock = [0], [0], threading.Lock()
    gate = threading.Event()
    entered = threading.Barrier(5)

    def first():
        with lim:
            with lock:
                inside[0] += 1
            entered.wait()
            gate.wait(5)
            with lock:
                inside[0] -= 1
    olds = [threading.Thread(target=first) for _ in range(4)]
    [t.start() for t in olds]
    entered.wait(5)                                          # 4 inside under the old limit
    assert limiter_for(key, 0, 1) is lim and lim.concurrent == 1

    def later():
        with lim:
            with lock:
                inside[0] += 1
                peak[0] = max(peak[0], inside[0])
            time.sleep(0.005)
            with lock:
                inside[0] -= 1
    news = [threading.Thread(target=later) for _ in range(6)]
    [t.start() for t in news]
    time.sleep(0.05)
    assert peak[0] == 0                                      # nobody new got in while 4 were inside
    gate.set()
    [t.join(5) for t in olds + news]
    assert peak[0] == 1 and lim.active == 0                  # afterwards one at a time
    lim.set_rate(5)
    assert limiter_for(key, 20).bucket.rate == 5             # a looser rate does not raise it

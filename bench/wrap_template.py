"""Wrap ANY knowledge system as a command bench can call. Copy this file into the system's own folder,
fill in the two functions marked FILL IN, and run it with that system's own Python (its own venv).

  Answer one question (what bench does for every question):
      .venv\\Scripts\\python.exe wrap_template.py "Who owns the payments gateway?"
      (bench also sends {"question_id": ..., "question": ...} on stdin and sets BENCH_QUESTION)
  Prints ONE JSON object:
      {"answer": "...", "citations": [{"file": "reviews/a.docx", "quote": "exact words"}],
       "retrieved": [{"file": "reviews/a.docx", "score": 1.2}], "tokens": 123, "model": "qwen3-8b"}

  Measure ingest (build the system from the shared data folder) and print time + peak RAM for the card:
      .venv\\Scripts\\python.exe wrap_template.py --ingest D:\\bench-data

Only the standard library is needed here (psutil is used for RAM if the system's venv has it).
Never install a friend's system into intelkb's .venv: give each system its own folder and venv.
"""
from __future__ import annotations

import json
import os
import sys
import threading
import time


# ============================================================ FILL IN 1: build the system from the data folder
def ingest(data_folder: str) -> None:
    """Build/index the system from exactly the shared data folder (the one `bench corpus` hashed).
    Example: import subprocess; subprocess.run([sys.executable, "build_wiki.py", "--src", data_folder], check=True)"""
    raise NotImplementedError("fill in ingest() for this system")


# ============================================================ FILL IN 2: answer one question
def answer(question: str) -> dict:
    """Ask the system one question. Return at least {"answer": "..."}; add citations when the system has them.
    citations[].file: path relative to the data folder, or an absolute path, or just the file name.
    citations[].quote: the exact words from that file the answer relies on (optional but scored).
    Example for a Python system:
        from my_system import ask
        r = ask(question)
        return {"answer": r.text, "citations": [{"file": s.path, "quote": s.snippet} for s in r.sources]}"""
    raise NotImplementedError("fill in answer() for this system")


# ============================================================ plumbing (no need to change)
def _read_question() -> tuple[str, str | None]:
    if len(sys.argv) > 1 and not sys.argv[1].startswith("--"):
        return " ".join(sys.argv[1:]), os.environ.get("BENCH_QUESTION_ID")
    if os.environ.get("BENCH_QUESTION"):
        return os.environ["BENCH_QUESTION"], os.environ.get("BENCH_QUESTION_ID")
    data = sys.stdin.read()
    try:
        d = json.loads(data)
        return d["question"], d.get("question_id")
    except (ValueError, KeyError):
        return data.strip(), None


def _measure(fn, *args) -> dict:
    peak = {"rss": 0}
    stop = threading.Event()

    def watch():
        try:
            import psutil
        except ImportError:
            return
        me = psutil.Process()
        while not stop.is_set():
            try:
                rss = sum(p.memory_info().rss for p in [me, *me.children(recursive=True)])
                peak["rss"] = max(peak["rss"], rss)
            except psutil.Error:
                pass
            stop.wait(0.5)

    t = threading.Thread(target=watch, daemon=True)
    t.start()
    t0 = time.perf_counter()
    try:
        fn(*args)
    finally:
        stop.set()
        t.join(timeout=2)
    return {"time_min": round((time.perf_counter() - t0) / 60, 2),
            "peak_ram_mb": round(peak["rss"] / 2**20) if peak["rss"] else None}


def main() -> int:
    for s in (sys.stdout, sys.stderr):
        try:
            s.reconfigure(encoding="utf-8", errors="replace")
        except Exception:
            pass
    if len(sys.argv) > 2 and sys.argv[1] == "--ingest":
        res = _measure(ingest, sys.argv[2])
        print(json.dumps({"ingest": res}, indent=1))
        print("Copy these numbers into the system card's `ingest:` block.", file=sys.stderr)
        return 0
    q, qid = _read_question()
    t0 = time.perf_counter()
    try:
        out = answer(q)
    except Exception as e:
        print(json.dumps({"answer": "", "error": f"{type(e).__name__}: {e}"}, ensure_ascii=False))
        return 0  # bench records the error for this question and carries on
    out.setdefault("latency_s", round(time.perf_counter() - t0, 3))
    print(json.dumps(out, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())

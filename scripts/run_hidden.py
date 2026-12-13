"""Run an intelkb command without a console window, for Task Scheduler.

Started with pythonw.exe (no window). Output goes to logs\\<command>.log next to the repo root,
rotated at about 5 MB (3 old files kept). Rotation is safe when several processes write at once
(intelkb/logsetup.py: concurrent-log-handler, or one file per process if it is missing).
Usage:  pythonw.exe scripts\\run_hidden.py nightly --all
"""
from __future__ import annotations

import datetime as dt
import os
import sys
from pathlib import Path

# Under pythonw.exe there is no console: sys.stdout/stderr are None, also in the "spawn" child
# processes that import this file as __mp_main__. A warning, log line or traceback written there
# would raise AttributeError and kill the child, so give them a sink (the parent replaces it below).
if sys.stdout is None or sys.stderr is None:
    _sink = open(os.devnull, "w", encoding="utf-8")
    sys.stdout = sys.stdout or _sink
    sys.stderr = sys.stderr or _sink

# The guard matters: intelkb parses files in "spawn" child processes (isolate.py), which import
# this file again as __mp_main__; without it every child would start the whole command again.
if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    os.chdir(root)
    sys.path.insert(0, str(root))
    os.environ.setdefault("PYTHONUTF8", "1")
    os.environ.setdefault("HF_HUB_OFFLINE", "1")
    logs = root / "logs"
    logs.mkdir(exist_ok=True)
    name = (sys.argv[1] if len(sys.argv) > 1 else "intelkb").replace("/", "_").replace("\\", "_")

    from intelkb.logsetup import log_stream, setup_logging

    f = log_stream(logs / f"{name}.log")
    sys.stdout = sys.stderr = f
    setup_logging(logs)
    print(f"\n=== {dt.datetime.now().isoformat(timespec='seconds')} pid {os.getpid()} intelkb {' '.join(sys.argv[1:])}")
    sys.argv = ["intelkb", *sys.argv[1:]]
    code = 1
    try:
        from intelkb.cli import main
        code = main() or 0
    except SystemExit as e:
        code = e.code if isinstance(e.code, int) else 1
    except BaseException:
        import traceback
        traceback.print_exc()
    finally:
        print(f"=== exit {code}")
        f.flush()
    sys.exit(code)

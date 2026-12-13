"""Log files that several processes can share on Windows.

The scheduled tasks (nightly, poll) and the server run as separate processes. The standard
library's RotatingFileHandler renames the file when it rotates, which fails on Windows while
another process has it open, so logs stop or get lost. concurrent-log-handler (Apache-2.0) takes
a file lock around every write and rotation instead. If it is not installed, each process writes
its own file (<name>.<pid>.log) so nothing collides.

  stream = log_stream(root / "logs" / "nightly.log")    # file-like, for redirecting print()
  setup_logging(root / "logs")                           # Python logging -> logs/intelkb.log
"""
from __future__ import annotations

import logging
import os
from pathlib import Path

MAX_BYTES = 5 * 2**20
BACKUPS = 3


def _handler(path: Path, max_bytes: int = MAX_BYTES, backups: int = BACKUPS) -> logging.Handler:
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    try:
        from concurrent_log_handler import ConcurrentRotatingFileHandler

        return ConcurrentRotatingFileHandler(str(path), "a", maxBytes=max_bytes, backupCount=backups,
                                             encoding="utf-8")
    except Exception:                               # not installed: one file per process, no rotation clash
        own = path.with_name(f"{path.stem}.{os.getpid()}{path.suffix}")
        return logging.FileHandler(str(own), encoding="utf-8")


class _LineWriter:
    """A file-like object: every complete line goes through a (process-safe) log handler."""

    def __init__(self, handler: logging.Handler):
        self.h = handler
        self.h.setFormatter(logging.Formatter("%(message)s"))
        self.buf = ""
        self.encoding = "utf-8"

    def write(self, text) -> int:
        text = str(text)
        self.buf += text
        while "\n" in self.buf:
            line, self.buf = self.buf.split("\n", 1)
            self._emit(line)
        return len(text)

    def _emit(self, line: str) -> None:
        rec = logging.LogRecord("intelkb", logging.INFO, "", 0, line, None, None)
        try:
            self.h.handle(rec)
        except Exception:
            pass

    def flush(self) -> None:
        if self.buf:
            self._emit(self.buf)
            self.buf = ""
        try:
            self.h.flush()
        except Exception:
            pass

    def isatty(self) -> bool:
        return False

    def fileno(self):
        raise OSError("log stream has no file descriptor")

    def close(self) -> None:
        self.flush()
        self.h.close()


def log_stream(path: Path, max_bytes: int = MAX_BYTES, backups: int = BACKUPS) -> _LineWriter:
    return _LineWriter(_handler(path, max_bytes, backups))


def setup_logging(log_dir: Path, level: int = logging.INFO, name: str = "intelkb") -> logging.Logger:
    """Send the 'intelkb' loggers to <log_dir>/<name>.log (shared safely between processes)."""
    lg = logging.getLogger("intelkb")
    if not any(getattr(h, "_intelkb_file", False) for h in lg.handlers):
        h = _handler(Path(log_dir) / f"{name}.log")
        h.setFormatter(logging.Formatter("%(asctime)s %(process)d %(name)s %(levelname)s %(message)s"))
        h._intelkb_file = True                     # type: ignore[attr-defined]
        lg.addHandler(h)
    lg.setLevel(level)
    return lg

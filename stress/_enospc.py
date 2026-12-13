"""Run the intelkb CLI with "disk full" injected: the Nth Python file write under a folder raises
OSError(ENOSPC). Used by stress.faults.scenario_disk_full.

    STRESS_ENOSPC_AFTER=N STRESS_ENOSPC_PREFIX=/path python -m stress._enospc --settings s.toml nightly ...

Only writes made by this Python process are affected (Git and LanceDB write through their own code).
"""
from __future__ import annotations

import builtins
import errno
import io
import os
import sys

_AFTER = int(os.environ.get("STRESS_ENOSPC_AFTER", "0") or 0)
_PREFIX = os.path.realpath(os.environ.get("STRESS_ENOSPC_PREFIX", "") or "/nonexistent")
_count = [0]
_real_open = builtins.open


def _is_write(mode) -> bool:
    m = mode if isinstance(mode, str) else "r"
    return any(c in m for c in "wax+")


def _guarded_open(file, mode="r", *a, **k):
    if _AFTER and _is_write(mode) and isinstance(file, (str, bytes, os.PathLike)):
        try:
            path = os.path.realpath(os.fsdecode(file))
        except Exception:
            path = ""
        if path.startswith(_PREFIX):
            _count[0] += 1
            if _count[0] >= _AFTER:
                raise OSError(errno.ENOSPC, "No space left on device (stress test)", path)
    return _real_open(file, mode, *a, **k)


builtins.open = _guarded_open
io.open = _guarded_open


def main() -> int:
    from intelkb.cli import main as cli_main
    sys.argv = ["intelkb", *sys.argv[1:]]
    return cli_main() or 0


if __name__ == "__main__":
    sys.exit(main())

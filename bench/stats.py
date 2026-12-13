"""Statistics for bench: the module intelkb uses (intelkb/stats.py), re-exported so bench code can
`from . import stats`. Standard library only. If bench is copied somewhere without the intelkb package,
the file is loaded from ../intelkb/stats.py next to this folder."""
try:
    from intelkb.stats import *  # noqa: F401,F403
    from intelkb.stats import _z  # noqa: F401
except ImportError:  # pragma: no cover - bench used outside the intelkb install
    import importlib.util as _iu
    from pathlib import Path as _P
    _spec = _iu.spec_from_file_location("_intelkb_stats", _P(__file__).resolve().parent.parent / "intelkb" / "stats.py")
    _mod = _iu.module_from_spec(_spec)
    _spec.loader.exec_module(_mod)
    globals().update({k: v for k, v in vars(_mod).items() if not k.startswith("__")})

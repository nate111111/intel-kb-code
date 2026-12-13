"""PowerShell resolves functions before programs, case-insensitively: a function named like a native
command it calls (function Git { & git ... }) calls itself until "call depth overflow" (seen in
bundle_to_git.ps1 on Windows). Guard every script against that."""
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
NATIVE = ["git", "python", "py", "pip", "powershell", "robocopy", "where", "tar", "curl"]


def test_no_function_shadows_a_native_command_it_calls():
    bad = []
    for p in (ROOT / "scripts").rglob("*.ps1"):
        s = p.read_text(encoding="utf-8", errors="replace")
        for name in NATIVE:
            if re.search(rf"^\s*function\s+{name}\b", s, re.I | re.M) and \
                    re.search(rf"&\s*{name}(\.exe)?\s", s, re.I):
                bad.append(f"{p.relative_to(ROOT)}: function {name} shadows the '{name}' program")
    assert not bad, bad

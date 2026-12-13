"""Static checks for the Windows PowerShell 5.1 scripts in scripts/ (no pwsh needed).

Catches the pitfalls that broke or could break the scripts on a stock Windows 10/11 PC:
  - non-ASCII characters (5.1 reads a .ps1 without a BOM as the ANSI code page)
  - Join-Path with three or more positional paths (only PowerShell 6+ accepts -AdditionalChildPath)
  - Invoke-WebRequest without -UseBasicParsing (5.1 needs Internet Explorer's engine otherwise)
  - Out-File without -Encoding (5.1 writes UTF-16)
  - Set-Content / Add-Content -Encoding utf8 (5.1 adds a BOM; Python's json and many tools reject it)
  - "$x -eq $null" (compares element-wise on arrays; put $null on the left)
  - assigning to automatic variables ($args, $input, $error, $matches, $_ ...)
  - ConvertTo-Json without -Depth (5.1 silently cuts nested objects at depth 2)
  - unbalanced braces, parentheses and here-strings
A line ending in "# ps-lint: ok" is exempt.
"""
from __future__ import annotations

import re
from pathlib import Path

import pytest

SCRIPTS = sorted((Path(__file__).resolve().parents[1] / "scripts").glob("*.ps1"))
TOKEN = re.compile(r'"(?:[^"`]|`.)*"|\'[^\']*\'|\$\([^)]*\)|[(){}]|[^\s(){}|;]+')
AUTOMATIC = ("args", "input", "error", "matches", "_", "PSItem", "this", "host", "home", "pid", "true", "false", "null")


def code_lines(text: str):
    """(line number, code) pairs without comments, block comments or here-string bodies."""
    out, in_block, in_here = [], False, None
    for i, line in enumerate(text.splitlines(), 1):
        s = line
        if in_here:
            if s.startswith(in_here):
                in_here = None
            continue
        if in_block:
            if "#>" in s:
                in_block = False
                s = s.split("#>", 1)[1]
            else:
                continue
        if "<#" in s:
            pre, post = s.split("<#", 1)
            if "#>" not in post:
                in_block = True
            s = pre + (post.split("#>", 1)[1] if "#>" in post else "")
        m = re.search(r"@(['\"])\s*$", s)
        if m:
            in_here = m.group(1) + "@"
        out.append((i, re.sub(r"(^|\s)#.*$", "", s) if "ps-lint: ok" not in line else ""))
    return out


def problems(path: Path) -> list[str]:
    raw = path.read_bytes()
    text = raw.decode("utf-8", errors="replace")
    errs = []
    for i, ch in ((n, c) for n, line in enumerate(text.splitlines(), 1) for c in line):
        if ord(ch) > 127:
            errs.append(f"{path.name}:{i}: non-ASCII character {ch!r}")
            break
    for n, line in code_lines(text):
        if not line.strip():
            continue
        m = re.search(r"\bJoin-Path\b(.*)", line, re.I)
        if m:
            positional, skip_next, depth = 0, False, 0
            for tok in TOKEN.findall(m.group(1)):
                if tok == "(":
                    depth += 1
                    continue
                if tok in ("{", "}"):
                    break
                if tok == ")":
                    if depth == 0:
                        break
                    depth -= 1
                    continue
                if depth:
                    continue
                if skip_next:
                    skip_next = False
                    continue
                if tok.startswith("-"):
                    skip_next = tok.lower() in ("-path", "-childpath", "-additionalchildpath")
                    continue
                positional += 1
            if positional >= 3:
                errs.append(f"{path.name}:{n}: Join-Path with {positional} paths (PS 5.1 takes two)")
        if re.search(r"\bInvoke-WebRequest\b", line, re.I) and not re.search(r"-UseBasicParsing", line, re.I):
            errs.append(f"{path.name}:{n}: Invoke-WebRequest without -UseBasicParsing")
        if re.search(r"\bOut-File\b", line, re.I) and not re.search(r"-Encoding", line, re.I):
            errs.append(f"{path.name}:{n}: Out-File without -Encoding (UTF-16 in PS 5.1)")
        if re.search(r"\b(Set|Add)-Content\b.*-Encoding\s+utf8\b", line, re.I):
            errs.append(f"{path.name}:{n}: -Encoding utf8 writes a BOM in PS 5.1 (use [IO.File]::WriteAllLines with UTF8Encoding($false), or ascii)")
        if re.search(r"-(eq|ne)\s+\$null\b", line, re.I):
            errs.append(f"{path.name}:{n}: put $null on the left of -eq/-ne")
        m = re.search(r"(?<![\w.])\$(\w+)\s*=(?!=)", line)
        if m and m.group(1).lower() in {a.lower() for a in AUTOMATIC}:
            errs.append(f"{path.name}:{n}: assigns the automatic variable ${m.group(1)}")
        if re.search(r"\bConvertTo-Json\b", line, re.I) and not re.search(r"-Depth", line, re.I):
            errs.append(f"{path.name}:{n}: ConvertTo-Json without -Depth")
    # Balance of brackets outside strings, comments and here-strings.
    stripped = "\n".join(re.sub(r'"(?:[^"`]|`.)*"|\'[^\']*\'', "", line) for _, line in code_lines(text))
    for o, c in ("{}", "()", "[]"):
        if stripped.count(o) != stripped.count(c):
            errs.append(f"{path.name}: unbalanced {o}{c}: {stripped.count(o)} vs {stripped.count(c)}")
    opens = len(re.findall(r"@['\"]\s*$", text, re.M))
    closes = len(re.findall(r"^['\"]@", text, re.M))
    if opens != closes:
        errs.append(f"{path.name}: {opens} here-strings opened, {closes} closed")
    return errs


@pytest.mark.parametrize("path", SCRIPTS, ids=lambda p: p.name)
def test_ps_script_has_no_known_pitfalls(path):
    assert not problems(path), "\n".join(problems(path))


def test_lint_catches_pitfalls(tmp_path):
    bad = tmp_path / "bad.ps1"
    bad.write_text(
        '$p = Join-Path $a "b" "c"\n'
        'Invoke-WebRequest -Uri $u -OutFile $f\n'
        '"x" | Out-File log.txt\n'
        '$t | Set-Content -Encoding utf8 x.json\n'
        'if ($x -eq $null) { }\n'
        '$args = 1\n'
        '$o | ConvertTo-Json\n'
        'Join-Path $root "offline"   # fine\n'
        '$s = @"\n{ unbalanced inside a here-string is fine\n"@\n', encoding="ascii")
    found = problems(bad)
    for needle in ("Join-Path with 3", "UseBasicParsing", "Out-File", "BOM", "$null on the left",
                   "automatic variable $args", "-Depth"):
        assert any(needle in f for f in found), (needle, found)
    assert not any(":8:" in f for f in found)
    assert not any("unbalanced" in f or "here-strings" in f for f in found)
    open_brace = tmp_path / "open.ps1"
    open_brace.write_text('if ($x) {\n  "y"\n', encoding="ascii")
    assert any("unbalanced {}" in f for f in problems(open_brace))

<#
Safety gate for code changes. Run it before every merge; never merge on FAIL (docs/CI_INSIDE.md).
Offline: uses the installed venv, fake LLM, no network.

Usage (from the repo root):
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\check_change.ps1 [-Quick | -Full] [-E2E]
             [-SaveBaseline -Reason "why"] [-Python C:\intel-kb\.venv\Scripts\python.exe] [-Settings path] [-Out folder]

  (none)        standard check: pytest, PowerShell lint, settings/docs audit, quick stress, eval gate
  -Quick        pytest and quick stress only (fast feedback; not enough for a merge)
  -Full         standard plus the end-to-end self-test (fake phase)
  -E2E          add the end-to-end self-test to a standard check
  -SaveBaseline record this run's eval as the new eval baseline; needs -Reason; only on purpose, logged
                in eval\baseline-log.md; refused when another check fails
  -Python       python.exe of the venv. Default: $env:INTELKB_PYTHON, else .venv\Scripts\python.exe here
  -Settings     settings.toml with [check] and the KB for the eval. Default: $env:INTELKB_CHECK_SETTINGS,
                $env:INTELKB_SETTINGS, else config\settings.toml here

Output: check-results\<yyyyMMdd-HHmmss>\summary.md (PASS/FAIL table), summary.json, junit.xml, one log
per step. Exit code 0 = pass, 1 = fail.
#>
param([switch]$Quick, [switch]$Full, [switch]$E2E, [switch]$SaveBaseline, [string]$Reason = "",
      [string]$Python = "", [string]$Settings = "", [string]$Out = "", [int]$StressN = 0)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$env:PYTHONUTF8 = "1"

if ($Quick -and $Full) { Write-Host "Use -Quick or -Full, not both." -ForegroundColor Red; exit 1 }

if (-not $Python) {
  if ($env:INTELKB_PYTHON) { $Python = $env:INTELKB_PYTHON }
  else { $Python = Join-Path $root ".venv\Scripts\python.exe" }
}
if (-not (Test-Path $Python)) {
  Write-Host "Python not found: $Python" -ForegroundColor Red
  Write-Host "Pass -Python <venv>\Scripts\python.exe or set INTELKB_PYTHON (the venv installed from the bundle)."
  exit 1
}

$argList = @((Join-Path $root "scripts\check_change.py"), "--python", $Python)
if ($Quick) { $argList += @("--mode", "quick") }
elseif ($Full) { $argList += @("--mode", "full") }
else { $argList += @("--mode", "standard") }
if ($E2E) { $argList += "--e2e" }
if ($SaveBaseline) {
  if (-not $Reason) { Write-Host "-SaveBaseline needs -Reason ""why"" (it is logged)." -ForegroundColor Red; exit 1 }
  $argList += @("--save-baseline", "--reason", $Reason)
}
if ($Settings) { $argList += @("--settings", $Settings) }
if ($Out) { $argList += @("--out", $Out) }
if ($StressN -gt 0) { $argList += @("--stress-n", "$StressN") }

& $Python @argList
$code = $LASTEXITCODE
if ($null -eq $code) { $code = 1 }
if ($code -ne 0) { Write-Host "CHECK FAILED (exit code $code). Do not merge; see summary.md." -ForegroundColor Red }
else { Write-Host "CHECK PASSED." -ForegroundColor Green }
exit $code

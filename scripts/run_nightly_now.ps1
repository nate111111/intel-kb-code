# Run the nightly cycle immediately (ignores the time window). Useful for the pilot.
# Extra arguments are passed on, e.g.:  scripts\run_nightly_now.ps1 --kb mykb --budget 50
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root ".venv\Scripts\intelkb.exe"
if (-not (Test-Path $exe)) { Write-Error "$exe not found. Run scripts\install.ps1 first."; exit 1 }
$env:PYTHONUTF8 = "1"
Set-Location $root
$kbArgs = if ($args -contains "--kb") { @() } else { @("--all") }
& $exe nightly @kbArgs --ignore-window @args
exit $LASTEXITCODE

<#
Restore drill: proves a backup can actually be restored. For each KB it makes a fresh backup
(index, originals, queues), restores it into a scratch folder under %TEMP%, then checks:
every file against the manifest, originals against their hashes, every source's original present,
the search index opens, and the KB answers a search from the restored data. The scratch folder
is removed afterwards (use -Keep to look at it). Nothing in data\ is changed. Run monthly.
Usage:  powershell -ExecutionPolicy Bypass -File scripts\restore_test.ps1 [-Keep]
#>
param([switch]$Keep)
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root ".venv\Scripts\intelkb.exe"
if (-not (Test-Path $exe)) { Write-Error "$exe not found. Run scripts\install.ps1 first."; exit 1 }
$env:PYTHONUTF8 = "1"
Set-Location $root
$extra = @()
if ($Keep) { $extra += "--keep" }
& $exe restore-test --all @extra
$code = $LASTEXITCODE
if ($code -eq 0) { Write-Host "Restore drill PASSED." } else { Write-Host "Restore drill FAILED (see the FAIL lines above)." }
exit $code

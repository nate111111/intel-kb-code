<#
Backs up each KB's local state. The KB repos themselves are backed up by your Git server
(a KB with no git_remote is local-only: its repo is included in the zip automatically).
  - intelkb backup: one zip per KB in backups\ with index, queues, gaps/usage logs and a
    checksum manifest (originals left out here, see below)
  - originals (data\<kb>\originals, NOT rebuildable): copied to backups\originals-<kb>\ with
    robocopy. They are named by their hash and never change, so only new files are copied.
Stop the server first if a file is reported busy:  scripts\stop.ps1, then scripts\start.ps1.
Test that a backup restores:  scripts\restore_test.ps1
Usage:  powershell -ExecutionPolicy Bypass -File scripts\backup.ps1
#>
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$exe = Join-Path $root ".venv\Scripts\intelkb.exe"
if (-not (Test-Path $exe)) { Write-Error "$exe not found. Run scripts\install.ps1 first."; exit 1 }
$env:PYTHONUTF8 = "1"
Set-Location $root
$data = Join-Path $root "data"
if (-not (Test-Path $data)) { Write-Host "No data\ folder yet; nothing to back up."; exit 0 }
$dest = Join-Path $root "backups"
New-Item -ItemType Directory -Force -Path $dest | Out-Null

& $exe backup --all --no-originals --dest $dest
if ($LASTEXITCODE -ne 0) { throw "intelkb backup failed (exit $LASTEXITCODE)" }

foreach ($kb in Get-ChildItem $data -Directory) {
  $orig = Join-Path $kb.FullName "originals"
  if (Test-Path $orig) {
    $odest = Join-Path $dest ("originals-{0}" -f $kb.Name)
    & robocopy $orig $odest /E /XO /XF *.part /NFL /NDL /NJH /NJS /NP | Out-Null
    if ($LASTEXITCODE -ge 8) { throw "robocopy failed for $orig (exit $LASTEXITCODE)" }
    $global:LASTEXITCODE = 0
    Write-Host "Copied new originals to $odest"
  }
}
Write-Host "Backup done: $dest"

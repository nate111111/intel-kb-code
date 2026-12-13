<#
Route A, inside: turn a clone of the bundle repo back into C:\intel-kb-offline (code + offline\),
ready for scripts\install.ps1. Uses only built-in Windows tools (no Python, no Git needed to run).
scripts\bundle_to_git.ps1 copies this script into the bundle repo's root.

  powershell -ExecutionPolicy Bypass -File C:\kb-bundle\bundle_from_git.ps1 [-Target C:\intel-kb-offline] [-BundleDir C:\kb-bundle] [-VerifyOnly]

  1. checks every part against bundle-manifest.json (size and SHA-256); stops on any mismatch
  2. rejoins the parts and checks every rejoined file's SHA-256; stops on any mismatch
  3. unpacks code.zip into -Target (existing files of the same name are overwritten; data\, .venv,
     config\settings.toml and logs\ are not in code.zip and stay as they are)
  4. places offline\ under -Target. An existing offline\ is renamed to offline.old-<time>, never
     deleted: delete it yourself once the new install works.
  -VerifyOnly  only step 1
#>
param([string]$Target = "C:\intel-kb-offline", [string]$BundleDir = "", [switch]$VerifyOnly)
$ErrorActionPreference = "Stop"
if (-not $BundleDir) { $BundleDir = $PSScriptRoot }
$BundleDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($BundleDir).TrimEnd("\")
$Target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Target).TrimEnd("\")
$script:t0 = Get-Date
trap {
  Write-Host "`nBUNDLE UNPACK FAILED: $($_.Exception.Message)" -ForegroundColor Red
  exit 1
}
function Sha([string]$p) { return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function InBundle([string]$rel) { return (Join-Path $BundleDir ($rel.Replace("/", "\"))) }

$manPath = Join-Path $BundleDir "bundle-manifest.json"
if (-not (Test-Path $manPath)) {
  throw "$manPath not found. Run this script from the root of a clone of the bundle repo, or pass -BundleDir <clone>."
}
$man = Get-Content $manPath -Raw | ConvertFrom-Json
$files = @($man.files)
$total = [long]0; $nParts = 0
foreach ($e in $files) { $total += [long]$e.size; $nParts += @($e.parts).Count }
Write-Host ("Bundle: code commit {0}, built {1}; {2} files in {3} parts, {4:N2} GB" -f $man.code_commit, $man.build_date, $files.Count, $nParts, ($total / 1GB))

# 1. Every part: present, right size, right SHA-256.
Write-Host "`n[1/4] Checking every part (SHA-256; a few minutes for 3 GB) ..."
$bad = New-Object System.Collections.ArrayList
$i = 0
foreach ($e in $files) {
  foreach ($p in @($e.parts)) {
    $i++
    if ($i % 100 -eq 0) { Write-Host "  $i / $nParts ..." }
    $f = InBundle $p.name
    if (-not (Test-Path -LiteralPath $f)) { [void]$bad.Add("missing part: $($p.name)"); continue }
    $len = (Get-Item -LiteralPath $f).Length
    if ($len -ne [long]$p.size) { [void]$bad.Add("wrong size: $($p.name) is $len bytes, expected $($p.size)"); continue }
    if ((Sha $f) -ne $p.sha256) { [void]$bad.Add("SHA-256 mismatch: $($p.name)") }
  }
}
if ($bad.Count -gt 0) {
  $bad | Select-Object -First 30 | ForEach-Object { Write-Host "  $_" -ForegroundColor Red }
  if ($bad.Count -gt 30) { Write-Host "  ... and $($bad.Count - 30) more" -ForegroundColor Red }
  throw ("$($bad.Count) parts failed the check; nothing was unpacked. Run 'git pull' in the bundle clone (or clone it again " +
         "with -c core.autocrlf=false). If it persists, the transfer changed the files: tell Nate which parts.")
}
Write-Host "  all $nParts parts OK"
if ($VerifyOnly) { Write-Host "`n-VerifyOnly: nothing unpacked."; exit 0 }

# Free space: rejoined files (staging) on the target drive; the move into place is a rename.
New-Item -ItemType Directory -Force -Path $Target | Out-Null
$drv = (Get-Item $Target).PSDrive
if ($drv -and $null -ne $drv.Free) {
  $needGB = [math]::Ceiling($total / 1GB + 1)
  $freeGB = [math]::Round($drv.Free / 1GB, 1)
  if ($drv.Free -lt ($total + 1GB)) { throw "Only $freeGB GB free on $($drv.Name):, need about $needGB GB." }
}

# 2. Rejoin into a staging folder inside the target; check each file.
Write-Host "`n[2/4] Rejoining and checking every file ..."
$stage = Join-Path $Target ".bundle-new"
if (Test-Path $stage) { Remove-Item -LiteralPath $stage -Recurse -Force }   # our own staging folder from an interrupted run
$i = 0
foreach ($e in $files) {
  $i++
  if ($i % 100 -eq 0) { Write-Host "  $i / $($files.Count) ..." }
  $dest = Join-Path $stage ($e.path.Replace("/", "\"))
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
  $out = [IO.File]::Create($dest)
  try {
    foreach ($p in @($e.parts)) {
      $in = [IO.File]::OpenRead((InBundle $p.name))
      try { $in.CopyTo($out) } finally { $in.Dispose() }
    }
  } finally { $out.Dispose() }
  if ((Sha $dest) -ne $e.sha256) { throw "Rejoined file differs from the manifest: $($e.path). Nothing was unpacked; clone the bundle again." }
}
Write-Host "  all $($files.Count) files OK"

# 3. Code.
Write-Host "`n[3/4] Unpacking the code (code.zip) into $Target ..."
$codeZip = Join-Path $stage "code.zip"
if (-not (Test-Path $codeZip)) { throw "code.zip is not in the bundle." }
Expand-Archive -LiteralPath $codeZip -DestinationPath $Target -Force
if (-not (Test-Path (Join-Path $Target "scripts\install.ps1"))) { throw "code.zip unpacked but scripts\install.ps1 is missing." }

# 4. offline\
Write-Host "`n[4/4] Placing offline\ ..."
$newOff = Join-Path $stage "offline"
$offDir = Join-Path $Target "offline"
if (Test-Path $newOff) {
  if (Test-Path $offDir) {
    $oldName = "offline.old-" + (Get-Date -Format "yyyyMMdd-HHmmss")
    Rename-Item -LiteralPath $offDir -NewName $oldName
    Write-Host "  the previous offline\ is now $oldName (delete it once the new install works)"
  }
  Move-Item -LiteralPath $newOff -Destination $offDir
  Copy-Item -LiteralPath $manPath -Destination (Join-Path $offDir "bundle-manifest.json") -Force
}
Remove-Item -LiteralPath $codeZip -Force
Remove-Item -LiteralPath $stage -Recurse -Force

Write-Host ("`nDone in {0:mm\:ss}. Next:" -f ((Get-Date) - $script:t0)) -ForegroundColor Green
Write-Host "  cd $Target"
Write-Host "  powershell -ExecutionPolicy Bypass -File scripts\install.ps1"
exit 0

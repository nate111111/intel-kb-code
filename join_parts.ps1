<#
Joins one piece of the intel-kb offline bundle into the install folder.
Run from the root of the clone of that piece (intel-kb-wheels, intel-kb-models, intel-kb-tools, or intel-kb-code):

  powershell -ExecutionPolicy Bypass -File C:\kb-wheels\join_parts.ps1 [-Target C:\intel-kb-offline] [-PieceDir C:\kb-wheels] [-VerifyOnly]

What it does:
  1. checks every part of this piece (present, right size, right SHA-256) against piece-manifest.json
  2. rejoins split files (.part001, .part002 ...) into -Target, keeping the same folder layout
  3. checks every rejoined file's SHA-256 against the manifest; stops on any mismatch
Files already in place with the right SHA-256 are skipped, so it is safe to run again.
If -PieceDir is the same folder as -Target (the intel-kb-code clone used as the install folder),
nothing is copied: the files are only checked in place.
Nothing is renamed, hidden or changed. Windows PowerShell 5.1, built-in tools only.
#>
param([string]$Target = "C:\intel-kb-offline", [string]$PieceDir = "", [switch]$VerifyOnly)
$ErrorActionPreference = "Stop"
if (-not $PieceDir) { $PieceDir = $PSScriptRoot }
$PieceDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($PieceDir).TrimEnd("\")
$Target = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($Target).TrimEnd("\")
trap {
  Write-Host ("`nJOIN FAILED: " + $_.Exception.Message) -ForegroundColor Red
  exit 1
}
function Sha([string]$p) { return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Rel([string]$base, [string]$rel) { return (Join-Path $base ($rel.Replace("/", "\"))) }

$manPath = Join-Path $PieceDir "piece-manifest.json"
if (-not (Test-Path -LiteralPath $manPath)) {
  throw ($manPath + " not found. Run this script from the root of a clone of one piece, or pass -PieceDir <clone>.")
}
$man = Get-Content -LiteralPath $manPath -Raw | ConvertFrom-Json
$files = @($man.files)
$inPlace = ($PieceDir -ieq $Target)
$total = [long]0; $nParts = 0
foreach ($e in $files) { $total += [long]$e.size; $nParts += @($e.parts).Count }
Write-Host ("Piece '{0}': code commit {1}; {2} files in {3} parts, {4:N2} GB" -f $man.piece, $man.code_commit, $files.Count, $nParts, ($total / 1GB))

Write-Host "`n[1/3] Checking every part (SHA-256) ..."
$bad = New-Object System.Collections.ArrayList
$i = 0
foreach ($e in $files) {
  foreach ($p in @($e.parts)) {
    $i++
    if ($i % 200 -eq 0) { Write-Host ("  " + $i + " / " + $nParts + " ...") }
    $f = Rel $PieceDir $p.name
    if (-not (Test-Path -LiteralPath $f)) { [void]$bad.Add("missing part: " + $p.name); continue }
    $len = (Get-Item -LiteralPath $f).Length
    if ($len -ne [long]$p.size) { [void]$bad.Add("wrong size: " + $p.name + " is " + $len + " bytes, expected " + $p.size); continue }
    if ((Sha $f) -ne $p.sha256) { [void]$bad.Add("SHA-256 mismatch: " + $p.name) }
  }
}
if ($bad.Count -gt 0) {
  $bad | Select-Object -First 30 | ForEach-Object { Write-Host ("  " + $_) -ForegroundColor Red }
  if ($bad.Count -gt 30) { Write-Host ("  ... and " + ($bad.Count - 30) + " more") -ForegroundColor Red }
  throw ([string]$bad.Count + " parts failed the check; nothing was joined. Run 'git pull' in this clone (or clone it again with -c core.autocrlf=false). If it persists, the transfer changed the files: tell Nate which parts.")
}
Write-Host ("  all " + $nParts + " parts OK")
if ($inPlace) { Write-Host "`nThis clone is the install folder: files checked in place, nothing to join."; exit 0 }
if ($VerifyOnly) { Write-Host "`n-VerifyOnly: nothing joined."; exit 0 }

New-Item -ItemType Directory -Force -Path $Target | Out-Null
$drv = (Get-Item -LiteralPath $Target).PSDrive
if ($drv -and $null -ne $drv.Free) {
  if ($drv.Free -lt ($total + 1GB)) { throw ("Only " + [math]::Round($drv.Free / 1GB, 1) + " GB free on " + $drv.Name + ":, need about " + [math]::Ceiling($total / 1GB + 1) + " GB.") }
}

Write-Host ("`n[2/3] Joining into " + $Target + " and checking every file ...")
$i = 0; $skipped = 0
foreach ($e in $files) {
  $i++
  if ($i % 200 -eq 0) { Write-Host ("  " + $i + " / " + $files.Count + " ...") }
  $dest = Rel $Target $e.path
  if ((Test-Path -LiteralPath $dest) -and ((Get-Item -LiteralPath $dest).Length -eq [long]$e.size) -and ((Sha $dest) -eq $e.sha256)) { $skipped++; continue }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $dest) | Out-Null
  $tmp = $dest + ".joining"
  $out = [IO.File]::Create($tmp)
  try {
    foreach ($p in @($e.parts)) {
      $in = [IO.File]::OpenRead((Rel $PieceDir $p.name))
      try { $in.CopyTo($out) } finally { $in.Dispose() }
    }
  } finally { $out.Dispose() }
  if ((Sha $tmp) -ne $e.sha256) { Remove-Item -LiteralPath $tmp -Force; throw ("Joined file differs from the manifest: " + $e.path + ". Clone this piece again.") }
  if (Test-Path -LiteralPath $dest) { Remove-Item -LiteralPath $dest -Force }
  Move-Item -LiteralPath $tmp -Destination $dest
}

Write-Host "`n[3/3] Done."
Write-Host ("  " + ($files.Count - $skipped) + " files joined, " + $skipped + " already in place and correct.")
Write-Host "  Run the other pieces too (any order), then: cd $Target ; powershell -ExecutionPolicy Bypass -File scripts\install.ps1"
exit 0

<#
Side-by-side releases with one-step rollback (research I2). Optional: the plain install
(scripts\install.ps1 in one folder) stays the default. Ask Nate before Prune (it deletes folders).

Layout under -Base (e.g. C:\intelkb):
  releases\<version>\     one folder per bundle: code, offline\, its own .venv
  shared\                 config, data, logs, backups, inbox, eval-results: kept across releases
                          (each release links to them with junctions)
  current                 junction to the release in use; tasks and the service run from here
  releases\state.json     current, previous, snapshots

Usage:  powershell -ExecutionPolicy Bypass -File scripts\release.ps1 -Action <A> -Base C:\intelkb [...]
  -Action Init      -From <existing install folder>   copy (not move) its config, data, logs, backups into shared\
  -Action Install   -Source <unpacked bundle folder>  verify (checksums, signature), install into releases\<version>,
                    doctor, stop the server, snapshot shared\data, switch current, start the server
       -RequireSignature  refuse an unsigned bundle (also automatic when shared\config\bundle-signing.pub exists)
       -NoSnapshot        skip the data snapshot (faster; rollback then keeps today's data)
       -Force             switch even if doctor reports FAIL
  -Action Rollback  switch current back to the previous release and restore the snapshot taken at the switch
       -KeepData          switch the code back but keep the current data
  -Action List      releases, current, previous, snapshots
  -Action Prune     delete releases and snapshots beyond the newest -Keep (default 2) plus current and previous
  -Yes              do not ask before Rollback's data restore or Prune's deletions
After the first Install: re-register tasks from <Base>\current\scripts\register_tasks.ps1 (and the service
from <Base>\current\scripts\service.ps1) so they point at the junction and survive switches.
Data format: a newer release may need `intelkb migrate` (a merge request, never automatic); doctor says so.
#>
param([ValidateSet("Init", "Install", "Rollback", "List", "Prune")][string]$Action = "List",
      [string]$Base = "", [string]$Source = "", [string]$From = "", [int]$Keep = 2,
      [switch]$RequireSignature, [switch]$NoSnapshot, [switch]$KeepData, [switch]$Force, [switch]$Yes)
$ErrorActionPreference = "Stop"
if (-not $Base) { throw "Give -Base, the folder that holds releases\, shared\ and current (e.g. C:\intelkb)." }
$rel = Join-Path $Base "releases"
$shared = Join-Path $Base "shared"
$current = Join-Path $Base "current"
$stateFile = Join-Path $rel "state.json"
$sharedDirs = @("config", "data", "logs", "backups", "inbox")
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)

function Invoke-Native([string]$what, [scriptblock]$cmd, [int]$okBelow = 1) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; & $cmd 2>&1 | ForEach-Object { "$_" } | Out-Host }
  finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ge $okBelow) { throw "$what failed (exit code $LASTEXITCODE)." }
}
# robocopy: exit codes 0-7 are success (8 and above are failures)
function Copy-Tree([string]$from, [string]$to, [string[]]$excludeDirs = @(), [switch]$Mirror) {
  New-Item -ItemType Directory -Force -Path $to | Out-Null
  $opts = @("/E", "/R:2", "/W:2", "/NFL", "/NDL", "/NP", "/XJ")
  if ($Mirror) { $opts = @("/MIR", "/R:2", "/W:2", "/NFL", "/NDL", "/NP", "/XJ") }
  if ($excludeDirs.Count -gt 0) { $opts += "/XD"; $opts += $excludeDirs }
  Invoke-Native "robocopy $from -> $to" { & robocopy $from $to @opts } 8
}
function Read-State {
  if (Test-Path $stateFile) { return (Get-Content $stateFile -Raw | ConvertFrom-Json) }
  return [pscustomobject]@{ current = ""; previous = ""; snapshot = ""; history = @() }
}
function Write-State($st) { [IO.File]::WriteAllText($stateFile, ($st | ConvertTo-Json -Depth 5), $utf8NoBom) }
function Set-Junction([string]$link, [string]$target) {
  if (Test-Path $link) {
    $item = Get-Item $link -Force
    if ($item.Attributes -band [IO.FileAttributes]::ReparsePoint) { [IO.Directory]::Delete($link) }
    else { throw "$link exists and is not a junction; move it away first." }
  }
  New-Item -ItemType Junction -Path $link -Target $target | Out-Null
}
function Confirm-Step([string]$question) {
  if ($Yes) { return }
  $a = Read-Host "$question Type YES to continue"
  if ($a -ne "YES") { throw "Stopped: not confirmed." }
}
function Stop-Server {
  $svc = Get-Service -Name "intelkb-server" -ErrorAction SilentlyContinue
  if ($svc -and $svc.Status -eq "Running") { Stop-Service -Name "intelkb-server"; return "service" }
  $t = Get-ScheduledTask -TaskName "intel-kb server" -ErrorAction SilentlyContinue
  if ($t -and $t.State -eq "Running") { Stop-ScheduledTask -TaskName "intel-kb server"; return "task" }
  return ""
}
function Start-Server([string]$how) {
  if ($how -eq "service") { Start-Service -Name "intelkb-server" }
  elseif ($how -eq "task") { Start-ScheduledTask -TaskName "intel-kb server" }
}
function New-Snapshot([string]$label) {
  $snap = Join-Path $shared ("snapshots\" + $label + "-" + (Get-Date -Format "yyyyMMdd-HHmmss"))
  Write-Host "Snapshot of shared\data and shared\config -> $snap ..."
  Copy-Tree (Join-Path $shared "data") (Join-Path $snap "data")
  Copy-Tree (Join-Path $shared "config") (Join-Path $snap "config")
  return $snap
}

New-Item -ItemType Directory -Force -Path $rel, $shared | Out-Null
foreach ($d in $sharedDirs) { New-Item -ItemType Directory -Force -Path (Join-Path $shared $d) | Out-Null }
New-Item -ItemType Directory -Force -Path (Join-Path $shared "eval-results") | Out-Null

switch ($Action) {
  "Init" {
    if (-not $From -or -not (Test-Path $From)) { throw "Give -From <existing install folder>." }
    foreach ($d in $sharedDirs) {
      $src = Join-Path $From $d
      if (Test-Path $src) { Write-Host "Copying $src -> shared\$d"; Copy-Tree $src (Join-Path $shared $d) }
    }
    $er = Join-Path $From "eval\results"
    if (Test-Path $er) { Copy-Tree $er (Join-Path $shared "eval-results") }
    Write-Host "Copied (the old folder is unchanged). Next: -Action Install -Source <bundle folder>."
  }
  "Install" {
    if (-not $Source -or -not (Test-Path (Join-Path $Source "offline\manifest.json"))) {
      throw "Give -Source, the unpacked bundle folder (it must contain offline\manifest.json)."
    }
    $man = Get-Content (Join-Path $Source "offline\manifest.json") -Raw | ConvertFrom-Json
    $stamp = ([datetime]$man.build_date).ToString("yyyyMMdd-HHmm")
    $commit = ("$($man.git_commit)" -replace '[^A-Za-z0-9._-]', '')
    $version = if ($commit) { "$stamp-$commit" } else { $stamp }
    $target = Join-Path $rel $version
    if (Test-Path $target) { throw "Release $version already exists ($target). Use -Action List / Rollback." }
    Write-Host "Installing release $version into $target ..."
    Copy-Tree $Source $target @("config", "data", "logs", "backups", "inbox", ".venv", "service", "selftest-logs", "selftest-inside", "results")
    foreach ($d in $sharedDirs) { Set-Junction (Join-Path $target $d) (Join-Path $shared $d) }
    New-Item -ItemType Directory -Force -Path (Join-Path $target "eval") | Out-Null
    Set-Junction (Join-Path $target "eval\results") (Join-Path $shared "eval-results")
    $instArgs = @("-ExecutionPolicy", "Bypass", "-File", (Join-Path $target "scripts\install.ps1"))
    if ($RequireSignature) { $instArgs += "-RequireSignature" }
    Invoke-Native "install.ps1 (checksums, signature, venv)" { & powershell.exe @instArgs }
    $kb = Join-Path $target ".venv\Scripts\intelkb.exe"
    $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    $global:LASTEXITCODE = 0
    & $kb doctor --all 2>&1 | ForEach-Object { "$_" } | Out-Host
    $doc = $LASTEXITCODE
    $ErrorActionPreference = $eap
    if ($doc -ne 0 -and -not $Force) { throw "doctor reported FAIL for $version; not switched (fix it, or rerun with -Force). The folder stays for inspection." }
    $st = Read-State
    $how = Stop-Server
    $snap = ""
    if (-not $NoSnapshot -and $st.current) { $snap = New-Snapshot $st.current }
    Set-Junction $current $target
    $hist = @($st.history) + @("$(Get-Date -Format s) switch $($st.current) -> $version")
    Write-State ([pscustomobject]@{ current = $version; previous = $st.current; snapshot = $snap; history = $hist })
    Start-Server $how
    Write-Host "Current release: $version (previous: $(if ($st.current) { $st.current } else { 'none' }))."
    if (-not $st.current) { Write-Host "First release: re-register tasks from $current\scripts\register_tasks.ps1 so they run from the junction." }
  }
  "Rollback" {
    $st = Read-State
    if (-not $st.previous) { throw "No previous release recorded in $stateFile." }
    $prev = Join-Path $rel $st.previous
    if (-not (Test-Path $prev)) { throw "Previous release folder $prev is gone." }
    $how = Stop-Server
    if (-not $KeepData -and $st.snapshot -and (Test-Path $st.snapshot)) {
      Confirm-Step "Restore data from $($st.snapshot)? Changes made since the switch (local index, queues, originals) are lost; KB repos re-sync from the Git server."
      Copy-Tree (Join-Path $st.snapshot "data") (Join-Path $shared "data") @() -Mirror
      Copy-Tree (Join-Path $st.snapshot "config") (Join-Path $shared "config") @() -Mirror
    } elseif (-not $KeepData) { Write-Warning "No snapshot recorded: only the code is switched back." }
    Set-Junction $current $prev
    $hist = @($st.history) + @("$(Get-Date -Format s) rollback $($st.current) -> $($st.previous)")
    Write-State ([pscustomobject]@{ current = $st.previous; previous = $st.current; snapshot = ""; history = $hist })
    Start-Server $how
    Write-Host "Rolled back to $($st.previous)."
  }
  "List" {
    $st = Read-State
    Write-Host "Base: $Base   current: $($st.current)   previous: $($st.previous)"
    Get-ChildItem $rel -Directory -ErrorAction SilentlyContinue | Sort-Object Name | ForEach-Object {
      $mark = if ($_.Name -eq $st.current) { "* " } elseif ($_.Name -eq $st.previous) { "p " } else { "  " }
      Write-Host "$mark$($_.Name)"
    }
    $sd = Join-Path $shared "snapshots"
    if (Test-Path $sd) { Get-ChildItem $sd -Directory | Sort-Object Name | ForEach-Object { Write-Host "snapshot $($_.Name)" } }
    foreach ($h in @($st.history)) { if ($h) { Write-Host "  $h" } }
  }
  "Prune" {
    $st = Read-State
    $all = @(Get-ChildItem $rel -Directory -ErrorAction SilentlyContinue | Sort-Object Name -Descending)
    $keepNames = @($all | Select-Object -First $Keep | ForEach-Object { $_.Name }) + @($st.current, $st.previous)
    $drop = @($all | Where-Object { $keepNames -notcontains $_.Name })
    $sd = Join-Path $shared "snapshots"
    $snaps = @()
    if (Test-Path $sd) { $snaps = @(Get-ChildItem $sd -Directory | Sort-Object Name -Descending | Select-Object -Skip $Keep | Where-Object { $_.FullName -ne $st.snapshot }) }
    if ($drop.Count -eq 0 -and $snaps.Count -eq 0) { Write-Host "Nothing to prune."; break }
    $drop | ForEach-Object { Write-Host "release  $($_.Name)" }
    $snaps | ForEach-Object { Write-Host "snapshot $($_.Name)" }
    Confirm-Step "Delete the folders above?"
    foreach ($r in $drop) {
      foreach ($d in $sharedDirs + @("eval\results")) {     # remove the junctions first: never delete shared data through them
        $j = Join-Path $r.FullName $d
        if ((Test-Path $j) -and ((Get-Item $j -Force).Attributes -band [IO.FileAttributes]::ReparsePoint)) { [IO.Directory]::Delete($j) }
      }
      Remove-Item $r.FullName -Recurse -Force
    }
    foreach ($s in $snaps) { Remove-Item $s.FullName -Recurse -Force }
    Write-Host "Pruned $($drop.Count) release(s) and $($snaps.Count) snapshot(s)."
  }
}

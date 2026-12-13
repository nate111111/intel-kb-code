<#
Route A into the closed network: put the whole offline bundle into a plain Git repo (no LFS).
Run on the internet PC AFTER a successful scripts\build_offline.ps1.

  powershell -ExecutionPolicy Bypass -File scripts\bundle_to_git.ps1 [-RepoUrl <url>] [-WorkDir <folder>]
      [-PartMB 90] [-BatchMB 1500] [-SelftestSummary selftest-logs\<time>\summary.md] [-NoPush]

What it does:
  - code.zip = git archive HEAD (a snapshot of the committed code: scripts, docs, tests, test data)
  - copies code.zip and every file under offline\ into <WorkDir>\files\ ; a file larger than -PartMB
    is split into numbered parts (files\<path>.part001, .part002, ...). GitHub refuses files over 100 MB.
  - bundle-manifest.json: per original file its path, size, SHA-256 and parts (each with its SHA-256),
    plus the code commit, the build date and the self-test summary (if given)
  - README.md for the inside side and bundle_from_git.ps1 (unpacks the bundle on the KB PC)
  - commits in batches of at most -BatchMB (default 1500 MB; GitHub refuses pushes over 2 GB) and
    pushes after each commit; the manifest goes in the last commit.
Safe to re-run: an unchanged file is not re-added, a changed file replaces its parts, a file no longer
in offline\ is deleted in a new commit. History is never rewritten and nothing is force-pushed.
Credentials: the saved Git login of this PC (Git Credential Manager). No token is written anywhere.
  -NoPush       commit only; push later with: git -C <WorkDir> push origin main
  -Force        continue although offline\completeness.txt does not say PASS
#>
param([string]$RepoUrl = "https://github.com/nate111111/intel-kb-bundle.git",
      [string]$WorkDir = "",
      [int]$PartMB = 90,
      [int]$BatchMB = 1500,
      [string]$Branch = "main",
      [string]$SelftestSummary = "",
      [switch]$NoPush, [switch]$Force)

# Keep the PC awake while this script runs (the lock screen must not let Windows sleep mid-build or
# mid-test). Uses SetThreadExecutionState: no setting is changed, and Windows may sleep again once
# this window closes. Also warns when sleep on AC power is on (Settings > Power: "Never").
try {
  Add-Type -Namespace IntelKb -Name Power -MemberDefinition '[DllImport("kernel32.dll")] public static extern uint SetThreadExecutionState(uint esFlags);' -ErrorAction Stop
  [void][IntelKb.Power]::SetThreadExecutionState([uint32]2147483649)   # ES_CONTINUOUS | ES_SYSTEM_REQUIRED
  Write-Host "Keeping this PC awake while the script runs (sleep returns to normal afterwards)."
} catch { Write-Warning "Could not ask Windows to stay awake: $($_.Exception.Message)" }
try {
  $pq = (& powercfg /query SCHEME_CURRENT SUB_SLEEP STANDBYIDLE 2>$null) -join "`n"
  if ($LASTEXITCODE -eq 0 -and $pq -match 'Current AC Power Setting Index:\s*0x([0-9a-fA-F]+)') {
    if ([Convert]::ToInt64($Matches[1], 16) -gt 0) {
      Write-Warning "This PC sleeps on AC power after $([Convert]::ToInt64($Matches[1], 16) / 60) minutes. Scheduled tasks and remote checks stop while it sleeps. To keep it on: Settings > System > Power > Never (or: powercfg /change standby-timeout-ac 0)."
    }
  }
} catch { }

$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$off = Join-Path $root "offline"
if (-not $WorkDir) { $WorkDir = Join-Path (Split-Path -Parent $root) "intel-kb-bundle" }
$WorkDir = $ExecutionContext.SessionState.Path.GetUnresolvedProviderPathFromPSPath($WorkDir).TrimEnd("\")
$utf8NoBom = New-Object System.Text.UTF8Encoding($false)
$script:t0 = Get-Date
$script:stepName = "start"
trap {
  Write-Host "`nBUNDLE TO GIT FAILED in [$($script:stepName)]: $($_.Exception.Message)" -ForegroundColor Red
  Write-Host "Fix the cause and run the same command again: finished parts and pushed commits are kept." -ForegroundColor Yellow
  exit 1
}
function Step([string]$title) {
  $script:stepName = $title
  Write-Host ("`n== {0}   (elapsed {1:mm\:ss})" -f $title, ((Get-Date) - $script:t0)) -ForegroundColor Cyan
}

# Git in the bundle repo. Output shown; a non-zero exit code stops the script unless -AllowFail.
function Git([string]$what, [string[]]$gitArgs, [switch]$AllowFail, [string]$Dir = $WorkDir) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; & $script:GitExe -C $Dir @gitArgs 2>&1 | ForEach-Object { "$_" } | Out-Host }
  finally { $ErrorActionPreference = $eap }
  $code = $LASTEXITCODE
  if ($code -ne 0 -and -not $AllowFail) { throw "$what failed: git $($gitArgs -join ' ') (exit code $code)." }
  return $code
}
# Git output as an array of lines; $script:gitCode holds the exit code.
function GitOut([string[]]$gitArgs, [string]$Dir = $WorkDir) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; $o = @(& $script:GitExe -C $Dir @gitArgs 2>$null) }
  finally { $ErrorActionPreference = $eap }
  $script:gitCode = $LASTEXITCODE
  return ,$o
}
# Size of the file's content. Get-Item .Length is 0 for a symbolic link (Hugging Face caches
# link snapshots/ to blobs/), but copying and hashing follow the link: open the file instead.
function FileLen([string]$p) { $fs = [IO.File]::OpenRead($p); try { return [long]$fs.Length } finally { $fs.Dispose() } }
function Sha([string]$p) { return (Get-FileHash -LiteralPath $p -Algorithm SHA256).Hash.ToLower() }
function Local([string]$rel) { return (Join-Path $WorkDir ($rel.Replace("/", "\"))) }

# Split $src into $base.part001, .part002 ... of at most $partBytes; returns the part paths.
function Split-File([string]$src, [string]$base, [long]$partBytes) {
  $list = New-Object System.Collections.ArrayList
  $buf = New-Object byte[] 4194304
  $in = [IO.File]::OpenRead($src)
  try {
    $n = 0
    while ($in.Position -lt $in.Length) {
      $n++
      $name = "{0}.part{1:D3}" -f $base, $n
      $out = [IO.File]::Create($name)
      try {
        [long]$left = [Math]::Min($partBytes, $in.Length - $in.Position)
        while ($left -gt 0) {
          $want = [int][Math]::Min([long]$buf.Length, $left)
          $r = $in.Read($buf, 0, $want)
          if ($r -le 0) { throw "unexpected end of $src" }
          $out.Write($buf, 0, $r)
          $left -= $r
        }
      } finally { $out.Dispose() }
      [void]$list.Add($name)
    }
  } finally { $in.Dispose() }
  return ,$list.ToArray()
}

if ($PartMB -lt 1 -or $PartMB -gt 95) { throw "-PartMB must be between 1 and 95 (GitHub refuses files over 100 MB)." }
if ($BatchMB -lt $PartMB -or $BatchMB -gt 1900) { throw "-BatchMB must be between -PartMB and 1900 (GitHub refuses pushes over 2 GB)." }
$partBytes = [long]$PartMB * 1MB
$batchBytes = [long]$BatchMB * 1MB

Step "Checking the bundle"
$gitCmd = Get-Command git -CommandType Application -ErrorAction SilentlyContinue | Select-Object -First 1
if (-not $gitCmd) { throw "git is not on PATH." }
$script:GitExe = $gitCmd.Source
if (-not (Test-Path "$off\manifest.json") -or -not (Test-Path "$off\checksums.txt")) {
  throw "offline\ has no manifest.json or checksums.txt: run scripts\build_offline.ps1 first (it must finish)."
}
$compl = Join-Path $off "completeness.txt"
$complOk = (Test-Path $compl) -and ((Get-Content $compl -TotalCount 1) -like "RESULT: PASS*")
if (-not $complOk) {
  if ($Force) { Write-Warning "offline\completeness.txt does not say PASS; continuing because of -Force." }
  else { throw "offline\completeness.txt does not say 'RESULT: PASS' (missing items, or an old build). Run build_offline.ps1 again, or pass -Force." }
} else { Write-Host "  completeness check: PASS" }
$dirty = GitOut @("status", "--porcelain", "--untracked-files=no") $root
if ($dirty.Count -gt 0) { Write-Warning "The code has uncommitted changes; code.zip holds only the last commit (HEAD)." }
$commit = (GitOut @("rev-parse", "HEAD") $root) -join ""
if ($script:gitCode -ne 0 -or -not $commit) { throw "Could not read the code commit (is $root a Git clone?)." }
$buildMan = Get-Content "$off\manifest.json" -Raw | ConvertFrom-Json
Write-Host "  code commit $commit, bundle built $($buildMan.build_date)"

Step "Bundle repo working tree ($WorkDir)"
if (-not (Test-Path (Join-Path $WorkDir ".git"))) {
  if ((Test-Path $WorkDir) -and @(Get-ChildItem -Force $WorkDir).Count -gt 0) { throw "$WorkDir exists, is not empty and is not a Git clone. Pass another -WorkDir." }
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $WorkDir) | Out-Null
  [void](Git "clone" @("clone", $RepoUrl, $WorkDir) -Dir (Split-Path -Parent $WorkDir))
}
[void](Git "config" @("config", "core.autocrlf", "false"))
[void](Git "config" @("config", "core.longpaths", "true"))
[void](Git "config" @("config", "http.postBuffer", "524288000"))
$em = (GitOut @("config", "user.email")) -join ""
if (-not $em) {
  Write-Host "  No Git identity on this PC: using 'intel-kb bundle' for this repo only."
  [void](Git "config" @("config", "user.name", "intel-kb bundle"))
  [void](Git "config" @("config", "user.email", "bundle@intel-kb.invalid"))
}
[void](Git "fetch" @("fetch", "origin") -AllowFail)
$remoteHas = $false
[void](GitOut @("rev-parse", "--verify", "-q", "refs/remotes/origin/$Branch"))
if ($script:gitCode -eq 0) { $remoteHas = $true }
[void](GitOut @("rev-parse", "--verify", "-q", "HEAD"))
$hasHead = ($script:gitCode -eq 0)
if (-not $hasHead) {
  if ($remoteHas) { [void](Git "checkout" @("checkout", "-B", $Branch, "origin/$Branch")) }
  else { [void](Git "set branch" @("symbolic-ref", "HEAD", "refs/heads/$Branch")) }
} else {
  $cur = (GitOut @("rev-parse", "--abbrev-ref", "HEAD")) -join ""
  if ($cur -ne $Branch) { [void](Git "checkout" @("checkout", $Branch)) }
  if ($remoteHas) {
    $code = Git "fast-forward" @("merge", "--ff-only", "origin/$Branch") -AllowFail
    if ($code -ne 0) { throw "The local bundle repo and GitHub have diverged. Nothing is force-pushed: move $WorkDir aside and run again (a fresh clone is made)." }
  }
}

# Push unpushed commits one at a time, so no push carries more than one batch.
function Push-Pending {
  if ($NoPush) { return }
  [void](GitOut @("rev-parse", "--verify", "-q", "refs/remotes/origin/$Branch"))
  $range = if ($script:gitCode -eq 0) { "origin/$Branch..HEAD" } else { "HEAD" }
  $shas = GitOut @("rev-list", "--reverse", $range)
  foreach ($s in $shas) {
    if (-not $s) { continue }
    Write-Host "  pushing commit $($s.Substring(0, 12)) ..."
    [void](Git "push" @("push", "origin", "${s}:refs/heads/$Branch"))
  }
  [void](Git "fetch" @("fetch", "origin") -AllowFail)
}
Push-Pending

Step "Code snapshot and file list"
$tmp = Join-Path $env:TEMP "intelkb-bundle-code"
New-Item -ItemType Directory -Force -Path $tmp | Out-Null
$codeZip = Join-Path $tmp "code.zip"
if (Test-Path $codeZip) { Remove-Item $codeZip -Force }
[void](Git "git archive" @("archive", "--format=zip", "-o", $codeZip, "HEAD") -Dir $root)
$sources = New-Object System.Collections.ArrayList
[void]$sources.Add(@{ rel = "code.zip"; path = $codeZip })
foreach ($f in @(Get-ChildItem -LiteralPath $off -Recurse -File -Force | Sort-Object FullName)) {
  if ($f.Name -eq ".verified.json" -or $f.Name -like "*.download" -or $f.Name -like "*.part") { continue }
  # Hugging Face download caches (.cache\huggingface: locks, metadata, their own .gitignore) are not
  # needed to load the models offline and would be ignored by Git; leave every .cache folder out.
  if ($f.FullName.Substring($off.Length) -match '[\\/]\.cache[\\/]') { continue }
  [void]$sources.Add(@{ rel = ("offline/" + $f.FullName.Substring($off.Length + 1).Replace("\", "/")); path = $f.FullName })
}
Write-Host "  $($sources.Count) files (code.zip + offline\)"

Step "Splitting and copying (only what changed)"
$old = @{}
$manPath = Join-Path $WorkDir "bundle-manifest.json"
if (Test-Path $manPath) {
  try { foreach ($e in @((Get-Content $manPath -Raw | ConvertFrom-Json).files)) { $old[$e.path] = $e } }
  catch { Write-Warning "bundle-manifest.json could not be read; every file is treated as new." }
}
$entries = New-Object System.Collections.ArrayList
$changed = New-Object System.Collections.ArrayList     # @{ name; size } of parts written in this run
$removed = New-Object System.Collections.ArrayList
$seen = @{}
$i = 0
foreach ($s in $sources) {
  $i++
  if ($i % 50 -eq 0) { Write-Host "  $i / $($sources.Count) ..." }
  $rel = $s.rel; $seen[$rel] = $true
  $size = FileLen $s.path
  $sha = Sha $s.path
  $want = if ($size -le $partBytes) { 1 } else { [long][Math]::Ceiling($size / [double]$partBytes) }
  $o = $old[$rel]
  if ($o -and $o.sha256 -eq $sha -and [long]$o.size -eq $size -and @($o.parts).Count -eq $want) {
    $intact = $true
    foreach ($p in @($o.parts)) {
      $lp = Local $p.name
      if (-not (Test-Path -LiteralPath $lp) -or (Get-Item -LiteralPath $lp).Length -ne [long]$p.size) { $intact = $false }
    }
    if ($intact) { [void]$entries.Add($o); continue }
  }
  if ($o) { foreach ($p in @($o.parts)) { $lp = Local $p.name; if (Test-Path -LiteralPath $lp) { Remove-Item -LiteralPath $lp -Force } } }
  $storedRel = "files/" + $rel
  $stored = Local $storedRel
  New-Item -ItemType Directory -Force -Path (Split-Path -Parent $stored) | Out-Null
  $parts = New-Object System.Collections.ArrayList
  if ($size -le $partBytes) {
    Copy-Item -LiteralPath $s.path -Destination $stored -Force
    [void]$parts.Add([ordered]@{ name = $storedRel; size = $size; sha256 = (Sha $stored) })
    [void]$changed.Add(@{ name = $storedRel; size = $size })
  } else {
    foreach ($pp in (Split-File $s.path $stored $partBytes)) {
      $pn = $storedRel + $pp.Substring($stored.Length)
      $psz = (Get-Item -LiteralPath $pp).Length
      [void]$parts.Add([ordered]@{ name = $pn; size = $psz; sha256 = (Sha $pp) })
      [void]$changed.Add(@{ name = $pn; size = $psz })
    }
    Write-Host "  split $rel into $($parts.Count) parts"
  }
  [void]$entries.Add([ordered]@{ path = $rel; size = $size; sha256 = $sha; parts = @($parts.ToArray()) })
}
# Files no longer in offline\ (and strays of an interrupted run): delete them from the working tree.
$keep = @{}
foreach ($e in $entries) { foreach ($p in @($e.parts)) { $keep[$p.name] = $true } }
$filesDir = Join-Path $WorkDir "files"
if (Test-Path $filesDir) {
  foreach ($f in @(Get-ChildItem -LiteralPath $filesDir -Recurse -File -Force)) {
    $r = $f.FullName.Substring($WorkDir.Length + 1).Replace("\", "/")
    if (-not $keep.ContainsKey($r)) { Remove-Item -LiteralPath $f.FullName -Force; [void]$removed.Add($r) }
  }
  foreach ($d in @(Get-ChildItem -LiteralPath $filesDir -Recurse -Directory -Force | Sort-Object { $_.FullName.Length } -Descending)) {
    if (@(Get-ChildItem -LiteralPath $d.FullName -Force).Count -eq 0) { Remove-Item -LiteralPath $d.FullName -Force }
  }
}
$addMB = [math]::Round((($changed | ForEach-Object { $_.size } | Measure-Object -Sum).Sum / 1MB), 0)
Write-Host "  $($changed.Count) parts new or changed ($addMB MB), $($removed.Count) removed, $($entries.Count) files in the bundle"

# No line-ending conversion for anything in the bundle repo, set before the data is added.
[IO.File]::WriteAllText((Join-Path $WorkDir ".gitattributes"), "* -text`n", (New-Object System.Text.UTF8Encoding $false))
Step "Committing and pushing data in batches of at most $BatchMB MB"
$batches = New-Object System.Collections.ArrayList
$cur = New-Object System.Collections.ArrayList; [long]$curSize = 0
foreach ($c in $changed) {
  if ($cur.Count -gt 0 -and ($curSize + $c.size) -gt $batchBytes) { [void]$batches.Add($cur.ToArray()); $cur = New-Object System.Collections.ArrayList; $curSize = 0 }
  [void]$cur.Add($c); $curSize += $c.size
}
if ($cur.Count -gt 0) { [void]$batches.Add($cur.ToArray()) }
$bn = 0
foreach ($b in $batches) {
  $bn++
  $list = Join-Path $tmp "pathspec.txt"
  [IO.File]::WriteAllLines($list, [string[]]@($b | ForEach-Object { $_.name }), $utf8NoBom)
  [void](Git "git add" @("add", "-f", "--pathspec-from-file=$list"))
  [void](GitOut @("diff", "--cached", "--quiet"))
  if ($script:gitCode -eq 1) {
    $mb = [math]::Round((($b | ForEach-Object { $_.size } | Measure-Object -Sum).Sum / 1MB), 0)
    [void](Git "commit" @("commit", "-q", "-m", "bundle: data batch $bn of $($batches.Count) ($mb MB)"))
    Write-Host "  committed batch $bn of $($batches.Count) ($mb MB)"
    Push-Pending
  } else { Write-Host "  batch ${bn}: nothing new (already committed)" }
}

Step "Manifest, README and unpack script (last commit)"
$selfRel = ""
if ($SelftestSummary) {
  if (-not (Test-Path $SelftestSummary)) { throw "-SelftestSummary $SelftestSummary not found." }
  Copy-Item -LiteralPath $SelftestSummary -Destination (Join-Path $WorkDir "selftest-summary.md") -Force
  $selfRel = "selftest-summary.md"
} elseif (Test-Path (Join-Path $WorkDir "selftest-summary.md")) { $selfRel = "selftest-summary.md" }
$total = [long]0; foreach ($e in $entries) { $total += [long]$e.size }
$manifest = [ordered]@{
  format = 1; created = (Get-Date -Format s); part_mb = $PartMB
  code_commit = $commit; build_date = "$($buildMan.build_date)"; selftest_summary = $selfRel
  total_size = $total; files = @($entries.ToArray())
}
[IO.File]::WriteAllText($manPath, (ConvertTo-Json -InputObject $manifest -Depth 6), $utf8NoBom)
[IO.File]::WriteAllText((Join-Path $WorkDir ".gitattributes"), "* -text`n", $utf8NoBom)
Copy-Item -LiteralPath (Join-Path $PSScriptRoot "bundle_from_git.ps1") -Destination (Join-Path $WorkDir "bundle_from_git.ps1") -Force
$gb = [math]::Round($total / 1GB, 2)
$readme = @(
  "# intel-kb offline bundle",
  "",
  "Code commit $commit, bundle built $($buildMan.build_date). $($entries.Count) files, $gb GB.",
  "Written by scripts/bundle_to_git.ps1. Do not edit or re-save files here: every file is checked by SHA-256.",
  "",
  "## On the KB PC inside (Windows PowerShell)",
  "",
  "1. Clone this repo from the inside Git server into a short path (or ``git pull`` an existing clone):",
  "",
  "       git clone -b main -c core.longpaths=true -c core.autocrlf=false <inside URL of this repo> C:\kb-bundle",
  "",
  "   No Git on the KB PC yet? Clone on any inside PC with Git and copy the C:\kb-bundle folder over.",
  "",
  "2. Check and unpack (needs about $([math]::Ceiling($gb * 2 + 1)) GB free; only built-in Windows tools):",
  "",
  "       powershell -ExecutionPolicy Bypass -File C:\kb-bundle\bundle_from_git.ps1 -Target C:\intel-kb-offline",
  "",
  "   It verifies every part and every rejoined file against bundle-manifest.json and stops on any mismatch.",
  "",
  "3. Install:",
  "",
  "       cd C:\intel-kb-offline",
  "       powershell -ExecutionPolicy Bypass -File scripts\install.ps1",
  "",
  "Then follow docs\INSIDE_CHECKLIST.md (part B). Self-test result from the build PC: $(if ($selfRel) { $selfRel } else { '(not given)' })."
)
[IO.File]::WriteAllLines((Join-Path $WorkDir "README.md"), [string[]]$readme, $utf8NoBom)
[void](Git "git add" @("add", "-A", "--", "."))
[void](GitOut @("diff", "--cached", "--quiet"))
if ($script:gitCode -eq 1) {
  $msg = "bundle: manifest for code $($commit.Substring(0, 12))"
  if ($removed.Count -gt 0) { $msg += ", $($removed.Count) files removed" }
  [void](Git "commit" @("commit", "-q", "-m", $msg))
  Push-Pending
} else { Write-Host "  nothing changed since the last run" }

$el = (Get-Date) - $script:t0
if ($NoPush) { Write-Host ("`nDone (not pushed, -NoPush), {0:hh\:mm\:ss}. Push later: git -C `"$WorkDir`" push origin $Branch (one commit at a time if large)." -f $el) -ForegroundColor Green }
else { Write-Host ("`nDone, {0:hh\:mm\:ss}: $RepoUrl ($Branch) holds the bundle ($gb GB). Bring it into the inside Git, then follow its README.md." -f $el) -ForegroundColor Green }

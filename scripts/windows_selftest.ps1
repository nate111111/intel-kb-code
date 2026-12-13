<#
Tests the whole Windows install on this PC and writes a report. No admin rights needed, except one
Windows approval prompt if the Visual C++ runtime is missing and install.ps1 installs it.
Each step runs in its own process; a failed step does not stop the others.

Usage (from the repo root):
  powershell -NoProfile -ExecutionPolicy Bypass -File scripts\windows_selftest.ps1 [-SkipBuild] [-SkipInstall] [-TestTasks] [-Python C:\path\python.exe]

  -SkipBuild    reuse an existing offline\ bundle (no internet needed)
  -SkipModels   build everything except the model downloads (keeps offline\models as it is)
  -OnlyModels   rebuild only the models, their manifest and the checksums (needs an earlier full build)
  -SkipSecurity leave out the SBOM / pip-audit / osv-scanner build steps
  -SkipInstall  reuse the existing .venv
  -TestTasks    also register the three Task Scheduler tasks, list them, then remove them again
  -Python       64-bit Python 3.12 python.exe to use (default: found automatically, or installed
                per-user from the bundle without changing PATH)

Output: selftest-logs\<yyyyMMdd-HHmmss>\NN-step.log, summary.md, and a PASS/FAIL table.
#>
param([switch]$SkipBuild, [switch]$SkipInstall, [switch]$TestTasks, [string]$Python = "", [string]$PythonVersion = "3.12",
      [switch]$SkipModels, [switch]$OnlyModels, [switch]$SkipSecurity)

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

$ErrorActionPreference = "Continue"
$root = Split-Path -Parent $PSScriptRoot
Set-Location $root
$stamp = Get-Date -Format "yyyyMMdd-HHmmss"
$logDir = Join-Path $root "selftest-logs\$stamp"
New-Item -ItemType Directory -Force -Path $logDir | Out-Null
# Console transcript of the whole run (kept even if the run is interrupted).
$script:transcript = $null
$script:transcript = Join-Path $logDir "console-transcript.txt"
try { Start-Transcript -Path $script:transcript -Append | Out-Null } catch { $script:transcript = $null }
$ps = Join-Path $PSHOME "powershell.exe"
if (-not (Test-Path $ps)) { $ps = (Get-Process -Id $PID).Path }
$vpy = Join-Path $root ".venv\Scripts\python.exe"
$intelkb = Join-Path $root ".venv\Scripts\intelkb.exe"
$env:PYTHONUTF8 = "1"
$utf8 = New-Object System.Text.UTF8Encoding($false)
$results = New-Object System.Collections.ArrayList
$script:n = 0
$t0 = Get-Date
$script:boundKeys = @($PSBoundParameters.Keys) -join ", "
# What to look at when a step fails (shown in the console and in summary.md).
$hints = @{
  "pc_check_before" = "Information only."
  "build_offline" = "Needs internet. Read the end of the log: the failed step, command and a hint are printed. Rerun with -SkipBuild once a bundle exists, or -OnlyModels / -SkipModels to redo part of it."
  "install" = "Checksum errors: offline\ incomplete. Python errors: pass -Python. VC++: approve the admin prompt or ask IT."
  "doctor" = "FAIL lines for GLM, Git server, OCR, Confluence are expected outside the closed network."
  "pytest" = "Send the last 60 lines of the log; tests run with a fake LLM and no network."
  "e2e_fake" = "See e2e-fake\selftest_summary.md in this folder for the failed step."
  "e2e_local_embeddings" = "Uses the real BGE-M3 model offline; see e2e-local\selftest_summary.md. A load error usually means the VC++ runtime or a model file is missing."
  "task_scheduler" = "Group policy may block user tasks; the log shows which task failed."
}

function Write-Log([string]$file, [string]$text) { [System.IO.File]::AppendAllText($file, $text + "`r`n", $utf8) }

# Runs a script block, streams its output to the console and to NN-name.log, records PASS/FAIL/SKIP.
# -Info: the step only reports; a non-zero exit is shown as INFO, not FAIL.
function Step([string]$name, [scriptblock]$body, [string]$skipReason = "", [switch]$Info) {
  $script:n++
  $id = "{0:D2}-{1}" -f $script:n, $name
  $log = Join-Path $logDir "$id.log"
  Write-Host "`n==== $id ====" -ForegroundColor Cyan
  if ($skipReason) {
    Write-Log $log "SKIPPED: $skipReason"
    [void]$results.Add([pscustomobject]@{ Step = $id; Result = "SKIP"; Seconds = 0; Note = $skipReason })
    Write-Host "SKIP: $skipReason" -ForegroundColor Yellow
    Write-Summary
    return
  }
  Write-Log $log "# $id  started $(Get-Date -Format s)"
  $sw = [Diagnostics.Stopwatch]::StartNew()
  $global:LASTEXITCODE = 0
  $note = ""
  try {
    & $body 2>&1 | ForEach-Object { $line = "$_"; Write-Host $line; Write-Log $log $line }
    $code = $LASTEXITCODE
  } catch {
    $code = -1; $note = "exception: $($_.Exception.Message)"
    Write-Host $note -ForegroundColor Red; Write-Log $log $note
  }
  $sw.Stop()
  if ($null -eq $code) { $code = 0 }
  $res = if ($code -eq 0) { "PASS" } elseif ($Info) { "INFO" } else { "FAIL" }
  if (-not $note -and $code -ne 0) { $note = "exit code $code" + $(if ($Info) { " (expected until settings.toml points at the real endpoints)" } else { "" }) }
  Write-Log $log "# finished $(Get-Date -Format s), exit code $code, $([int]$sw.Elapsed.TotalSeconds) s"
  [void]$results.Add([pscustomobject]@{ Step = $id; Result = $res; Seconds = [int]$sw.Elapsed.TotalSeconds; Note = $note })
  Write-Host "$res ($([int]$sw.Elapsed.TotalSeconds) s)" -ForegroundColor $(switch ($res) { "PASS" { "Green" } "INFO" { "Yellow" } default { "Red" } })
  if ($res -eq "FAIL" -and $hints.ContainsKey($name)) { Write-Host "Hint: $($hints[$name])" -ForegroundColor Yellow }
  Write-Summary
}

# summary.md is rewritten after every step, so an interrupted run (Ctrl+C, closed window, a child that
# took the console down) still leaves a summary of the steps that ran.
function Write-Summary([switch]$Final) {
  try {
    if ($Final) {
      Write-Host "`n==== Summary ====" -ForegroundColor Cyan
      $results | Format-Table -AutoSize | Out-String -Width 200 | Write-Host
    }
    $total = (Get-Date) - $t0
    $fails = @($results | Where-Object { $_.Result -eq "FAIL" })
    $passes = @($results | Where-Object { $_.Result -eq "PASS" }).Count
    $verdict = if ($fails.Count -eq 0) { "ALL PASSED" } else { "$($fails.Count) FAILED" }
    if (-not $Final) { $verdict = "NOT FINISHED (stopped or still running after $($results.Count) steps); so far: $verdict" }
    $md = @("# intel-kb Windows self-test, $stamp", "",
            "**$verdict** ($passes passed), total time $("{0:hh\:mm\:ss}" -f $total).", "",
            "Computer: $env:COMPUTERNAME; options: $script:boundKeys", "",
            "| Step | Result | Seconds | Note |", "| --- | --- | --- | --- |")
    $md += $results | ForEach-Object { "| $($_.Step) | $($_.Result) | $($_.Seconds) | $($_.Note) |" }
    if ($fails.Count) {
      $md += @("", "## What to look at", "")
      foreach ($f in $fails) {
        $nm = $f.Step.Substring(3)
        $md += "- **$($f.Step)**: log ``$($f.Step).log``. $(if ($hints.ContainsKey($nm)) { $hints[$nm] } else { '' })"
      }
    }
    $envLog = Join-Path $logDir "01-environment.log"
    if (Test-Path $envLog) {
      $md += @("", "## This PC", "", '```') + @(Get-Content $envLog | Where-Object { $_ -notmatch '^#' } | Select-Object -First 14) + @('```')
    }
    $vers = Join-Path $root "offline\versions.txt"
    if (Test-Path $vers) { $md += @("", "## Bundle", "", '```') + @(Get-Content $vers) + @('```') }
    $inst = Join-Path $root "logs\install-summary.txt"
    if ((Test-Path $inst) -and (Get-Item $inst).LastWriteTime -ge $startedAt) {
      $md += @("", "## What install.ps1 changed on this PC", "", '```') + @(Get-Content $inst) + @('```')
    } elseif ($Final -and -not $SkipInstall) {
      $md += @("", "install.ps1 did not finish; see its log for what it changed.")
    }
    $md += @("", "Logs: one file per step in this folder (pc_check_before shows what the PC had before).",
            "To share: send this summary.md and the logs of failed steps (they hold no document content).")
    [System.IO.File]::WriteAllLines((Join-Path $logDir "summary.md"), [string[]]$md, $utf8)
    if ($Final) { Write-Host ("{0}, total time {1:hh\:mm\:ss}. Logs and summary.md: {2}" -f $verdict, $total, $logDir) }
  } catch { Write-Host "Could not write summary.md: $($_.Exception.Message)" -ForegroundColor Red }
}

function Child([string]$script, [string[]]$more = @()) {
  & $ps -NoProfile -ExecutionPolicy Bypass -File (Join-Path $root "scripts\$script") @more
}
$pyArgs = @("-PythonVersion", $PythonVersion)
if ($Python) { $pyArgs += @("-Python", $Python) }
$buildArgs = @() + $pyArgs
if ($SkipModels) { $buildArgs += "-SkipModels" }
if ($OnlyModels) { $buildArgs += "-OnlyModels" }
if ($SkipSecurity) { $buildArgs += "-SkipSecurity" }
Write-Host "intel-kb Windows self-test. A first run with the build takes 30-90 minutes (downloads about 3 GB);"
Write-Host "with -SkipBuild about 10-20 minutes. Logs: $logDir"
$drive0 = (Get-Item $root).PSDrive
if ($drive0 -and $null -ne $drive0.Free -and ($drive0.Free / 1GB) -lt 8 -and -not $SkipBuild) {
  Write-Warning ("Only {0:N1} GB free on {1}: the build and install need about 8 GB." -f ($drive0.Free / 1GB), $drive0.Name)
}

try {
# 0. Environment report (always passes; it is information)
Step "environment" {
  $os = Get-CimInstance Win32_OperatingSystem
  $cs = Get-CimInstance Win32_ComputerSystem
  $cpu = Get-CimInstance Win32_Processor | Select-Object -First 1
  "Computer:   $env:COMPUTERNAME  user $env:USERDOMAIN\$env:USERNAME"
  "Windows:    $($os.Caption) $($os.Version) build $($os.BuildNumber) $($os.OSArchitecture)"
  "PowerShell: $($PSVersionTable.PSVersion) ($($PSVersionTable.PSEdition))"
  "CPU:        $($cpu.Name.Trim()), $($cpu.NumberOfCores) cores / $($cpu.NumberOfLogicalProcessors) threads"
  "RAM:        $([math]::Round($cs.TotalPhysicalMemory / 1GB, 1)) GB total, $([math]::Round($os.FreePhysicalMemory / 1MB, 1)) GB free"
  $drive = (Get-Item $root).PSDrive
  "Disk $($drive.Name):     $([math]::Round($drive.Free / 1GB, 1)) GB free"
  "Repo:       $root"
  "Execution policy: $(Get-ExecutionPolicy)"
  "Long paths enabled: $((Get-ItemProperty 'HKLM:\SYSTEM\CurrentControlSet\Control\FileSystem' -ErrorAction SilentlyContinue).LongPathsEnabled)"
  foreach ($c in "py", "python", "git") {
    $cmd = Get-Command $c -ErrorAction SilentlyContinue
    "where $c`:  $(if ($cmd) { $cmd.Source } else { 'NOT FOUND' })"
  }
  if (Get-Command py -ErrorAction SilentlyContinue) { "py -0p:"; & py -0p 2>&1 | ForEach-Object { "  $_" } }
  if ($Python) { "-Python: $(& $Python --version 2>&1)" }
  if (Get-Command git -ErrorAction SilentlyContinue) { & git --version 2>&1; "git core.autocrlf = $(& git config --global core.autocrlf 2>&1)" }
  "Proxy env: HTTPS_PROXY=$env:HTTPS_PROXY HTTP_PROXY=$env:HTTP_PROXY"
  "HF_HUB_OFFLINE (user) = $([Environment]::GetEnvironmentVariable('HF_HUB_OFFLINE', 'User'))"
  $global:LASTEXITCODE = 0
}

# 0b. What the PC had BEFORE anything is changed (install.ps1 -CheckOnly changes nothing)
$startedAt = Get-Date
Step "pc_check_before" { Child "install.ps1" (@("-CheckOnly") + $pyArgs) } -Info

# 1. Build the offline bundle (needs internet)
Step "build_offline" { Child "build_offline.ps1" $buildArgs } $(if ($SkipBuild) { "-SkipBuild" } else { "" })

# 2. Install from offline\ only
Step "install" { Child "install.ps1" $pyArgs } $(if ($SkipInstall) { "-SkipInstall" } else { "" })

# If the PC has no Git, install.ps1 unpacked the bundled MinGit: use it for the test processes (this process only).
$mingitCmd = Join-Path $root "tools\mingit\cmd"
if (-not (Get-Command git -ErrorAction SilentlyContinue) -and (Test-Path "$mingitCmd\git.exe")) {
  $env:Path = "$mingitCmd;$env:Path"; Write-Host "Using bundled MinGit: $mingitCmd"
}

$haveVenv = Test-Path $vpy
$noVenv = $(if ($haveVenv) { "" } else { ".venv missing (install failed or skipped)" })

# 3. Doctor with config\settings.toml (endpoints of the closed network: FAIL lines are expected outside it)
Step "doctor" { $env:HF_HUB_OFFLINE = "1"; & $intelkb doctor --all } $noVenv -Info

# 4. Unit tests
# pytest's own settings (pyproject.toml) pick the folders: tests\ and bench\tests\. About 3-5 minutes:
# every ingested file is parsed in its own process.
Step "pytest" { & $vpy -m pytest -q -p no:cacheprovider -rfE } $noVenv

# 5. End-to-end with fake LLM and fake embeddings
$e2e = Join-Path $root "tests\windows_selftest.py"
$noE2e = $(if (-not $haveVenv) { $noVenv } elseif (-not (Test-Path $e2e)) { "tests\windows_selftest.py not found" } else { "" })
Step "e2e_fake" { & $vpy $e2e --out (Join-Path $logDir "e2e-fake") --phase fake } $noE2e

# 6. End-to-end with the real local embedding model, offline
$cache = Join-Path $root "offline\models"
$noLocal = $(if ($noE2e) { $noE2e } elseif (-not (Test-Path $cache)) { "offline\models not found" } else { "" })
Step "e2e_local_embeddings" {
  $env:HF_HUB_OFFLINE = "1"
  & $vpy $e2e --out (Join-Path $logDir "e2e-local") --phase local --model-cache $cache
} $noLocal

# 7. Task Scheduler (optional): register, inspect, remove
$noTasks = $(if (-not $TestTasks) { "use -TestTasks to include" } elseif (-not $haveVenv) { $noVenv } else { "" })
Step "task_scheduler" {
  Child "register_tasks.ps1" @("-NoStart")
  $reg = $LASTEXITCODE
  foreach ($t in "intel-kb server", "intel-kb nightly", "intel-kb poll") {
    $task = Get-ScheduledTask -TaskName $t -ErrorAction SilentlyContinue
    if (-not $task) { "MISSING: $t"; $reg = 1; continue }
    $ti = Get-ScheduledTaskInfo -TaskName $t
    $trig = ($task.Triggers | ForEach-Object { "$($_.CimClass.CimClassName -replace 'MSFT_Task','' -replace 'Trigger','') rep=$($_.Repetition.Interval)/$($_.Repetition.Duration)" }) -join "; "
    "{0,-17} state={1} next={2} action={3} {4} trigger={5}" -f $t, $task.State, $ti.NextRunTime, $task.Actions[0].Execute, $task.Actions[0].Arguments, $trig
  }
  "Running the poll task once ..."
  Start-ScheduledTask -TaskName "intel-kb poll" -ErrorAction SilentlyContinue
  Start-Sleep -Seconds 20
  "poll last result: $((Get-ScheduledTaskInfo -TaskName 'intel-kb poll' -ErrorAction SilentlyContinue).LastTaskResult)"
  $pl = Join-Path $root "logs\poll.log"
  if (Test-Path $pl) { "--- logs\poll.log (tail)"; Get-Content $pl -Tail 15 }
  Child "register_tasks.ps1" @("-Unregister")
  $left = @("intel-kb server", "intel-kb nightly", "intel-kb poll" | Where-Object { Get-ScheduledTask -TaskName $_ -ErrorAction SilentlyContinue })
  if ($left) { "NOT REMOVED: $($left -join ', ')"; $reg = 1 }
  $global:LASTEXITCODE = $reg
} $noTasks
} finally {
  Write-Summary -Final
  if ($script:transcript) { try { Stop-Transcript | Out-Null } catch { } }
}
if ($results | Where-Object { $_.Result -eq "FAIL" }) { exit 1 } else { exit 0 }

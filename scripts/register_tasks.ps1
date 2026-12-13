<#
Registers three Windows Task Scheduler tasks for the current user (no admin needed):
  intel-kb server   at this user's logon, restarts on failure   (MCP endpoint for agents)
  intel-kb nightly  at the window start every N days (-NightlyEveryDays, default 1), wakes the PC, below-normal priority
  intel-kb poll     every 5 minutes (pull merged reviews, stamp approvals, re-index)
Optional (off unless asked):
  intel-kb watchdog every -WatchdogMinutes (default 60) with -Watchdog: last successes, disk, server, test questions
The tasks run with pythonw.exe (no console window); output goes to logs\<command>.log.
Usage:  powershell -ExecutionPolicy Bypass -File scripts\register_tasks.ps1 [-NightlyAt 01:00] [-NightlyEveryDays 1] [-PollMinutes 5] [-NoStart] [-Unregister]
  -NightlyEveryDays 2  runs the nightly cycle every second day (little new material: fewer runs)
  -Watchdog            also register the watchdog task (intelkb watchdog --all)
  -NoServerTask        no server task: the server runs as a Windows service (scripts\service.ps1, [service] mode = "winsw")
#>
param([string]$NightlyAt = "01:00", [int]$NightlyEveryDays = 1, [int]$PollMinutes = 5, [switch]$NoStart, [switch]$Unregister,
      [switch]$Watchdog, [int]$WatchdogMinutes = 60, [switch]$NoServerTask)
if ($NightlyEveryDays -lt 1) { throw "-NightlyEveryDays must be 1 or more." }
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$pyw = Join-Path $root ".venv\Scripts\pythonw.exe"
$runner = Join-Path $root "scripts\run_hidden.py"
$names = "intel-kb server", "intel-kb nightly", "intel-kb poll", "intel-kb watchdog"

foreach ($n in $names) {
  $t = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
  if ($t) {
    if ($t.State -eq "Running") { Stop-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue }
    Unregister-ScheduledTask -TaskName $n -Confirm:$false
  }
}
if ($Unregister) { Write-Host "Removed: $($names -join ', ')"; exit 0 }
if (-not (Test-Path $pyw)) { throw "$pyw not found. Run scripts\install.ps1 first." }

$user = "$env:USERDOMAIN\$env:USERNAME"
# Interactive = runs only while this user is logged on, and needs no stored password or admin rights.
$principal = New-ScheduledTaskPrincipal -UserId $user -LogonType Interactive -RunLevel Limited
function Action([string]$cmd) {
  New-ScheduledTaskAction -Execute $pyw -Argument "`"$runner`" $cmd" -WorkingDirectory $root
}

$common = New-ScheduledTaskSettingsSet -StartWhenAvailable -DontStopIfGoingOnBatteries -AllowStartIfOnBatteries `
          -MultipleInstances IgnoreNew -ExecutionTimeLimit (New-TimeSpan -Minutes 30)
$server = New-ScheduledTaskSettingsSet -StartWhenAvailable -RestartCount 999 -RestartInterval (New-TimeSpan -Minutes 1) `
          -ExecutionTimeLimit ([TimeSpan]::Zero) -Priority 6 -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries `
          -MultipleInstances IgnoreNew
$nightly = New-ScheduledTaskSettingsSet -StartWhenAvailable -WakeToRun -Priority 7 -ExecutionTimeLimit (New-TimeSpan -Hours 6) `
          -AllowStartIfOnBatteries -DontStopIfGoingOnBatteries -MultipleInstances IgnoreNew

# -User is required: an "any user" logon trigger needs admin rights.
if (-not $NoServerTask) {
  Register-ScheduledTask -TaskName "intel-kb server" -Principal $principal -Settings $server `
    -Action (Action "serve") -Trigger (New-ScheduledTaskTrigger -AtLogOn -User $user) | Out-Null
}
Register-ScheduledTask -TaskName "intel-kb nightly" -Principal $principal -Settings $nightly `
  -Action (Action "nightly --all") -Trigger (New-ScheduledTaskTrigger -Daily -DaysInterval $NightlyEveryDays -At $NightlyAt) | Out-Null
# No -RepetitionDuration: on Windows 10/11 that means "repeat indefinitely"
# ([TimeSpan]::MaxValue is rejected by some versions).
$poll = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(1) -RepetitionInterval (New-TimeSpan -Minutes $PollMinutes)
Register-ScheduledTask -TaskName "intel-kb poll" -Principal $principal -Settings $common `
  -Action (Action "poll --all") -Trigger $poll | Out-Null

if ($Watchdog) {
  if ($WatchdogMinutes -lt 5) { throw "-WatchdogMinutes must be 5 or more." }
  $wd = New-ScheduledTaskTrigger -Once -At (Get-Date).AddMinutes(2) -RepetitionInterval (New-TimeSpan -Minutes $WatchdogMinutes)
  Register-ScheduledTask -TaskName "intel-kb watchdog" -Principal $principal -Settings $common `
    -Action (Action "watchdog --all") -Trigger $wd | Out-Null
}

foreach ($n in $names) {
  $t = Get-ScheduledTask -TaskName $n -ErrorAction SilentlyContinue
  if (-not $t) { continue }
  $rep = $t.Triggers | ForEach-Object { $_.Repetition.Interval } | Where-Object { $_ }
  Write-Host ("{0,-17} {1,-8} {2}" -f $n, $t.State, ($(if ($rep) { "repeat $rep" } else { "" })))
}
if (-not $NoStart -and -not $NoServerTask) { Start-ScheduledTask -TaskName "intel-kb server"; Write-Host "Server started (log: logs\serve.log)." }
if ($NoServerTask) { Write-Host "No server task: the server runs as the Windows service (scripts\service.ps1)." }
$every = if ($NightlyEveryDays -eq 1) { "every night" } else { "every $NightlyEveryDays days" }
Write-Host "Registered. Nightly at $NightlyAt, $every; poll every $PollMinutes minutes."
Write-Host "Secrets: set the env vars named in settings.toml (e.g. setx INTELKB_LLM_KEY ...) before the tasks run."

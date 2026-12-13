<#
Runs the intel-kb MCP server as a Windows service with WinSW (MIT), instead of the scheduled task.
Optional: the default stays the scheduled task ([service] mode = "task"). Install and Uninstall
need an administrator PowerShell, once. Ask Nate before installing or removing the service.

Usage:  powershell -ExecutionPolicy Bypass -File scripts\service.ps1 -Action Install|Uninstall|Start|Stop|Restart|Status [-Account]
  -Account   ask for the Windows account the service runs as (recommended: a dedicated low-privilege
             account). Without it the service runs as LocalSystem. The password is typed into WinSW's
             prompt and stored by Windows, never in a file.
After Install:
  - set [service] mode = "winsw" in config\settings.toml
  - re-register the tasks without the server task:  scripts\register_tasks.ps1 -NoServerTask [-Watchdog]
  - secrets: the service does not see your user environment variables. Store them for the service
    account in Credential Manager ([secrets] store = "keyring_then_env"; intelkb secret set NAME, run
    as that account) or as that account's environment variables.
Files: service\<name>.exe (copy of offline\tools\WinSW-x64.exe) and service\<name>.xml (intelkb service-xml).
Service logs: logs\service\. Server log: logs\serve.log.
#>
param([ValidateSet("Install", "Uninstall", "Start", "Stop", "Restart", "Status")][string]$Action = "Status",
      [string]$Name = "intelkb-server", [switch]$Account)
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $PSScriptRoot
$dir = Join-Path $root "service"
$exe = Join-Path $dir "$Name.exe"
$xml = Join-Path $dir "$Name.xml"
$intelkb = Join-Path $root ".venv\Scripts\intelkb.exe"

function Invoke-Native([string]$what, [scriptblock]$cmd) {
  $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
  try { $global:LASTEXITCODE = 0; & $cmd 2>&1 | ForEach-Object { "$_" } | Out-Host }
  finally { $ErrorActionPreference = $eap }
  if ($LASTEXITCODE -ne 0) { throw "$what failed (exit code $LASTEXITCODE)." }
}
function Test-Admin {
  $id = [Security.Principal.WindowsIdentity]::GetCurrent()
  return (New-Object Security.Principal.WindowsPrincipal $id).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
}

if ($Action -eq "Install") {
  if (-not (Test-Admin)) { throw "Install needs an administrator PowerShell (right-click > Run as administrator)." }
  $winsw = Join-Path $root "offline\tools\WinSW-x64.exe"
  if (-not (Test-Path $winsw)) { throw "$winsw not found. It is in the offline bundle (scripts\build_offline.ps1)." }
  if (-not (Test-Path $intelkb)) { throw "$intelkb not found. Run scripts\install.ps1 first." }
  New-Item -ItemType Directory -Force -Path $dir | Out-Null
  New-Item -ItemType Directory -Force -Path (Join-Path $root "logs\service") | Out-Null
  Copy-Item $winsw $exe -Force
  Invoke-Native "intelkb service-xml" { & $intelkb service-xml --out $xml --root $root }
  $t = Get-ScheduledTask -TaskName "intel-kb server" -ErrorAction SilentlyContinue
  if ($t) {
    Write-Warning "The scheduled task 'intel-kb server' exists; it would start a second server on the same port."
    Write-Host "Run scripts\register_tasks.ps1 -NoServerTask after this (it re-registers nightly and poll without the server task)."
    if ($t.State -eq "Running") { Stop-ScheduledTask -TaskName "intel-kb server" -ErrorAction SilentlyContinue }
  }
  if ($Account) { Invoke-Native "WinSW install" { & $exe install /p } }
  else { Invoke-Native "WinSW install" { & $exe install } }
  # Event log source for intelkb watchdog ([watchdog] event_log = true); needs admin once.
  try { if (-not [Diagnostics.EventLog]::SourceExists("intel-kb")) { New-EventLog -LogName Application -Source "intel-kb" } } catch { Write-Warning "Event log source not registered: $($_.Exception.Message)" }
  Invoke-Native "WinSW start" { & $exe start }
  Write-Host "Service $Name installed and started. Set [service] mode = `"winsw`" in config\settings.toml."
  exit 0
}
if (-not (Test-Path $exe)) { throw "$exe not found: the service is not installed (scripts\service.ps1 -Action Install)." }
switch ($Action) {
  "Uninstall" {
    if (-not (Test-Admin)) { throw "Uninstall needs an administrator PowerShell." }
    $eap = $ErrorActionPreference; $ErrorActionPreference = "Continue"
    & $exe stop 2>&1 | Out-Host
    $ErrorActionPreference = $eap
    Invoke-Native "WinSW uninstall" { & $exe uninstall }
    Write-Host "Service removed. Register the server task again with scripts\register_tasks.ps1 and set [service] mode = `"task`"."
  }
  "Start" { Invoke-Native "WinSW start" { & $exe start } }
  "Stop" { Invoke-Native "WinSW stop" { & $exe stop } }
  "Restart" { Invoke-Native "WinSW restart" { & $exe restart } }
  "Status" { Invoke-Native "WinSW status" { & $exe status } }
}

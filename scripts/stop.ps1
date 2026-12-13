$ErrorActionPreference = "Stop"
Stop-ScheduledTask -TaskName "intel-kb server"
Write-Host "intel-kb server stopped."

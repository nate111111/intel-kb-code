$ErrorActionPreference = "Stop"
Start-ScheduledTask -TaskName "intel-kb server"
Write-Host "intel-kb server started (log: logs\serve.log)."

# Launch both ExitShield AI Backend (127.0.0.1:8001) and Frontend (localhost:5173)
$ErrorActionPreference = "Stop"
$ScriptsDir = $PSScriptRoot

Start-Process powershell.exe -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$ScriptsDir\start_backend.ps1`""
Start-Sleep -Seconds 2
Start-Process powershell.exe -ArgumentList "-NoExit", "-ExecutionPolicy", "Bypass", "-File", "`"$ScriptsDir\start_frontend.ps1`""

Write-Host "ExitShield AI launched:" -ForegroundColor Green
Write-Host "  Backend API : http://127.0.0.1:8001/health"
Write-Host "  Frontend UI : http://localhost:5173"


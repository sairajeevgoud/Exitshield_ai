# Start ExitShield AI FastAPI Backend on http://127.0.0.1:8001
# Port 8001 avoids conflict with Windows Splunk daemon on port 8000.
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location "$RepoRoot\backend"
Write-Host "Starting ExitShield AI Backend on http://127.0.0.1:8001 ..." -ForegroundColor Cyan
& "$RepoRoot\.venv\Scripts\python.exe" -m uvicorn app.main:app --host 127.0.0.1 --port 8001


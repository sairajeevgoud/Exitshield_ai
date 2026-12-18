# Verify ExitShield AI M00 Foundation (Backend + Frontend)
$ErrorActionPreference = "Stop"
$RepoRoot = Split-Path -Parent $PSScriptRoot

Write-Host "=== Running Backend Pytest Suite ===" -ForegroundColor Cyan
Push-Location "$RepoRoot\backend"
try {
    & "$RepoRoot\.venv\Scripts\python.exe" -m pytest -v
} finally {
    Pop-Location
}

Write-Host "`n=== Running Frontend Typecheck, Tests & Build ===" -ForegroundColor Cyan
Push-Location "$RepoRoot\frontend"
try {
    npm.cmd run typecheck
    npm.cmd run test
    npm.cmd run build
} finally {
    Pop-Location
}

Write-Host "`nFoundation checks passed." -ForegroundColor Green


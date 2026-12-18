# Start ExitShield AI React/Vite Frontend on http://localhost:5173
$ErrorActionPreference = "Stop"
$env:Path = [System.Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [System.Environment]::GetEnvironmentVariable("Path","User")
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location "$RepoRoot\frontend"
Write-Host "Starting ExitShield AI Frontend on http://localhost:5173 ..." -ForegroundColor Cyan
npm.cmd run dev


<#
.SYNOPSIS
    Starts the Equipment Rental Management System (FastAPI + Frontend UI) on Windows.
#>
$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    Write-Host "Creating Python virtual environment (.venv)..." -ForegroundColor Cyan
    python -m venv .venv
}

Write-Host "Activating virtual environment..." -ForegroundColor Cyan
& ".\.venv\Scripts\Activate.ps1"

Write-Host "Ensuring dependencies are installed..." -ForegroundColor Cyan
python -m pip install -r requirements.txt

if (-not (Test-Path ".env")) {
    Write-Host "No .env file found. Using local demo API_KEY=dev-secret-change-me" -ForegroundColor Yellow
    if (-not $env:API_KEY) { $env:API_KEY = "dev-secret-change-me" }
}

Write-Host ""
Write-Host "Frontend Dashboard : http://127.0.0.1:8000" -ForegroundColor Green
Write-Host "Swagger API Docs   : http://127.0.0.1:8000/docs" -ForegroundColor Green
Write-Host "ReDoc API Docs     : http://127.0.0.1:8000/redoc" -ForegroundColor Green
Write-Host ""

python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

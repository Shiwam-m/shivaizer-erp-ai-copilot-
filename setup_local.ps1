# ==============================================================================
# One-shot local setup for MySQL, Python AI Service, Spring Boot, and Angular
# ==============================================================================
$ErrorActionPreference = "Stop"

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Created .env from .env.example. Please set MYSQL_ADMIN_PASSWORD in .env and re-run." -ForegroundColor Yellow
    exit 1
}

Write-Host "=== Step 1: Loading MySQL 8.0 Schema & Seed Data ===" -ForegroundColor Cyan
.\setup_db.ps1

Write-Host "=== Step 2: Installing Python AI Service Dependencies ===" -ForegroundColor Cyan
Push-Location "ai-service"
if (-not (Test-Path ".venv")) {
    python -m venv .venv
}
.\.venv\Scripts\pip.exe install -r requirements.txt
Pop-Location

Write-Host "=== Step 3: Installing Angular Dependencies ===" -ForegroundColor Cyan
Push-Location "frontend-angular"
if (-not (Test-Path "node_modules")) {
    npm install
}
Pop-Location

Write-Host "Setup complete! Run .\start_local.ps1 to launch all services." -ForegroundColor Green

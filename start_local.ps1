# ==============================================================================
# Launch FastAPI (:8000), Spring Boot (:8080), and Angular (:4200) locally
# ==============================================================================
$ErrorActionPreference = "Stop"
$root = $PSScriptRoot

Write-Host "Starting Python FastAPI AI Service on http://localhost:8000 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\ai-service'; .\.venv\Scripts\uvicorn.exe app.main:app --host 0.0.0.0 --port 8000"

Write-Host "Starting Java Spring Boot Gateway on http://localhost:8080 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\backend-spring'; .\mvnw.cmd spring-boot:run"

Write-Host "Starting Angular Dashboard on http://localhost:4200 ..." -ForegroundColor Cyan
Start-Process powershell -ArgumentList "-NoExit", "-Command", "cd '$root\frontend-angular'; npm start"

Write-Host "All 3 services launched in separate terminals. Open http://localhost:4200 once ready." -ForegroundColor Green

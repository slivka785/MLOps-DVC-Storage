$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $Root
Write-Host "=== MLOps Phishing Detector / Windows 11 ===" -ForegroundColor Cyan
if (-not (Get-Command docker -ErrorAction SilentlyContinue)) { throw "Docker CLI not found. Install Docker Desktop." }
if (-not (Get-Command py -ErrorAction SilentlyContinue)) { throw "Python Launcher not found. Install Python 3.11 x64." }
if (-not (Get-Command git -ErrorAction SilentlyContinue)) { throw "Git not found. Install Git for Windows." }
docker compose version
docker info *> $null
if ($LASTEXITCODE -ne 0) { throw "Docker Engine is not running. Start Docker Desktop and retry." }
py -3.11 --version
if ($LASTEXITCODE -ne 0) { throw "Python 3.11 not found. Install Python 3.11 x64 and enable PATH." }
if (-not (Test-Path ".venv\Scripts\python.exe")) { py -3.11 -m venv .venv }
$Python = Join-Path $Root ".venv\Scripts\python.exe"
$env:PATH = (Join-Path $Root ".venv\Scripts") + ";" + $env:PATH
& $Python -m pip install --upgrade pip
& $Python -m pip install -r requirements.txt
if ($LASTEXITCODE -ne 0) { throw "Python dependency installation failed." }
if (-not (Test-Path ".git")) { git init }
git config user.name "MLOps Student"
git config user.email "student@example.local"
git add .
git rev-parse --verify HEAD *> $null
if ($LASTEXITCODE -ne 0) { git commit -m "Initial MLOps project" }
Write-Host "Starting infrastructure (MLflow, Kafka, PostgreSQL, n8n, Kafka UI)..." -ForegroundColor Cyan
docker compose up -d postgres kafka mlflow n8n kafka-ui
if ($LASTEXITCODE -ne 0) { throw "Docker infrastructure startup failed." }
docker compose run --rm kafka-init
if ($LASTEXITCODE -ne 0) { throw "Kafka topic initialization failed." }
$deadline=(Get-Date).AddMinutes(5); $ready=$false
while ((Get-Date) -lt $deadline) { try { Invoke-RestMethod -Uri "http://localhost:5000/health" -TimeoutSec 3 | Out-Null; $ready=$true; break } catch { Start-Sleep -Seconds 5 } }
if (-not $ready) { docker compose logs mlflow; throw "MLflow did not become ready in 5 minutes." }
$env:MLFLOW_TRACKING_URI="http://localhost:5000"
Write-Host "Running reproducible training via DVC..." -ForegroundColor Cyan
& $Python -m dvc repro
if ($LASTEXITCODE -ne 0) { throw "DVC pipeline failed. See error output." }
& $Python -m dvc push
if ($LASTEXITCODE -ne 0) { throw "DVC push failed. Check .dvc/config and .dvc-storage." }
git add dvc.lock reports/metrics.json
git diff --cached --quiet
if ($LASTEXITCODE -ne 0) { git commit -m "Add reproducible training results" }
Write-Host "Building API and starting monitoring..." -ForegroundColor Cyan
docker compose up -d --build model-api prometheus grafana
if ($LASTEXITCODE -ne 0) { throw "API/monitoring startup failed." }
$deadline=(Get-Date).AddMinutes(3); $ready=$false
while ((Get-Date) -lt $deadline) { try { $h=Invoke-RestMethod -Uri "http://localhost:8000/health" -TimeoutSec 3; if ($h.model_loaded) { $ready=$true; break } } catch { Start-Sleep -Seconds 4 } }
if (-not $ready) { docker compose logs model-api; throw "Model API did not become ready. Check models/phishing_pipeline.joblib." }
git add .
Write-Host "`nPROJECT STARTED" -ForegroundColor Green
Write-Host "MLflow:     http://localhost:5000"
Write-Host "API docs:   http://localhost:8000/docs"
Write-Host "Kafka UI:   http://localhost:8080"
Write-Host "n8n:        http://localhost:5678 (import workflow and configure credentials)"
Write-Host "Prometheus: http://localhost:9090"
Write-Host "Grafana:    http://localhost:3000 (admin / admin12345)"
Write-Host "Next: follow n8n/SETUP.md, then run .\05_SMOKE_TEST.ps1"

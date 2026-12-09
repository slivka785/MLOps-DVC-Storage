$ErrorActionPreference="Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$health=Invoke-RestMethod http://localhost:8000/health
if(-not $health.model_loaded){throw "API is up but model is not loaded."}
$body=@{id="direct-test";text="Срочно подтвердите пароль учетной записи по ссылке http://secure-check.example/login"}|ConvertTo-Json
$result=Invoke-RestMethod -Method Post -Uri http://localhost:8000/predict -ContentType "application/json" -Body $body
Write-Host "Direct API prediction:" -ForegroundColor Cyan;$result|Format-List
$Python=Join-Path (Get-Location) ".venv\Scripts\python.exe"
& $Python src/producer.py --text "Срочно подтвердите пароль учетной записи по ссылке http://secure-check.example/login"
if($LASTEXITCODE -ne 0){throw "Kafka producer failed."}
Write-Host "Wait 10-20 seconds. Ensure n8n workflow is active, then inspect PostgreSQL:" -ForegroundColor Yellow
Start-Sleep -Seconds 12
docker compose exec -T postgres psql -U phishing -d phishing -c "SELECT message_id,predicted_class,phishing_probability,created_at FROM predictions ORDER BY id DESC LIMIT 10;"

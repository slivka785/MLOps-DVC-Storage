$ErrorActionPreference="Continue"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
Write-Host "=== Docker containers ===" -ForegroundColor Cyan
docker compose ps
$urls=@("http://localhost:5000/health","http://localhost:8000/health","http://localhost:5678","http://localhost:8080","http://localhost:9090/-/healthy","http://localhost:3000/api/health")
foreach($u in $urls){try{$r=Invoke-WebRequest -Uri $u -TimeoutSec 5 -UseBasicParsing;Write-Host "OK   $u [$($r.StatusCode)]" -ForegroundColor Green}catch{Write-Host "FAIL $u -- $($_.Exception.Message)" -ForegroundColor Yellow}}

Write-Warning "This removes persistent PostgreSQL, MLflow and n8n data volumes."
$confirm=Read-Host "Type DELETE to continue"
if($confirm -eq "DELETE"){Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path);docker compose down -v;Write-Host "All project volumes removed."}else{Write-Host "Cancelled."}

Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
docker compose down
Write-Host "Containers stopped. Named volumes were preserved."

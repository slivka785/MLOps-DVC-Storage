$ErrorActionPreference="Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Python=Join-Path (Get-Location) ".venv\Scripts\python.exe"
$env:PATH=(Join-Path (Get-Location) ".venv\Scripts") + ";" + $env:PATH
if(-not(Test-Path $Python)){py -3.11 -m venv .venv;& $Python -m pip install -r requirements.txt}
$env:MLFLOW_TRACKING_URI="http://localhost:5000"
& $Python -m dvc repro;if($LASTEXITCODE -ne 0){throw "DVC training pipeline failed."}
& $Python -m dvc push;if($LASTEXITCODE -ne 0){throw "DVC push failed."}

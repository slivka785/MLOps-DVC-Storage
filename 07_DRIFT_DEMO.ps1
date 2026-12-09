$ErrorActionPreference="Stop"
Set-Location (Split-Path -Parent $MyInvocation.MyCommand.Path)
$Python=Join-Path (Get-Location) ".venv\Scripts\python.exe"
& $Python src/make_drift.py;if($LASTEXITCODE -ne 0){throw "Could not generate current batch."}
& $Python src/drift_report.py;if($LASTEXITCODE -ne 0){throw "Evidently report generation failed."}
Start-Process (Join-Path (Get-Location) "reports\drift_report.html")

$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $projectRoot

if (-not (Test-Path ".deps")) {
    Write-Host "Installing dependencies into .deps..."
    python -m pip install --target .deps -r requirements.txt
}

$env:PYTHONPATH = ".deps"

Write-Host "Starting FastAPI app on http://127.0.0.1:8000"
python -m uvicorn app.main:app --host 127.0.0.1 --port 8000 --reload

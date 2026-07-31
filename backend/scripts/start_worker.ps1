$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Split-Path -Parent $scriptDir
$pythonExe = Join-Path $backendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $pythonExe)) {
    Write-Error "未找到后端虚拟环境: $pythonExe"
}

Set-Location $backendDir
& $pythonExe -m celery -A app.workers.celery_app:celery_app worker --pool solo --loglevel info

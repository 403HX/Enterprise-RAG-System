$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backendDir = Split-Path -Parent $scriptDir
$pythonExe = Join-Path $backendDir ".venv\Scripts\python.exe"

if (-not (Test-Path $pythonExe)) {
    Write-Error "未找到后端虚拟环境: $pythonExe"
}

Set-Location $backendDir
& $pythonExe -m pip install -r requirements.txt -i https://pypi.tuna.tsinghua.edu.cn/simple
& $pythonExe -m alembic upgrade head
& $pythonExe -m app.scripts.init_admin

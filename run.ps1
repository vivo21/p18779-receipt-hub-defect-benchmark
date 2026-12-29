# ReceiptHub 一键准备 + 可选 verifier（Windows PowerShell）
# 用法：pwsh -File run.ps1 [-Branch solution-ref] [-NodeBin <node.exe>] [-PythonBin <python.exe>]
param(
  [string]$Branch = "solution-ref",
  [string]$NodeBin = $env:NODE_BIN,
  [string]$PythonBin = $env:PYTHON_BIN
)
$ErrorActionPreference = "Stop"
$Root = Split-Path -Parent $MyInvocation.MyCommand.Path
if (-not $PythonBin) { $PythonBin = "python" }
if (-not $NodeBin) { $NodeBin = "node" }
if (-not $env:DATABASE_URL) { $env:DATABASE_URL = "postgresql+asyncpg://postgres:clawhunt123@127.0.0.1:5433/receipt_hub" }
if (-not $env:MEDIA_ROOT) { $env:MEDIA_ROOT = Join-Path $Root "api\media" }

Write-Output "[1/3] alembic upgrade head"
Push-Location (Join-Path $Root "api")
& $PythonBin -m alembic upgrade head
Pop-Location
Write-Output "[2/3] python -m app.seed"
$env:PYTHONPATH = Join-Path $Root "api"
Push-Location (Join-Path $Root "api")
& $PythonBin -m app.seed
Pop-Location
Write-Output "[3/3] verifier on branch $Branch"
& $PythonBin (Join-Path $Root "verifier\run_verifier.py") --branch $Branch --node-bin $NodeBin

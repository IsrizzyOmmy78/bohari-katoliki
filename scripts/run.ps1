# One-command local runner: MySQL -> migrations -> seed -> dev server.
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$python = Join-Path $root ".venv\Scripts\python.exe"
$manage = Join-Path $root "manage.py"

if (-not (Test-Path -LiteralPath $python)) {
    throw "Virtual environment not found. Run: python -m venv .venv; .\.venv\Scripts\pip install -r requirements.txt"
}

& (Join-Path $PSScriptRoot "start_mysql.ps1")
& $python $manage migrate
& $python $manage seed_shop
Write-Host "Starting Django at http://127.0.0.1:8000/"
& $python $manage runserver 127.0.0.1:8000

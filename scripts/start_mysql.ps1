# Starts the bundled portable MySQL 8.4 server on 127.0.0.1:3307.
# No admin rights required. Data is stored in .mysql/mysql-8.4.9-winx64/data.
$ErrorActionPreference = "Stop"

$root = Split-Path -Parent $PSScriptRoot
$base = Join-Path $root ".mysql\mysql-8.4.9-winx64"
$data = Join-Path $base "data"
$mysqld = Join-Path $base "bin\mysqld.exe"
$mysql = Join-Path $base "bin\mysql.exe"
$mysqladmin = Join-Path $base "bin\mysqladmin.exe"

if (-not (Test-Path -LiteralPath $mysqld)) {
    throw "Portable MySQL not found at $base. See README.md for installation steps."
}

if (-not (Test-Path -LiteralPath $data)) {
    Write-Host "Initializing MySQL data directory..."
    & $mysqld --initialize-insecure --basedir=$base --datadir=$data --console
}

& $mysqladmin -u root -h 127.0.0.1 -P 3307 ping 2>$null | Out-Null
if ($LASTEXITCODE -eq 0) {
    Write-Host "MySQL is already running on port 3307."
} else {
    Write-Host "Starting MySQL on port 3307..."
    Start-Process -FilePath $mysqld `
        -ArgumentList "--basedir=$base", "--datadir=$data", "--port=3307", `
            "--bind-address=127.0.0.1", "--mysqlx=0", "--console" `
        -RedirectStandardOutput (Join-Path $base "server.out.log") `
        -RedirectStandardError (Join-Path $base "server.err.log") `
        -WindowStyle Hidden
    Start-Sleep -Seconds 6
    & $mysqladmin -u root -h 127.0.0.1 -P 3307 ping
    if ($LASTEXITCODE -ne 0) {
        throw "MySQL failed to start. Check .mysql\mysql-8.4.9-winx64\server.err.log"
    }
}

& $mysql -u root -h 127.0.0.1 -P 3307 -e "CREATE DATABASE IF NOT EXISTS bohari_katoliki CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci;"
Write-Host "Database 'bohari_katoliki' is ready."

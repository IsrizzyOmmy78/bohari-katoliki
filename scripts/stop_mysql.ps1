# Stops the bundled portable MySQL server.
$root = Split-Path -Parent $PSScriptRoot
$base = Join-Path $root ".mysql\mysql-8.4.9-winx64"
$mysqladmin = Join-Path $base "bin\mysqladmin.exe"

if (-not (Test-Path -LiteralPath $mysqladmin)) {
    Write-Host "Portable MySQL is not installed."
    exit 0
}

& $mysqladmin -u root -h 127.0.0.1 -P 3307 shutdown 2>$null
if ($LASTEXITCODE -eq 0) {
    Write-Host "MySQL stopped."
} else {
    Write-Host "MySQL was not running."
}

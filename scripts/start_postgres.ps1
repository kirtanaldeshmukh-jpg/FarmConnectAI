$ErrorActionPreference = "Stop"
$PgBin = Join-Path $PSScriptRoot "..\.postgres\pgsql\bin"
$PgData = Join-Path $PSScriptRoot "..\.postgres\data"
$PgLog = Join-Path $PSScriptRoot "..\.postgres\postgres.log"

if (-not (Test-Path (Join-Path $PgBin "pg_ctl.exe"))) {
    Write-Error "Portable PostgreSQL binaries not found at $PgBin"
    exit 1
}

if (-not (Test-Path $PgData)) {
    Write-Host "Initializing PostgreSQL data cluster..."
    $pwFile = Join-Path $PSScriptRoot "..\.postgres\pw.tmp"
    Set-Content -Path $pwFile -Value "postgres" -NoNewline
    & (Join-Path $PgBin "initdb.exe") -D $PgData -U postgres --auth=scram-sha-256 --pwfile=$pwFile -E UTF8
    Remove-Item $pwFile -Force
}

Write-Host "Starting PostgreSQL 16 on localhost:5432..."
& (Join-Path $PgBin "pg_ctl.exe") -D $PgData -l $PgLog -o "-p 5432" start
& (Join-Path $PgBin "pg_isready.exe") -h 127.0.0.1 -p 5432 -U postgres

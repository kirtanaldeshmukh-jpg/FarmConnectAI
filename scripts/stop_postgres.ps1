$PgBin = Join-Path $PSScriptRoot "..\.postgres\pgsql\bin"
$PgData = Join-Path $PSScriptRoot "..\.postgres\data"
if (Test-Path (Join-Path $PgBin "pg_ctl.exe")) {
    & (Join-Path $PgBin "pg_ctl.exe") -D $PgData stop -m fast
}

<#
.SYNOPSIS
    Genera un backup comprimido (pg_dump -Fc) de la base de datos PostgreSQL de APP_FARMACIA,
    elimina copias antiguas y opcionalmente replica el backup a una carpeta espejo (OneDrive/pendrive).
.EXAMPLE
    .\backup_postgres.ps1 -Database "farmacia" -PgUser "farmacia" -PgPassword "mi_clave"
    .\backup_postgres.ps1 -BackupDir "C:\Backups\APP_FARMACIA" -MirrorDir "D:\Backups_Farma" -RetentionDays 30
#>
param(
    [string]$PgHost = "127.0.0.1",
    [int]$PgPort = 5432,
    [string]$Database = "farmacia",
    [string]$PgUser = "farmacia",
    [string]$PgPassword = "",
    [string]$PgBinDir = "",
    [string]$BackupDir = "C:\Backups\APP_FARMACIA",
    [string]$MirrorDir = "",
    [int]$RetentionDays = 30
)

$ErrorActionPreference = "Stop"

function Find-PgDump {
    param([string]$CustomBinDir)
    if ($CustomBinDir -ne "") {
        $candidate = Join-Path $CustomBinDir "pg_dump.exe"
        if (Test-Path $candidate) { return $candidate }
    }
    $cmd = Get-Command "pg_dump.exe" -ErrorAction SilentlyContinue
    if ($cmd) { return $cmd.Source }

    foreach ($ver in @("17", "16", "15", "14", "13")) {
        $candidate = "C:\Program Files\PostgreSQL\$ver\bin\pg_dump.exe"
        if (Test-Path $candidate) { return $candidate }
    }
    throw "No se encontro pg_dump.exe. Instale PostgreSQL o indique -PgBinDir."
}

$pgDump = Find-PgDump -CustomBinDir $PgBinDir

if (-not (Test-Path $BackupDir)) {
    New-Item -ItemType Directory -Path $BackupDir -Force | Out-Null
}

$timestamp = Get-Date -Format "yyyyMMdd_HHmmss"
$outFile = Join-Path $BackupDir ("{0}_{1}.dump" -f $Database, $timestamp)

$previousPgPass = $env:PGPASSWORD
try {
    if ($PgPassword -ne "") {
        $env:PGPASSWORD = $PgPassword
    }
    Write-Host "Ejecutando backup de '$Database' hacia $outFile..." -ForegroundColor Cyan
    & $pgDump -h $PgHost -p $PgPort -U $PgUser -F c -b -f $outFile $Database
    if ($LASTEXITCODE -ne 0) {
        throw "pg_dump fallo con codigo de salida $LASTEXITCODE"
    }
} finally {
    $env:PGPASSWORD = $previousPgPass
}

Write-Host "[OK] Backup creado: $outFile" -ForegroundColor Green

if ($MirrorDir -ne "") {
    if (-not (Test-Path $MirrorDir)) {
        New-Item -ItemType Directory -Path $MirrorDir -Force | Out-Null
    }
    Copy-Item -Path $outFile -Destination $MirrorDir -Force
    Write-Host "[OK] Copia espejo guardada en: $MirrorDir" -ForegroundColor Green
}

$cutoff = (Get-Date).AddDays(-$RetentionDays)
$oldFiles = Get-ChildItem -Path $BackupDir -Filter "*.dump" | Where-Object { $_.LastWriteTime -lt $cutoff }
foreach ($f in $oldFiles) {
    Remove-Item -Path $f.FullName -Force
    Write-Host "Eliminado backup vencido: $($f.Name)" -ForegroundColor DarkGray
}

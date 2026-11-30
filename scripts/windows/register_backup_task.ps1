#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Programa un backup diario automatico de PostgreSQL en el Programador de Tareas de Windows 10/11.
.EXAMPLE
    .\register_backup_task.ps1 -TriggerTime "21:30" -PgUser "farmacia" -PgPassword "mi_clave" -BackupDir "C:\Backups\APP_FARMACIA"
#>
param(
    [string]$TaskName = "APP_FARMACIA_Backup_Diario",
    [string]$TriggerTime = "21:30",
    [string]$Database = "farmacia",
    [string]$PgUser = "farmacia",
    [string]$PgPassword = "",
    [string]$BackupDir = "C:\Backups\APP_FARMACIA",
    [string]$MirrorDir = "",
    [int]$RetentionDays = 30
)

$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$backupScript = Join-Path $scriptDir "backup_postgres.ps1"
if (-not (Test-Path $backupScript)) {
    throw "No se encontro $backupScript"
}

$argList = @(
    "-NoProfile",
    "-ExecutionPolicy", "Bypass",
    "-File", "`"$backupScript`"",
    "-Database", "`"$Database`"",
    "-PgUser", "`"$PgUser`"",
    "-BackupDir", "`"$BackupDir`"",
    "-RetentionDays", "$RetentionDays"
)
if ($PgPassword -ne "") {
    $argList += @("-PgPassword", "`"$PgPassword`"")
}
if ($MirrorDir -ne "") {
    $argList += @("-MirrorDir", "`"$MirrorDir`"")
}

$arguments = $argList -join " "

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

$action = New-ScheduledTaskAction -Execute "powershell.exe" -Argument $arguments
$trigger = New-ScheduledTaskTrigger -Daily -At $TriggerTime
$principal = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Backup diario automatico de PostgreSQL para APP_FARMACIA." | Out-Null

Write-Host "[OK] Tarea '$TaskName' programada todos los dias a las $TriggerTime." -ForegroundColor Green

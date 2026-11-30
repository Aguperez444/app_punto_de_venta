#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Registra el servidor FastAPI de APP_FARMACIA en el Programador de Tareas de Windows 10/11
    para que arranque automaticamente al encender la PC Principal (sin necesidad de iniciar sesion)
    y se reinicie ante fallos.
.EXAMPLE
    .\register_api_task.ps1 -ApiDir "C:\Program Files\APP_FARMACIA\api"
    .\register_api_task.ps1 -PythonExe "C:\APP_FARMACIA\.venv\Scripts\python.exe" -WorkDir "C:\APP_FARMACIA"
#>
param(
    [string]$TaskName = "APP_FARMACIA_API",
    [string]$ApiDir = "C:\Program Files\APP_FARMACIA\api",
    [string]$PythonExe = "",
    [string]$WorkDir = "",
    [int]$ApiPort = 8000
)

$ErrorActionPreference = "Stop"

if ($PythonExe -ne "") {
    if (-not (Test-Path $PythonExe)) {
        throw "No se encontro PythonExe en: $PythonExe"
    }
    $exePath = $PythonExe
    $arguments = "-m app.runners.run_api --host 0.0.0.0 --port $ApiPort"
    $workingDirectory = if ($WorkDir -ne "") { $WorkDir } else { Split-Path -Parent (Split-Path -Parent (Split-Path -Parent $PythonExe)) }
} else {
    $exePath = Join-Path $ApiDir "APP_FARMACIA_API.exe"
    if (-not (Test-Path $exePath)) {
        throw "No se encontro $exePath. Instale el componente Servidor o indique -PythonExe."
    }
    $arguments = "--host 0.0.0.0 --port $ApiPort"
    $workingDirectory = $ApiDir
}

$envFile = Join-Path $workingDirectory ".env"
if (-not (Test-Path $envFile)) {
    Write-Host "[AVISO] No se encontro $envFile. Cree el archivo .env con DATABASE_URL antes de usar en produccion." -ForegroundColor Yellow
}

$existing = Get-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
if ($existing) {
    Stop-ScheduledTask -TaskName $TaskName -ErrorAction SilentlyContinue
    Unregister-ScheduledTask -TaskName $TaskName -Confirm:$false
}

$action = New-ScheduledTaskAction -Execute $exePath -Argument $arguments -WorkingDirectory $workingDirectory
$trigger = New-ScheduledTaskTrigger -AtStartup
$principal = New-ScheduledTaskPrincipal -UserId "NT AUTHORITY\SYSTEM" -LogonType ServiceAccount -RunLevel Highest
$settings = New-ScheduledTaskSettingsSet `
    -AllowStartIfOnBatteries `
    -DontStopIfGoingOnBatteries `
    -StartWhenAvailable `
    -RestartCount 3 `
    -RestartInterval (New-TimeSpan -Minutes 1) `
    -ExecutionTimeLimit ([TimeSpan]::Zero) `
    -MultipleInstances IgnoreNew

Register-ScheduledTask `
    -TaskName $TaskName `
    -Action $action `
    -Trigger $trigger `
    -Principal $principal `
    -Settings $settings `
    -Description "Servidor REST FastAPI de APP_FARMACIA (arranque automatico en PC Principal)." | Out-Null

Write-Host "[OK] Tarea '$TaskName' registrada para iniciar con Windows." -ForegroundColor Green
Write-Host "Iniciando servicio FastAPI..." -ForegroundColor Cyan
Start-ScheduledTask -TaskName $TaskName

Start-Sleep -Seconds 4
try {
    $resp = Invoke-RestMethod -Uri "http://127.0.0.1:$ApiPort/api/v1/health" -TimeoutSec 5
    Write-Host "[OK] FastAPI respondiendo: status=$($resp.status), database=$($resp.database), version=$($resp.version)" -ForegroundColor Green
} catch {
    Write-Host "[AVISO] La tarea inicio pero http://127.0.0.1:$ApiPort/api/v1/health aun no respondio. Revise $envFile y los logs." -ForegroundColor Yellow
}

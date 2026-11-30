#Requires -RunAsAdministrator
<#
.SYNOPSIS
    Configura Windows Defender Firewall en la PC Principal (Windows 10/11) para permitir
    conexiones LAN a PostgreSQL (5432), FastAPI (8000) y opcionalmente Next.js (3000).
.EXAMPLE
    .\configure_firewall.ps1
    .\configure_firewall.ps1 -RemoteAddress "192.168.1.0/24" -IncludeNextJs
#>
param(
    [int]$PostgresPort = 5432,
    [int]$ApiPort = 8000,
    [int]$NextJsPort = 3000,
    [string]$RemoteAddress = "LocalSubnet",
    [switch]$IncludeNextJs,
    [switch]$EnsurePrivateProfile
)

$ErrorActionPreference = "Stop"

if ($EnsurePrivateProfile) {
    Write-Host "Verificando perfil de red activo..." -ForegroundColor Cyan
    $profiles = Get-NetConnectionProfile | Where-Object { $_.NetworkCategory -eq "Public" }
    foreach ($p in $profiles) {
        Write-Host "Cambiando adaptador '$($p.InterfaceAlias)' de Public a Private..." -ForegroundColor Yellow
        Set-NetConnectionProfile -InterfaceIndex $p.InterfaceIndex -NetworkCategory Private
    }
}

function Set-InboundLanRule {
    param(
        [string]$RuleName,
        [int]$Port,
        [string]$Subnet
    )

    $existing = Get-NetFirewallRule -DisplayName $RuleName -ErrorAction SilentlyContinue
    if ($existing) {
        Remove-NetFirewallRule -DisplayName $RuleName
    }

    New-NetFirewallRule `
        -DisplayName $RuleName `
        -Direction Inbound `
        -Action Allow `
        -Protocol TCP `
        -LocalPort $Port `
        -RemoteAddress $Subnet `
        -Profile Private `
        -Description "Regla creada por APP_FARMACIA para acceso exclusivo en red local (LAN)." | Out-Null

    Write-Host "[OK] Regla '$RuleName' habilitada (TCP $Port, Perfil: Private, Origen: $Subnet)" -ForegroundColor Green
}

Set-InboundLanRule -RuleName "APP_FARMACIA - PostgreSQL LAN" -Port $PostgresPort -Subnet $RemoteAddress
Set-InboundLanRule -RuleName "APP_FARMACIA - FastAPI LAN" -Port $ApiPort -Subnet $RemoteAddress

if ($IncludeNextJs) {
    Set-InboundLanRule -RuleName "APP_FARMACIA - Next.js Web LAN" -Port $NextJsPort -Subnet $RemoteAddress
}

Write-Host ""
Write-Host "Firewall configurado correctamente. Solo se permiten conexiones desde '$RemoteAddress' en red Privada." -ForegroundColor Green

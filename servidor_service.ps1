<# 
.SYNOPSIS
    Inicia Bingo Pirámide 777 como servicio persistente en Windows
.DESCRIPTION
    Ejecuta el servidor Python en segundo plano. 
    Se mantiene corriendo aunque cierres la terminal/teléfono.
#>

param(
    [string]$ProjectPath = "C:\Users\sa\Desktop\bingopiramide777",
    [int]$Port = 8000,
    [switch]$InstallService,
    [switch]$RemoveService,
    [switch]$StartService,
    [switch]$StopService
)

$ServiceName = "BingoPiramide777"
$DisplayName = "Bingo Pirámide 777 Server"
$PythonExe = (Get-Command python -ErrorAction SilentlyContinue).Source
if (-not $PythonExe) { $PythonExe = "python" }

# Cargar variables de entorno
function Cargar-Env {
    param([string]$EnvFile)
    if (Test-Path $EnvFile) {
        Get-Content $EnvFile | ForEach-Object {
            if ($_ -match "^([^#=]+)=(.*)$") {
                $key = $matches[1].Trim()
                $val = $matches[2].Trim().Trim('"').Trim("'")
                if ($key -and -not [Environment]::GetEnvironmentVariable($key)) {
                    [Environment]::SetEnvironmentVariable($key, $val, "Process")
                }
            }
        }
    }
}

Cargar-Env "$ProjectPath\.env"

if ($InstallService) {
    $NssmPath = "C:\Program Files\NSSM\nssm.exe"
    if (-not (Test-Path $NssmPath)) {
        Write-Warning "NSSM no encontrado. Instala NSSM o usa el modo simple."
        Write-Host "Descarga: https://nssm.cc/download"
        exit 1
    }
    
    & $NssmPath install $ServiceName $PythonExe "-m web.servidor"
    & $NssmPath set $ServiceName AppDirectory $ProjectPath
    & $NssmPath set $ServiceName DisplayName $DisplayName
    & $NssmPath set $ServiceName Description "Servidor Bingo Pirámide 777"
    & $NssmPath set $ServiceName Start SERVICE_AUTO_START
    & $NssmPath set $ServiceName AppStdout "$ProjectPath\logs\servidor.log"
    & $NssmPath set $ServiceName AppStderr "$ProjectPath\logs\servidor_error.log"
    & $NssmPath set $ServiceName AppRotateFiles 1
    & $NssmPath set $ServiceName AppRotateBytes 10485760
    
    $envVars = @()
    Get-Content "$ProjectPath\.env" | ForEach-Object {
        if ($_ -match "^([^#=]+)=(.*)$") {
            $envVars += "$($matches[1].Trim())=$($matches[2].Trim())"
        }
    }
    $envString = $envVars -join "`n"
    & $NssmPath set $ServiceName AppEnvironmentExtra $envString
    
    Write-Host "✓ Servicio '$ServiceName' instalado. Inicia con: net start $ServiceName"
    exit 0
}

if ($RemoveService) {
    $NssmPath = "C:\Program Files\NSSM\nssm.exe"
    if (Test-Path $NssmPath) {
        & $NssmPath stop $ServiceName 2>$null
        & $NssmPath remove $ServiceName confirm
        Write-Host "✓ Servicio '$ServiceName' eliminado."
    } else {
        Write-Warning "NSSM no encontrado."
    }
    exit 0
}

if ($StartService) {
    net start $ServiceName
    exit 0
}

if ($StopService) {
    net stop $ServiceName
    exit 0
}

Write-Host "Iniciando Bingo Pirámide 777 en puerto $Port..."
Write-Host "Directorio: $ProjectPath"
Write-Host "Para detener: Ctrl+C o cierra esta ventana"
Write-Host ""

Set-Location $ProjectPath
$logFile = "$ProjectPath\logs\servidor_$(Get-Date -Format "yyyyMMdd_HHmmss").log"
New-Item -ItemType Directory -Force -Path "$ProjectPath\logs" | Out-Null

$proc = Start-Process -FilePath $PythonExe -ArgumentList "-m web.servidor" `
    -WorkingDirectory $ProjectPath `
    -RedirectStandardOutput $logFile `
    -RedirectStandardError "$ProjectPath\logs\servidor_error.log" `
    -PassThru

Write-Host "✓ Servidor iniciado (PID: $($proc.Id))"
Write-Host "✓ Logs: $logFile"
Write-Host ""
Write-Host "Para mantenerlo corriendo al cerrar esta ventana:"
Write-Host "  1. Instala NSSM y usa: .\servidor_service.ps1 -InstallService"
Write-Host "  2. O usa: .\iniciar_servidor.bat en el Inicio de Windows"
Write-Host ""
Write-Host "Presiona Enter para detener el servidor..."
Read-Host | Out-Null

Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
Write-Host "Servidor detenido."
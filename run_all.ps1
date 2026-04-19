#Requires -Version 5.1
[CmdletBinding()]
param(
    [ValidateSet('Web', 'Desktop')]
    [string]$Mode            = 'Web',
    [int]   $ApiPort         = 8000,
    [switch]$SkipBrowserOpen
)

Set-StrictMode -Version Latest
$ErrorActionPreference = 'SilentlyContinue'

# -- Paths ---------------------------------------------------------------------
$ROOT        = $PSScriptRoot
$API_DIR     = Join-Path $ROOT 'api'
$WEB_DIR     = Join-Path $ROOT 'web-ui'
$DESKTOP_DIR = Join-Path $ROOT 'desktop-app'

$script:SpawnedPIDs = [System.Collections.Generic.List[int]]::new()

# -- Console helpers -----------------------------------------------------------
function Write-Banner {
    Clear-Host
    Write-Host ""
    Write-Host "  ============================================================" -ForegroundColor Cyan
    Write-Host "       Oracle Monitor  --  Monorepo Orchestrator              " -ForegroundColor Cyan
    Write-Host "  ============================================================" -ForegroundColor Cyan
    Write-Host "  Mode : $Mode" -ForegroundColor White
    Write-Host "  API  : http://localhost:$ApiPort" -ForegroundColor White
    Write-Host ""
}

function Write-Step ([string]$m) { Write-Host "  >> $m" -ForegroundColor Cyan   }
function Write-Ok   ([string]$m) { Write-Host "  OK $m" -ForegroundColor Green  }
function Write-Warn ([string]$m) { Write-Host "  !! $m" -ForegroundColor Yellow }
function Write-Fail ([string]$m) { Write-Host "  XX $m" -ForegroundColor Red    }
function Write-Dim  ([string]$m) { Write-Host "  $m"    -ForegroundColor DarkGray }

# -- Prerequisite checks -------------------------------------------------------
function Test-Cmd ([string]$c) { return ($null -ne (Get-Command $c -ErrorAction SilentlyContinue)) }

function Resolve-PythonExe {
    $candidates = @(
        (Join-Path $API_DIR '.venv\Scripts\python.exe'),
        (Join-Path $API_DIR  'venv\Scripts\python.exe'),
        (Join-Path $ROOT     '.venv\Scripts\python.exe')
    )
    foreach ($p in $candidates) { if (Test-Path $p) { return $p } }
    return 'python'
}

function Assert-Prerequisites {
    Write-Step 'Checking prerequisites...'
    $ok = $true

    $script:PythonExe = Resolve-PythonExe
    if ($script:PythonExe -eq 'python' -and -not (Test-Cmd 'python')) {
        Write-Fail 'python not found. Install Python 3.9+ and add it to PATH.'
        $ok = $false
    } else {
        Write-Ok "Python -> $($script:PythonExe)"
    }

    $uvCheck = & $script:PythonExe -m uvicorn --version 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Warn 'uvicorn not found. Run: pip install -r api/requirements.txt'
        $ok = $false
    } else {
        Write-Ok "uvicorn -> $($uvCheck -replace 'Running uvicorn ','')"
    }

    if (-not (Test-Cmd 'npm')) {
        Write-Fail 'npm not found. Install Node.js LTS from https://nodejs.org'
        $ok = $false
    } else {
        Write-Ok "npm -> $(npm --version 2>&1)"
    }

    $envFile = Join-Path $API_DIR '.env'
    if (-not (Test-Path $envFile)) {
        Write-Warn '.env not found at api/.env -- Oracle connection will fail at runtime.'
        Write-Dim  'Copy .env.example -> api/.env and fill in DB_USER / DB_PASSWORD / DB_DSN'
    } else {
        Write-Ok '.env found'
    }

    if ($Mode -eq 'Web' -and -not (Test-Path (Join-Path $WEB_DIR 'node_modules'))) {
        Write-Step 'Installing web-ui dependencies (first run)...'
        Push-Location $WEB_DIR ; npm install --silent ; Pop-Location
        Write-Ok 'web-ui node_modules installed'
    }

    if ($Mode -eq 'Desktop' -and -not (Test-Path (Join-Path $DESKTOP_DIR 'node_modules'))) {
        Write-Step 'Installing desktop-app dependencies (first run)...'
        Push-Location $DESKTOP_DIR ; npm install --silent ; Pop-Location
        Write-Ok 'desktop-app node_modules installed'
    }

    if (-not $ok) {
        Write-Host ""
        Write-Fail 'Fix the issues above and re-run.'
        exit 1
    }
    Write-Host ""
}

# -- Process launcher ----------------------------------------------------------
function Start-Tracked {
    param(
        [string]   $FilePath,
        [string[]] $ArgumentList,
        [string]   $WorkingDirectory,
        [string]   $Label
    )
    $psi                  = New-Object System.Diagnostics.ProcessStartInfo
    $psi.FileName         = $FilePath
    $psi.Arguments        = $ArgumentList -join ' '
    $psi.WorkingDirectory = $WorkingDirectory
    $psi.UseShellExecute  = $false
    $psi.CreateNoWindow   = $false

    $proc = [System.Diagnostics.Process]::Start($psi)
    if ($null -eq $proc) { Write-Fail "Failed to start $Label"; return $null }

    $script:SpawnedPIDs.Add($proc.Id)
    Write-Ok "$Label started (PID $($proc.Id))"
    return $proc
}

function Start-Api {
    Write-Step 'Starting FastAPI (uvicorn)...'
    return Start-Tracked -FilePath $script:PythonExe `
        -ArgumentList @('-m','uvicorn','main:app','--host','0.0.0.0','--port',$ApiPort,'--reload') `
        -WorkingDirectory $API_DIR `
        -Label "FastAPI :$ApiPort"
}

function Start-WebUI {
    Write-Step 'Starting Vite dev server...'
    return Start-Tracked -FilePath 'npm' `
        -ArgumentList @('run','dev') `
        -WorkingDirectory $WEB_DIR `
        -Label 'Vite  :5173'
}

function Start-Desktop {
    Write-Step 'Launching Electron desktop app...'
    return Start-Tracked -FilePath 'npm' `
        -ArgumentList @('start') `
        -WorkingDirectory $DESKTOP_DIR `
        -Label 'Electron (desktop)'
}

# -- Health check --------------------------------------------------------------
function Wait-ForApi {
    Write-Step "Waiting for API on port $ApiPort"
    Start-Sleep -Seconds 4          # dar tiempo a uvicorn para iniciar el proceso hijo
    $url     = "http://localhost:$ApiPort/api/v1/health"
    $timeout = 90
    $elapsed = 0
    while ($elapsed -lt $timeout) {
        try {
            $r = Invoke-WebRequest $url -UseBasicParsing -TimeoutSec 2 -ErrorAction Stop
            if ($r.StatusCode -in 200,503) {
                Write-Ok "API responding (HTTP $($r.StatusCode))"
                return
            }
        } catch { }
        Start-Sleep -Seconds 1
        $elapsed++
        Write-Host '.' -NoNewline -ForegroundColor DarkGray
    }
    Write-Host ""
    Write-Warn "API did not respond within ${timeout}s -- it may still be starting."
}

# -- Cleanup -------------------------------------------------------------------
function Stop-AllProcesses {
    Write-Host ""
    Write-Step 'Shutting down services...'
    foreach ($pid in $script:SpawnedPIDs) {
        & taskkill /T /F /PID $pid 2>&1 | Out-Null
        Write-Ok "Killed process tree PID $pid"
    }
    Write-Ok 'All services stopped.'
    Write-Host ""
}

# -- Main ----------------------------------------------------------------------
Write-Banner
Assert-Prerequisites

try {
    $apiProc = Start-Api
    Wait-ForApi
    Write-Host ""

    switch ($Mode) {
        'Desktop' {
            $frontProc = Start-Desktop
            Write-Host ""
            Write-Ok  'Oracle Monitor desktop app is running.'
            Write-Dim 'Close the Electron window to stop the desktop app.'
        }
        default {
            $frontProc = Start-WebUI
            Write-Host ""
            if (-not $SkipBrowserOpen) {
                Start-Sleep -Seconds 3
                Start-Process "http://localhost:5173"
            }
            Write-Ok  "Dashboard --> http://localhost:5173"
            Write-Ok  "API Docs  --> http://localhost:$ApiPort/docs"
        }
    }

    Write-Host ""
    Write-Host "  ------------------------------------------------------------" -ForegroundColor DarkGray
    Write-Host "  Press Ctrl+C to stop all services cleanly." -ForegroundColor Yellow
    Write-Host "  ------------------------------------------------------------" -ForegroundColor DarkGray
    Write-Host ""

    while ($true) {
        Start-Sleep -Seconds 5
        if ($null -ne $apiProc -and $apiProc.HasExited) {
            Write-Fail "FastAPI exited unexpectedly (code $($apiProc.ExitCode))."
            break
        }
        if ($null -ne $frontProc -and $frontProc.HasExited) {
            Write-Warn "$Mode frontend exited (code $($frontProc.ExitCode))."
            break
        }
    }

} finally {
    Stop-AllProcesses
}

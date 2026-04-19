#Requires -Version 5.1
[CmdletBinding()]
param(
    [switch]$CreateVenv
)

$ErrorActionPreference = 'Stop'
$ROOT = $PSScriptRoot

function Write-Step ([string]$m) { Write-Host "  >> $m" -ForegroundColor Cyan   }
function Write-Ok   ([string]$m) { Write-Host "  OK $m" -ForegroundColor Green  }
function Write-Warn ([string]$m) { Write-Host "  !! $m" -ForegroundColor Yellow }
function Write-Fail ([string]$m) { Write-Host "  XX $m" -ForegroundColor Red    }

Write-Host ""
Write-Host "  Oracle Monitor -- Setup" -ForegroundColor Cyan
Write-Host ""

# -- .env ----------------------------------------------------------------------
$envDest = Join-Path (Join-Path $ROOT 'api') '.env'
if (-not (Test-Path $envDest)) {
    Write-Step 'Creating api/.env from .env.example...'
    Copy-Item (Join-Path $ROOT '.env.example') $envDest
    Write-Ok  'api/.env created -- fill in DB_USER, DB_PASSWORD, DB_DSN before running.'
} else {
    Write-Ok  'api/.env already exists'
}

# -- Python venv (optional) ----------------------------------------------------
$pythonExe = 'python'
if ($CreateVenv) {
    Write-Step 'Creating Python virtual environment in api/.venv...'
    Push-Location (Join-Path $ROOT 'api')
    & python -m venv .venv
    $pythonExe = Join-Path $ROOT 'api' '.venv\Scripts\python.exe'
    Pop-Location
    Write-Ok '.venv created'
}

# -- Python dependencies -------------------------------------------------------
Push-Location (Join-Path $ROOT 'api')

Write-Step 'Installing Python dependencies (requirements.txt)...'
& $pythonExe -m pip install -r requirements.txt --quiet
$pipResult = $LASTEXITCODE

if ($pipResult -ne 0) {
    Write-Warn 'Full install failed (python-oracledb not available for this Python).'
    Write-Step 'Falling back to requirements-mock.txt (no Oracle driver)...'

    & $pythonExe -m pip install -r requirements-mock.txt --quiet
    if ($LASTEXITCODE -ne 0) { Pop-Location; Write-Fail 'pip install failed'; exit 1 }

    # Activa MOCK_DB automaticamente en api/.env
    $envContent = Get-Content $envDest -Raw
    if ($envContent -notmatch '(?m)^\s*MOCK_DB\s*=') {
        Add-Content $envDest "`nMOCK_DB=true"
    } else {
        $envContent = $envContent -replace '(?m)^\s*MOCK_DB\s*=.*$', 'MOCK_DB=true'
        Set-Content $envDest $envContent
    }
    Write-Ok 'requirements-mock.txt installed -- MOCK_DB=true set in api/.env'
} else {
    Write-Ok 'Python dependencies installed (full, with Oracle driver)'
}

Pop-Location

# -- Node: web-ui --------------------------------------------------------------
Write-Step 'Installing web-ui Node.js dependencies...'
Push-Location (Join-Path $ROOT 'web-ui')
npm install --silent
if ($LASTEXITCODE -ne 0) { Write-Fail 'npm install failed for web-ui'; exit 1 }
Pop-Location
Write-Ok 'web-ui node_modules ready'

# -- Node: desktop-app ---------------------------------------------------------
Write-Step 'Installing desktop-app Node.js dependencies...'
Push-Location (Join-Path $ROOT 'desktop-app')
npm install --silent
if ($LASTEXITCODE -ne 0) { Write-Fail 'npm install failed for desktop-app'; exit 1 }
Pop-Location
Write-Ok 'desktop-app node_modules ready'

Write-Host ""
Write-Host "  Setup complete." -ForegroundColor Green
Write-Host "  Edit api/.env with your Oracle credentials, then run:" -ForegroundColor DarkGray
Write-Host "    .\run_all.ps1                  # Web dashboard" -ForegroundColor White
Write-Host "    .\run_all.ps1 -Mode Desktop    # Desktop app" -ForegroundColor White
Write-Host ""

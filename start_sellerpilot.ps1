# SellerPilot AI - PowerShell Startup Script
$ErrorActionPreference = "Stop"
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "          SELLERPILOT AI - MEESHO SELLER SUITE           " -ForegroundColor Cyan
Write-Host "                 Version 1.0.2 (Production)             " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

# 1. Folders
$Folders = @("data", "data\images", "data\backups", "data\exports")
foreach ($f in $Folders) {
    if (-not (Test-Path $f)) { New-Item -ItemType Directory -Path $f | Out-Null }
}

# 2. Check running
$PidFile = "data\sellerpilot.pid"
if (Test-Path $PidFile) {
    $OldPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($OldPid -and (Get-Process -Id $OldPid -ErrorAction SilentlyContinue)) {
        Write-Host "[INFO] SellerPilot is already running (PID $OldPid)." -ForegroundColor Yellow
        Start-Process "http://127.0.0.1:8000"
        exit 0
    } else {
        Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
    }
}

# 3. Database Migration
Write-Host "[1/4] Running statutory schema migrations..." -ForegroundColor Gray
python -c "from backend.database import init_db; init_db()"

# 4. Vite Frontend Check
if (-not (Test-Path "frontend\dist\index.html")) {
    Write-Host "[2/4] Building production frontend with Vite..." -ForegroundColor Yellow
    cmd.exe /c "cd frontend && npm.cmd run build"
} else {
    Write-Host "[2/4] Production frontend bundle verified." -ForegroundColor Gray
}

# 5. Launch Backend
Write-Host "[3/4] Launching backend server on http://127.0.0.1:8000 ..." -ForegroundColor Gray
$Proc = Start-Process python -ArgumentList "-m uvicorn backend.main:app --host 127.0.0.1 --port 8000" -PassThru -WindowStyle Hidden
Set-Content -Path $PidFile -Value $Proc.Id

# 6. Wait for Health
Write-Host "[4/4] Verifying platform readiness..." -ForegroundColor Gray
$Ready = $false
for ($i = 0; $i -lt 25; $i++) {
    Start-Sleep -Seconds 1
    try {
        $res = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/health" -TimeoutSec 2 -ErrorAction Stop
        if ($res.status -in @("healthy", "degraded")) {
            $Ready = $true
            break
        }
    } catch {}
}

if ($Ready) {
    Write-Host "`n[SUCCESS] SellerPilot AI v1.0 is ONLINE and READY at http://127.0.0.1:8000" -ForegroundColor Green
    Start-Process "http://127.0.0.1:8000"
} else {
    Write-Host "`n[WARNING] Startup timed out. Run .\status_sellerpilot.ps1 to inspect." -ForegroundColor Red
}

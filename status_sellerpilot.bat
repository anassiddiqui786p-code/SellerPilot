@echo off
setlocal enabledelayedexpansion
title SellerPilot AI - System Status

cd /d "%~dp0"

echo ==========================================================
echo           SELLERPILOT AI - PLATFORM STATUS
echo ==========================================================
echo.

if exist "data\sellerpilot.pid" (
    set /p RUNNING_PID=<"data\sellerpilot.pid"
    tasklist /fi "PID eq !RUNNING_PID!" | findstr /i "!RUNNING_PID!" >nul 2>&1
    if !ERRORLEVEL! equ 0 (
        echo [PROCESS STATUS] Running (PID: !RUNNING_PID!)
    ) else (
        echo [PROCESS STATUS] Process !RUNNING_PID! is not active (Stale PID file).
    )
) else (
    echo [PROCESS STATUS] No PID file found.
)

echo.
echo Querying platform health endpoint (http://127.0.0.1:8000/api/health)...
powershell -NoProfile -ExecutionPolicy Bypass -Command "try { $resp = Invoke-RestMethod -Uri 'http://127.0.0.1:8000/api/health' -TimeoutSec 3; Write-Host ('[APPLICATION] ' + $resp.app + ' v' + $resp.version + ' (' + $resp.status + ')'); Write-Host ('[DATABASE]    ' + $resp.database.status + ' | WAL: ' + $resp.database.wal_active + ' | Tables: ' + $resp.database.table_count); Write-Host ('[MEMORY]      ' + $resp.system_resources.process_ram_mb + ' MB RSS RAM'); Write-Host ('[AI ENGINE]   ' + $resp.ai_status.configured_provider + ' (' + $resp.ai_status.gemini.status + ')'); exit 0 } catch { Write-Host '[OFFLINE] Could not reach SellerPilot on 127.0.0.1:8000'; exit 1 }"

echo.
pause

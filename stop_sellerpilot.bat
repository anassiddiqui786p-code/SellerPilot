@echo off
setlocal enabledelayedexpansion
title SellerPilot AI - Stopping Platform

cd /d "%~dp0"

echo ==========================================================
echo           SELLERPILOT AI - SHUTTING DOWN
echo ==========================================================
echo.

set STOPPED=0

if exist "data\sellerpilot.pid" (
    set /p PID_TO_STOP=<"data\sellerpilot.pid"
    echo Stopping recorded SellerPilot process [PID !PID_TO_STOP!]...
    taskkill /F /PID !PID_TO_STOP! >nul 2>&1
    if !ERRORLEVEL! equ 0 (
        echo Process !PID_TO_STOP! terminated successfully.
        set STOPPED=1
    )
    del /f /q "data\sellerpilot.pid" >nul 2>&1
)

:: Also ensure port 8000 is released safely
for /f "tokens=5" %%a in ('netstat -aon ^| findstr /r ":8000 .*LISTENING"') do (
    set P_ON_8000=%%a
    if defined P_ON_8000 (
        echo Freeing port 8000 [PID !P_ON_8000!]...
        taskkill /F /PID !P_ON_8000! >nul 2>&1
        set STOPPED=1
    )
)

if %STOPPED% equ 1 (
    echo [SUCCESS] SellerPilot AI application has stopped cleanly.
) else (
    echo [INFO] No active SellerPilot AI process was found running.
)

echo.
exit /b 0

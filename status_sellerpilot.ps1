# SellerPilot AI - PowerShell Status Script
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "==========================================================" -ForegroundColor Cyan
Write-Host "             SELLERPILOT AI - PLATFORM STATUS            " -ForegroundColor Cyan
Write-Host "==========================================================" -ForegroundColor Cyan

$PidFile = "data\sellerpilot.pid"
if (Test-Path $PidFile) {
    $RunPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($RunPid -and (Get-Process -Id $RunPid -ErrorAction SilentlyContinue)) {
        Write-Host "[PROCESS] Active (PID: $RunPid)" -ForegroundColor Green
    } else {
        Write-Host "[PROCESS] Stale PID file ($RunPid) - process not found" -ForegroundColor Yellow
    }
} else {
    Write-Host "[PROCESS] No active PID file" -ForegroundColor Gray
}

try {
    $diag = Invoke-RestMethod -Uri "http://127.0.0.1:8000/api/system/diagnostics" -TimeoutSec 3 -ErrorAction Stop
    Write-Host "`n[DIAGNOSTICS REPORT]" -ForegroundColor Cyan
    Write-Host "  App:       $($diag.app_name) v$($diag.app_version) ($($diag.status))"
    Write-Host "  Database:  $($diag.database.status) | WAL: $($diag.database.wal_active) | Integrity: $($diag.database.integrity_check)"
    Write-Host "  DB Size:   $($diag.database.file_size_mb) MB"
    Write-Host "  Disk Free: $($diag.disk.free_gb) GB ($($diag.disk.percent_used)% used)"
    Write-Host "  RAM RSS:   $($diag.server.process_ram_mb) MB"
    Write-Host "  AI Engine: $($diag.ai_providers.default_provider) | Gemini: $($diag.ai_providers.gemini.status) | Ollama: $($diag.ai_providers.ollama.status)"
    Write-Host "  Products:  $($diag.table_record_counts.products) | Variants: $($diag.table_record_counts.product_variants) | Orders: $($diag.table_record_counts.orders)"
} catch {
    Write-Host "`n[OFFLINE] Could not reach SellerPilot API on http://127.0.0.1:8000" -ForegroundColor Red
}

# SellerPilot AI - PowerShell Shutdown Script
$ScriptDir = Split-Path -Parent $MyInvocation.MyCommand.Definition
Set-Location $ScriptDir

Write-Host "Shutting down SellerPilot AI..." -ForegroundColor Yellow

$PidFile = "data\sellerpilot.pid"
if (Test-Path $PidFile) {
    $TargetPid = Get-Content $PidFile -ErrorAction SilentlyContinue
    if ($TargetPid) {
        try {
            Stop-Process -Id $TargetPid -Force -ErrorAction SilentlyContinue
            Write-Host "Terminated SellerPilot process [PID $TargetPid]." -ForegroundColor Green
        } catch {}
    }
    Remove-Item $PidFile -Force -ErrorAction SilentlyContinue
}

# Free port 8000 if lingering
$Netstat = netstat -aon | Select-String ":8000 .*LISTENING"
if ($Netstat) {
    foreach ($line in $Netstat) {
        $parts = $line.ToString().Trim() -split '\s+'
        $PortPid = $parts[-1]
        if ($PortPid -and ($PortPid -match '^\d+$')) {
            try {
                Stop-Process -Id $PortPid -Force -ErrorAction SilentlyContinue
                Write-Host "Released port 8000 [PID $PortPid]." -ForegroundColor Green
            } catch {}
        }
    }
}

Write-Host "[SUCCESS] SellerPilot AI has stopped." -ForegroundColor Green

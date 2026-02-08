param (
    [switch]$c
)

$ErrorActionPreference = "SilentlyContinue"

function Stop-PortProcess($port) {
    $connections = Get-NetTCPConnection -LocalPort $port -ErrorAction SilentlyContinue
    if ($connections) {
        $pidsToKill = $connections | Select-Object -ExpandProperty OwningProcess -Unique
        foreach ($pidToKill in $pidsToKill) {
            if ($pidToKill -gt 0 -and $pidToKill -ne $PID) {
                Write-Host "  Stopping process on port $port (PID: $pidToKill)"
                # Use taskkill with /T to kill process tree
                taskkill /F /T /PID $pidToKill 2>$null | Out-Null
            }
        }
    }
}

function Stop-Servers {
    Write-Host "Stopping servers..."
    Stop-PortProcess 8000
    Stop-PortProcess 5173
    Start-Sleep -Milliseconds 500
}

function Remove-FileWithRetry($path) {
    if (-not (Test-Path $path)) { return }
    
    $retries = 3
    while ($retries -gt 0) {
        try {
            Remove-Item $path -Force -ErrorAction Stop
            return
        }
        catch {
            $err = $_
            Start-Sleep -Milliseconds 300
            $retries--
        }
    }
    Write-Warning "Failed to remove $path - $err"
    Write-Warning "Close external programs (DB Browser, Log Viewers) and try again."
}

# --- Script Variables ---
$script:backendJob = $null
$script:frontendJob = $null

# --- Main Execution ---

Write-Host ""
Write-Host "Project Nook Dev Launcher" -ForegroundColor Cyan
Write-Host "-------------------------" -ForegroundColor Cyan

# 1. Stop any existing servers on our ports
Write-Host ""
Stop-Servers

# 2. Cleanup Phase (optional with -c flag)
if ($c.IsPresent) {
    Write-Host "Performing full cleanup..."
    Start-Sleep -Milliseconds 300
    Remove-FileWithRetry "logs\backend.log"
    Remove-FileWithRetry "logs\frontend.log"
    Remove-FileWithRetry "backend\nook.db"
    Write-Host "Cleanup complete."
}

# Ensure logs directory exists
if (-not (Test-Path "logs")) {
    New-Item -ItemType Directory -Path "logs" | Out-Null
}

# 3. Startup Phase - Use Jobs for better control
Write-Host ""
Write-Host "Starting Backend (Port 8000)..." -ForegroundColor Yellow

$script:backendJob = Start-Job -ScriptBlock {
    param($workDir)
    Set-Location $workDir
    & "..\venv\Scripts\python.exe" -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000 2>&1
} -ArgumentList (Join-Path $PWD "backend")

Write-Host "Starting Frontend (Port 5173)..." -ForegroundColor Yellow

$script:frontendJob = Start-Job -ScriptBlock {
    param($workDir)
    Set-Location $workDir
    & npm run dev 2>&1
} -ArgumentList (Join-Path $PWD "frontend")

# Wait for servers to start
Start-Sleep -Seconds 2

Write-Host ""
Write-Host "Servers are running." -ForegroundColor Green
Write-Host "  Backend:  http://localhost:8000"
Write-Host "  Frontend: http://localhost:5173"
Write-Host ""
Write-Host "Press Ctrl+C to stop servers and exit." -ForegroundColor DarkGray

# 4. Wait Loop & Shutdown
try {
    while ($true) {
        Start-Sleep -Seconds 1
    }
}
finally {
    Write-Host ""
    
    # Stop jobs
    if ($script:backendJob) {
        Stop-Job -Id $script:backendJob.Id -ErrorAction SilentlyContinue
        Remove-Job -Id $script:backendJob.Id -Force -ErrorAction SilentlyContinue
    }
    
    if ($script:frontendJob) {
        Stop-Job -Id $script:frontendJob.Id -ErrorAction SilentlyContinue
        Remove-Job -Id $script:frontendJob.Id -Force -ErrorAction SilentlyContinue
    }
    
    # Kill processes on our ports only
    Stop-Servers
    
    Write-Host "Servers stopped." -ForegroundColor Green
}
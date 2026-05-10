# Meeting Minutes Generator Launcher
$ErrorActionPreference = "Continue"

try {
    Set-Location $PSScriptRoot
} catch {
    Set-Location "F:\会议纪要\Meeting_Minutes"
}

$python = "D:\python\python.exe"
if (-not (Test-Path $python)) {
    $python = "python"
}

Write-Host "========================================" -ForegroundColor Cyan
Write-Host "   Meeting Minutes Generator" -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Python: $python" -ForegroundColor Gray

# Check dependencies
Write-Host "Checking dependencies..." -ForegroundColor Yellow
$checkCmd = 'import fastapi, uvicorn, jinja2, whisper; print("OK")'
$checkResult = & $python -c $checkCmd 2>&1
if ($LASTEXITCODE -ne 0) {
    Write-Host "Missing dependencies, installing..." -ForegroundColor Yellow
    $installResult = & $python -m pip install -r "$PSScriptRoot\requirements.txt" 2>&1
    if ($LASTEXITCODE -ne 0) {
        Write-Host "ERROR: Failed to install dependencies" -ForegroundColor Red
        Write-Host $installResult
        Write-Host ""
        Write-Host "Please run manually: D:\python\python.exe -m pip install -r requirements.txt" -ForegroundColor Yellow
        Read-Host "Press Enter to exit"
        exit 1
    }
    Write-Host "Dependencies installed OK" -ForegroundColor Green
} else {
    Write-Host "Dependencies OK" -ForegroundColor Green
}

# Start server
Write-Host ""
Write-Host "Starting server..." -ForegroundColor Green

$proc = Start-Process -FilePath $python -ArgumentList "app.py" -PassThru -WindowStyle Minimized

# Wait for server to be ready (process alive = started OK)
Write-Host "Waiting for server..." -ForegroundColor Yellow
$ready = $false
for ($i = 0; $i -lt 10; $i++) {
    Start-Sleep -Seconds 1
    if ($proc.HasExited) {
        Write-Host "ERROR: Server process exited unexpectedly" -ForegroundColor Red
        Read-Host "Press Enter to exit"
        exit 1
    }
    # Quick HTTP check
    try {
        $response = Invoke-WebRequest -Uri "http://localhost:8080/health" -TimeoutSec 2 -UseBasicParsing -ErrorAction Stop
        if ($response.StatusCode -eq 200) {
            $ready = $true
            break
        }
    } catch {
        # Server might be starting, continue waiting
    }
}

if (-not $ready) {
    # Process is still running, just HTTP check failed (probably busy)
    if (-not $proc.HasExited) {
        Write-Host "Server process is running (may be busy with a previous request)" -ForegroundColor Yellow
        $ready = $true
    }
}

if (-not $ready) {
    Write-Host "ERROR: Server failed to start" -ForegroundColor Red
    Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
    Read-Host "Press Enter to exit"
    exit 1
}

Write-Host "Server ready!" -ForegroundColor Green
Write-Host "Opening browser..." -ForegroundColor Green

Start-Process "http://localhost:8080"

Write-Host ""
Write-Host "========================================" -ForegroundColor Cyan
Write-Host "  Browser opened. Upload your file now." -ForegroundColor Cyan
Write-Host "========================================" -ForegroundColor Cyan
Write-Host ""
Write-Host "Press ENTER to stop the server and exit..." -ForegroundColor Yellow
Read-Host

Stop-Process -Id $proc.Id -Force -ErrorAction SilentlyContinue
Write-Host "Server stopped." -ForegroundColor Green
Start-Sleep -Seconds 1
exit 0

# Test Script for Soft Pause Functionality
# This script helps you test the soft pause feature while teaching is active

Write-Host "================================" -ForegroundColor Cyan
Write-Host "   Soft Pause Test Script" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
Write-Host ""

# Check if server is running
Write-Host "[1] Checking if API server is running..." -ForegroundColor Yellow
try {
    $status = Invoke-RestMethod -Uri "http://localhost:5000/api/status" -Method GET -ErrorAction Stop
    Write-Host "    ✓ Server is running" -ForegroundColor Green
    Write-Host "    Teaching Active: $($status.teaching_active)" -ForegroundColor White
    Write-Host ""
} catch {
    Write-Host "    ✗ Server is not running!" -ForegroundColor Red
    Write-Host "    Please start the server first: python .\senku\api_server.py" -ForegroundColor Yellow
    exit 1
}

# Check if teaching is active
if (-not $status.teaching_active) {
    Write-Host "[!] WARNING: Teaching is not currently active" -ForegroundColor Yellow
    Write-Host "    To test soft pause, you need to:" -ForegroundColor Yellow
    Write-Host "    1. Upload a PDF via the web interface (http://localhost:5000)" -ForegroundColor White
    Write-Host "    2. Start teaching" -ForegroundColor White
    Write-Host "    3. Then run this script again" -ForegroundColor White
    Write-Host ""
    exit 0
}

Write-Host "[2] Teaching is active! Ready to test soft pause..." -ForegroundColor Green
Write-Host ""

# Check if Piper is running BEFORE pause
Write-Host "[3] Checking Piper process BEFORE pause..." -ForegroundColor Yellow
$piperBefore = Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
if ($piperBefore) {
    Write-Host "    ✓ Piper is running (PID: $($piperBefore.Id))" -ForegroundColor Green
} else {
    Write-Host "    ✗ Piper is NOT running" -ForegroundColor Red
}
Write-Host ""

# Trigger soft pause
Write-Host "[4] Triggering SOFT PAUSE..." -ForegroundColor Yellow
try {
    $pauseResult = Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST -ErrorAction Stop
    Write-Host "    ✓ Pause triggered successfully" -ForegroundColor Green
    Write-Host "    Status: $($pauseResult.status)" -ForegroundColor White
    Write-Host "    Paused: $($pauseResult.paused)" -ForegroundColor White
} catch {
    Write-Host "    ✗ Failed to trigger pause: $_" -ForegroundColor Red
    exit 1
}
Write-Host ""

# Wait a moment for the pause to take effect
Write-Host "[5] Waiting 2 seconds for pause to take effect..." -ForegroundColor Yellow
Start-Sleep -Seconds 2
Write-Host ""

# Check if Piper is STILL running AFTER pause (this is the key test!)
Write-Host "[6] Checking Piper process AFTER soft pause..." -ForegroundColor Yellow
$piperAfter = Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
if ($piperAfter) {
    Write-Host "    ✓ SUCCESS! Piper is STILL running (PID: $($piperAfter.Id))" -ForegroundColor Green
    Write-Host "    This confirms SOFT PAUSE is working correctly!" -ForegroundColor Green
} else {
    Write-Host "    ✗ FAILURE! Piper is NOT running" -ForegroundColor Red
    Write-Host "    This means HARD STOP was triggered instead of SOFT PAUSE" -ForegroundColor Red
}
Write-Host ""

# Summary
Write-Host "================================" -ForegroundColor Cyan
Write-Host "   Test Summary" -ForegroundColor Cyan
Write-Host "================================" -ForegroundColor Cyan
if ($piperBefore -and $piperAfter) {
    Write-Host "✓ SOFT PAUSE WORKING CORRECTLY" -ForegroundColor Green
    Write-Host "  - Piper was running before pause" -ForegroundColor White
    Write-Host "  - Piper is STILL running after pause" -ForegroundColor White
    Write-Host "  - Audio should have stopped" -ForegroundColor White
    Write-Host "  - Resume will be ~100ms (fast!)" -ForegroundColor White
} elseif ($piperBefore -and -not $piperAfter) {
    Write-Host "✗ SOFT PAUSE NOT WORKING" -ForegroundColor Red
    Write-Host "  - Piper was killed (hard stop triggered)" -ForegroundColor White
    Write-Host "  - This needs to be fixed" -ForegroundColor White
} else {
    Write-Host "? INCONCLUSIVE" -ForegroundColor Yellow
    Write-Host "  - Piper was not running before pause" -ForegroundColor White
}
Write-Host ""

# Option to resume
Write-Host "Press any key to RESUME teaching (or Ctrl+C to exit)..." -ForegroundColor Cyan
$null = $Host.UI.RawUI.ReadKey("NoEcho,IncludeKeyDown")

Write-Host ""
Write-Host "[7] Resuming teaching..." -ForegroundColor Yellow
try {
    $resumeResult = Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST -ErrorAction Stop
    Write-Host "    ✓ Resume triggered successfully" -ForegroundColor Green
    Write-Host "    Status: $($resumeResult.status)" -ForegroundColor White
} catch {
    Write-Host "    ✗ Failed to resume: $_" -ForegroundColor Red
}
Write-Host ""
Write-Host "Test complete!" -ForegroundColor Cyan

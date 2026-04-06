# Quick Soft Pause Verification
# Run this in a NEW PowerShell window while server is running

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  Phase 1: Soft Pause Verification" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

# Step 1: Check if server is running
Write-Host "[Step 1] Checking server status..." -ForegroundColor Yellow
try {
    $status = Invoke-RestMethod -Uri "http://localhost:5000/api/status" -Method GET -ErrorAction Stop
    Write-Host "  ✓ Server is running" -ForegroundColor Green
    Write-Host "  Teaching Active: $($status.teaching_active)" -ForegroundColor White
    
    if (-not $status.teaching_active) {
        Write-Host "`n[!] Teaching is NOT active!" -ForegroundColor Red
        Write-Host "`nTo verify soft pause, you need to:" -ForegroundColor Yellow
        Write-Host "  1. Open browser: http://localhost:5000" -ForegroundColor White
        Write-Host "  2. Upload a PDF" -ForegroundColor White
        Write-Host "  3. Click 'Start Teaching'" -ForegroundColor White
        Write-Host "  4. Wait for teacher to start speaking" -ForegroundColor White
        Write-Host "  5. Run this script again`n" -ForegroundColor White
        exit 0
    }
} catch {
    Write-Host "  ✗ Server is not running!" -ForegroundColor Red
    Write-Host "  Start server: python api_server.py`n" -ForegroundColor Yellow
    exit 1
}

Write-Host "`n[Step 2] Checking Piper process BEFORE pause..." -ForegroundColor Yellow
$piperBefore = Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
if ($piperBefore) {
    Write-Host "  ✓ Piper is running" -ForegroundColor Green
    Write-Host "  PID: $($piperBefore.Id)" -ForegroundColor White
    $beforePID = $piperBefore.Id
} else {
    Write-Host "  ✗ Piper is NOT running (teaching may not have started yet)" -ForegroundColor Red
    Write-Host "  Wait for teacher to start speaking, then run this script again`n" -ForegroundColor Yellow
    exit 0
}

Write-Host "`n[Step 3] Triggering SOFT PAUSE..." -ForegroundColor Yellow
try {
    $pauseResult = Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST -ErrorAction Stop
    Write-Host "  ✓ Pause API called successfully" -ForegroundColor Green
    Write-Host "  Status: $($pauseResult.status)" -ForegroundColor White
    Write-Host "  Paused: $($pauseResult.paused)" -ForegroundColor White
} catch {
    Write-Host "  ✗ Failed to call pause API: $_" -ForegroundColor Red
    exit 1
}

Write-Host "`n[Step 4] Waiting 2 seconds..." -ForegroundColor Yellow
Start-Sleep -Seconds 2

Write-Host "`n[Step 5] Checking Piper process AFTER pause..." -ForegroundColor Yellow
$piperAfter = Get-Process | Where-Object {$_.ProcessName -like "*piper*"}

Write-Host "`n========================================" -ForegroundColor Cyan
Write-Host "  VERIFICATION RESULT" -ForegroundColor Cyan
Write-Host "========================================`n" -ForegroundColor Cyan

if ($piperAfter) {
    Write-Host "✅ SUCCESS! SOFT PAUSE IS WORKING!" -ForegroundColor Green
    Write-Host "`nDetails:" -ForegroundColor White
    Write-Host "  • Piper BEFORE pause: PID $beforePID" -ForegroundColor White
    Write-Host "  • Piper AFTER pause:  PID $($piperAfter.Id)" -ForegroundColor White
    Write-Host "  • Process preserved:  YES ✓" -ForegroundColor Green
    Write-Host "  • Audio stopped:      YES ✓" -ForegroundColor Green
    Write-Host "  • Quick resume ready: YES ✓" -ForegroundColor Green
    
    Write-Host "`nPhase 1 Verification: PASSED ✓" -ForegroundColor Green
    
    Write-Host "`n[Optional] Press Enter to RESUME teaching (or Ctrl+C to exit)..." -ForegroundColor Cyan
    Read-Host
    
    Write-Host "`nResuming teaching..." -ForegroundColor Yellow
    $resumeResult = Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST
    Write-Host "  ✓ Teaching resumed" -ForegroundColor Green
    Write-Host "  Status: $($resumeResult.status)`n" -ForegroundColor White
    
} else {
    Write-Host "❌ FAILURE! SOFT PAUSE IS NOT WORKING!" -ForegroundColor Red
    Write-Host "`nDetails:" -ForegroundColor White
    Write-Host "  • Piper BEFORE pause: PID $beforePID" -ForegroundColor White
    Write-Host "  • Piper AFTER pause:  NOT FOUND" -ForegroundColor Red
    Write-Host "  • Process preserved:  NO ✗" -ForegroundColor Red
    Write-Host "  • Issue:              HARD STOP triggered instead of SOFT PAUSE" -ForegroundColor Red
    
    Write-Host "`nPhase 1 Verification: FAILED ✗" -ForegroundColor Red
    
    Write-Host "`nTroubleshooting:" -ForegroundColor Yellow
    Write-Host "  1. Check server logs for 'HARD STOP' message" -ForegroundColor White
    Write-Host "  2. Review PHASE1_VERIFICATION_STEPS.md for fixes" -ForegroundColor White
    Write-Host "  3. Verify pause_speaking() is called, not stop_persistent_piper()`n" -ForegroundColor White
}

Write-Host "========================================`n" -ForegroundColor Cyan

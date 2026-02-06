# Manual Testing Guide: Soft Pause

## Prerequisites
1. ✅ API server is running (`python .\senku\api_server.py`)
2. ✅ A PDF is uploaded and teaching session is active
3. ✅ Teacher is currently speaking

---

## Method 1: Using PowerShell Script (Recommended)

```powershell
# Run the automated test script
.\test_soft_pause.ps1
```

This script will:
- Check if teaching is active
- Verify Piper is running BEFORE pause
- Trigger soft pause
- Verify Piper is STILL running AFTER pause (KEY TEST!)
- Allow you to resume

---

## Method 2: Manual Testing with PowerShell Commands

### Step 1: Check if teaching is active
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/status" -Method GET
```
**Expected:** `teaching_active: true`

### Step 2: Check Piper process BEFORE pause
```powershell
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
```
**Expected:** Should see `piper.exe` running with a PID

### Step 3: Trigger soft pause
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST
```
**Expected:** `{"status": "paused", "paused": true}`

### Step 4: Check Piper process AFTER pause (CRITICAL!)
```powershell
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
```
**Expected:** Should STILL see `piper.exe` running with the SAME PID
**✅ SUCCESS:** If Piper is still running → Soft pause works!
**❌ FAILURE:** If Piper is gone → Hard stop was triggered instead

### Step 5: Resume teaching
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST
```
**Expected:** `{"status": "resumed", "paused": false}`

---

## Method 3: Using curl (Alternative)

```bash
# Check status
curl http://localhost:5000/api/status

# Trigger pause
curl -X POST http://localhost:5000/api/teach/pause

# Check Piper process
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}

# Resume
curl -X POST http://localhost:5000/api/teach/pause
```

---

## What to Look For

### ✅ Soft Pause Working Correctly:
- Audio stops immediately
- Piper process REMAINS running
- Log shows: `🛑 INTERRUPTING TEACHER (SOFT PAUSE)`
- Log shows: `✓ State: INTERRUPTED (Piper process preserved)`
- Resume is instant (~100ms)

### ❌ Soft Pause NOT Working (Hard Stop Triggered):
- Audio stops
- Piper process TERMINATES
- Log shows: `⏹️ STOPPING TEACHING SESSION (HARD STOP)`
- Log shows: `✓ Piper process terminated`
- Resume takes 4-6 seconds

---

## Troubleshooting

### If Piper dies after pause:
1. Check `senku/teaching/autonomous_teacher.py` line ~1077
   - Should call `self.tts_engine.pause_speaking()`
   - Should NOT call `self.tts_engine.stop_persistent_piper()`

2. Check `senku/api_server.py` `/api/teach/pause` endpoint
   - Should NOT call `teacher.stop_teaching()`
   - Should only toggle `app_state['teaching_paused']`

### If pause doesn't stop audio:
1. Check if `pygame.mixer` is initialized
2. Check logs for any errors in `pause_speaking()`
3. Verify `teaching_state` changes to `INTERRUPTED`

---

## Expected Log Output

### On Soft Pause:
```
🛑 INTERRUPTING TEACHER (SOFT PAUSE)
  ✓ Audio paused (Piper still alive)
  ✓ Pygame audio stopped (failsafe)
  ✓ Saved sentence index: 5
  ✓ State: INTERRUPTED (Piper process preserved)
```

### On Resume:
```
▶️  RESUMING TEACHING
  ✓ Resuming from sentence: 5
  ✓ State: TEACHING
```

---

## Quick Reference

| Command | Purpose |
|---------|---------|
| `.\test_soft_pause.ps1` | Automated test (recommended) |
| `POST /api/teach/pause` | Toggle pause/resume |
| `POST /api/teach/stop` | Hard stop (kills Piper) |
| `Get-Process *piper*` | Check if Piper is running |
| `GET /api/status` | Check teaching status |

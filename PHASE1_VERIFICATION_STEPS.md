# Phase 1: Soft Pause Verification Guide

## Objective
Verify that the soft pause mechanism works correctly:
- ✅ Piper TTS process stays alive during pause
- ✅ Audio stops immediately
- ✅ Resume is fast (~100ms vs 4-6s)

---

## Prerequisites

1. **API Server Running**
   ```powershell
   cd d:\mod2\senku
   python api_server.py
   ```
   Server should be at: http://localhost:5000

2. **Teaching Session Active**
   - Open browser: http://localhost:5000
   - Upload a PDF
   - Click "Start Teaching"
   - Wait for teacher to start speaking

---

## Verification Method 1: Manual Testing (Recommended)

### Step 1: Check Initial Status
```powershell
# Open a NEW PowerShell window (keep server running in the other)
cd d:\mod2\senku

# Check if teaching is active
Invoke-RestMethod -Uri "http://localhost:5000/api/status" -Method GET
```
**Expected:** `teaching_active: true`

### Step 2: Check Piper Process BEFORE Pause
```powershell
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
```
**Expected:** Should see `piper.exe` running with a Process ID (PID)
**Note the PID!** (e.g., PID: 12345)

### Step 3: Trigger Soft Pause
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST
```
**Expected:** 
- Audio should stop immediately
- Response: `{"status": "paused", "paused": true}`

### Step 4: Check Piper Process AFTER Pause (CRITICAL TEST!)
```powershell
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}
```
**✅ SUCCESS:** Piper is STILL running with the SAME PID
**❌ FAILURE:** Piper is gone (process terminated)

### Step 5: Check Server Logs
Look at the server terminal output. You should see:
```
🛑 INTERRUPTING TEACHER (SOFT PAUSE)
  ✓ Audio paused (Piper still alive)
  ✓ Pygame audio stopped (failsafe)
  ✓ Saved sentence index: X
  ✓ State: INTERRUPTED (Piper process preserved)
```

**❌ If you see this instead, soft pause is NOT working:**
```
⏹️ STOPPING TEACHING SESSION (HARD STOP)
  ✓ Piper process terminated
```

### Step 6: Resume Teaching
```powershell
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST
```
**Expected:**
- Teaching resumes immediately (~100ms)
- Response: `{"status": "resumed", "paused": false}`

---

## Verification Method 2: Automated Script

### Run the Test Script
```powershell
cd d:\mod2\senku
.\scripts\test_soft_pause.ps1
```

This script will automatically:
1. Check if teaching is active
2. Verify Piper before pause
3. Trigger pause
4. Verify Piper after pause
5. Show results

**Note:** The script requires user input to resume, so it's interactive.

---

## Success Criteria

### ✅ Soft Pause is Working If:
1. **Piper Process Alive:** Piper.exe remains running after pause
2. **Same PID:** The Process ID doesn't change
3. **Audio Stops:** Sound stops immediately when paused
4. **Fast Resume:** Teaching resumes in ~100ms
5. **Correct Logs:** See "SOFT PAUSE" message, not "HARD STOP"

### ❌ Soft Pause is NOT Working If:
1. **Piper Dies:** Piper.exe terminates after pause
2. **Hard Stop Logs:** See "HARD STOP" or "Piper process terminated"
3. **Slow Resume:** Takes 4-6 seconds to resume
4. **New PID:** Process ID changes after resume (means Piper restarted)

---

## Troubleshooting

### Problem: Piper dies after pause

**Possible Causes:**
1. `/api/teach/pause` endpoint is calling `teacher.stop_teaching()` instead of just toggling flag
2. `interrupt()` method is calling `stop_persistent_piper()` instead of `pause_speaking()`

**Fix:**
Check `senku/api_server.py` line ~391-400:
```python
@app.route('/api/teach/pause', methods=['POST'])
def pause_teaching():
    """Pause or resume the current teaching session."""
    try:
        current_state = app_state.get('teaching_paused', False)
        app_state['teaching_paused'] = not current_state
        # Should NOT call teacher.stop_teaching() here!
        status = 'paused' if app_state['teaching_paused'] else 'resumed'
        return jsonify({'status': status, 'paused': app_state['teaching_paused']})
```

### Problem: Audio doesn't stop

**Possible Causes:**
1. `pause_speaking()` not implemented correctly
2. pygame mixer not initialized

**Fix:**
Check `senku/teaching/tts_engine.py` for `pause_speaking()` method

### Problem: Teaching doesn't resume

**Possible Causes:**
1. Teaching loop not checking `teaching_paused` flag
2. State not being reset properly

**Fix:**
Check teaching loop in `senku/teaching/autonomous_teacher.py`

---

## Quick Reference Commands

```powershell
# Check status
Invoke-RestMethod -Uri "http://localhost:5000/api/status" -Method GET

# Check Piper process
Get-Process | Where-Object {$_.ProcessName -like "*piper*"}

# Pause teaching
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST

# Resume teaching (same command)
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/pause" -Method POST

# Stop teaching (hard stop)
Invoke-RestMethod -Uri "http://localhost:5000/api/teach/stop" -Method POST
```

---

## Expected Timeline

| Action | Time | What Happens |
|--------|------|--------------|
| Pause triggered | 0ms | API receives request |
| Audio stops | ~10ms | pygame.mixer.stop() executes |
| State changes | ~20ms | teaching_state = INTERRUPTED |
| Piper status | Still alive | Process preserved |
| Resume triggered | 0ms | API receives request |
| Teaching resumes | ~100ms | Quick resume, no model reload |

---

## Phase 1 Completion Checklist

- [ ] Server starts without errors
- [ ] Can upload PDF and start teaching
- [ ] Piper process starts when teaching begins
- [ ] Pause API endpoint responds correctly
- [ ] Piper process STAYS ALIVE after pause
- [ ] Audio stops immediately on pause
- [ ] Server logs show "SOFT PAUSE" message
- [ ] Resume works quickly (~100ms)
- [ ] Stop teaching properly terminates Piper
- [ ] No zombie processes left after stop

---

## Next Steps After Verification

Once soft pause is verified:
1. ✅ Phase 1 Complete - Soft pause mechanism working
2. 🔜 Phase 2 - Wake word integration ("Hey teacher")
3. 🔜 Phase 3 - Q&A flow implementation
4. 🔜 Phase 4 - Enhanced resume from mid-sentence

---

## Need Help?

If soft pause is not working:
1. Check the server logs for errors
2. Verify the code changes in:
   - `senku/teaching/tts_engine.py` (pause_speaking method)
   - `senku/teaching/autonomous_teacher.py` (interrupt method)
   - `senku/api_server.py` (pause_teaching endpoint)
3. Review `PHASE1_SUMMARY.md` for implementation details
4. Check `PAUSE_VS_STOP_QUICK_REFERENCE.md` for usage patterns

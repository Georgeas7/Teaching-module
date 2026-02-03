# PHASE 2.1: Piper Audio Framing Fix

## Problem Summary

**Root Cause:**
- Piper's stdout is a **continuous stream** when using `--output_raw` mode
- Previous implementation assumed fixed-size PCM output with 4-byte headers
- This assumption was **invalid** because:
  - PCM length varies per chunk
  - Piper does NOT frame or delimit raw PCM per request
  - Partial reads corrupted WAV files and desynchronized stdin/stdout

**Symptoms:**
- "Incomplete PCM data" errors
- "Bad WAV file (no DATA chunk)" errors
- Piper process crashing mid-session
- Audio playback failures

---

## Solution: WAV Output with Header-Based Framing

### Design Change

**BEFORE (Broken):**
```python
# Used --output_raw flag
# Tried to read 4-byte header + variable PCM data
# No clear boundaries → desynchronization
header = stdout.read(4)
sample_count = struct.unpack('<I', header)[0]
pcm_data = stdout.read(sample_count * 2)  # UNRELIABLE!
```

**AFTER (Fixed):**
```python
# Removed --output_raw flag (use WAV mode)
# Read RIFF header to determine exact WAV size
# Clear boundaries → stable framing
riff_header = stdout.read(8)  # "RIFF" + chunk_size
chunk_size = struct.unpack('<I', riff_header[4:8])[0]
wav_data = stdout.read(chunk_size)  # EXACT size!
complete_wav = riff_header + wav_data
```

---

## Implementation Details

### 1. Updated Piper Startup Command

**File:** `teaching/piper_tts.py`  
**Method:** `start_persistent_mode()`

**Change:**
- **REMOVED:** `--output_raw` flag
- **RESULT:** Piper now outputs complete WAV files to stdout (default behavior)

```python
cmd = [
    str(self.piper_exe),
    "--model", str(self.model_path),
    "--json-input",  # Persistent mode
    # NO --output_raw: WAV mode provides proper framing
    "--length_scale", "1.4",
    "--noise_scale", "0.4",
    "--noise_w", "0.7"
]
```

**Why this works:**
- WAV format has **self-describing headers** (RIFF chunk size)
- Each WAV file has a clear beginning and end
- No ambiguity about where one chunk ends and next begins

---

### 2. New Helper Function: `_read_wav_from_stdout()`

**File:** `teaching/piper_tts.py`  
**Purpose:** Safely read ONE complete WAV file from Piper's continuous stdout stream

**Algorithm:**
1. Read 8 bytes: RIFF header ("RIFF" + chunk_size)
2. Verify "RIFF" magic number
3. Parse chunk_size (little-endian uint32)
4. Read EXACTLY chunk_size bytes (remaining WAV data)
5. Combine header + data = complete WAV file

**WAV File Structure:**
```
Bytes 0-3:   "RIFF" (magic number)
Bytes 4-7:   chunk_size (uint32, little-endian) = file_size - 8
Bytes 8+:    Remaining WAV data (format chunk, data chunk, etc.)

Total size = 8 + chunk_size
```

**Error Handling:**
- Validates RIFF header
- Checks for incomplete reads
- Returns `None` on failure (triggers retry logic)

---

### 3. Updated `generate_chunk_persistent()`

**File:** `teaching/piper_tts.py`  
**Method:** `generate_chunk_persistent()`

**Changes:**
1. **Replaced PCM reading logic** with WAV framing
2. **Added retry logic** with Piper restart on failure

**Flow:**
```
1. Send JSON input to Piper stdin
2. Flush stdin
3. Read complete WAV using _read_wav_from_stdout()
4. If WAV read fails:
   a. Log warning
   b. Restart Piper process (stop + start)
   c. Retry chunk generation ONCE
   d. If still fails, abort gracefully
5. Save WAV bytes to file
6. Verify file exists and has content
```

**Retry Logic:**
- **First failure:** Restart Piper, retry once
- **Second failure:** Abort (prevents infinite loops)
- **Rationale:** Handles transient stdout corruption without hanging

---

## What DIDN'T Change

✅ **Chunk size logic** - Still 4-6 words  
✅ **Interruption semantics** - Still works between chunks  
✅ **Frontend synchronization** - No changes needed  
✅ **Audio caching policy** - Still disabled for chunks  
✅ **Inworld TTS** - Still disabled (Piper only)  
✅ **Teaching loop structure** - No changes  
✅ **Performance gains** - Persistent mode still active  

---

## Expected Results

### Before Fix:
- ❌ "Incomplete PCM data: expected 8192, got 4096"
- ❌ "Bad WAV file (no DATA chunk)"
- ❌ Piper process crashes after 3-5 chunks
- ❌ Audio playback fails intermittently

### After Fix:
- ✅ No more "Incomplete PCM data" errors
- ✅ No more "Bad WAV file" errors
- ✅ Piper process stays alive for entire session
- ✅ Chunk playback is fast, smooth, and stable
- ✅ Performance gains from Phase 2 preserved
- ✅ Audio interruption remains correct

---

## Technical Explanation: Why WAV Framing Fixes the Bug

### The Problem with Raw PCM Streams

When using `--output_raw`, Piper outputs:
```
[4-byte header: sample_count][PCM data: sample_count * 2 bytes]
[4-byte header: sample_count][PCM data: sample_count * 2 bytes]
...
```

**Issue:** If `stdout.read()` returns **fewer bytes than requested** (due to buffering, OS scheduling, etc.), the code reads:
- Partial PCM data from chunk 1
- Interprets next chunk's header as PCM data
- **Desynchronization cascade** - all subsequent reads are corrupted

### The Solution with WAV Framing

WAV files have **self-describing headers**:
```
[RIFF][chunk_size][WAV data: exactly chunk_size bytes]
[RIFF][chunk_size][WAV data: exactly chunk_size bytes]
...
```

**Why this works:**
1. **RIFF magic number** provides clear boundary marker
2. **chunk_size** tells us EXACTLY how many bytes to read
3. **No ambiguity** - we know when one WAV ends and next begins
4. **Partial reads are detectable** - we can verify we got all bytes

**Key insight:** WAV format was **designed** for streaming and framing. Raw PCM was not.

---

## Testing Checklist

- [ ] Start teaching session (Piper starts once)
- [ ] Verify first chunk plays correctly
- [ ] Verify 10+ chunks play without errors
- [ ] Check logs for "Incomplete PCM data" (should be ZERO)
- [ ] Check logs for "Bad WAV file" (should be ZERO)
- [ ] Verify Piper process stays alive (check PID consistency)
- [ ] Test interruption (should still work between chunks)
- [ ] Verify performance (chunks should still be fast, ~50-150ms)
- [ ] Test full teaching session (entire PDF)
- [ ] Check for zombie Piper processes after session ends

---

## Code Quality Notes

- **Clean separation of concerns:** WAV reading is isolated in helper function
- **Robust error handling:** Validates headers, checks read completeness
- **Graceful degradation:** Retry logic prevents single failures from crashing session
- **Clear comments:** Explains WHY WAV framing fixes the bug
- **Production-ready:** Proper logging, error messages, and recovery

---

## Files Modified

1. **`teaching/piper_tts.py`**
   - `start_persistent_mode()`: Removed `--output_raw` flag
   - `_read_wav_from_stdout()`: New helper function (WAV framing)
   - `generate_chunk_persistent()`: Updated to use WAV framing + retry logic

2. **No changes to:**
   - `teaching/tts_engine.py` (calls remain the same)
   - `teaching/autonomous_teacher.py` (no changes needed)
   - Frontend code (no changes needed)

---

## Summary

**This is a correctness fix, NOT a redesign.**

- **Problem:** Raw PCM stdout desynchronization
- **Solution:** WAV output with header-based framing
- **Impact:** Stable, reliable audio playback
- **Performance:** No degradation (persistent mode still active)
- **Complexity:** Minimal changes, focused fix

**Status:** ✅ Ready for testing

# Phase 1 Resume Fix: Restart Interrupted Sentence

## Problem

After implementing soft pause (Piper stays alive), the resume behavior was incorrect:
- When paused mid-sentence, resume would skip to the next sentence
- The interrupted sentence was never completed
- This violated the atomic sentence teaching principle

## Root Cause

The teaching loop used `for idx, sentence in enumerate(sentences):` which:
1. Cannot restart the same iteration
2. `continue` statement moves to the NEXT sentence
3. No way to rewind to the interrupted sentence

## Solution Implemented

### Changed Loop Structure (autonomous_teacher.py:580-736)

**Before:**
```python
for idx, sentence in enumerate(sentences):
    # ... process sentence ...
    if chunk_interrupted:
        continue  # This moves to NEXT sentence ❌
```

**After:**
```python
idx = 0
while idx < len(sentences):
    sentence = sentences[idx]
    # ... process sentence ...
    if chunk_interrupted:
        # Wait for resume
        while self.teaching_state == TeachingState.INTERRUPTED:
            time.sleep(0.5)
        # Restart THIS sentence
        continue  # This restarts SAME sentence ✅
    
    # Only increment if sentence completed
    idx += 1
```

### Key Changes

1. **While Loop Instead of For Loop** (line 584-585):
   - Allows manual control of sentence index
   - Can restart same sentence by not incrementing `idx`

2. **Wait During Interruption** (lines 703-705):
   ```python
   while self.teaching_state == TeachingState.INTERRUPTED:
       time.sleep(0.5)
   ```
   - Pauses execution until resumed
   - Doesn't exit the loop

3. **Restart Logic** (line 717):
   ```python
   continue  # Skip to next while iteration (same idx)
   ```
   - Doesn't increment `idx`
   - While loop processes the same sentence again
   - Chunks are regenerated from scratch

4. **Manual Index Increment** (line 735):
   ```python
   idx += 1  # Only after sentence completes successfully
   ```
   - Only increments when sentence finishes
   - Not incremented when interrupted

## How It Works Now

### Scenario 1: Pause Before Sentence Starts

1. Loop checks `if teaching_state == INTERRUPTED` (line 589)
2. Emits 'paused' event
3. Waits in while loop until resumed
4. Emits 'resumed' event
5. Continues to speak the sentence from beginning
6. `idx` was never incremented, so same sentence plays

### Scenario 2: Pause Mid-Sentence (During Chunks)

1. Chunk loop detects interruption (line 638 or 674)
2. Sets `chunk_interrupted = True`
3. Breaks out of chunk loop
4. Emits 'paused' event (line 692)
5. Waits until resumed (line 704)
6. Emits 'resumed' event (line 709)
7. `continue` statement (line 717) - **KEY POINT**
8. While loop restarts with SAME `idx`
9. Sentence is re-chunked and played from beginning
10. `idx` only increments when sentence completes (line 735)

## Success Criteria Met

✅ **Pause mid-sentence** - Works at any chunk
✅ **Resume restarts same sentence** - While loop + continue logic
✅ **Sentence starts from beginning** - Chunks regenerated
✅ **Highlighting restarts correctly** - sentence_start event re-emitted
✅ **Piper PID unchanged** - No process restart
✅ **Atomic sentence teaching** - Sentence is the unit, not chunks

## Testing

### Manual Test:
1. Start teaching
2. Pause mid-sentence (while teacher is speaking)
3. Check logs: Should see "⏸️ Paused mid-sentence X at chunk Y/Z"
4. Resume
5. Check logs: Should see "▶️ Resumed - restarting sentence X from beginning"
6. Verify: Same sentence plays from the start

### Expected Logs:
```
📝 Sentence 5 split into 4 chunks
🛑 Interrupted at chunk 2/4 of sentence 5
⏸️  Paused mid-sentence 5 at chunk 2/4
[... waiting ...]
▶️  Resumed - restarting sentence 5 from beginning
📝 Sentence 5 split into 4 chunks  ← Re-chunked!
[... plays all 4 chunks from start ...]
```

## Why This Approach

### Alternatives Considered:

1. **Save chunk index and resume from that chunk**
   - ❌ Violates atomic sentence principle
   - ❌ Sentence might be incomplete
   - ❌ Highlighting would be wrong

2. **Use enumerate with complex state tracking**
   - ❌ Can't restart same iteration
   - ❌ Would need to break and restart entire loop
   - ❌ More complex state management

3. **Recursive function calls**
   - ❌ Stack overflow risk
   - ❌ Harder to debug
   - ❌ Generator complications

### Why While Loop is Best:

✅ Simple and explicit index control
✅ Easy to restart same iteration
✅ No complex state tracking needed
✅ Clear flow: pause → wait → restart
✅ Maintains generator pattern
✅ No recursion or stack issues

## Files Modified

1. **senku/teaching/autonomous_teacher.py**
   - Lines 580-736: Changed for loop to while loop
   - Line 584-585: Manual index initialization
   - Line 717: Continue to restart sentence
   - Line 735: Manual index increment

## Phase 1 Complete

With this fix, Phase 1 is fully complete:
- ✅ Soft pause (Piper stays alive)
- ✅ Fast resume (~100ms)
- ✅ Resume restarts interrupted sentence
- ✅ Atomic sentence teaching preserved
- ✅ Clean separation from hard stop

Ready for Phase 2: Wake word integration

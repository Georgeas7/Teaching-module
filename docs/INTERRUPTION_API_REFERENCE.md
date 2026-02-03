# Phase 1 Interruption Control - Quick Reference

## API Reference

### TeachingState Enum

```python
from teaching.autonomous_teacher import TeachingState

TeachingState.TEACHING      # Teacher is actively teaching
TeachingState.INTERRUPTED   # Teacher has been interrupted
```

### AutonomousTeacher Methods

#### `interrupt()`
Stop the teacher immediately.

```python
teacher.interrupt()
```

**Effects**:
- Stops audio playback (hard stop)
- Saves current sentence index
- Sets state to `INTERRUPTED`

**Thread-safe**: Yes  
**Can be called multiple times**: Yes (will log warning if already interrupted)

---

#### `resume()`
Resume teaching from the interrupted sentence.

```python
teacher.resume()
```

**Effects**:
- Speaks "Let me repeat that."
- Sets state to `TEACHING`
- Teaching loop continues from interrupted sentence

**Thread-safe**: Yes  
**Can be called when not interrupted**: Yes (will log warning)

---

### State Properties

```python
# Check current state
if teacher.teaching_state == TeachingState.INTERRUPTED:
    print("Teacher is paused")

# Get interrupted sentence index
sentence_idx = teacher.interrupted_sentence_index  # None if not interrupted

# Get current sentence index
current_idx = teacher.current_sentence_index
```

## Usage Examples

### Example 1: Simple Interrupt and Resume

```python
import time
import threading

# Start teaching in background
def teach():
    for progress in teacher.teach_entire_curriculum_with_highlighting():
        # Handle progress
        pass

thread = threading.Thread(target=teach, daemon=True)
thread.start()

# Interrupt after 5 seconds
time.sleep(5)
teacher.interrupt()

# Resume after 2 seconds
time.sleep(2)
teacher.resume()
```

### Example 2: Keyboard Interrupt

```python
import keyboard  # pip install keyboard

def on_space_press(event):
    if teacher.teaching_state == TeachingState.TEACHING:
        teacher.interrupt()
    else:
        teacher.resume()

keyboard.on_press_key("space", on_space_press)

# Start teaching
for progress in teacher.teach_entire_curriculum_with_highlighting():
    # Display to UI
    pass
```

### Example 3: Web API Endpoint

```python
from flask import Flask, jsonify

app = Flask(__name__)

@app.route('/api/interrupt', methods=['POST'])
def interrupt_teacher():
    teacher.interrupt()
    return jsonify({"status": "interrupted"})

@app.route('/api/resume', methods=['POST'])
def resume_teacher():
    teacher.resume()
    return jsonify({"status": "resumed"})

@app.route('/api/status', methods=['GET'])
def get_status():
    return jsonify({
        "state": teacher.teaching_state.value,
        "current_sentence": teacher.current_sentence_index,
        "interrupted_at": teacher.interrupted_sentence_index
    })
```

### Example 4: Simulated Student Interruption

```python
import random
import time
import threading

def simulate_student_interruption():
    """Randomly interrupt teacher to simulate student questions."""
    while True:
        # Wait random time (10-30 seconds)
        wait_time = random.randint(10, 30)
        time.sleep(wait_time)
        
        if teacher.teaching_state == TeachingState.TEACHING:
            print("\n👋 Student raises hand...")
            teacher.interrupt()
            
            # Simulate question/answer time (3-5 seconds)
            qa_time = random.randint(3, 5)
            time.sleep(qa_time)
            
            print("✅ Question answered, resuming...\n")
            teacher.resume()

# Start simulation in background
simulator = threading.Thread(target=simulate_student_interruption, daemon=True)
simulator.start()

# Start teaching
for progress in teacher.teach_entire_curriculum_with_highlighting():
    # Display progress
    pass
```

## Testing Checklist

- [ ] Interrupt during sentence playback
- [ ] Interrupt between sentences
- [ ] Resume after interrupt
- [ ] Multiple interrupt/resume cycles
- [ ] Interrupt when already interrupted (should log warning)
- [ ] Resume when not interrupted (should log warning)
- [ ] Interrupt without voice enabled
- [ ] Check sentence index tracking
- [ ] Verify "Let me repeat that" is spoken
- [ ] Verify interrupted sentence is re-spoken

## Common Patterns

### Pattern 1: Conditional Interrupt

```python
def maybe_interrupt(condition):
    if condition and teacher.teaching_state == TeachingState.TEACHING:
        teacher.interrupt()
        return True
    return False
```

### Pattern 2: Auto-Resume Timer

```python
def auto_resume_after(seconds):
    """Resume teaching after N seconds if still interrupted."""
    time.sleep(seconds)
    if teacher.teaching_state == TeachingState.INTERRUPTED:
        teacher.resume()

# Usage
teacher.interrupt()
threading.Thread(target=lambda: auto_resume_after(5), daemon=True).start()
```

### Pattern 3: State Change Callback

```python
class TeacherMonitor:
    def __init__(self, teacher):
        self.teacher = teacher
        self.last_state = teacher.teaching_state
    
    def check_state_change(self):
        current_state = self.teacher.teaching_state
        if current_state != self.last_state:
            self.on_state_change(self.last_state, current_state)
            self.last_state = current_state
    
    def on_state_change(self, old_state, new_state):
        print(f"State changed: {old_state.value} → {new_state.value}")

# Usage
monitor = TeacherMonitor(teacher)
while teaching:
    monitor.check_state_change()
    time.sleep(0.1)
```

## Troubleshooting

### Issue: Interrupt doesn't stop audio immediately

**Cause**: Audio playback loop not checking state  
**Solution**: Ensure using `teach_entire_curriculum_with_highlighting()` method (not the older `teach_entire_curriculum()`)

### Issue: Resume doesn't restart from interrupted sentence

**Cause**: `interrupted_sentence_index` is None  
**Solution**: Ensure `interrupt()` was called before `resume()`

### Issue: "Let me repeat that" not spoken

**Cause**: Voice not enabled  
**Solution**: Call `teacher.enable_voice()` before teaching

### Issue: Teaching loop doesn't respond to resume

**Cause**: Not using the updated teaching method  
**Solution**: Use `teach_entire_curriculum_with_highlighting()` which includes interruption control

## Performance Notes

- State checks add ~0.1ms overhead per sentence
- Polling during interrupt uses `time.sleep(0.1)` (100ms intervals)
- Audio stop is immediate (no buffering delay)
- Resume message adds ~1-2 seconds to resume time

## Next Steps (Phase 2)

To integrate ASR for voice-based interruption:

1. Add microphone capture loop
2. Use Whisper for transcription
3. Detect wake words ("excuse me", "teacher", etc.)
4. Call `teacher.interrupt()` on detection
5. Process student question
6. Call `teacher.resume()` after answering

See `PHASE1_INTERRUPTION_CONTROL.md` for detailed Phase 2 integration plan.

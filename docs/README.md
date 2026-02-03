# Senku Interruption Control Documentation

This directory contains documentation for the Phase 1 interruption control implementation.

## Documents

### 📘 [PHASE1_INTERRUPTION_CONTROL.md](./PHASE1_INTERRUPTION_CONTROL.md)
**Comprehensive implementation guide**

- Architecture overview
- Implementation details
- Design decisions
- State transitions
- Code examples
- Future integration plans (Phase 2)

**Read this first** to understand the complete implementation.

---

### 📗 [INTERRUPTION_API_REFERENCE.md](./INTERRUPTION_API_REFERENCE.md)
**Quick reference for developers**

- API reference
- Usage examples
- Common patterns
- Troubleshooting guide
- Performance notes

**Use this** for quick lookups while coding.

---

## Demo Script

Located in the root senku directory: [`demo_interruption.py`](../demo_interruption.py)

### Run the demo:

**Simple API demo** (no actual teaching):
```bash
cd senku
python demo_interruption.py --simple
```

**Full teaching demo** (with simulated interruption):
```bash
cd senku
python demo_interruption.py
```

## Quick Start

### 1. Import the teacher
```python
from teaching.autonomous_teacher import AutonomousTeacher, TeachingState
```

### 2. Create and start teaching
```python
teacher = AutonomousTeacher(
    vector_database=vector_db,
    embedding_generator=embedding_gen,
    curriculum=curriculum,
    pdf_hash=pdf_hash
)

teacher.enable_voice()

for progress in teacher.teach_entire_curriculum_with_highlighting():
    # Handle progress updates
    pass
```

### 3. Interrupt and resume
```python
# Interrupt (can be called from any thread)
teacher.interrupt()

# Resume
teacher.resume()
```

## Implementation Summary

**What was added:**
- `TeachingState` enum (TEACHING, INTERRUPTED)
- `interrupt()` method - stops audio immediately
- `resume()` method - restarts from interrupted sentence
- Modified teaching loop with state tracking

**Lines of code:** ~120 lines  
**Files modified:** 1 (`teaching/autonomous_teacher.py`)  
**New dependencies:** 0  
**Breaking changes:** 0

## Phase 2 Preview

The next phase will add:
- ASR (Automatic Speech Recognition) using Whisper
- Microphone input capture
- Wake word detection ("excuse me", "teacher")
- Voice Activity Detection (VAD)
- Question answering capability

The current Phase 1 implementation is designed to integrate seamlessly with these features.

## Support

For questions or issues:
1. Check the [API Reference](./INTERRUPTION_API_REFERENCE.md) troubleshooting section
2. Review the [Implementation Guide](./PHASE1_INTERRUPTION_CONTROL.md)
3. Run the demo script to see it in action

---

**Last Updated:** 2026-01-15  
**Phase:** 1 (Interruption Control)  
**Status:** ✅ Complete

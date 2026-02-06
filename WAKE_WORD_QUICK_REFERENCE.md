# Wake-Word Detection Quick Reference

## Installation (One-Time Setup)

```powershell
# Install Python packages
pip install vosk pyaudio

# Download Vosk model
Invoke-WebRequest -Uri "https://alphacephei.com/vosk/models/vosk-model-small-en-us-0.15.zip" -OutFile ".\models\vosk-model-small-en-us-0.15.zip"
Expand-Archive -Path ".\models\vosk-model-small-en-us-0.15.zip" -DestinationPath ".\models\" -Force
```

## Testing

```powershell
# Test wake-word detection
python test_wake_word.py
# Say "hey teacher" → should see "✅ WAKE WORD DETECTED!"

# Test in teaching session
python api_server.py
# Upload PDF, start teaching, say "hey teacher"
```

## Expected Behavior

```
Teacher speaking → Student says "hey teacher" → Audio stops → "Yes, please." → Waits
```

## Verification Checklist

- [ ] `pip list | Select-String vosk` shows vosk installed
- [ ] `pip list | Select-String pyaudio` shows pyaudio installed
- [ ] `Test-Path ".\models\vosk-model-small-en-us-0.15"` returns True
- [ ] `python test_wake_word.py` detects "hey teacher"
- [ ] During teaching, "hey teacher" stops audio
- [ ] Teacher says "Yes, please." after detection
- [ ] `Get-Process piper` shows same PID before/after

## Troubleshooting

| Issue | Solution |
|-------|----------|
| Vosk not found | `pip install vosk` |
| PyAudio not found | `pip install pipwin && pipwin install pyaudio` |
| Model not found | Download and extract to `./models/vosk-model-small-en-us-0.15/` |
| Mic not working | Check permissions, test in other apps |
| Not detecting | Speak clearly, reduce background noise |
| False positives | Use larger model, adjust mic position |

## Key Files

- **Listener:** `teaching/wake_word_listener.py`
- **Integration:** `teaching/autonomous_teacher.py` (lines 256-340, 545-550, 878-882)
- **Test:** `test_wake_word.py`
- **Docs:** `PHASE2_WAKE_WORD_IMPLEMENTATION.md`
- **Setup:** `WAKE_WORD_SETUP_GUIDE.md`

## Important Logs

```
🎤 Wake-word detection enabled: 'hey teacher'
🎤 WAKE WORD DETECTED: 'hey teacher'
🛑 INTERRUPTING TEACHER (SOFT PAUSE)
  Speaking acknowledgment: 'Yes, please.'
  ✓ Acknowledgment spoken
  Entering LISTENING state
```

## Phase Status

- ✅ Phase 1: Soft pause (Piper stays alive)
- ✅ Phase 2: Wake-word detection
- 🔜 Phase 3: Question answering

## Quick Commands

```powershell
# Check Piper PID
Get-Process piper | Select-Object Id

# Test microphone
python -c "import pyaudio; p = pyaudio.PyAudio(); print('Mic OK')"

# Verify model
Test-Path ".\models\vosk-model-small-en-us-0.15\am"

# View logs
# (Check console where api_server.py is running)
```

## Configuration

**Change wake phrase:** Edit `autonomous_teacher.py` line 547
```python
self.enable_wake_word(wake_phrase="your phrase here")
```

**Use larger model:** Download different model, edit `wake_word_listener.py` line 53
```python
model_path = "./models/your-model-name"
```

## Support

- **Setup issues:** See `WAKE_WORD_SETUP_GUIDE.md`
- **Implementation details:** See `PHASE2_WAKE_WORD_IMPLEMENTATION.md`
- **Vosk docs:** https://alphacephei.com/vosk/
- **PyAudio docs:** https://people.csail.mit.edu/hubert/pyaudio/

---

**Ready to test?** Run `python test_wake_word.py` and say "hey teacher"! 🎤

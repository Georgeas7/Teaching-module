# Scripts Directory

This directory contains utility scripts for testing and managing the Senku project.

## Available Scripts

### `test_soft_pause.ps1`
PowerShell script to test the soft pause functionality of the autonomous teacher.

**Purpose:**
- Verifies that the Piper TTS process remains alive during pause (soft pause)
- Checks that audio stops immediately when paused
- Confirms quick resume capability (~100ms vs 4-6s)

**Prerequisites:**
- API server must be running (`python api_server.py`)
- A teaching session must be active

**Usage:**
```powershell
# From the senku directory
.\scripts\test_soft_pause.ps1
```

**What it does:**
1. Checks if teaching is active
2. Verifies Piper process is running BEFORE pause
3. Triggers soft pause via API
4. Verifies Piper process is STILL running AFTER pause (key test!)
5. Allows you to resume teaching

**Expected Result:**
✅ Piper process should remain alive after pause
✅ Audio should stop immediately
✅ Resume should be instant (~100ms)

## Documentation

For detailed testing instructions, see:
- `docs/HOW_TO_TEST_SOFT_PAUSE.md` - Comprehensive testing guide
- `docs/PAUSE_VS_STOP_QUICK_REFERENCE.md` - Quick reference for pause vs stop

## Adding New Scripts

When adding new scripts:
1. Use descriptive names
2. Add a comment header explaining the purpose
3. Update this README with usage instructions

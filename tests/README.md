# Tests Directory

This directory contains test files for the Senku project.

## Test Files

### `test_enhancer.py`
Tests for the curriculum enhancement functionality using Gemini API.

**Usage:**
```bash
python tests/test_enhancer.py
```

### `test_whisper.py`
Tests for the Whisper speech recognition integration.

**Usage:**
```bash
python tests/test_whisper.py
```

## Running Tests

From the `senku` directory:
```bash
# Run a specific test
python tests/test_enhancer.py

# Or run all tests (if you add a test runner)
python -m pytest tests/
```

## Adding New Tests

When adding new test files:
1. Name them with the `test_` prefix
2. Place them in this directory
3. Update this README with a brief description

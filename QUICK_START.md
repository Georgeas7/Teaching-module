# AI Tutor - Quick Start Guide (Refactored Version)

## Prerequisites

### 1. Install Ollama (for local teaching)
```bash
# Download and install from: https://ollama.ai

# Pull the mistral model
ollama pull mistral

# Verify installation
ollama list
```

### 2. Set up Gemini API Key (for embeddings)
Create a `.env` file in the project root:
```
GEMINI_API_KEY=your_gemini_api_key_here
```

### 3. Install Python dependencies
```bash
pip install -r requirements.txt
```

---

## Running the Application

### Start Ollama Service
```bash
# Ollama usually starts automatically, but if not:
ollama serve
```

### Launch AI Tutor
```bash
python app.py
```

The web interface will open at: http://localhost:8501

---

## Usage Workflow

### Step 1: Upload a PDF Textbook

1. Go to the **"📚 Textbook Upload"** tab
2. Click **"Choose a PDF file"** and select your textbook
3. Click **"Process PDF"**

**What happens**:
- System computes a unique hash for your PDF
- If this PDF was uploaded before:
  - ✅ Embeddings are loaded instantly (no API calls)
  - ⚡ Ready in ~2 seconds
- If this is a new PDF:
  - 📝 Text is extracted and chunked
  - 🧠 Embeddings are generated using Gemini API (one-time)
  - 💾 Stored permanently at `data/chroma_db/{pdf_hash}/`
  - ⏱️ Takes ~60 seconds

### Step 2: Configure Teaching Mode

In the **sidebar**, choose your teaching mode:

#### Option A: OFFLINE Mode (Recommended for testing)
- ⚡ Fastest
- 💰 Free
- 🔌 No API calls
- 📚 Uses retrieved chunks directly
- ✅ Works offline

#### Option B: LLM Mode with Ollama (Recommended for production)
1. Select **"LLM"** mode
2. Choose **"ollama"** as provider
3. System uses local Mistral model
4. Benefits:
   - 🦙 Runs locally
   - 💰 Free
   - 🔌 No API calls
   - 📚 High-quality generated lectures
   - ✅ Works offline

#### Option C: LLM Mode with Gemini (Cloud-based)
1. Select **"LLM"** mode
2. Choose **"gemini"** as provider
3. Requires API key
4. Uses cloud-based generation

### Step 3: Request a Lecture

1. Go to the **"🧑‍🏫 Teaching Room"** tab
2. Enter a topic (e.g., "Photosynthesis", "Newton's Laws")
3. Click **"Start Lecture 🎓"**

**What happens**:
- System retrieves relevant chunks from the textbook
- Generates a structured lecture:
  - Introduction
  - Explanation
  - Key Points
  - Summary
- Lecture is cached for instant reuse

---

## Understanding the System

### PDF Fingerprinting

Every PDF gets a unique SHA-256 hash:
```
sample.pdf → Hash: abcd1234ef567890...
```

This hash is used to:
- Identify duplicate uploads
- Name the storage directory
- Avoid redundant processing

### Storage Structure

```
data/
└── chroma_db/
    ├── abcd1234ef567890.../  (PDF 1)
    │   └── [embeddings]
    ├── 9876fedc54321ba0.../  (PDF 2)
    │   └── [embeddings]
    └── ...
```

Each PDF has its own isolated embedding storage.

### Lecture Caching

```
lectures/
├── photosynthesis.txt
├── cellular_respiration.txt
└── ...
```

Lectures are cached by topic for instant reuse.

---

## Common Scenarios

### Scenario 1: First-time Setup
```
1. Install Ollama → Pull mistral model
2. Set GEMINI_API_KEY in .env
3. Run: python app.py
4. Upload a PDF (generates embeddings - one time)
5. Request lectures (uses Ollama - unlimited)
```

### Scenario 2: Completely Offline Teaching
```
Prerequisites:
- PDF already processed (embeddings exist)
- Ollama running locally

Steps:
1. Disconnect from internet
2. Run: python app.py
3. Upload the same PDF (loads from disk)
4. Select LLM mode with Ollama
5. Request lectures (works offline!)
```

### Scenario 3: Multiple Textbooks
```
1. Upload Biology.pdf → Hash A → Stored at data/chroma_db/{hash_A}/
2. Upload Physics.pdf → Hash B → Stored at data/chroma_db/{hash_B}/
3. System automatically uses the most recent one
4. Each maintains separate embeddings
```

### Scenario 4: Re-uploading the Same PDF
```
1. Upload sample.pdf (first time)
   → Generates embeddings (~60s)
   
2. Upload sample.pdf again (later)
   → Detects hash match
   → Loads existing embeddings (~2s)
   → No API calls!
```

---

## Performance Tips

### Tip 1: Use Ollama for Teaching
- Gemini API has rate limits
- Ollama is unlimited and free
- Quality is comparable for teaching

### Tip 2: Keep Processed PDFs
- Don't delete `data/chroma_db/` directory
- Embeddings are reused automatically
- Saves time and API costs

### Tip 3: Cache Lectures
- Lectures are cached in `lectures/` directory
- Same topic = instant response
- Clear cache if you want fresh lectures

### Tip 4: Monitor Ollama
```bash
# Check if Ollama is running
curl http://localhost:11434/api/tags

# View Ollama logs
ollama logs
```

---

## Troubleshooting

### Problem: "Ollama service is not running"

**Solution**:
```bash
# Start Ollama
ollama serve

# Verify it's running
curl http://localhost:11434/api/tags
```

### Problem: "Failed to generate embeddings"

**Possible causes**:
1. No Gemini API key
2. Invalid API key
3. Rate limit exceeded

**Solution**:
```bash
# Check .env file
cat .env

# Verify API key is set
echo $GEMINI_API_KEY

# Wait 60 seconds if rate limited
```

### Problem: "No database found"

**Cause**: No PDFs have been processed yet

**Solution**:
1. Go to "Textbook Upload" tab
2. Upload a PDF
3. Wait for processing to complete

### Problem: Slow lecture generation

**Possible causes**:
1. Using Gemini (network latency)
2. Ollama model not loaded

**Solution**:
```bash
# Preload Ollama model
ollama run mistral "test"

# Switch to Ollama in UI
```

---

## Advanced Usage

### Using Different Ollama Models

Edit `teaching/rag_engine.py`:
```python
# Change default model
self.llm_model = "llama2"  # or "codellama", "neural-chat", etc.
```

Then pull the model:
```bash
ollama pull llama2
```

### Viewing PDF Hashes

Check the logs or UI during upload:
```
✓ PDF Hash: abcd1234ef567890... (truncated)
```

Full hash is stored in session state.

### Managing Storage

```bash
# View all processed PDFs
ls data/chroma_db/

# Check storage size
du -sh data/chroma_db/*

# Remove old PDFs (if needed)
rm -rf data/chroma_db/{hash}/
```

---

## System Requirements

### Minimum:
- Python 3.8+
- 4GB RAM
- 2GB disk space
- Internet (for initial PDF processing)

### Recommended:
- Python 3.10+
- 8GB RAM (for Ollama)
- 10GB disk space
- GPU (optional, speeds up Ollama)

---

## Next Steps

1. ✅ Upload your first PDF
2. ✅ Test with Ollama (LLM mode)
3. ✅ Try uploading the same PDF again (see instant loading)
4. ✅ Request multiple lectures on different topics
5. ✅ Test offline mode (disconnect internet)

---

## Support

For issues or questions:
1. Check `REFACTORING_SUMMARY.md` for detailed architecture
2. Review logs in terminal
3. Verify Ollama is running: `curl http://localhost:11434/api/tags`

---

## Summary

**Key Features**:
- 🔍 PDF fingerprinting (no duplicate processing)
- 🦙 Local LLM teaching (Ollama)
- 💾 Persistent embeddings (reused automatically)
- ⚡ Fast duplicate uploads (~2s vs ~60s)
- 🔌 Offline capability (after initial setup)
- 💰 Minimal API costs (~90% reduction)

**Workflow**:
```
Upload PDF → Generate Embeddings (once) → Store by Hash
                                              ↓
                                    Reuse on re-upload
                                              
Request Lecture → Retrieve Chunks → Generate with Ollama → Cache
                                              ↓
                                    Instant on same topic
```

Enjoy your offline-capable AI Tutor! 🎓

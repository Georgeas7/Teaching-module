# 🧠 Senku — Autonomous AI Teacher  
### Complete Setup Guide

---

## 📋 What You Need (Before Starting)

| Tool | Purpose | Free? |
|------|---------|-------|
| Python 3.10 / 3.11 | Run the project | ✅ |
| Ollama + Mistral 7B | The AI brain (offline LLM) | ✅ |
| Piper TTS | Teacher's voice (offline) | ✅ |
| Picovoice Porcupine key | Wake-word detection ("computer") | ✅ Free tier |
| Google Gemini API key | Text embeddings for the PDF | ✅ Free tier |

---

## Step 1 — Install Python

Download **Python 3.10 or 3.11**: https://www.python.org/downloads/

> ⚠️ During install, **check "Add Python to PATH"**.

Verify it works:
```powershell
python --version
```

---

## Step 2 — Clone the Project

```powershell
git clone <your-repo-url>
cd senku
```

---

## Step 3 — Install Ollama (Offline AI)

1. Download and install from: https://ollama.com
2. Pull the AI model (this downloads ~4 GB, do it once):
```powershell
ollama pull mistral:7b
```
3. Start the server — **keep this terminal open while using the app**:
```powershell
ollama serve
```
> ✅ You'll see: `Listening on 127.0.0.1:11434`

---

## Step 4 — Install Piper TTS (Teacher's Voice)

Piper is an external exe — it must be placed at exactly `D:\piper\`.

1. Download the Windows binary from:  
   https://github.com/rhasspy/piper/releases  
   → Get `piper_windows_amd64.zip`

2. Extract it so you have:
   ```
   D:\piper\piper.exe
   ```

3. Download a voice model from:  
   https://huggingface.co/rhasspy/piper-voices/tree/main/en/en_US/kusal/medium  
   → Download both files:
   - `en_US-kusal-medium.onnx`
   - `en_US-kusal-medium.onnx.json`

4. Place them at:
   ```
   D:\piper\voices\en_US-kusal-medium.onnx
   D:\piper\voices\en_US-kusal-medium.onnx.json
   ```

> ⚠️ The paths above are **hardcoded** in the app. The folder structure must match exactly.

---

## Step 5 — Get Your Free API Keys

### Gemini API Key (for PDF embeddings)
1. Go to: https://aistudio.google.com/app/apikey
2. Sign in with your Google account → click **"Create API Key"**
3. Copy the key

### Porcupine Access Key (for wake-word "computer")
1. Go to: https://console.picovoice.ai/signup
2. Create a free account → copy your **Access Key** from the dashboard

---

## Step 6 — Configure the .env File

Open the `.env` file in the project root and fill in your keys:

```env
GEMINI_API_KEY=paste_your_gemini_key_here
PORCUPINE_ACCESS_KEY=paste_your_porcupine_key_here
DEBUG=False
LOG_LEVEL=INFO
```

> 🔒 Never share this file — it contains your private API keys.

---

## Step 7 — Set Up Python Environment

Open a terminal **inside the `senku` folder** and run:

```powershell
python -m venv venv
.\venv\Scripts\activate
pip install -r requirements.txt
```

> ⏳ This takes a few minutes — it installs PyTorch, Whisper, ChromaDB, etc.

---

## Step 8 — Add a PDF Textbook

Drop any textbook PDF into the `data/` folder:

```
senku/
  data/
    your_textbook.pdf   ← place it here
```

---

## Step 9 — Run the App

Make sure Ollama is running (`ollama serve` in a separate terminal), then:

```powershell
python senku.py
```

Open your browser at: **http://localhost:5000**

---

## How to Use

1. **Upload your PDF** in the web UI — first-time processing takes ~1–2 minutes
2. **Click "Start Teaching"** — the AI starts speaking chapter by chapter
3. **Say "computer"** out loud — the teacher pauses and listens for your question
4. **Ask your question** — Whisper transcribes it, Ollama answers it
5. Teaching automatically resumes after the answer

> 🎤 The wake word is **"computer"** (not "hey teacher")

---

## Troubleshooting

| Problem | Fix |
|---------|-----|
| `Ollama is not running` | Run `ollama serve` in a separate terminal |
| `GEMINI_API_KEY not found` | Check your `.env` file has the correct key |
| `Piper executable not found` | Make sure `D:\piper\piper.exe` exists |
| `Piper model not found` | Make sure `D:\piper\voices\en_US-kusal-medium.onnx` exists |
| Wake word not detected | Check mic is set as default device, run `python list_mics.py` |
| `PyAudio` install fails | Run `pip install pipwin` then `pipwin install pyaudio` |
| `(venv)` not showing | Run PowerShell as Administrator |

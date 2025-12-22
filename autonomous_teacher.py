"""
Autonomous AI Teacher Application Launcher

Launches the autonomous teaching interface.
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    """Run the Autonomous AI Teacher application."""
    print("=" * 60)
    print("🤖 Autonomous AI Teacher - Starting...")
    print("=" * 60)
    
    # Get the path to the UI script
    ui_path = Path(__file__).parent / "ui" / "autonomous_teacher_app.py"
    
    if not ui_path.exists():
        print(f"❌ Error: UI script not found at {ui_path}")
        return
    
    # Check for Gemini API Key
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("\n⚠️  WARNING: GEMINI_API_KEY not found in environment.")
        print("   Embeddings generation requires an API key for new PDFs.")
        print("   Set it in your .env file.\n")
    
    # Check for Ollama
    print("\n🦙 Checking Ollama status...")
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            print("   ✅ Ollama is running")
        else:
            print("   ⚠️  Ollama responded with error")
    except:
        print("   ❌ Ollama is not running")
        print("   Please start Ollama: ollama serve")
        print("   The autonomous teacher requires Ollama for teaching.\n")
    
    print("\n🚀 Launching Autonomous Teacher UI...")
    print("   Press Ctrl+C to stop the application.\n")
    
    # Run Streamlit
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ui_path)], check=True)
    except KeyboardInterrupt:
        print("\n👋 Autonomous Teacher stopped.")
    except Exception as e:
        print(f"\n❌ Failed to launch UI: {e}")

if __name__ == "__main__":
    main()

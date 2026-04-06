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
    print("🧠 Senku – Autonomous AI Teacher")
    print("=" * 60)
    
    # Get the path to the UI script
    ui_path = Path(__file__).parent / "ui" / "autonomous_teacher_app.py"
    
    if not ui_path.exists():
        print(f" Error: UI script not found at {ui_path}")
        return
    
    # Check for API Key (internal requirement, generic message)
    api_key = os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY")
    if not api_key:
        print("\n⚠️  WARNING: API key not found in environment.")
        print("   Embeddings generation requires an API key for new PDFs.")
        print("   Set it in your .env file.\n")
    
    # Check for backend service (Ollama, but don't mention it)
    print("\n🧠 Checking Senku status...")
    try:
        import requests
        response = requests.get("http://localhost:11434/api/tags", timeout=2)
        if response.status_code == 200:
            print("   ✅ Senku is ready")
        else:
            print("     Senku responded with error")
    except:
        print("    Senku is not running")
        print("   Please start the backend service: ollama serve")
        print("   The autonomous teacher requires this service.\n")
    
    print("\n🚀 Launching Senku UI...")
    print("   Press Ctrl+C to stop the application.\n")
    
    # Run Streamlit
    try:
        subprocess.run([sys.executable, "-m", "streamlit", "run", str(ui_path)], check=True)
    except KeyboardInterrupt:
        print("\n👋 Senku stopped.")
    except Exception as e:
        print(f"\n❌ Failed to launch UI: {e}")

if __name__ == "__main__":
    main()

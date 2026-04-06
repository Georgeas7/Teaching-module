"""
Senku Modern UI Launcher

Quick launcher for the modern web interface.
"""

import os
import sys
import subprocess
from pathlib import Path

def main():
    print("=" * 60)
    print("🧠 Senku - Modern UI Launcher")
    print("=" * 60)
    print()
    
    # Check if Flask is installed
    try:
        import flask
        import flask_cors
        print("✅ Flask dependencies found")
    except ImportError:
        print("❌ Flask dependencies not found")
        print("\n📦 Installing required packages...")
        subprocess.run([sys.executable, "-m", "pip", "install", "-r", "web/requirements.txt"])
        print("✅ Installation complete")
    
    print()
    print("🚀 Starting Senku Modern UI...")
    print("📍 URL: http://localhost:5000")
    print("💡 Press Ctrl+C to stop")
    print()
    
    # Run the API server
    try:
        subprocess.run([sys.executable, "api_server.py"])
    except KeyboardInterrupt:
        print("\n\n👋 Senku stopped. Goodbye!")

if __name__ == "__main__":
    main()

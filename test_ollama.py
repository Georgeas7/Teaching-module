"""
Test Ollama Integration

This script tests the Ollama integration to ensure it's working correctly.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from teaching.rag_engine import generate_with_ollama

def test_ollama_connection():
    """Test if Ollama service is running and responding."""
    print("=" * 60)
    print("Testing Ollama Integration")
    print("=" * 60)
    
    try:
        print("\n1. Testing Ollama connection...")
        prompt = "Say 'Hello, I am Ollama!' and nothing else."
        
        response = generate_with_ollama(prompt, model="mistral")
        
        print(f"✓ Ollama is working!")
        print(f"\nResponse from Ollama:")
        print("-" * 60)
        print(response)
        print("-" * 60)
        
        return True
        
    except Exception as e:
        print(f"✗ Ollama test failed: {e}")
        print("\nTroubleshooting:")
        print("1. Make sure Ollama is installed: https://ollama.ai")
        print("2. Start Ollama service: ollama serve")
        print("3. Pull the mistral model: ollama pull mistral")
        print("4. Verify it's running: curl http://localhost:11434/api/tags")
        return False


def test_ollama_teaching():
    """Test Ollama with a teaching prompt."""
    print("\n" + "=" * 60)
    print("Testing Ollama Teaching Capability")
    print("=" * 60)
    
    try:
        print("\n2. Testing teaching generation...")
        
        teaching_prompt = """You are a school teacher. Explain the concept of photosynthesis in simple terms.

Structure your response as:
1. Introduction
2. Main explanation
3. Key points
4. Summary

Keep it brief (3-4 sentences per section)."""

        response = generate_with_ollama(teaching_prompt, model="mistral")
        
        print(f"✓ Teaching generation successful!")
        print(f"\nGenerated Lecture:")
        print("-" * 60)
        print(response)
        print("-" * 60)
        
        return True
        
    except Exception as e:
        print(f"✗ Teaching test failed: {e}")
        return False


if __name__ == "__main__":
    print("\nAI Tutor - Ollama Integration Test\n")
    
    # Test 1: Basic connection
    test1_passed = test_ollama_connection()
    
    if test1_passed:
        # Test 2: Teaching capability
        test2_passed = test_ollama_teaching()
        
        if test2_passed:
            print("\n" + "=" * 60)
            print("✅ All tests passed! Ollama is ready for teaching.")
            print("=" * 60)
            print("\nYou can now:")
            print("1. Run the AI Tutor: python app.py")
            print("2. Select 'LLM' mode in the UI")
            print("3. Choose 'ollama' as the provider")
            print("4. Start teaching!")
        else:
            print("\n" + "=" * 60)
            print("⚠️ Basic connection works, but teaching failed.")
            print("=" * 60)
    else:
        print("\n" + "=" * 60)
        print("❌ Ollama is not running or not configured correctly.")
        print("=" * 60)
        print("\nPlease fix the issues above and try again.")

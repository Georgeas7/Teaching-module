"""
Quick Voice Demo

Demonstrates the AI teacher speaking a short lesson.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

def main():
    print("=" * 70)
    print("🎓 AI TEACHER VOICE DEMONSTRATION")
    print("=" * 70)
    print()
    
    try:
        from teaching.tts_engine import create_tts_engine
        
        # Create TTS engine
        print("Initializing AI teacher voice...")
        tts = create_tts_engine(rate=150, volume=0.9, voice_gender="female")
        print("✅ Voice initialized\n")
        
        # Demo lesson
        lesson = """Lesson 1

Good morning, students! Welcome to our AI-powered classroom.

Today, I'm demonstrating the new text-to-speech feature. As you can hear, I can now speak lessons aloud, just like a real teacher would in a classroom.

This makes learning more engaging because you can both see and hear the content. It's especially helpful when the lesson is displayed on a projector.

Let's make learning interactive and fun together!"""
        
        print("📖 Lesson Content:")
        print("-" * 70)
        print(lesson)
        print("-" * 70)
        print()
        
        print("🔊 Now speaking the lesson aloud...")
        print("   (You should hear the AI teacher's voice)")
        print()
        
        # Speak the lesson
        tts.speak_lesson(lesson, lesson_number=1)
        
        print()
        print("=" * 70)
        print("✅ DEMONSTRATION COMPLETE")
        print("=" * 70)
        print()
        print("The AI teacher can now:")
        print("  ✓ Speak lessons aloud")
        print("  ✓ Use natural sentence-by-sentence pacing")
        print("  ✓ Work completely offline")
        print("  ✓ Be configured for different speech rates")
        print()
        print("Ready for classroom use! 🎓")
        
        # Cleanup
        tts.cleanup()
        
    except Exception as e:
        print(f"❌ Demo failed: {e}")
        import traceback
        traceback.print_exc()

if __name__ == "__main__":
    main()

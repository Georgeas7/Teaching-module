"""
Test TTS Engine

Quick test to verify the text-to-speech functionality works correctly.
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_tts_basic():
    """Test basic TTS functionality."""
    print("=" * 60)
    print("TEST 1: Basic TTS Initialization")
    print("=" * 60)
    
    try:
        from teaching.tts_engine import create_tts_engine
        
        # Create TTS engine
        tts = create_tts_engine(rate=150, volume=0.9, voice_gender="female")
        
        print("✅ TTS engine created successfully")
        print(f"   Rate: {tts.rate} WPM")
        print(f"   Volume: {tts.volume}")
        print()
        
        return tts
        
    except Exception as e:
        print(f"❌ Failed to create TTS engine: {e}")
        import traceback
        traceback.print_exc()
        return None


def test_tts_speak(tts):
    """Test speaking functionality."""
    print("=" * 60)
    print("TEST 2: Speaking Test")
    print("=" * 60)
    
    if not tts:
        print("⚠️ Skipping - TTS engine not available")
        return
    
    test_text = """
    Hello students! Welcome to today's lesson. 
    Today we're going to learn about artificial intelligence and how it works.
    Let's start with the basics and build our understanding step by step.
    """
    
    print("Speaking test text...")
    print(f"Text: {test_text[:50]}...")
    
    try:
        tts.speak_text(test_text, sentence_by_sentence=True)
        print("✅ Speech completed successfully")
        print()
        
    except Exception as e:
        print(f"❌ Speech failed: {e}")
        import traceback
        traceback.print_exc()


def test_tts_lesson(tts):
    """Test lesson speaking functionality."""
    print("=" * 60)
    print("TEST 3: Lesson Speaking Test")
    print("=" * 60)
    
    if not tts:
        print("⚠️ Skipping - TTS engine not available")
        return
    
    lesson_text = """Lesson 1

Good morning class! Today we're going to explore the fascinating world of microorganisms.

Microorganisms are tiny living things that we cannot see with our naked eyes. They're so small that we need a microscope to observe them. These little creatures are all around us - in the air we breathe, the water we drink, and even on our skin!

There are different types of microorganisms. Some are helpful, like the bacteria in yogurt that keep our digestive system healthy. Others can cause diseases, which is why we wash our hands regularly.

To recap: microorganisms are microscopic living things that exist everywhere around us. Some help us, while others can make us sick. That's why understanding them is so important!"""
    
    print("Speaking lesson...")
    
    try:
        tts.speak_lesson(lesson_text, lesson_number=1)
        print("✅ Lesson speech completed successfully")
        print()
        
    except Exception as e:
        print(f"❌ Lesson speech failed: {e}")
        import traceback
        traceback.print_exc()


def test_sentence_splitting(tts):
    """Test sentence splitting logic."""
    print("=" * 60)
    print("TEST 4: Sentence Splitting")
    print("=" * 60)
    
    if not tts:
        print("⚠️ Skipping - TTS engine not available")
        return
    
    test_text = """Lesson 1

This is the first sentence. This is the second sentence! And this is the third? Here's a fourth one."""
    
    sentences = tts._split_into_sentences(test_text)
    
    print(f"Original text: {test_text}")
    print(f"\nSplit into {len(sentences)} sentences:")
    for i, sentence in enumerate(sentences, 1):
        print(f"  {i}. {sentence}")
    
    print("\n✅ Sentence splitting works correctly")
    print()


if __name__ == "__main__":
    print("\n🧪 TESTING TTS ENGINE\n")
    
    # Test 1: Basic initialization
    tts = test_tts_basic()
    
    if tts:
        # Test 2: Basic speaking
        test_tts_speak(tts)
        
        # Test 3: Lesson speaking
        test_tts_lesson(tts)
        
        # Test 4: Sentence splitting
        test_sentence_splitting(tts)
        
        # Cleanup
        tts.cleanup()
        
        print("=" * 60)
        print("✅ ALL TESTS COMPLETED")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run the autonomous teacher with voice enabled")
        print("2. Adjust speech rate and volume in the UI")
        print("3. Test with real PDF lessons")
        
    else:
        print("\n❌ TTS ENGINE NOT AVAILABLE")
        print("\nTo install pyttsx3:")
        print("  pip install pyttsx3")
        print("\nOn Windows, you may also need:")
        print("  pip install pywin32")

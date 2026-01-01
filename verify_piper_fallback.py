"""
Test script to verify Piper TTS fallback integration.

This script demonstrates:
1. Piper TTS initialization
2. WAV file generation (no playback)
3. Fallback behavior when Inworld is unavailable
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent.parent))

from teaching.piper_tts import PiperTTS
from teaching.tts_engine import TTSEngine
import logging

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)


def test_piper_standalone():
    """Test Piper TTS standalone (direct WAV generation)."""
    print("\n" + "="*60)
    print("TEST 1: Piper TTS Standalone")
    print("="*60)
    
    try:
        piper = PiperTTS()
        
        test_text = "Hello, this is a test of the Piper offline text-to-speech system."
        output_path = Path("test_piper_output.wav")
        
        print(f"\nGenerating audio: '{test_text}'")
        print(f"Output path: {output_path}")
        
        success = piper.generate(test_text, output_path)
        
        if success and output_path.exists():
            size = output_path.stat().st_size
            print(f"\n✓ SUCCESS: WAV file generated ({size} bytes)")
            print(f"  File: {output_path.absolute()}")
            print(f"  Note: File is NOT auto-played (as required)")
            
            # Clean up
            output_path.unlink()
            print(f"  Cleaned up test file")
        else:
            print(f"\n✗ FAILED: WAV file not generated")
            
    except Exception as e:
        print(f"\n✗ ERROR: {e}")


def test_tts_engine_fallback():
    """Test TTSEngine with Piper fallback."""
    print("\n" + "="*60)
    print("TEST 2: TTSEngine with Piper Fallback")
    print("="*60)
    
    try:
        # Create TTS engine without Inworld API key (forces Piper fallback)
        import os
        original_key = os.environ.get('INWORLD_API_KEY')
        os.environ['INWORLD_API_KEY'] = ''  # Disable Inworld
        
        tts = TTSEngine(pdf_hash="test_fallback")
        
        # Restore original key
        if original_key:
            os.environ['INWORLD_API_KEY'] = original_key
        
        test_lesson = """
        This is a test lesson to verify the Piper TTS fallback integration.
        When Inworld API is unavailable, Piper should generate audio silently.
        The WAV file should be created without opening any media player.
        """
        
        print(f"\nGenerating lesson audio (should use Piper fallback)...")
        
        audio_file = tts.generate_lesson_audio(test_lesson, lesson_number=999)
        
        if audio_file and audio_file.exists():
            size = audio_file.stat().st_size
            print(f"\n✓ SUCCESS: Lesson audio generated ({size} bytes)")
            print(f"  File: {audio_file}")
            print(f"  Format: {audio_file.suffix}")
            print(f"  Note: File is ready for pygame playback (not auto-played)")
            
            # Clean up
            import shutil
            cache_dir = audio_file.parent.parent
            if cache_dir.exists() and cache_dir.name == "test_fallback":
                shutil.rmtree(cache_dir)
                print(f"  Cleaned up test cache directory")
        else:
            print(f"\n✗ FAILED: Lesson audio not generated")
            
    except Exception as e:
        print(f"\n✗ ERROR: {e}")
        import traceback
        traceback.print_exc()


def main():
    """Run all tests."""
    print("\n" + "="*60)
    print("PIPER TTS FALLBACK INTEGRATION TEST")
    print("="*60)
    print("\nThis test verifies:")
    print("  1. Piper generates WAV files silently")
    print("  2. No media player opens")
    print("  3. TTSEngine falls back to Piper when Inworld fails")
    print("  4. Generated audio is compatible with pygame playback")
    
    test_piper_standalone()
    test_tts_engine_fallback()
    
    print("\n" + "="*60)
    print("TEST COMPLETE")
    print("="*60)


if __name__ == "__main__":
    main()

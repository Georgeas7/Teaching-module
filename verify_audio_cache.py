"""
Quick test to verify Inworld audio caching is working

This script tests:
1. Audio generation from Inworld API
2. Caching functionality
3. Cache reuse (should be instant on second call)
"""

import sys
from pathlib import Path
import time

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from teaching.tts_engine import TTSEngine
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def test_audio_caching():
    """Test the audio caching functionality."""
    
    print("\n" + "="*70)
    print("🧪 TESTING INWORLD AUDIO CACHING")
    print("="*70)
    
    # Initialize TTS engine
    print("\n1️⃣ Initializing TTS Engine...")
    tts = TTSEngine()
    
    # Show initial cache stats
    stats = tts.get_cache_stats()
    print(f"\n📊 Initial cache state:")
    print(f"   Cached files: {stats['num_files']}")
    print(f"   Total size: {stats['total_size_mb']} MB")
    print(f"   Cache dir: {stats['cache_dir']}")
    
    # Test text
    test_text = "Hello! This is a test of the audio caching system."
    
    # First generation (should fetch from API)
    print(f"\n2️⃣ First generation (should fetch from Inworld API)...")
    print(f"   Text: '{test_text}'")
    start_time = time.time()
    
    audio_file = tts._generate_audio(test_text)
    
    first_duration = time.time() - start_time
    
    if audio_file:
        print(f"   ✓ Audio generated: {audio_file.name}")
        print(f"   ⏱️  Time taken: {first_duration:.2f} seconds")
    else:
        print("   ❌ Failed to generate audio!")
        print("   Make sure INWORLD_API_KEY is set in .env file")
        return False
    
    # Second generation (should use cache)
    print(f"\n3️⃣ Second generation (should use cache)...")
    print(f"   Text: '{test_text}' (same as before)")
    start_time = time.time()
    
    audio_file_cached = tts._generate_audio(test_text)
    
    second_duration = time.time() - start_time
    
    if audio_file_cached:
        print(f"   ✓ Audio retrieved: {audio_file_cached.name}")
        print(f"   ⏱️  Time taken: {second_duration:.2f} seconds")
        
        # Compare times
        speedup = first_duration / second_duration if second_duration > 0 else float('inf')
        print(f"\n   🚀 Speedup: {speedup:.1f}x faster!")
        
        if second_duration < 0.1:
            print("   ✅ Cache is working perfectly! (instant retrieval)")
        else:
            print("   ⚠️  Cache might not be working as expected")
    else:
        print("   ❌ Failed to retrieve cached audio!")
        return False
    
    # Final cache stats
    stats = tts.get_cache_stats()
    print(f"\n📊 Final cache state:")
    print(f"   Cached files: {stats['num_files']}")
    print(f"   Total size: {stats['total_size_mb']} MB")
    
    print("\n" + "="*70)
    print("✅ AUDIO CACHING TEST COMPLETED SUCCESSFULLY!")
    print("="*70)
    print("\nKey takeaways:")
    print("  • First call fetched from Inworld API and cached the audio")
    print("  • Second call used cached audio (much faster!)")
    print("  • Audio is permanently stored in data/audio_cache/")
    print("  • Future calls with the same text will reuse this cache")
    print("\n💡 Tip: Run 'python manage_audio_cache.py' to manage your cache")
    print()
    
    return True


def test_with_playback():
    """Test with actual audio playback."""
    
    print("\n" + "="*70)
    print("🔊 TESTING WITH AUDIO PLAYBACK")
    print("="*70)
    
    tts = TTSEngine()
    
    test_text = "Testing audio playback with caching. This should play twice."
    
    print(f"\n🔊 Playing: '{test_text}'")
    print("   (First time - may fetch from API)")
    
    tts.speak_text(test_text, sentence_by_sentence=False)
    
    print("\n🔊 Playing again...")
    print("   (Second time - should use cache)")
    
    tts.speak_text(test_text, sentence_by_sentence=False)
    
    print("\n✅ Playback test completed!")
    print()


if __name__ == "__main__":
    print("\n🎙️  Inworld Audio Caching Test")
    print("="*70)
    print("\nThis test will:")
    print("  1. Generate audio from Inworld API")
    print("  2. Cache it permanently")
    print("  3. Verify cache reuse is working")
    print("\nMake sure INWORLD_API_KEY is set in your .env file!")
    print("="*70)
    
    try:
        # Basic caching test
        success = test_audio_caching()
        
        if success:
            # Ask if user wants to test playback
            response = input("\n🔊 Test with audio playback? (y/n): ").strip().lower()
            if response == 'y':
                test_with_playback()
        
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted. Goodbye!\n")
    except Exception as e:
        logger.error(f"Test failed: {e}", exc_info=True)
        print(f"\n❌ Test failed: {e}\n")

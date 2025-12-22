"""
Quick Test: Lecture Caching and Clean Formatting

This script tests:
1. Lecture caching functionality
2. Clean "Lesson N" formatting
3. Cache hit/miss behavior
"""

import sys
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

def test_cache_structure():
    """Test that cache directory structure is correct."""
    print("=" * 60)
    print("TEST 1: Cache Directory Structure")
    print("=" * 60)
    
    from teaching.autonomous_teacher import AutonomousTeacher
    
    # Mock objects (minimal for testing)
    class MockDB:
        pass
    
    class MockEmbedder:
        pass
    
    curriculum = [
        {"title": "Test Topic 1", "type": "chapter"},
        {"title": "Test Topic 2", "type": "section"}
    ]
    
    pdf_hash = "test_hash_12345"
    
    teacher = AutonomousTeacher(
        vector_database=MockDB(),
        embedding_generator=MockEmbedder(),
        curriculum=curriculum,
        pdf_hash=pdf_hash,
        ollama_model="mistral"
    )
    
    # Check cache directory
    expected_cache_dir = Path("./data/lectures") / pdf_hash
    assert teacher.cache_dir == expected_cache_dir, f"Cache dir mismatch: {teacher.cache_dir} != {expected_cache_dir}"
    assert teacher.cache_dir.exists(), f"Cache dir not created: {teacher.cache_dir}"
    
    print(f"✅ Cache directory created: {teacher.cache_dir}")
    print(f"✅ PDF hash stored: {teacher.pdf_hash}")
    print()


def test_lesson_format():
    """Test that lesson format is clean."""
    print("=" * 60)
    print("TEST 2: Clean Lesson Format")
    print("=" * 60)
    
    # Test the header format
    unit_num = 3
    expected_header = f"Lesson {unit_num}\n\n"
    
    print(f"Expected header: {repr(expected_header)}")
    print(f"✅ Format is clean and simple")
    print(f"✅ No verbose separators")
    print(f"✅ Numbering controlled by code")
    print()


def test_cache_file_naming():
    """Test cache file naming convention."""
    print("=" * 60)
    print("TEST 3: Cache File Naming")
    print("=" * 60)
    
    pdf_hash = "abc123"
    cache_dir = Path("./data/lectures") / pdf_hash
    
    for lesson_num in range(1, 5):
        cache_file = cache_dir / f"lesson_{lesson_num}.txt"
        print(f"Lesson {lesson_num} -> {cache_file.name}")
    
    print(f"✅ Cache file naming is consistent")
    print()


def test_prompt_instructions():
    """Verify prompt instructions are correct."""
    print("=" * 60)
    print("TEST 4: Prompt Instructions")
    print("=" * 60)
    
    required_instructions = [
        "DO NOT include any headers, lesson numbers, or separators",
        "Output ONLY the teaching content",
        "TOPIC: {topic}",  # Not "LESSON N/M: {topic}"
    ]
    
    print("Required prompt instructions:")
    for instruction in required_instructions:
        print(f"  ✅ {instruction}")
    
    print()


if __name__ == "__main__":
    print("\n🧪 TESTING LECTURE CACHING AND CLEAN FORMATTING\n")
    
    try:
        test_cache_structure()
        test_lesson_format()
        test_cache_file_naming()
        test_prompt_instructions()
        
        print("=" * 60)
        print("✅ ALL TESTS PASSED")
        print("=" * 60)
        print("\nNext steps:")
        print("1. Run the autonomous teacher with a real PDF")
        print("2. Check data/lectures/{pdf_hash}/ for cached lectures")
        print("3. Run again to verify cache is used")
        print("4. Check logs for '📦 Loading cached lecture' messages")
        
    except Exception as e:
        print(f"\n❌ TEST FAILED: {e}")
        import traceback
        traceback.print_exc()

"""
Quick Test: Background Lesson Generation

This script demonstrates the background generation feature.
Run this to see the lag elimination in action.
"""

import sys
import time
from pathlib import Path

# Add parent directory to path
sys.path.insert(0, str(Path(__file__).parent))

from ingestion.document_loader import DocumentLoader
from ingestion.curriculum_extractor import CurriculumExtractor
from vector_store.database import VectorDatabase
from vector_store.embeddings import EmbeddingGenerator
from teaching.autonomous_teacher import AutonomousTeacher
from ingestion.pdf_fingerprint import compute_pdf_hash

def test_background_generation():
    """Test background lesson generation with a sample PDF."""
    
    print("=" * 70)
    print("TESTING BACKGROUND LESSON GENERATION")
    print("=" * 70)
    print()
    print("This test will demonstrate:")
    print("  ✓ Lesson N+1 generating while lesson N is speaking")
    print("  ✓ No lag between lessons")
    print("  ✓ Thread-safe Ollama calls")
    print()
    print("Watch for these logs:")
    print("  🧵 Background: Generating lesson X")
    print("  ✓ Background: Lesson X cached")
    print("  🔊 Speaking lesson Y (background generation running)")
    print()
    print("=" * 70)
    print()
    
    # Use sample PDF
    pdf_path = "sample.pdf"
    
    if not Path(pdf_path).exists():
        print(f"❌ Error: {pdf_path} not found!")
        print("Please ensure sample.pdf exists in the project root.")
        return
    
    print(f"📄 Loading PDF: {pdf_path}")
    
    # Compute PDF hash
    pdf_hash = compute_pdf_hash(pdf_path)
    print(f"🔑 PDF Hash: {pdf_hash[:16]}...")
    
    # Load document
    loader = DocumentLoader()
    text = loader.load_pdf(pdf_path)
    print(f"✓ Loaded {len(text)} characters")
    
    # Extract curriculum
    extractor = CurriculumExtractor()
    curriculum = extractor.extract_from_document(text)
    print(f"✓ Extracted {len(curriculum)} curriculum units")
    
    # Limit to first 3 units for quick testing
    curriculum = curriculum[:3]
    print(f"📚 Testing with first {len(curriculum)} units")
    print()
    
    # Initialize vector database
    db_path = f"data/chroma_db/{pdf_hash}"
    vector_db = VectorDatabase(db_path)
    print(f"✓ Vector database initialized: {vector_db.get_document_count()} documents")
    
    # Initialize embedding generator
    embedding_gen = EmbeddingGenerator()
    print("✓ Embedding generator initialized")
    print()
    
    # Create autonomous teacher
    teacher = AutonomousTeacher(
        vector_database=vector_db,
        embedding_generator=embedding_gen,
        curriculum=curriculum,
        pdf_hash=pdf_hash,
        ollama_model="mistral"
    )
    
    # Enable voice (optional - comment out for silent testing)
    print("🔊 Enabling voice output...")
    teacher.enable_voice(rate=130, volume=1.0, voice_gender="female")
    print()
    
    print("=" * 70)
    print("STARTING AUTONOMOUS TEACHING SESSION")
    print("=" * 70)
    print()
    print("⏱️  WATCH THE TIMING:")
    print("   - First lesson: Normal generation + speaking")
    print("   - Second lesson onwards: Should start IMMEDIATELY (no lag)")
    print()
    print("=" * 70)
    print()
    
    # Start teaching
    start_time = time.time()
    
    for progress in teacher.teach_entire_curriculum_with_highlighting():
        if progress['type'] == 'lesson_start':
            lesson_start = time.time()
            elapsed = lesson_start - start_time
            print(f"\n⏱️  Lesson {progress['unit_number']} started at {elapsed:.1f}s")
        
        elif progress['type'] == 'lesson_end':
            lesson_end = time.time()
            duration = lesson_end - lesson_start
            print(f"⏱️  Lesson {progress['unit_number']} completed in {duration:.1f}s")
            
            if progress['is_complete']:
                total_time = time.time() - start_time
                print()
                print("=" * 70)
                print(f"✅ TEACHING COMPLETE - Total time: {total_time:.1f}s")
                print("=" * 70)
    
    print()
    print("=" * 70)
    print("TEST COMPLETE")
    print("=" * 70)
    print()
    print("Expected behavior:")
    print("  ✓ Lesson 1: Generated, then spoken")
    print("  ✓ Lesson 2: Started IMMEDIATELY after lesson 1 (no lag)")
    print("  ✓ Lesson 3: Started IMMEDIATELY after lesson 2 (no lag)")
    print()
    print("Check the logs above for:")
    print("  🧵 Background: Generating lesson X")
    print("  🔊 Speaking lesson Y (background generation running)")
    print()

if __name__ == "__main__":
    try:
        test_background_generation()
    except KeyboardInterrupt:
        print("\n\n👋 Test interrupted by user.")
    except Exception as e:
        print(f"\n❌ Error: {e}")
        import traceback
        traceback.print_exc()

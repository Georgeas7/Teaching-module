"""
Debug script to test question capture and see actual errors
"""

import logging
import sys
import traceback

# Configure logging to see everything
logging.basicConfig(
    level=logging.DEBUG,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

try:
    logger.info("=" * 60)
    logger.info("DEBUGGING QUESTION CAPTURE")
    logger.info("=" * 60)
    
    # Step 1: Import
    logger.info("\n1. Importing question_capturer...")
    from teaching.question_capturer import get_question_capturer
    logger.info("   ✓ Import successful")
    
    # Step 2: Create instance
    logger.info("\n2. Creating QuestionCapturer instance...")
    capturer = get_question_capturer()
    logger.info("   ✓ Instance created")
    
    # Step 3: Load models
    logger.info("\n3. Loading Whisper model...")
    capturer.load_model()
    logger.info("   ✓ Whisper loaded")
    
    logger.info("\n4. Loading Silero VAD model...")
    capturer._load_vad_model()
    logger.info("   ✓ VAD loaded")
    
    # Step 4: Try to capture
    logger.info("\n5. Testing capture_question()...")
    logger.info("\n" + "=" * 60)
    logger.info("🎙️  SPEAK NOW! (Will record for a few seconds)")
    logger.info("=" * 60 + "\n")
    
    question = capturer.capture_question()
    
    logger.info("\n" + "=" * 60)
    logger.info(f"RESULT: '{question}'")
    logger.info("=" * 60)
    
    if question:
        logger.info("\n✓ SUCCESS - Question captured!")
    else:
        logger.warning("\n  WARNING - Empty result (but no crash)")
    
except Exception as e:
    logger.error("\n" + "=" * 60)
    logger.error("✗ ERROR OCCURRED:")
    logger.error("=" * 60)
    logger.error(f"\nError type: {type(e).__name__}")
    logger.error(f"Error message: {str(e)}")
    logger.error("\nFull traceback:")
    logger.error(traceback.format_exc())
    logger.error("=" * 60)
    sys.exit(1)

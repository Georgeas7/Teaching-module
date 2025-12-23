"""
Text-to-Speech Engine for AI Teacher

Provides offline voice synthesis for autonomous teaching.
Uses pyttsx3 for cross-platform, offline TTS.

Features:
- Offline TTS (no internet required)
- Sentence-by-sentence speech
- Teacher-like voice settings
- Adjustable speech rate for clarity
- Cross-platform support (Windows, Mac, Linux)
"""

import logging
import re
from typing import Optional, List
import pyttsx3

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


class TTSEngine:
    """
    Text-to-Speech Engine for AI Teacher.
    
    Converts teaching text into spoken audio using offline TTS.
    Optimized for classroom teaching with clear, calm speech.
    """
    
    def __init__(
        self,
        rate: int = 150,
        volume: float = 0.9,
        voice_gender: str = "female"
    ):
        """
        Initialize the TTS Engine.
        
        Args:
            rate: Speech rate (words per minute). Default 150 (slower for clarity)
            volume: Volume level (0.0 to 1.0). Default 0.9
            voice_gender: Preferred voice gender ("female" or "male")
        """
        self.rate = rate
        self.volume = volume
        self.voice_gender = voice_gender
        self.engine = None
        
        # Initialize engine
        self._initialize_engine()
        
        logger.info(
            f"TTSEngine initialized: rate={rate}, volume={volume}, "
            f"voice={voice_gender}"
        )
    
    def _initialize_engine(self):
        """Initialize pyttsx3 engine with teacher-optimized settings."""
        try:
            self.engine = pyttsx3.init()
            
            # Set speech rate (slower for classroom clarity)
            self.engine.setProperty('rate', self.rate)
            
            # Set volume
            self.engine.setProperty('volume', self.volume)
            
            # Select voice based on gender preference
            self._set_voice()
            
            logger.info("✓ TTS engine initialized successfully")
            
        except Exception as e:
            logger.error(f"Failed to initialize TTS engine: {e}")
            raise
    
    def _set_voice(self):
        """Set voice based on gender preference."""
        try:
            voices = self.engine.getProperty('voices')
            
            if not voices:
                logger.warning("No voices available")
                return
            
            # Try to find a voice matching the gender preference
            selected_voice = None
            
            for voice in voices:
                voice_name = voice.name.lower()
                
                if self.voice_gender == "female" and "female" in voice_name:
                    selected_voice = voice.id
                    break
                elif self.voice_gender == "male" and "male" in voice_name:
                    selected_voice = voice.id
                    break
            
            # Fallback: use first available voice
            if not selected_voice:
                selected_voice = voices[0].id
                logger.info(f"Using default voice: {voices[0].name}")
            
            self.engine.setProperty('voice', selected_voice)
            
        except Exception as e:
            logger.warning(f"Could not set voice preference: {e}")
    
    def speak_text(self, text: str, sentence_by_sentence: bool = True):
        """
        Speak the given text aloud.
        
        Args:
            text: Text to speak
            sentence_by_sentence: If True, speak sentence-by-sentence with pauses
        """
        if not text or not text.strip():
            logger.warning("Empty text provided for speech")
            return
        
        try:
            if sentence_by_sentence:
                # Split into sentences and speak each one
                sentences = self._split_into_sentences(text)
                
                logger.info(f"🔊 Speaking {len(sentences)} sentences...")
                
                for i, sentence in enumerate(sentences, 1):
                    if sentence.strip():
                        logger.debug(f"  Speaking sentence {i}/{len(sentences)}")
                        self.engine.say(sentence)
                        self.engine.runAndWait()
            else:
                # Speak entire text at once
                logger.info("🔊 Speaking text...")
                self.engine.say(text)
                self.engine.runAndWait()
            
            logger.info("✓ Speech completed")
            
        except Exception as e:
            logger.error(f"Speech failed: {e}")
    
    def _split_into_sentences(self, text: str) -> List[str]:
        """
        Split text into sentences for natural speech pacing.
        
        Args:
            text: Text to split
        
        Returns:
            List of sentences
        """
        # Remove "Lesson N" header if present
        text = re.sub(r'^Lesson \d+\s*\n+', '', text)
        
        # Split on sentence boundaries (., !, ?)
        # Keep the punctuation with the sentence
        sentences = re.split(r'(?<=[.!?])\s+', text)
        
        # Filter out empty sentences
        sentences = [s.strip() for s in sentences if s.strip()]
        
        return sentences
    
    def speak_lesson(self, lesson_text: str, lesson_number: int):
        """
        Speak a complete lesson with proper introduction.
        
        Args:
            lesson_text: The lesson content to speak
            lesson_number: The lesson number
        """
        logger.info(f"🎓 Starting to speak Lesson {lesson_number}")
        
        try:
            # Introduce the lesson
            intro = f"Lesson {lesson_number}."
            self.engine.say(intro)
            self.engine.runAndWait()
            
            # Small pause after introduction
            import time
            time.sleep(0.5)
            
            # Speak the lesson content
            self.speak_text(lesson_text, sentence_by_sentence=True)
            
            logger.info(f"✓ Completed speaking Lesson {lesson_number}")
            
        except Exception as e:
            logger.error(f"Failed to speak lesson: {e}")
    
    def speak_lesson_with_callback(
        self,
        lesson_text: str,
        lesson_number: int,
        on_sentence_start=None,
        on_sentence_end=None
    ):
        """
        Speak a complete lesson with callbacks for sentence highlighting.
        
        This method enables synchronized text highlighting by calling
        callbacks before and after speaking each sentence.
        
        Args:
            lesson_text: The lesson content to speak
            lesson_number: The lesson number
            on_sentence_start: Callback(sentence_index, sentence_text) called before speaking
            on_sentence_end: Callback(sentence_index, sentence_text) called after speaking
        """
        logger.info(f"🎓 Starting to speak Lesson {lesson_number} with callbacks")
        
        try:
            import time
            
            # Introduce the lesson
            intro = f"Lesson {lesson_number}."
            self.engine.say(intro)
            self.engine.runAndWait()
            
            # Small pause after introduction
            time.sleep(1.0)
            
            # Split lesson into sentences
            sentences = self._split_into_sentences(lesson_text)
            
            logger.info(f"  🔊 Speaking {len(sentences)} sentences with highlighting...")
            
            # Speak each sentence with callbacks
            for i, sentence in enumerate(sentences):
                if sentence.strip():
                    # Call before-speak callback (for bold highlighting)
                    if on_sentence_start:
                        on_sentence_start(i, sentence)
                    
                    # Small pause before speaking
                    time.sleep(0.3)
                    
                    # Speak the sentence
                    logger.debug(f"  Speaking sentence {i+1}/{len(sentences)}")
                    self.engine.say(sentence)
                    self.engine.runAndWait()
                    
                    # Call after-speak callback (to remove bold)
                    if on_sentence_end:
                        on_sentence_end(i, sentence)
                    
                    # Small pause between sentences
                    time.sleep(0.2)
            
            logger.info(f"✓ Completed speaking Lesson {lesson_number}")
            
        except Exception as e:
            logger.error(f"Failed to speak lesson with callbacks: {e}")
    
    def get_sentences(self, lesson_text: str) -> List[str]:
        """
        Get the list of sentences from lesson text.
        
        This is useful for pre-rendering text with proper sentence boundaries.
        
        Args:
            lesson_text: The lesson content
        
        Returns:
            List of sentences
        """
        return self._split_into_sentences(lesson_text)
    
    def set_rate(self, rate: int):
        """
        Adjust speech rate.
        
        Args:
            rate: Speech rate in words per minute (100-200 recommended)
        """
        self.rate = rate
        if self.engine:
            self.engine.setProperty('rate', rate)
            logger.info(f"Speech rate updated to {rate} WPM")
    
    def set_volume(self, volume: float):
        """
        Adjust volume.
        
        Args:
            volume: Volume level (0.0 to 1.0)
        """
        self.volume = max(0.0, min(1.0, volume))
        if self.engine:
            self.engine.setProperty('volume', self.volume)
            logger.info(f"Volume updated to {self.volume}")
    
    def stop(self):
        """Stop current speech."""
        if self.engine:
            try:
                self.engine.stop()
                logger.info("Speech stopped")
            except Exception as e:
                logger.error(f"Failed to stop speech: {e}")
    
    def cleanup(self):
        """Cleanup TTS engine resources."""
        if self.engine:
            try:
                self.engine.stop()
                logger.info("TTS engine cleaned up")
            except Exception as e:
                logger.error(f"Cleanup error: {e}")


def create_tts_engine(
    rate: int = 150,
    volume: float = 0.9,
    voice_gender: str = "female"
) -> TTSEngine:
    """
    Factory function to create a TTS engine.
    
    Args:
        rate: Speech rate (words per minute)
        volume: Volume level (0.0 to 1.0)
        voice_gender: Preferred voice gender
    
    Returns:
        TTSEngine instance
    """
    return TTSEngine(rate=rate, volume=volume, voice_gender=voice_gender)

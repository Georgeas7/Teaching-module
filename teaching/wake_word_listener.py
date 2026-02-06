"""
Wake Word Listener for Senku AI Teacher

Listens for wake phrases like "hello peter", "hello teacher", "hey teacher" to trigger soft pause.
Uses Vosk for offline, lightweight wake-word detection.
"""

import logging
import threading
import time
import queue
from typing import Callable, Optional
import pyaudio
import json

logger = logging.getLogger(__name__)


class WakeWordListener:
    """
    Lightweight wake-word listener using Vosk for offline detection.
    
    Listens for multiple wake phrases ("hello peter", "hello teacher", "hey teacher") 
    and triggers a callback when detected.
    Runs in a background thread to avoid blocking the main teaching loop.
    """
    
    def __init__(self, wake_phrases: list = None, on_wake_word: Optional[Callable] = None):
        """
        Initialize the wake-word listener.
        
        Args:
            wake_phrases: List of phrases to detect (default: ["hello peter", "hello teacher", "hey teacher"])
            on_wake_word: Callback function to call when wake word is detected
        """
        if wake_phrases is None:
            wake_phrases = ["hello peter", "hello teacher", "hey teacher"]
        
        self.wake_phrases = [phrase.lower() for phrase in wake_phrases]
        self.on_wake_word = on_wake_word
        self.is_listening = False
        self.listener_thread = None
        self.audio_queue = queue.Queue()
        
        # Vosk model (will be initialized when starting)
        self.model = None
        self.recognizer = None
        
        # Debounce flag (shared with listener thread)
        self.wake_word_triggered = False
        
        # Rolling buffer for progressive wake-word detection
        # Accumulates recent partial ASR text to detect fragmented phrases
        self.rolling_buffer = ""
        self.buffer_max_length = 50  # Keep last ~50 characters
        
        logger.info(f"WakeWordListener initialized with phrases: {self.wake_phrases}")
    
    def start_listening(self):
        """Start the wake-word listener in a background thread."""
        if self.is_listening:
            logger.warning("Wake-word listener is already running")
            return
        
        try:
            # Import Vosk here to avoid import errors if not installed
            from vosk import Model, KaldiRecognizer
            
            # Load Vosk model (small model for wake-word detection)
            # Model should be downloaded separately
            model_path = "./models/vosk-model-small-en-us-0.15"
            
            try:
                self.model = Model(model_path)
                logger.info(f"✓ Vosk model loaded from {model_path}")
            except Exception as e:
                logger.error(f"Failed to load Vosk model: {e}")
                logger.error("Please download the model from https://alphacephei.com/vosk/models")
                logger.error(f"Extract it to: {model_path}")
                return
            
            # Initialize recognizer with 44100 Hz for Windows laptop microphones
            # Most Windows laptops use 44100 Hz or 48000 Hz, not 16000 Hz
            self.recognizer = KaldiRecognizer(self.model, 44100)
            self.recognizer.SetWords(True)
            
            # Start listener thread
            self.is_listening = True
            self.listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.listener_thread.start()
            
            logger.info("🎤 Wake-word listener started")
            
        except ImportError:
            logger.error("Vosk not installed. Install with: pip install vosk")
            logger.error("Wake-word detection will not work")
        except Exception as e:
            logger.error(f"Failed to start wake-word listener: {e}")
    
    def stop_listening(self):
        """Stop the wake-word listener."""
        if not self.is_listening:
            return
        
        self.is_listening = False
        
        if self.listener_thread:
            self.listener_thread.join(timeout=2.0)
        
        logger.info("🎤 Wake-word listener stopped")
    
    def _listen_loop(self):
        """Main listening loop (runs in background thread)."""
        p = pyaudio.PyAudio()
        stream = None
        
        # Windows microphone configuration
        # Most Windows laptops use 44100 Hz, not 16000 Hz
        SAMPLE_RATE = 44100
        DEVICE_INDEX = 1  # Real microphone (from list_mics.py)
        
        try:
            # Open microphone stream with explicit device and correct sample rate
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=SAMPLE_RATE,
                input=True,
                input_device_index=DEVICE_INDEX,
                frames_per_buffer=8000  # Larger buffer for 44100 Hz
            )
            
            logger.info(f"  ✓ Microphone opened: device={DEVICE_INDEX}, rate={SAMPLE_RATE} Hz")
            logger.info(f"  ✓ Using PARTIAL results for immediate detection (no silence required)")
            
            while self.is_listening:
                try:
                    # Read audio data (larger buffer for 44100 Hz)
                    data = stream.read(8000, exception_on_overflow=False)
                    
                    # Process with Vosk
                    # CRITICAL: Use PARTIAL results for progressive detection
                    # Accumulate text in rolling buffer to detect fragmented phrases
                    
                    text_to_add = None
                    is_final = False
                    
                    if self.recognizer.AcceptWaveform(data):
                        # Final result (after silence/pause)
                        result = json.loads(self.recognizer.Result())
                        text_to_add = result.get('text', '').lower().strip()
                        is_final = True
                        if text_to_add:
                            logger.debug(f"  📝 Final: '{text_to_add}'")
                    else:
                        # Partial result (real-time, no silence needed)
                        # THIS IS THE KEY FOR NOISY ENVIRONMENTS
                        partial = json.loads(self.recognizer.PartialResult())
                        text_to_add = partial.get('partial', '').lower().strip()
                        if text_to_add:
                            logger.debug(f"  🎧 Partial ASR: '{text_to_add}'")
                    
                    # Update rolling buffer with new text
                    if text_to_add:
                        # Add space separator if buffer not empty
                        if self.rolling_buffer and not self.rolling_buffer.endswith(' '):
                            self.rolling_buffer += ' '
                        
                        self.rolling_buffer += text_to_add
                        
                        # Trim buffer to max length (keep recent text)
                        if len(self.rolling_buffer) > self.buffer_max_length:
                            self.rolling_buffer = self.rolling_buffer[-self.buffer_max_length:]
                        
                        logger.debug(f"  🧠 Wake buffer: '{self.rolling_buffer}'")
                        
                        # PROGRESSIVE WAKE-WORD DETECTION
                        # Check if any wake phrase appears in rolling buffer
                        # This detects phrases even if fragmented across multiple partials
                        wake_detected = False
                        matched_phrase = None
                        
                        # Method 1: Exact phrase match in buffer
                        for phrase in self.wake_phrases:
                            if phrase in self.rolling_buffer:
                                wake_detected = True
                                matched_phrase = phrase
                                logger.debug(f"  ✓ Exact match: '{phrase}' in buffer")
                                break
                        
                        # Method 2: Loose token match for common variations
                        # "hello" + "peter" OR "hello" + "teach" OR "hey" + "teach"
                        if not wake_detected:
                            if ('hello' in self.rolling_buffer and 'peter' in self.rolling_buffer):
                                wake_detected = True
                                matched_phrase = "hello peter (tokens)"
                                logger.debug(f"  ✓ Token match: 'hello' + 'peter' in buffer")
                            elif ('hello' in self.rolling_buffer and 'teach' in self.rolling_buffer):
                                wake_detected = True
                                matched_phrase = "hello teacher (tokens)"
                                logger.debug(f"  ✓ Token match: 'hello' + 'teach' in buffer")
                            elif ('hey' in self.rolling_buffer and 'teach' in self.rolling_buffer):
                                wake_detected = True
                                matched_phrase = "hey teacher (tokens)"
                                logger.debug(f"  ✓ Token match: 'hey' + 'teach' in buffer")
                        
                        # Trigger wake-word callback if detected
                        if wake_detected and not self.wake_word_triggered:
                            logger.info(f"🎤 WAKE WORD DETECTED: '{matched_phrase}' from buffer: '{self.rolling_buffer}'")
                            self.wake_word_triggered = True
                            
                            # Clear buffer after detection
                            self.rolling_buffer = ""
                            
                            # Trigger callback
                            if self.on_wake_word:
                                try:
                                    self.on_wake_word()
                                except Exception as e:
                                    logger.error(f"Error in wake-word callback: {e}")
                                
                                # Small delay to avoid multiple triggers
                                time.sleep(1.0)
                    
                except Exception as e:
                    if self.is_listening:
                        logger.debug(f"  Audio processing error: {e}")
                    
        except Exception as e:
            logger.error(f"Wake-word listener error: {e}")
        
        finally:
            # Cleanup
            if stream:
                stream.stop_stream()
                stream.close()
            p.terminate()
            logger.info("  Microphone stream closed")
    
    def reset_debounce(self):
        """
        Reset the debounce flag to allow wake-word detection again.
        
        Call this when teaching resumes to re-enable wake-word detection.
        """
        if self.wake_word_triggered:
            self.wake_word_triggered = False
            self.rolling_buffer = ""  # Clear buffer for fresh detection
            logger.debug("  Wake-word debounce reset (ready for next detection)")
    
    def pause_listening(self):
        """
        Temporarily pause listening (e.g., while teacher is responding).
        Keeps the thread alive but doesn't process audio.
        """
        # For this phase, we'll implement a simple flag
        # In next phase, this will be used during Q&A
        pass
    
    def resume_listening(self):
        """Resume listening after pause."""
        pass


# Singleton instance (optional, for easy access)
_wake_word_listener = None


def get_wake_word_listener() -> WakeWordListener:
    """Get the global wake-word listener instance."""
    global _wake_word_listener
    if _wake_word_listener is None:
        _wake_word_listener = WakeWordListener()
    return _wake_word_listener

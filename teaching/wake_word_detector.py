"""
Wake Word Detector for Senku AI Teacher

PHASE 1: Minimal, reliable wake-word interruption using Picovoice Porcupine.

Uses Porcupine (CPU-only) to detect ONLY the wake phrase "hey teacher".
- Runs continuously on CPU (lightweight)
- Always-on keyword spotting
- No transcription, no VAD, no heuristics
- Triggers immediate teacher pause when wake word detected
"""

import logging
import threading
import struct
from typing import Callable, Optional
import pyaudio
import pvporcupine

logger = logging.getLogger(__name__)


class WakeWordDetector:
    """
    Lightweight wake-word detector using Picovoice Porcupine.
    
    Detects ONLY the wake phrase "hey teacher" and triggers a callback.
    Runs in a background thread to avoid blocking the main teaching loop.
    
    CPU-only, always-on, minimal overhead.
    """
    
    def __init__(self, on_wake_word_detected: Optional[Callable] = None):
        """
        Initialize the wake-word detector.
        
        Args:
            on_wake_word_detected: Callback function to call when "hey teacher" is detected
        """
        self.on_wake_word_detected = on_wake_word_detected
        self.is_listening = False
        self.listener_thread = None
        
        # Porcupine instance (will be initialized when starting)
        self.porcupine = None
        
        # Debounce flag (shared with listener thread)
        self.wake_word_triggered = False
        
        logger.info("WakeWordDetector initialized (Porcupine CPU)")
    
    def start_listening(self):
        """Start the wake-word detector in a background thread."""
        if self.is_listening:
            logger.warning("Wake-word detector is already running")
            return
        
        try:
            # Load environment variables from .env file
            from dotenv import load_dotenv
            import os
            load_dotenv()
            
            # Get Porcupine access key from environment variable
            access_key = os.getenv("PORCUPINE_ACCESS_KEY")
            
            if not access_key:
                logger.error("=" * 60)
                logger.error("PORCUPINE ACCESS KEY REQUIRED")
                logger.error("=" * 60)
                logger.error("")
                logger.error("Porcupine requires a free access key.")
                logger.error("")
                logger.error("Steps to get your FREE access key:")
                logger.error("1. Visit: https://console.picovoice.ai/signup")
                logger.error("2. Sign up (free tier: 3 keywords, unlimited usage)")
                logger.error("3. Copy your access key")
                logger.error("4. Add to .env file:")
                logger.error("   PORCUPINE_ACCESS_KEY=your_key_here")
                logger.error("")
                logger.error("=" * 60)
                return
            
            logger.info("Loading Porcupine wake-word engine...")
            
            # Use built-in keyword for now (you can train custom "hey teacher" later)
            # Available built-in keywords: alexa, americano, blueberry, bumblebee,
            # computer, grapefruit, grasshopper, hey google, hey siri, jarvis,
            # ok google, picovoice, porcupine, terminator

            # For Phase 1, we'll use "computer" as it's easy to say and natural
            # TODO: Train custom "hey teacher" keyword for production
            # SENSITIVITY ADJUSTED: 0.7 for better detection at moderate distance
            # Lower value = more sensitive = works from farther away
            # Trade-off: slightly higher false positive rate (acceptable for classroom)
            self.porcupine = pvporcupine.create(
                access_key=access_key,
                keywords=["computer"],  # Say "computer" to trigger
                sensitivities=[0.7]  # 0.0 (least sensitive) to 1.0 (most sensitive) - MEDIUM-HIGH sensitivity for moderate distance
            )
            
            logger.info(f"✓ Porcupine loaded (sample_rate={self.porcupine.sample_rate} Hz)")
            logger.info(f"  Wake phrase: 'computer' (built-in keyword)")
            logger.info(f"  Sensitivity: 0.7 (optimized for moderate distance)")
            logger.info(f"  ⚠️  TODO: Train custom 'hey teacher' keyword")
            
            # Start listener thread
            self.is_listening = True
            self.listener_thread = threading.Thread(target=self._listen_loop, daemon=True)
            self.listener_thread.start()
            
            logger.info("🎤 Wake-word detector started (CPU-only)")
            
        except Exception as e:
            logger.error(f"Failed to start wake-word detector: {e}")
            logger.error("")
            logger.error("Troubleshooting:")
            logger.error("1. Make sure pvporcupine is installed: pip install pvporcupine")
            logger.error("2. Get free access key: https://console.picovoice.ai/signup")
            logger.error("3. Add to .env file: PORCUPINE_ACCESS_KEY=your_key_here")
    
    def stop_listening(self):
        """Stop the wake-word detector."""
        if not self.is_listening:
            return
        
        self.is_listening = False
        
        if self.listener_thread:
            self.listener_thread.join(timeout=2.0)
        
        if self.porcupine:
            self.porcupine.delete()
            self.porcupine = None
        
        logger.info("🎤 Wake-word detector stopped")
    
    def _listen_loop(self):
        """Main listening loop (runs in background thread)."""
        p = pyaudio.PyAudio()
        stream = None
        
        # Microphone configuration
        DEVICE_INDEX = 1  # Real microphone (from list_mics.py)
        
        try:
            # Open microphone stream
            # Porcupine requires specific sample rate and frame length
            stream = p.open(
                format=pyaudio.paInt16,
                channels=1,
                rate=self.porcupine.sample_rate,
                input=True,
                input_device_index=DEVICE_INDEX,
                frames_per_buffer=self.porcupine.frame_length
            )
            
            logger.info(f"  ✓ Microphone opened: device={DEVICE_INDEX}, rate={self.porcupine.sample_rate} Hz")
            
            while self.is_listening:
                try:
                    # Read audio frame
                    pcm = stream.read(self.porcupine.frame_length, exception_on_overflow=False)
                    pcm = struct.unpack_from("h" * self.porcupine.frame_length, pcm)
                    
                    # Skip if debounced
                    if self.wake_word_triggered:
                        continue
                    
                    # Process frame with Porcupine
                    keyword_index = self.porcupine.process(pcm)
                    
                    # Check if wake word detected
                    if keyword_index >= 0:
                        logger.info("🎤 WAKE WORD DETECTED: 'computer'")
                        print("Wake word detected")  # Debug log
                        self.wake_word_triggered = True

                        # STEP 1: STOP ALL CURRENT TTS PLAYBACK IMMEDIATELY
                        # This prevents audio overlap between teaching and acknowledgement
                        try:
                            from teaching.audio_control import mute_output
                            print("Stopping TTS...")  # Debug log
                            mute_output()  # Stops pygame audio if playing
                            logger.info("  🔇 Stopped current TTS playback")
                        except Exception as e:
                            logger.warning(f"Failed to stop TTS: {e}")

                        # STEP 2: Signal frontend to stop audio playback
                        # The frontend needs to stop any ongoing Web Audio API playback
                        # This is handled by the autonomous_teacher.py callback

                        # STEP 3: Wait for audio system to clear (brief echo drain)
                        import time
                        time.sleep(0.3)  # 300ms for audio to stop

                        # STEP 4: Play acknowledgement AFTER stopping current audio
                        # This runs in a separate thread to avoid blocking wake word detection
                        def _speak_acknowledgement():
                            try:
                                print("Starting acknowledgement...")  # Debug log
                                import pyttsx3
                                engine = pyttsx3.init()
                                engine.setProperty('rate', 180)  # Slightly faster speech
                                engine.say("Yes, what is your question?")
                                engine.runAndWait()
                                engine.stop()
                            except Exception as e:
                                # Fallback to beep if TTS fails
                                try:
                                    import winsound
                                    winsound.Beep(800, 200)
                                except Exception:
                                    pass

                        # Run acknowledgement in background thread (non-blocking)
                        import threading
                        ack_thread = threading.Thread(target=_speak_acknowledgement, daemon=True)
                        ack_thread.start()

                        # STEP 5: Trigger callback (interrupts teaching)
                        if self.on_wake_word_detected:
                            try:
                                self.on_wake_word_detected()
                            except Exception as e:
                                logger.error(f"Error in wake-word detection callback: {e}")

                        # Debounce delay to avoid multiple triggers
                        time.sleep(2.0)
                    
                except Exception as e:
                    if self.is_listening:
                        # Suppress verbose audio errors to avoid terminal clutter
                        pass
                    
        except Exception as e:
            logger.error(f"Wake-word detector error: {e}")
        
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
            logger.debug("  Wake-word detection debounce reset (ready for next detection)")


# Singleton instance (optional, for easy access)
_wake_word_detector = None


def get_wake_word_detector() -> WakeWordDetector:
    """Get the global wake-word detector instance."""
    global _wake_word_detector
    if _wake_word_detector is None:
        _wake_word_detector = WakeWordDetector()
    return _wake_word_detector

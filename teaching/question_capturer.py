"""
Question Capturer for Senku AI Teacher

PHASE 2: Clean audio hygiene system with VAD-based recording.

Features:
- Pre-roll buffer to avoid losing first words
- Silero VAD for speech detection (streaming mode)
- Recording starts only when speech is detected
- Sustained silence detection for natural stop
- Audio validation with retry logic
- No echo capture (400ms drain delay)
"""

import logging
import time
import numpy as np
import whisper
import torch
import sounddevice as sd
from collections import deque
from typing import Optional

logger = logging.getLogger(__name__)

# Audio configuration constants
SAMPLE_RATE = 16000  # Whisper and Silero VAD requirement
FRAME_SIZE = 512  # Silero VAD requires 512, 1024, or 1536 samples
FRAME_MS = int(FRAME_SIZE / SAMPLE_RATE * 1000)  # ~32ms per frame

# Timing parameters (tuned for natural speech)
PRE_ROLL_MS = 400  # Pre-roll buffer duration (captures first words)
ECHO_DRAIN_MS = 400  # Wait time for echo to clear after TTS stops
SILENCE_STOP_MS = 4000  # Sustained silence before stopping (4 seconds - allows long thinking pauses)
MAX_RECORD_SECONDS = 30  # Safety cap to prevent infinite recording (high value - stops on silence, not time)

# Audio validation thresholds
MIN_DURATION_SECONDS = 0.3  # Minimum valid recording duration
MIN_RMS_THRESHOLD = 0.01  # Minimum RMS energy (filters silence/noise)


class QuestionCapturer:
    """
    Captures student questions using VAD-based recording with audio hygiene.
    
    Workflow:
    1. Maintains rolling pre-roll buffer (400ms)
    2. Starts recording only when VAD detects speech
    3. Prepends buffered frames to recording
    4. Stops on sustained silence (800ms) or max duration (7s)
    5. Validates audio quality before returning
    """
    
    def __init__(self):
        self.whisper_model = None
        self.device = "cuda" if torch.cuda.is_available() else "cpu"
        
        # Silero VAD model (loaded lazily)
        self.vad_model = None
        self.vad_iterator = None
        
        # Audio configuration
        self.sample_rate = SAMPLE_RATE
        self.device_index = 1  # Real microphone (from list_mics.py)
        
        logger.info(f"QuestionCapturer initialized (Whisper on {self.device})")
    
    def load_model(self):
        """Load Whisper model for transcription."""
        if self.whisper_model is None:
            logger.info(f"Loading Whisper model on {self.device}...")
            # Use 'small' for good balance of speed and accuracy
            self.whisper_model = whisper.load_model("small", device=self.device)
            logger.info("✓ Whisper 'small' model loaded (fast + accurate)")
    
    def _load_vad_model(self):
        """Load Silero VAD model for speech detection."""
        if self.vad_model is None:
            logger.info("Loading Silero VAD model...")
            try:
                # Load Silero VAD from torch hub
                model, utils = torch.hub.load(
                    repo_or_dir='snakers4/silero-vad',
                    model='silero_vad',
                    force_reload=False,
                    onnx=False
                )
                
                self.vad_model = model
                
                # For streaming, we'll use the model directly
                # The model returns speech probability for each frame
                logger.info("✓ Silero VAD loaded and ready")
                
            except Exception as e:
                logger.error(f"Failed to load Silero VAD: {e}")
                logger.warning("Will fall back to energy-based detection")
                self.vad_model = None
    
    def capture_question(self, timeout: int = 10) -> str:
        """
        Capture and transcribe a student question.
        
        Uses VAD-based recording with pre-roll buffer and audio validation.
        
        Args:
            timeout: Maximum time to wait for question (unused, kept for API compatibility)
        
        Returns:
            Transcribed question text, or empty string if capture failed
        """
        try:
            # Ensure models are loaded
            self.load_model()
            self._load_vad_model()
            
            logger.info("🎤 Listening for question (VAD-based recording)...")
            logger.info("  💬 Start speaking when ready!")
            
            # Record audio with VAD-based capture
            audio_data = self._record_question()
            
            if audio_data is None or len(audio_data) == 0:
                logger.warning("No audio captured")
                return ""
            
            # Transcribe with Whisper
            logger.info("🔄 Transcribing question...")
            
            use_fp16 = self.device == "cuda"
            
            result = self.whisper_model.transcribe(
                audio_data,
                language="en",
                fp16=use_fp16,
                verbose=False
            )
            
            question = result["text"].strip()
            
            if question:
                logger.info(f"📝 Question captured: '{question}'")
            else:
                logger.warning("⚠️  No speech detected in recording (empty transcription)")
            
            return question
            
        except Exception as e:
            logger.error(f"Failed to capture question: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return ""
    
    def _record_question(self) -> Optional[np.ndarray]:
        """
        Record question using VAD-based capture with pre-roll buffer.
        
        Recording workflow:
        1. Maintain rolling pre-roll buffer (400ms)
        2. Wait for VAD to detect speech
        3. When speech detected:
           - Prepend buffered frames
           - Continue recording live frames
        4. Stop when:
           - Sustained silence >= 800ms
           - OR max duration reached (7s)
        5. Validate audio quality
        6. Retry once if validation fails
        
        Returns:
            Audio data as float32 numpy array, or None if failed
        """
        # Try recording twice (with one retry)
        for attempt in range(2):
            if attempt > 0:
                logger.info("  🔄 Retrying audio capture...")
            
            audio = self._record_question_once()
            
            if audio is not None and self._is_valid_audio(audio):
                logger.info(f"  ✓ Valid audio captured ({len(audio)/SAMPLE_RATE:.2f}s)")
                return audio
            else:
                logger.warning(f"  ⚠️  Invalid audio (attempt {attempt + 1}/2)")
        
        logger.error("  ✗ Failed to capture valid audio after 2 attempts")
        return None
    
    def _record_question_once(self) -> Optional[np.ndarray]:
        """
        Single attempt to record question with VAD-based capture.
        
        Returns:
            Audio data as float32 numpy array, or None if failed
        """
        try:
            # Pre-roll buffer (rolling window of most recent frames)
            pre_roll_frames = int(PRE_ROLL_MS / FRAME_MS)
            pre_roll_buffer = deque(maxlen=pre_roll_frames)
            
            # Recording state
            recording_started = False
            recorded_frames = []
            last_speech_timestamp = None
            silence_threshold_seconds = 5.0
            max_total_frames = int(MAX_RECORD_SECONDS * 1000 / FRAME_MS)
            
            # Open audio stream
            stream = sd.InputStream(
                samplerate=SAMPLE_RATE,
                channels=1,
                dtype='int16',
                device=self.device_index,
                blocksize=FRAME_SIZE
            )
            
            stream.start()
            logger.debug(f"  🎙️  Stream opened (device={self.device_index}, rate={SAMPLE_RATE}Hz)")
            
            try:
                frame_count = 0
                
                while frame_count < max_total_frames:
                    # Read one frame
                    audio_chunk, overflowed = stream.read(FRAME_SIZE)
                    
                    if overflowed:
                        logger.debug("  ⚠️  Audio buffer overflow (non-critical)")
                    
                    # Convert to float32 for VAD and Whisper
                    audio_int16 = audio_chunk.flatten()
                    audio_float32 = audio_int16.astype(np.float32) / 32768.0
                    
                    # Check if recording has started
                    if not recording_started:
                        # Add to pre-roll buffer (always keep most recent frames)
                        pre_roll_buffer.append(audio_float32)
                        
                        # Check if speech detected (VAD)
                        if self.vad_model is not None:
                            # Convert to torch tensor for VAD
                            audio_tensor = torch.from_numpy(audio_float32)
                            
                            # Get speech probability from VAD model
                            speech_prob = self.vad_model(audio_tensor, SAMPLE_RATE).item()
                            
                            # Threshold: 0.5 (speech if probability > 0.5)
                            if speech_prob > 0.5:
                                # Speech detected! Start recording
                                logger.info(f"  🎤 Speech detected (prob={speech_prob:.2f}) - recording started")
                                recording_started = True
                                last_speech_timestamp = time.time()
                                
                                # Prepend buffered frames to recording
                                for buffered_frame in pre_roll_buffer:
                                    recorded_frames.append(buffered_frame)
                                
                                # Add current frame
                                recorded_frames.append(audio_float32)
                        else:
                            # Fallback: Start recording immediately if VAD unavailable
                            if frame_count == 0:
                                logger.warning("  ⚠️  VAD unavailable - using immediate recording")
                                recording_started = True
                                last_speech_timestamp = time.time()
                            
                            if recording_started:
                                recorded_frames.append(audio_float32)
                    
                    else:
                        # Recording in progress - add frame
                        recorded_frames.append(audio_float32)
                        
                        # Check for silence (VAD)
                        if self.vad_model is not None:
                            # Convert to torch tensor for VAD
                            audio_tensor = torch.from_numpy(audio_float32)
                            
                            # Get speech probability from VAD model
                            speech_prob = self.vad_model(audio_tensor, SAMPLE_RATE).item()
                            
                            # Threshold: 0.5 (speech if probability > 0.5)
                            if speech_prob > 0.5:
                                last_speech_timestamp = time.time()
                                
                            # Check time elapsed since last speech
                            if time.time() - last_speech_timestamp > silence_threshold_seconds:
                                logger.info(f"🛑 Silence detected (5s) — stopping recording early")
                                break
                        else:
                            # Fallback: Simple energy-based silence detection
                            rms = np.sqrt(np.mean(audio_float32**2))
                            if rms >= MIN_RMS_THRESHOLD:
                                last_speech_timestamp = time.time()
                                
                            if time.time() - last_speech_timestamp > silence_threshold_seconds:
                                logger.info(f"🛑 Silence detected (5s) — stopping recording early")
                                break
                    
                    frame_count += 1
                
                # Check if max duration reached
                if frame_count >= max_total_frames:
                    logger.info(f"  ⏱️  Max duration reached ({MAX_RECORD_SECONDS}s) - stopping")
                
            finally:
                stream.stop()
                stream.close()
            
            # Combine recorded frames
            if not recorded_frames:
                logger.warning("  ⚠️  No frames recorded")
                return None
            
            audio_data = np.concatenate(recorded_frames)
            duration = len(audio_data) / SAMPLE_RATE
            
            logger.debug(f"  ✓ Recording complete ({duration:.2f}s, {len(recorded_frames)} frames)")
            
            return audio_data
            
        except Exception as e:
            logger.error(f"  ✗ Recording error: {e}")
            import traceback
            logger.debug(traceback.format_exc())
            return None
    
    def _is_valid_audio(self, audio: np.ndarray) -> bool:
        """
        Validate audio quality.
        
        Checks:
        - Minimum duration (>= 0.3s)
        - Minimum RMS energy (> 0.01)
        
        Args:
            audio: Audio data as float32 numpy array
        
        Returns:
            True if audio is valid, False otherwise
        """
        if audio is None or len(audio) == 0:
            return False
        
        # Check duration
        duration = len(audio) / SAMPLE_RATE
        if duration < MIN_DURATION_SECONDS:
            logger.debug(f"  ✗ Audio too short ({duration:.2f}s < {MIN_DURATION_SECONDS}s)")
            return False
        
        # Check RMS energy
        rms = np.sqrt(np.mean(audio**2))
        if rms < MIN_RMS_THRESHOLD:
            logger.debug(f"  ✗ Audio energy too low (RMS={rms:.4f} < {MIN_RMS_THRESHOLD})")
            return False
        
        logger.debug(f"  ✓ Audio valid (duration={duration:.2f}s, RMS={rms:.4f})")
        return True


# Singleton instance
_question_capturer = None


def get_question_capturer() -> QuestionCapturer:
    """Get the global question capturer instance."""
    global _question_capturer
    if _question_capturer is None:
        _question_capturer = QuestionCapturer()
    return _question_capturer

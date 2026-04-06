"""
Voice Interaction State Manager for Senku AI Teacher

Manages the interaction lifecycle between student and teacher:
- LISTENING:   Mic active, VAD active, wake-word detector active
- PROCESSING:  Mic paused, VAD paused, Ollama running inference
- SPEAKING:    Mic paused, VAD paused, TTS speaking the answer

Key design decisions:
- Whisper stays loaded at all times (no unload/reload cycle)
- Mistral stays loaded in Ollama (no model swapping)
- Memory pressure is managed by pausing audio subsystems during inference
- RAM guard prevents OOM by checking available memory before inference

Thread safety:
- State transitions are protected by a threading Lock
- State change callbacks are fired synchronously under the lock
"""

import logging
import threading
import time
from enum import Enum
from typing import Optional, Callable

logger = logging.getLogger(__name__)


# ---------------------------------------------------------------------------
# Memory guard configuration
# ---------------------------------------------------------------------------
# Minimum available RAM (in GB) required before calling Ollama inference.
# Mistral 7B needs ~3.1 GB model weight + working memory for KV cache.
# Since Ollama keeps the model loaded, we only need headroom for KV cache.
MIN_AVAILABLE_RAM_GB = 1.0  # 1 GB headroom for KV cache + OS


class InteractionState(Enum):
    """
    Voice interaction states for the Q&A flow.
    
    State transitions:
        LISTENING  → PROCESSING  (wake word detected, question transcribed)
        PROCESSING → SPEAKING    (Ollama answer generated)
        SPEAKING   → LISTENING   (answer spoken, mic re-enabled)
        
    Any state  → LISTENING       (error recovery)
    """
    LISTENING = "listening"
    PROCESSING = "processing"
    SPEAKING = "speaking"


class VoiceInteractionStateManager:
    """
    Manages voice interaction state transitions with hardware control.
    
    Controls which subsystems are active in each state:
    
    ┌─────────────┬──────────┬──────┬──────────┐
    │ Subsystem   │ LISTENING│ PROC │ SPEAKING │
    ├─────────────┼──────────┼──────┼──────────┤
    │ Microphone  │   ✅     │  ⏸   │    ⏸    │
    │ VAD         │   ✅     │  ⏸   │    ⏸    │
    │ Wake-word   │   ✅     │  ⏸   │    ⏸    │
    │ Whisper     │  loaded  │ idle │   idle   │
    │ Ollama      │  loaded  │  ✅  │   idle   │
    │ TTS/Piper   │  idle    │ idle │    ✅    │
    └─────────────┴──────────┴──────┴──────────┘
    
    Whisper and Ollama are ALWAYS loaded — no unloading.
    Audio subsystems are paused during PROCESSING and SPEAKING
    to reduce RAM pressure and prevent echo capture.
    """
    
    def __init__(self):
        self._state = InteractionState.LISTENING
        self._lock = threading.Lock()
        
        # Optional callbacks for state change notifications
        self._on_state_change: Optional[Callable] = None
        
        # Subsystem references (set by AutonomousTeacher)
        self.wake_word_detector = None
        self.question_capturer = None
        
        logger.info("VoiceInteractionStateManager initialized (state=LISTENING)")
    
    @property
    def state(self) -> InteractionState:
        """Current interaction state (thread-safe read)."""
        return self._state
    
    @property
    def is_listening(self) -> bool:
        return self._state == InteractionState.LISTENING
    
    @property
    def is_processing(self) -> bool:
        return self._state == InteractionState.PROCESSING
    
    @property
    def is_speaking(self) -> bool:
        return self._state == InteractionState.SPEAKING
    
    def set_state_change_callback(self, callback: Callable):
        """Register a callback for state changes: callback(old_state, new_state)."""
        self._on_state_change = callback
    
    def transition_to_processing(self):
        """
        LISTENING → PROCESSING
        
        Called after wake word detected and question transcribed.
        Pauses mic and VAD to free RAM for Ollama inference.
        """
        with self._lock:
            old_state = self._state
            if old_state != InteractionState.LISTENING:
                logger.warning(
                    f"Unexpected transition: {old_state.value} → PROCESSING "
                    f"(expected LISTENING)"
                )
            
            self._state = InteractionState.PROCESSING
            logger.info(f"🔄 State: {old_state.value} → PROCESSING")
            
            # Pause audio subsystems to reduce RAM pressure
            self._pause_audio_subsystems()
            
            if self._on_state_change:
                self._on_state_change(old_state, self._state)
    
    def transition_to_speaking(self):
        """
        PROCESSING → SPEAKING
        
        Called after Ollama generates the answer.
        Audio subsystems stay paused (TTS is playing).
        """
        with self._lock:
            old_state = self._state
            self._state = InteractionState.SPEAKING
            logger.info(f"🔄 State: {old_state.value} → SPEAKING")
            
            # Audio subsystems remain paused during TTS playback
            # This prevents echo capture
            
            if self._on_state_change:
                self._on_state_change(old_state, self._state)
    
    def transition_to_listening(self):
        """
        SPEAKING → LISTENING  (or error recovery from any state)
        
        Called after TTS finishes speaking the answer.
        Re-enables mic and VAD for next wake word detection.
        """
        with self._lock:
            old_state = self._state
            self._state = InteractionState.LISTENING
            logger.info(f"🔄 State: {old_state.value} → LISTENING")
            
            # Re-enable audio subsystems
            self._resume_audio_subsystems()
            
            if self._on_state_change:
                self._on_state_change(old_state, self._state)
    
    def _pause_audio_subsystems(self):
        """
        Pause microphone, VAD, and wake-word detection.
        
        This serves two purposes:
        1. Frees CPU and RAM resources for Ollama inference
        2. Prevents echo capture during TTS playback
        """
        # Pause wake-word detector (stops mic reading in its thread)
        if self.wake_word_detector:
            try:
                self.wake_word_detector.wake_word_triggered = True  # Pauses processing
                logger.debug("  ⏸  Wake-word detection paused")
            except Exception as e:
                logger.warning(f"Failed to pause wake-word detector: {e}")
        
        logger.info("  ⏸  Audio subsystems paused")
    
    def _resume_audio_subsystems(self):
        """
        Resume microphone, VAD, and wake-word detection.
        """
        # Resume wake-word detector
        if self.wake_word_detector:
            try:
                self.wake_word_detector.reset_debounce()
                logger.debug("  ▶️  Wake-word detection resumed")
            except Exception as e:
                logger.warning(f"Failed to resume wake-word detector: {e}")
        
        logger.info("  ▶️  Audio subsystems resumed")


# ---------------------------------------------------------------------------
# RAM Guard
# ---------------------------------------------------------------------------
def check_ram_available(min_gb: float = MIN_AVAILABLE_RAM_GB) -> bool:
    """
    Lightweight RAM guard — checks if enough system memory is available
    for Ollama inference.
    
    Uses psutil to read available memory. This is a non-blocking check
    that takes <1ms.
    
    Args:
        min_gb: Minimum available RAM in GB (default: 1.0 GB)
    
    Returns:
        True if enough RAM is available, False otherwise
    """
    try:
        import psutil
        mem = psutil.virtual_memory()
        available_gb = mem.available / (1024 ** 3)
        
        if available_gb < min_gb:
            logger.warning(
                f"⚠️  Low RAM: {available_gb:.1f} GB available "
                f"(need {min_gb:.1f} GB minimum)"
            )
            return False
        
        logger.debug(f"✓ RAM check passed: {available_gb:.1f} GB available")
        return True
        
    except ImportError:
        logger.warning("psutil not installed — skipping RAM guard")
        return True  # Optimistic fallback
    except Exception as e:
        logger.warning(f"RAM check failed: {e} — proceeding anyway")
        return True  # Optimistic fallback


def attempt_free_memory():
    """
    Best-effort memory reclamation without unloading any models.
    
    Triggers Python garbage collection and clears CUDA cache.
    Does NOT unload Whisper or any other model.
    """
    import gc
    
    logger.info("  🧹 Running garbage collection...")
    
    # Force Python GC (frees unreferenced objects)
    collected = gc.collect()
    logger.debug(f"  GC collected {collected} objects")
    
    # Clear CUDA memory cache (Whisper may have orphaned tensors)
    try:
        import torch
        if torch.cuda.is_available():
            torch.cuda.empty_cache()
            logger.debug("  CUDA cache cleared")
    except Exception:
        pass


# ---------------------------------------------------------------------------
# Singleton
# ---------------------------------------------------------------------------
_voice_state_manager: Optional[VoiceInteractionStateManager] = None


def get_voice_state_manager() -> VoiceInteractionStateManager:
    """Get the global voice interaction state manager instance."""
    global _voice_state_manager
    if _voice_state_manager is None:
        _voice_state_manager = VoiceInteractionStateManager()
    return _voice_state_manager

"""
Audio Output Control for Senku AI Teacher

Provides utilities to mute/unmute audio output during question capture.
This prevents teacher echo from being captured in student questions.
"""

import logging
import pygame

logger = logging.getLogger(__name__)


def mute_output():
    """
    Mute audio output (stop current playback).
    
    This stops pygame mixer playback but does NOT kill the Piper process.
    The Piper process remains alive and ready for next TTS request.
    
    Note: This is a soft pause - it stops the current audio chunk,
    but the Piper subprocess continues running in the background.
    """
    try:
        if pygame.mixer.music.get_busy():
            pygame.mixer.music.stop()
            logger.debug("  🔇 Audio output muted (playback stopped)")
        else:
            logger.debug("  🔇 Audio output already silent")
    except Exception as e:
        logger.warning(f"Failed to mute output: {e}")


def unmute_output():
    """
    Unmute audio output (resume playback capability).
    
    Note: This doesn't actually resume playback, it just ensures
    the audio system is ready for the next TTS request.
    
    In the current architecture, this is a no-op since we don't
    actually mute the mixer - we just stop playback.
    """
    # No-op in current implementation
    # Audio system is always ready after mute_output() stops playback
    logger.debug("  🔊 Audio output ready")


def get_audio_status() -> dict:
    """
    Get current audio output status.
    
    Returns:
        Dictionary with audio status information:
        {
            'is_playing': bool,
            'is_busy': bool
        }
    """
    try:
        return {
            'is_playing': pygame.mixer.music.get_busy(),
            'is_busy': pygame.mixer.music.get_busy()
        }
    except Exception as e:
        logger.warning(f"Failed to get audio status: {e}")
        return {
            'is_playing': False,
            'is_busy': False
        }

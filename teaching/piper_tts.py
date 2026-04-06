"""
Piper TTS - Offline Text-to-Speech Fallback

Provides offline TTS generation using Piper when Inworld API is unavailable.
Uses FILE-BASED WAV generation for production-safe, reliable audio output.

CRITICAL IMPLEMENTATION DETAILS:
- Piper runs in persistent mode (one process per teaching session)
- Each chunk generates a WAV file via "output_file" in JSON input
- stdout is IGNORED (contains logs, not audio)
- File-based approach eliminates RIFF header errors and corruption
- Timeout-based waiting ensures reliable chunk generation
"""

import logging
import subprocess
from pathlib import Path
from typing import Optional
import re

logger = logging.getLogger(__name__)


class PiperTTS:
    """
    Offline TTS engine using Piper with PERSISTENT PROCESS support.
    
    PRODUCTION-SAFE FILE-BASED IMPLEMENTATION:
    - Keeps Piper process alive for entire teaching session
    - ONNX model loads ONLY ONCE (eliminates 200-500ms overhead per chunk)
    - Uses file-based WAV output (NOT stdout parsing)
    - Each chunk: JSON with "output_file" → wait for file → play → delete
    - Timeout-based waiting with auto-recovery on failure
    
    Generates WAV files without any playback.
    All audio playback is handled by the existing pygame-based system.
    """
    
    def __init__(
        self,
        piper_exe: str = r"D:\piper\piper.exe",
        model_path: str = r"D:\piper\voices\en_US-kusal-medium.onnx"
    ):
        """
        Initialize Piper TTS engine.
        
        Args:
            piper_exe: Path to piper.exe
            model_path: Path to voice model (.onnx file)
        """
        self.piper_exe = Path(piper_exe)
        self.model_path = Path(model_path)
        
        # Persistent process handle (None = not started)
        self.piper_process = None
        self._process_lock = None  # Will be set to threading.Lock() if needed
        
        # Validate paths
        if not self.piper_exe.exists():
            logger.error(f"Piper executable not found: {self.piper_exe}")
            raise FileNotFoundError(f"Piper executable not found: {self.piper_exe}")
        
        if not self.model_path.exists():
            logger.error(f"Piper model not found: {self.model_path}")
            raise FileNotFoundError(f"Piper model not found: {self.model_path}")
        
        logger.info(f"✓ PiperTTS initialized: {self.model_path.name}")
    
    def start_persistent_mode(self):
        """
        Start Piper as a persistent process for the teaching session.
        
        LIFECYCLE:
        - Call this ONCE when teaching session starts
        - Process stays alive until stop_persistent_mode() is called
        - All chunks are sent to the SAME process (no model reload)
        
        CRITICAL: ONNX model loads ONLY ONCE here, not per chunk.
        """
        if self.piper_process is not None:
            logger.warning("Piper persistent mode already started")
            return
        
        try:
            import threading
            self._process_lock = threading.Lock()
            
            # Start Piper with JSON input mode for persistent operation
            # --json-input allows sending multiple synthesis requests to same process
            # Each JSON request includes "output_file" for file-based WAV generation
            # stdout is ignored (contains logs, not audio)
            cmd = [
                str(self.piper_exe),
                "--model", str(self.model_path),
                "--json-input",  # CRITICAL: Enables persistent mode with JSON requests
                "--length_scale", "1.4",
                "--noise_scale", "0.4",
                "--noise_w", "0.7"
            ]
            
            logger.info("🚀 Starting persistent Piper process...")
            
            # Start process with pipes for communication
            self.piper_process = subprocess.Popen(
                cmd,
                stdin=subprocess.PIPE,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                bufsize=0  # Unbuffered for immediate response
            )
            
            logger.info(f"✓ Persistent Piper started (PID: {self.piper_process.pid})")
            logger.info("  Model loaded ONCE - ready for fast chunk synthesis")
            
        except Exception as e:
            logger.error(f"Failed to start persistent Piper: {e}")
            self.piper_process = None
            self._process_lock = None
            raise
    
    def stop_persistent_mode(self):
        """
        Stop the persistent Piper process gracefully.
        
        LIFECYCLE:
        - Call this when teaching session ends OR is interrupted
        - Ensures clean shutdown, no zombie processes
        """
        if self.piper_process is None:
            return
        
        try:
            logger.info("🛑 Stopping persistent Piper process...")
            
            # Close stdin to signal end of input
            if self.piper_process.stdin:
                self.piper_process.stdin.close()
            
            # Wait for process to exit (max 2 seconds)
            try:
                self.piper_process.wait(timeout=2.0)
                logger.info("✓ Piper process exited cleanly")
            except subprocess.TimeoutExpired:
                # Force terminate if it doesn't exit gracefully
                logger.warning("Piper didn't exit gracefully, terminating...")
                self.piper_process.terminate()
                try:
                    self.piper_process.wait(timeout=1.0)
                except subprocess.TimeoutExpired:
                    # Last resort: kill
                    self.piper_process.kill()
                    self.piper_process.wait()
                logger.info("✓ Piper process terminated")
            
        except Exception as e:
            logger.error(f"Error stopping Piper: {e}")
        finally:
            self.piper_process = None
            self._process_lock = None
    
    def cleanup_old_chunks(self, chunks_dir: Path, ttl_hours: int = 3):
        """
        Clean up old chunk WAV files based on TTL (time-to-live).
        
        LAZY CLEANUP STRATEGY:
        - Deletes chunk WAV files older than ttl_hours
        - Called at session start or end
        - Prevents disk bloat from ephemeral chunk audio
        - Does NOT affect lesson/sentence cache
        
        Args:
            chunks_dir: Path to chunks_tmp directory
            ttl_hours: Time-to-live in hours (default: 3)
        """
        if not chunks_dir.exists():
            return
        
        try:
            import time
            current_time = time.time()
            ttl_seconds = ttl_hours * 3600
            deleted_count = 0
            
            for wav_file in chunks_dir.glob("chunk_*.wav"):
                try:
                    file_age = current_time - wav_file.stat().st_mtime
                    if file_age > ttl_seconds:
                        wav_file.unlink()
                        deleted_count += 1
                except Exception as e:
                    logger.debug(f"Failed to delete old chunk {wav_file.name}: {e}")
            
            if deleted_count > 0:
                logger.info(f"🧹 Cleaned up {deleted_count} old chunk WAV files (TTL: {ttl_hours}h)")
        
        except Exception as e:
            logger.warning(f"Chunk cleanup failed: {e}")

    


    def generate_chunk_persistent(self, text: str, output_path: Path) -> bool:
        """
        Generate WAV for a single chunk using the persistent Piper process.
        
        PRODUCTION-SAFE FILE-BASED IMPLEMENTATION:
        - Sends JSON with "output_file" to Piper stdin
        - Waits for WAV file to be created on disk
        - NO stdout parsing (stdout contains logs, not audio)
        - Timeout-based waiting with auto-recovery
        
        Args:
            text: Chunk text (6-8 words)
            output_path: Where to save WAV file
        
        Returns:
            True if generation succeeded, False otherwise
        """
        if self.piper_process is None:
            logger.error("Persistent mode not started - call start_persistent_mode() first")
            return False
        
        if not text or not text.strip():
            logger.warning("Empty text provided to Piper")
            return False
        
        try:
            with self._process_lock:
                # Check if process is still alive
                if self.piper_process.poll() is not None:
                    logger.error("Piper process died unexpectedly - attempting restart")
                    self.piper_process = None
                    self.start_persistent_mode()
                    if self.piper_process is None:
                        return False
                
                # Ensure output directory exists
                output_path.parent.mkdir(parents=True, exist_ok=True)
                
                # Delete any existing file to ensure fresh generation
                if output_path.exists():
                    output_path.unlink()
                
                # Clean text
                clean_text = self._clean_text(text)
                
                # Prepare JSON input for Piper with FILE-BASED output
                # CRITICAL: output_file tells Piper to write WAV to disk, not stdout
                import json
                json_input = json.dumps({
                    "text": clean_text,
                    "output_file": str(output_path.absolute())
                }) + "\n"
                
                # Send to Piper's stdin
                self.piper_process.stdin.write(json_input.encode('utf-8'))
                self.piper_process.stdin.flush()
                
                # Wait for WAV file to be created (file-based, NOT stdout)
                # Timeout: 1 second (generous for 6-8 word chunks)
                import time
                timeout = 1.0
                poll_interval = 0.01  # 10ms polling
                elapsed = 0.0
                
                while elapsed < timeout:
                    # Check if file exists and has content
                    if output_path.exists() and output_path.stat().st_size > 0:
                        logger.debug(f"✓ Chunk synthesized (persistent): {output_path.name}")
                        return True
                    
                    time.sleep(poll_interval)
                    elapsed += poll_interval
                
                # Timeout reached - WAV file not created
                logger.warning(f"Piper timeout: WAV not created within {timeout}s - attempting recovery")
                
                # RECOVERY: Restart Piper ONCE and retry
                try:
                    logger.info("Restarting Piper process for recovery...")
                    self.stop_persistent_mode()
                    self.start_persistent_mode()
                    
                    if self.piper_process is None:
                        logger.error("Failed to restart Piper process")
                        return False
                    
                    # Retry chunk generation with fresh process
                    logger.debug("Retrying chunk generation after Piper restart...")
                    
                    # Delete any partial file
                    if output_path.exists():
                        output_path.unlink()
                    
                    json_input = json.dumps({
                        "text": clean_text,
                        "output_file": str(output_path.absolute())
                    }) + "\n"
                    
                    self.piper_process.stdin.write(json_input.encode('utf-8'))
                    self.piper_process.stdin.flush()
                    
                    # Wait again (shorter timeout for retry)
                    retry_timeout = 1.0
                    elapsed = 0.0
                    
                    while elapsed < retry_timeout:
                        if output_path.exists() and output_path.stat().st_size > 0:
                            logger.info("✓ Chunk generation succeeded after Piper restart")
                            return True
                        
                        time.sleep(poll_interval)
                        elapsed += poll_interval
                    
                    logger.error("Retry failed - WAV not created after restart")
                    return False
                    
                except Exception as retry_error:
                    logger.error(f"Piper restart/retry failed: {retry_error}")
                    return False
                
        except Exception as e:
            logger.error(f"Persistent chunk generation failed: {e}")
            return False

    
    def generate(self, text: str, output_path: Path) -> bool:
        """
        Generate WAV audio file from text using Piper (LEGACY ONE-SHOT MODE).
        
        This is the original implementation for backward compatibility.
        Used for full sentences/lessons when persistent mode is not active.
        
        CRITICAL: This method ONLY generates a WAV file.
        It does NOT play audio or open any media player.
        
        Args:
            text: Text to convert to speech
            output_path: Path where WAV file should be saved
        
        Returns:
            True if generation succeeded, False otherwise
        """
        if not text or not text.strip():
            logger.warning("Empty text provided to Piper TTS")
            return False
        
        try:
            # Ensure output directory exists
            output_path.parent.mkdir(parents=True, exist_ok=True)
            
            # Clean text for TTS (remove any remaining markers)
            clean_text = self._clean_text(text)
            
            # Build Piper command
            # CRITICAL: --output_file ensures WAV is written to disk
            # No playback commands, no shell=True, no os.startfile
            cmd = [
                str(self.piper_exe),
                "--model", str(self.model_path),
                "--output_file", str(output_path),
                "--length_scale", "1.4",  # Slower, calmer speech
                "--noise_scale", "0.4",   # Clear voice
                "--noise_w", "0.7"        # Natural variation
            ]
            
            logger.debug(f"🎙️ Generating Piper audio (one-shot): {output_path.name}")
            
            # Run Piper with text piped to stdin
            # subprocess.run waits for completion and exits cleanly
            result = subprocess.run(
                cmd,
                input=clean_text.encode('utf-8'),
                capture_output=True,
                timeout=60,  # 60 second timeout for long lessons
                check=False  # Don't raise on non-zero exit
            )
            
            # Check if WAV file was created
            if output_path.exists() and output_path.stat().st_size > 0:
                logger.info(f"✓ Piper generated audio successfully (offline): {output_path.name}")
                return True
            else:
                logger.error(f"Piper failed to generate audio file")
                if result.stderr:
                    logger.error(f"Piper stderr: {result.stderr.decode('utf-8', errors='ignore')}")
                return False
        
        except subprocess.TimeoutExpired:
            logger.error("Piper TTS generation timed out (60s)")
            return False
        except Exception as e:
            logger.error(f"Piper TTS generation failed: {e}")
            return False
    
    def _clean_text(self, text: str) -> str:
        """
        Clean text for Piper TTS.
        
        Removes any remaining markers or problematic characters.
        
        Args:
            text: Raw text
        
        Returns:
            Cleaned text
        """
        # Remove any remaining bracketed markers
        clean = re.sub(r'\[.*?\]', '', text)
        
        # Remove excessive whitespace
        clean = re.sub(r'\s+', ' ', clean)
        clean=clean.strip()
        
        return clean

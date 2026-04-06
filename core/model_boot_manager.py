"""
Model Boot Manager — Preloads all AI models at application startup.

PURPOSE:
    Eliminates startup lag when a teaching session begins by loading all
    models ONCE at process boot, not when teaching starts.

MODELS LOADED:
    1. Whisper 'small' (CUDA, int8) — Speech-to-text for question capture
    2. Silero VAD (CPU)             — Voice activity detection
    3. Ollama/Mistral 7B (CPU)      — Warmed via 1-token dummy request
    4. Piper TTS (subprocess)       — Voice model loaded into persistent process

MEMORY BUDGET (16 GB RAM, 4 GB VRAM):
    ┌──────────────────┬──────────┬──────────┐
    │ Model            │ RAM      │ VRAM     │
    ├──────────────────┼──────────┼──────────┤
    │ Mistral 7B       │ ~3.1 GB  │ —        │
    │ Whisper small    │ ~0.5 GB  │ ~1 GB    │
    │ Silero VAD       │ ~0.1 GB  │ —        │
    │ Piper TTS        │ ~0.2 GB  │ —        │
    │ OS + Python      │ ~3.0 GB  │ —        │
    ├──────────────────┼──────────┼──────────┤
    │ TOTAL            │ ~6.9 GB  │ ~1 GB    │
    │ HEADROOM         │ ~9.1 GB  │ ~3 GB    │
    └──────────────────┴──────────┴──────────┘

DESIGN DECISIONS:
    - Models are loaded ONCE and never unloaded
    - Whisper is accessible globally via get_question_capturer() singleton
    - Ollama warmup uses keep_alive="30m" to prevent model eviction
    - Piper starts in persistent mode (JSON input, single ONNX load)
    - Boot runs sequentially to avoid memory spikes from parallel loading
    - All errors are handled gracefully — partial boot is acceptable

USAGE:
    Called once at application entry point (api_server.py):

        from core.model_boot_manager import boot_all_models
        boot_all_models()
"""

import logging
import time
from typing import Optional

logger = logging.getLogger(__name__)


class ModelBootManager:
    """
    Orchestrates model preloading at application startup.

    Singleton — only one instance should exist per process.
    All loaded models are accessible via their respective module singletons
    (e.g. get_question_capturer() for Whisper).
    """

    def __init__(self):
        self._boot_started = False
        self._boot_complete = False
        self._boot_time_s: Optional[float] = None

        # References (for status reporting only — models are held by their singletons)
        self._whisper_loaded = False
        self._vad_loaded = False
        self._ollama_warmed = False
        self._piper_ready = False

    @property
    def is_ready(self) -> bool:
        """True if boot sequence completed (even if some models failed)."""
        return self._boot_complete

    def boot(self):
        """
        Execute the full model boot sequence.

        Order matters — load heaviest GPU model first (Whisper), then CPU models.
        Each step is isolated: a failure in one does not block the others.
        """
        if self._boot_complete:
            logger.info("ModelBootManager: already booted — skipping")
            return

        self._boot_started = True
        t0 = time.time()

        logger.info("=" * 60)
        logger.info("🚀 MODEL BOOT SEQUENCE — preloading all models at startup")
        logger.info("=" * 60)

        # Step 1: Whisper (GPU) — heaviest, load first
        self._boot_whisper()

        # Step 2: Silero VAD (CPU) — lightweight
        self._boot_vad()

        # Step 3: Ollama warmup (CPU) — keeps model resident
        self._boot_ollama()

        # Step 4: Piper TTS subprocess — starts persistent process
        # NOTE: Piper depends on a PiperTTS instance which is created
        # inside TTSEngine.  We verify PiperTTS can be constructed but
        # do NOT start persistent mode here because Piper's persistent
        # mode needs to match the teaching session's lifecycle.
        # Persistent mode is started in teach_entire_curriculum_with_highlighting().
        self._verify_piper()

        self._boot_complete = True
        self._boot_time_s = time.time() - t0

        logger.info("=" * 60)
        logger.info(f"✅ MODEL BOOT COMPLETE in {self._boot_time_s:.1f}s")
        logger.info(f"   Whisper: {'✅' if self._whisper_loaded else '❌'}")
        logger.info(f"   VAD:     {'✅' if self._vad_loaded else '❌'}")
        logger.info(f"   Ollama:  {'✅' if self._ollama_warmed else '❌'}")
        logger.info(f"   Piper:   {'✅' if self._piper_ready else '❌'}")
        logger.info("=" * 60)

    # ------------------------------------------------------------------
    # Step 1: Whisper
    # ------------------------------------------------------------------
    def _boot_whisper(self):
        """
        Load Whisper 'small' model onto CUDA and run a silent warmup.

        Uses the global QuestionCapturer singleton so the model is
        available everywhere via get_question_capturer().
        """
        logger.info("📥 [1/4] Loading Whisper 'small' (CUDA)...")
        t0 = time.time()

        try:
            from teaching.question_capturer import get_question_capturer

            capturer = get_question_capturer()
            capturer.load_model()  # Loads whisper onto self.device (cuda)

            dt = time.time() - t0
            logger.info(f"   ✅ Whisper loaded in {dt:.1f}s (device={capturer.device})")

            # Warmup: run a dummy transcription to JIT-compile CUDA kernels.
            # This uses a 1-second silent numpy array — fast and deterministic.
            self._warmup_whisper(capturer)

            self._whisper_loaded = True

        except Exception as e:
            logger.error(f"   ❌ Whisper boot failed: {e}")
            logger.warning("   Will attempt lazy load on first question capture")

    def _warmup_whisper(self, capturer):
        """
        Run a dummy transcription on a 1-second silent audio buffer.

        This forces CUDA to allocate memory and JIT-compile kernels,
        so the first real transcription has no cold-start spike.
        """
        try:
            import numpy as np

            logger.info("   🔥 Warming up Whisper (silent 1s transcription)...")

            # Create 1 second of silence at 16 kHz (Whisper's expected sample rate)
            silence = np.zeros(16000, dtype=np.float32)

            # Run transcription — result will be empty string, but CUDA is now warm
            if capturer.whisper_model is not None:
                result = capturer.whisper_model.transcribe(
                    silence,
                    language="en",
                    fp16=capturer.device == "cuda"
                )
                logger.info("   ✅ Whisper CUDA warmup complete")
            else:
                logger.warning("   ⚠️ Whisper model is None — skipping warmup")

        except Exception as e:
            logger.warning(f"   ⚠️ Whisper warmup failed (non-fatal): {e}")

    # ------------------------------------------------------------------
    # Step 2: Silero VAD
    # ------------------------------------------------------------------
    def _boot_vad(self):
        """
        Load Silero VAD model via the QuestionCapturer singleton.

        VAD is small (~30 MB) and loads quickly on CPU.
        """
        logger.info("📥 [2/4] Loading Silero VAD (CPU)...")
        t0 = time.time()

        try:
            from teaching.question_capturer import get_question_capturer

            capturer = get_question_capturer()
            capturer._load_vad_model()  # Populates capturer.vad_model

            dt = time.time() - t0

            if capturer.vad_model is not None:
                logger.info(f"   ✅ Silero VAD loaded in {dt:.1f}s")
                self._vad_loaded = True
            else:
                logger.warning("   ⚠️ VAD model is None after load attempt")

        except Exception as e:
            logger.error(f"   ❌ Silero VAD boot failed: {e}")
            logger.warning("   Will attempt lazy load on first question capture")

    # ------------------------------------------------------------------
    # Step 3: Ollama / Mistral warmup
    # ------------------------------------------------------------------
    def _start_ollama_server(self):
        """
        Start 'ollama serve' as a detached background process.

        The subprocess is fully detached so it survives even if this
        Python process exits. On Windows we use CREATE_NO_WINDOW +
        DETACHED_PROCESS so no console window pops up.
        """
        import subprocess
        import sys

        logger.info("   🚀 Ollama not running — auto-starting 'ollama serve'...")

        kwargs = {
            "stdout": subprocess.DEVNULL,
            "stderr": subprocess.DEVNULL,
            "stdin": subprocess.DEVNULL,
        }

        if sys.platform == "win32":
            # Detach on Windows without opening a new console window
            CREATE_NO_WINDOW = 0x08000000
            DETACHED_PROCESS = 0x00000008
            kwargs["creationflags"] = DETACHED_PROCESS | CREATE_NO_WINDOW

        try:
            subprocess.Popen(["ollama", "serve"], **kwargs)
            logger.info("   🚀 'ollama serve' process launched")
        except FileNotFoundError:
            logger.error("   ❌ 'ollama' binary not found on PATH — install Ollama first")
            return False
        except Exception as e:
            logger.error(f"   ❌ Failed to start ollama serve: {e}")
            return False

        return True

    def _wait_for_ollama(self, timeout: float = 30.0, poll_interval: float = 1.0) -> bool:
        """
        Poll Ollama's health endpoint until it responds or we time out.
        """
        import requests

        logger.info(f"   ⏳ Waiting for Ollama to be ready (up to {timeout:.0f}s)...")
        t0 = time.time()

        while time.time() - t0 < timeout:
            try:
                resp = requests.get("http://localhost:11434/", timeout=3)
                if resp.status_code == 200:
                    dt = time.time() - t0
                    logger.info(f"   ✅ Ollama is ready (took {dt:.1f}s)")
                    return True
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                pass
            time.sleep(poll_interval)

        logger.error(f"   ❌ Ollama did not start within {timeout:.0f}s")
        return False

    def _boot_ollama(self):
        """
        Send a 1-token warmup request to Ollama to ensure Mistral is loaded.

        If Ollama is not running, it will be auto-started as a background
        process before attempting the warmup.

        Uses:
            num_ctx=2048    — same cap used during teaching
            num_predict=1   — generate only 1 token (fast)
            keep_alive=30m  — keep model in memory for 30 minutes

        This prevents the first real inference from paying the model load cost.
        """
        logger.info("📥 [3/4] Warming up Ollama (Mistral 7B, 1-token)...")
        t0 = time.time()

        try:
            import requests

            # ---- First, check if Ollama is reachable ----
            try:
                requests.get("http://localhost:11434/", timeout=3)
            except (requests.exceptions.ConnectionError, requests.exceptions.Timeout):
                # Not running — try to auto-start it
                if not self._start_ollama_server():
                    return  # binary not found or launch failed
                if not self._wait_for_ollama():
                    return  # timed out waiting for server

            # ---- Send 1-token warmup ----
            response = requests.post(
                "http://localhost:11434/api/generate",
                json={
                    "model": "mistral",
                    "prompt": "hi",
                    "stream": False,
                    "keep_alive": "30m",
                    "options": {
                        "num_ctx": 2048,
                        "num_predict": 1,
                    }
                },
                timeout=120  # Model load can take up to ~60s on cold start
            )

            dt = time.time() - t0

            if response.status_code == 200:
                logger.info(f"   ✅ Ollama warmup complete in {dt:.1f}s (keep_alive=30m)")
                self._ollama_warmed = True
            else:
                logger.warning(
                    f"   ⚠️ Ollama returned status {response.status_code}: "
                    f"{response.text[:200]}"
                )

        except requests.exceptions.Timeout:
            logger.error("   ❌ Ollama warmup timed out (120s) — model may be loading")
        except Exception as e:
            logger.error(f"   ❌ Ollama warmup failed: {e}")

    # ------------------------------------------------------------------
    # Step 4: Piper TTS verification
    # ------------------------------------------------------------------
    def _verify_piper(self):
        """
        Verify that PiperTTS can be constructed (exe + model exist).

        We do NOT start persistent mode here because:
        - Persistent mode is session-scoped (started per teaching session)
        - It needs TTSEngine context (pdf_hash for cache dirs)
        - teach_entire_curriculum_with_highlighting() already calls
          tts_engine.start_persistent_piper()

        We only verify the binary and model are available at boot.
        """
        logger.info("📥 [4/4] Verifying Piper TTS availability...")

        try:
            from teaching.piper_tts import PiperTTS

            # Constructor validates paths (raises FileNotFoundError if missing)
            piper = PiperTTS()
            logger.info(f"   ✅ Piper verified: {piper.model_path.name}")
            self._piper_ready = True

            # Don't hold reference — TTSEngine creates its own PiperTTS instance
            del piper

        except FileNotFoundError as e:
            logger.error(f"   ❌ Piper not found: {e}")
        except ImportError:
            logger.error("   ❌ PiperTTS module not available")
        except Exception as e:
            logger.error(f"   ❌ Piper verification failed: {e}")

    # ------------------------------------------------------------------
    # Status
    # ------------------------------------------------------------------
    def get_status(self) -> dict:
        """Return boot status for monitoring / API endpoints."""
        return {
            "boot_complete": self._boot_complete,
            "boot_time_s": self._boot_time_s,
            "whisper": self._whisper_loaded,
            "vad": self._vad_loaded,
            "ollama": self._ollama_warmed,
            "piper": self._piper_ready,
        }


# ---------------------------------------------------------------------------
# Module-level singleton
# ---------------------------------------------------------------------------
_boot_manager: Optional[ModelBootManager] = None


def get_boot_manager() -> ModelBootManager:
    """Get the global ModelBootManager instance."""
    global _boot_manager
    if _boot_manager is None:
        _boot_manager = ModelBootManager()
    return _boot_manager


def boot_all_models():
    """
    Convenience function — call once at application startup.

    Usage in api_server.py:
        from core.model_boot_manager import boot_all_models
        boot_all_models()
    """
    manager = get_boot_manager()
    manager.boot()
    return manager

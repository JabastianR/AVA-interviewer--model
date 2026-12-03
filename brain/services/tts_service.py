import os
import io
import wave
import asyncio
import hashlib
import logging
import numpy as np
from typing import Optional, Tuple
from db.redis_client import RedisClient

logger = logging.getLogger(__name__)

CACHE_DIR = os.path.join(os.path.dirname(__file__), "..", "scratch", "tts_cache")
os.makedirs(CACHE_DIR, exist_ok=True)

KOKORO_DIR = os.path.join(os.path.dirname(__file__), "..", "models_cache", "kokoro")
os.makedirs(KOKORO_DIR, exist_ok=True)
MODEL_PATH = os.path.join(KOKORO_DIR, "kokoro-v0_19.onnx")
VOICES_PATH = os.path.join(KOKORO_DIR, "voices.bin")


import re

def preprocess_for_tts(text: str) -> str:
    """Preprocesses text for TTS synthesis to prevent phonemizer mispronunciations and warnings."""
    if not text:
        return ""
    replacements = {
        r'\bYOLOv8\b':  "YOLO version 8",
        r'\byolov8\b':  "YOLO version 8",
        r'\bYOLO\b':    "YOLO",
        r'\byolo\b':    "YOLO",
        r'\bIoT\b':     "I O T",
        r'\biot\b':     "I O T",
        r'\bAI\b':      "A I",
        r'\bML\b':      "M L",
        r'\bAPI\b':     "A P I",
        r'\bAPIs\b':    "A P Eyes",
        r'\bFastAPI\b': "Fast A P I",
        r'\bUI\b':      "U I",
        r'\bUX\b':      "U X",
        r'\bCV\b':      "C V",
        r'\bSQL\b':     "S Q L",
        r'\bOOP\b':     "O O P",
        r'\bOOPs\b':    "O O P",
        r'\bREST\b':    "REST",
        r'\bRESTful\b': "REST-ful",
        r'\bCSS\b':     "C S S",
        r'\bHTML\b':    "H T M L",
        r'\bAWS\b':     "A W S",
        r'\bCI/CD\b':   "C I C D",
        r'\bDBMS\b':    "D B M S",
        r'\bOS\b':      "O S",
        r'\bLLM\b':     "L L M",
        r'\bLLMs\b':    "L L Ms",
        r'\bJWT\b':     "J W T",
    }
    processed = text
    for pattern, spoken in replacements.items():
        processed = re.sub(pattern, spoken, processed)
    return processed


class TTSService:
    """
    Local Kokoro Text-To-Speech (TTS) Service.
    High-fidelity neural speech synthesis running 100% locally and offline.
    Zero external API costs or cloud limits.
    """
    _instance: Optional["TTSService"] = None

    def __init__(self, default_voice: str = "af_sarah"):
        self.default_voice = default_voice
        self._kokoro = None
        self._semaphore = asyncio.Semaphore(4)
        # TTS_ENABLED=false -> the avatar (Ava) speaks with her own voice, so the server skips synthesis entirely.
        self.enabled = os.getenv("TTS_ENABLED", "true").strip().lower() not in ("0", "false", "no", "off")
        if self.enabled:
            self._load_kokoro()

    @classmethod
    def get_instance(cls) -> "TTSService":
        if cls._instance is None:
            cls._instance = TTSService()
        return cls._instance

    def _load_kokoro(self):
        """Initializes Kokoro ONNX model."""
        try:
            if os.path.exists(MODEL_PATH) and os.path.exists(VOICES_PATH):
                import kokoro_onnx
                self._kokoro = kokoro_onnx.Kokoro(MODEL_PATH, VOICES_PATH)
                logger.info(f"✅ Kokoro TTS initialized locally from: {MODEL_PATH}")
            else:
                logger.warning(f"Kokoro weights not found at {MODEL_PATH}; attempting download...")
                self._download_and_load()
        except Exception as e:
            logger.error(f"Failed to initialize Kokoro TTS: {e}")

    def _download_and_load(self):
        import urllib.request
        import kokoro_onnx
        try:
            if not os.path.exists(MODEL_PATH):
                logger.info("Downloading kokoro-v0_19.onnx...")
                urllib.request.urlretrieve("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/kokoro-v0_19.onnx", MODEL_PATH)
            if not os.path.exists(VOICES_PATH):
                logger.info("Downloading voices.bin...")
                urllib.request.urlretrieve("https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/voices.bin", VOICES_PATH)
            self._kokoro = kokoro_onnx.Kokoro(MODEL_PATH, VOICES_PATH)
            logger.info("✅ Kokoro TTS loaded successfully after download!")
        except Exception as e:
            logger.error(f"Kokoro TTS download failed: {e}")

    def _get_hash(self, text: str, voice: Optional[str] = None) -> str:
        chosen_voice = voice or self.default_voice
        return hashlib.sha256(f"{chosen_voice}:{text.strip().lower()}".encode("utf-8")).hexdigest()

    def _synthesize_sync(self, text: str, voice: Optional[str] = None) -> Optional[bytes]:
        """Synchronously creates WAV audio bytes using Kokoro ONNX."""
        if not text or not text.strip():
            return None

        clean_text = preprocess_for_tts(text.strip())
        chosen_voice = voice or self.default_voice

        if self._kokoro is None:
            self._load_kokoro()

        if self._kokoro is not None:
            try:
                samples, sample_rate = self._kokoro.create(
                    clean_text,
                    voice=chosen_voice,
                    speed=1.0,
                    lang="en-us"
                )
                return self._numpy_to_wav(samples, sample_rate)
            except Exception as e:
                logger.error(f"Kokoro ONNX synthesis failed: {e}")

        return None

    @staticmethod
    def _numpy_to_wav(audio_np: np.ndarray, sample_rate: int = 24000) -> bytes:
        """Encodes float32 numpy audio waveform to 16-bit PCM WAV container."""
        max_val = np.max(np.abs(audio_np))
        if max_val > 1.0:
            audio_np = audio_np / max_val

        audio_int16 = (audio_np * 32767).astype(np.int16)
        buffer = io.BytesIO()
        with wave.open(buffer, "wb") as wav_file:
            wav_file.setnchannels(1)
            wav_file.setsampwidth(2)
            wav_file.setframerate(sample_rate)
            wav_file.writeframes(audio_int16.tobytes())
        return buffer.getvalue()

    async def synthesize_question(self, text: str, voice: Optional[str] = None) -> Tuple[Optional[bytes], bool]:
        """
        Synthesizes question text to local Kokoro neural audio bytes.
        Returns:
            Tuple[Optional[bytes], bool]: (audio_bytes, is_cached)
        """
        if not text or not text.strip():
            return None, False
        if not getattr(self, "enabled", True):
            return None, False

        chosen_voice = voice or self.default_voice
        text_hash = self._get_hash(text, chosen_voice)
        cache_key = f"tts:kokoro:{text_hash}"
        disk_cache_path = os.path.join(CACHE_DIR, f"kokoro_{text_hash}.wav")

        # 1. Check Redis Cache
        cached_audio = await RedisClient.get_bytes(cache_key)
        if cached_audio:
            logger.info(f"🔊 Served Kokoro TTS from Redis cache ({text_hash[:8]})")
            return cached_audio, True

        # 2. Check Local Disk Cache
        if os.path.exists(disk_cache_path):
            try:
                with open(disk_cache_path, "rb") as f:
                    audio_bytes = f.read()
                await RedisClient.set_bytes(cache_key, audio_bytes, ttl=604800)
                logger.info(f"🔊 Served Kokoro TTS from Disk cache ({text_hash[:8]})")
                return audio_bytes, True
            except Exception as e:
                logger.warning(f"Failed to read disk cache for TTS: {e}")

        # 3. Local Neural Synthesis with Kokoro
        async with self._semaphore:
            try:
                audio_bytes = await asyncio.to_thread(self._synthesize_sync, text, voice)

                if audio_bytes:
                    # Cache in Redis and local disk
                    await RedisClient.set_bytes(cache_key, audio_bytes, ttl=604800)
                    try:
                        with open(disk_cache_path, "wb") as f:
                            f.write(audio_bytes)
                    except Exception as e:
                        logger.warning(f"Could not write to TTS disk cache: {e}")

                    logger.info(f"🔊 Kokoro TTS synthesized: '{text[:35]}...' ({len(audio_bytes)} bytes)")
                    return audio_bytes, False
                else:
                    logger.warning(f"⚠️ Kokoro TTS yielded empty audio for: '{text[:30]}...'")
                    return None, False

            except Exception as e:
                logger.error(f"⚠️ Kokoro TTS synthesis error ({e}).")
                return None, False


tts_service = TTSService.get_instance()

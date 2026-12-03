import os
import sys
import re
import tempfile
from typing import Optional

def setup_cuda_dlls():
    """Add all NVIDIA / Torch / cuDNN DLL directories to Python DLL search path on Windows."""
    if sys.platform != "win32":
        return
    prefix = sys.prefix
    candidates = [
        os.path.join(prefix, "Library", "bin"),
        os.path.join(prefix, "Lib", "site-packages", "ctranslate2"),
        os.path.join(prefix, "Lib", "site-packages", "torch", "lib"),
        os.path.join(prefix, "Lib", "site-packages", "nvidia", "cudnn", "bin"),
        os.path.join(prefix, "Lib", "site-packages", "nvidia", "cublas", "bin"),
        os.path.join(prefix, "Lib", "site-packages", "nvidia", "cuda_nvrtc", "bin"),
        os.path.join(prefix, "Lib", "site-packages", "nvidia", "cuda_runtime", "bin"),
    ]
    cuda_path = os.environ.get("CUDA_PATH")
    if cuda_path:
        candidates.append(os.path.join(cuda_path, "bin"))

    for p in candidates:
        if os.path.isdir(p):
            try:
                os.add_dll_directory(p)
                os.environ["PATH"] = p + os.pathsep + os.environ.get("PATH", "")
            except Exception:
                pass

setup_cuda_dlls()

from faster_whisper import WhisperModel


def _has_looping_repetition(text: str) -> bool:
    """
    Detect Whisper looping hallucinations at both word and sentence level.
    Examples caught:
      - "a little bit of a little bit of a little bit"  (word n-gram loop)
      - "I'm going to start with the first step. I'm going to start with the first st"  (sentence loop)
    """
    normalized = re.sub(r'[^a-z0-9\s]', ' ', text.lower()).strip()
    words = normalized.split()

    # Word-level n-gram loop detection (phrase of 3-8 words repeating)
    if len(words) >= 8:
        for phrase_len in range(3, 9):
            if phrase_len >= len(words):
                break
            phrase = tuple(words[:phrase_len])
            count = 0
            i = 0
            while i + phrase_len <= len(words):
                if tuple(words[i:i + phrase_len]) == phrase:
                    count += 1
                    i += phrase_len
                else:
                    i += 1
            # If phrase repeats ≥3 times or covers >55% of all words, it's a loop
            if count >= 3 or (count >= 2 and count * phrase_len > 0.55 * len(words)):
                return True

    # Sentence-level repetition detection
    # Split on sentence-ending punctuation or ". " / "! " / "? "
    sentences = [s.strip() for s in re.split(r'[.!?]\s+', text.strip()) if s.strip()]
    if len(sentences) >= 3:
        seen: dict = {}
        for s in sentences:
            key = re.sub(r'\s+', ' ', s.lower().strip())[:60]  # first 60 chars as fingerprint
            seen[key] = seen.get(key, 0) + 1
        if any(v >= 2 for v in seen.values()):
            return True

    return False


def _is_hallucinated_no_speech(text: str) -> bool:
    """Reject transcript strings that are common Whisper hallucinations for silent/empty audio."""
    if not text:
        return True

    normalized = re.sub(r'[^a-z0-9\s]', ' ', text.lower()).strip()
    if not normalized:
        return True

    no_speech_phrases = {
        "thank you for watching",
        "thanks for watching",
        "thank you",
        "thanks",
        "you are watching",
        "goodbye",
        "see you next time",
        "subtitles by the amara org community",
        "subtitles by the amara org",
        "subtitles",
        "subtitles by",
        "amara org",
        "foreign",
        "bye",
        "thank you very much",
        "thanks a lot",
    }

    if normalized in no_speech_phrases:
        return True
    if any(phrase in normalized for phrase in ["thank you for watching", "thanks for watching", "subtitles by", "amara.org", "amara org"]):
        return True

    if _has_looping_repetition(text):
        return True

    return False





def clean_transcript(text: str) -> str:
    """
    Clean raw speech transcript:
    - Fix accent / speech-to-text acoustic phonetic misinterpretations (e.g. yellow model -> YOLO model, gothic -> Karthi)
    - Remove disfluencies / stutter fillers ("um", "uh", "er", "ah")
    - Deduplicate accidental back-to-back repeated words ("the the", "is is")
    - Normalize technical terms casing (e.g., python -> Python, api -> API, fast api -> FastAPI)
    """
    if not text or not text.strip():
        return ""

    cleaned = text.strip()

    # 1. Phonetic & Accent Misrecognition Corrections (AI / ML / SWE terminology)
    phonetic_fixes = [
        # Self-intro name & intro acoustic fixes
        (r'\b(myself|i am|this is)\s+(?:gothic|catholic|karthic|karthik|karti|karthi)\b', r'\1 Karthi'),
        (r'\b(?:gothic|catholic)\b(?=.*(?:agent|model|project|developer|engineer|college|student))', 'Karthi'),
        
        # AI / ML / Computer Vision fixes
        (r'\b(?:yellow|yelo|yallo)\s+models?\b', 'YOLO model'),
        (r'\b(?:yellow|yelo)\b(?=.*(?:detection|object|image|vision|darknet|bounding|vgg|resnet|cnn))', 'YOLO'),
        (r'\b(?:llms|l\s*l\s*m\s*s|el\s*el\s*em\s*s)\b', 'LLMs'),
        (r'\b(?:llm|l\s*l\s*m|el\s*el\s*em)\b', 'LLM'),
        (r'\b(?:rag|r\s*a\s*g)\b(?=.*(?:pipeline|retrieval|augmented|generation|vector|llm|embed))', 'RAG'),
        (r'\blang\s*chain\b', 'LangChain'),
        (r'\bllama\s*index\b', 'LlamaIndex'),
        (r'\bcrew\s*ai\b', 'CrewAI'),
        (r'\bauto\s*gen\b', 'AutoGen'),
        (r'\bmulti\s*agent\b', 'multi-agent'),
        (r'\bvector\s*(?:db|database|databases|store|stores)\b', 'Vector DB'),
        (r'\bchroma\s*db\b', 'ChromaDB'),
        (r'\bpine\s*cone\b', 'Pinecone'),
        (r'\bpy\s*torch\b', 'PyTorch'),
        (r'\btensor\s*flow\b', 'TensorFlow'),
        (r'\bsci\s*kit\s*learn\b', 'Scikit-Learn'),
        (r'\bopen\s*cv\b', 'OpenCV'),
        (r'\bhugging\s*face\b', 'HuggingFace'),
        (r'\bprompt\s*engineering\b', 'prompt engineering'),

        # Web / Backend / Database fixes
        (r'\bfast\s*api\b', 'FastAPI'),
        (r'\brest\s*apis?\b', 'REST API'),
        (r'\brestful\b', 'RESTful'),
        (r'\bnode\s*js\b', 'Node.js'),
        (r'\bnext\s*js\b', 'Next.js'),
        (r'\bexpress\s*js\b', 'Express.js'),
        (r'\bpostgre?s?ql?\b', 'PostgreSQL'),
        (r'\bpost\s*gres\b', 'PostgreSQL'),
        (r'\bmongo\s*db\b', 'MongoDB'),
        (r'\bmy\s*sql\b', 'MySQL'),
        (r'\bmy\s*sequel\b', 'MySQL'),
        (r'\bk8s\b', 'Kubernetes'),
        (r'\bci\s*\/?\s*cd\b', 'CI/CD'),
        (r'\bweb\s*sockets?\b', 'WebSocket'),
        (r'\bgraph\s*ql\b', 'GraphQL'),
        (r'\boop\s*s?\b', 'OOP'),
        (r'\bdsa\b', 'DSA'),
        (r'\bdbms\b', 'DBMS'),
    ]

    for pattern, replacement in phonetic_fixes:
        cleaned = re.sub(pattern, replacement, cleaned, flags=re.IGNORECASE)

    # 2. Remove disfluencies / filler noises standalone
    filler_pattern = r'\b(um+|uh+|er+|ah+|hmmm+)\b[,.]?'
    cleaned = re.sub(filler_pattern, '', cleaned, flags=re.IGNORECASE)

    # 3. Deduplicate back-to-back repeated words (e.g. "in in" -> "in")
    cleaned = re.sub(r'\b(\w+)\s+\1\b', r'\1', cleaned, flags=re.IGNORECASE)

    # 4. Clean up extra spaces or punctuation gaps
    cleaned = re.sub(r'\s+', ' ', cleaned).strip()

    if _is_hallucinated_no_speech(cleaned):
        return ""

    # 5. Standardize technical jargon casing dictionary
    tech_terms = {
        "python": "Python",
        "java": "Java",
        "cpp": "C++",
        "c++": "C++",
        "c": "C",
        "dsa": "DSA",
        "oop": "OOP",
        "oops": "OOP",
        "dbms": "DBMS",
        "os": "OS",
        "javascript": "JavaScript",
        "typescript": "TypeScript",
        "react": "React",
        "node": "Node.js",
        "nodejs": "Node.js",
        "fastapi": "FastAPI",
        "django": "Django",
        "docker": "Docker",
        "kubernetes": "Kubernetes",
        "k8s": "Kubernetes",
        "aws": "AWS",
        "gcp": "GCP",
        "azure": "Azure",
        "mongodb": "MongoDB",
        "postgres": "PostgreSQL",
        "postgresql": "PostgreSQL",
        "mysql": "MySQL",
        "redis": "Redis",
        "graphql": "GraphQL",
        "api": "API",
        "apis": "APIs",
        "rest": "REST",
        "json": "JSON",
        "html": "HTML",
        "css": "CSS",
        "sql": "SQL",
        "git": "Git",
        "github": "GitHub",
        "ci/cd": "CI/CD",
        "devops": "DevOps",
        "yolo": "YOLO",
        "llm": "LLM",
        "llms": "LLMs",
        "rag": "RAG",
        "langchain": "LangChain",
        "pytorch": "PyTorch",
        "tensorflow": "TensorFlow",
        "opencv": "OpenCV",
    }
    
    words = cleaned.split()
    for i, word in enumerate(words):
        lower_word = re.sub(r'[^\w]', '', word.lower())
        if lower_word in tech_terms:
            punct = word[len(lower_word):] if len(word) > len(lower_word) else ""
            words[i] = tech_terms[lower_word] + punct

    return " ".join(words)


def _decode_audio_bytes_to_np(audio_bytes: bytes):
    """
    Decodes in-memory audio bytes (e.g. browser WebM/Opus streaming chunks) directly to 16kHz float32 mono PCM.
    Gracefully handles truncated / premature stream ends without emitting libav container errors.
    """
    if not audio_bytes:
        return None
    try:
        import io
        import av
        import numpy as np

        # Suppress benign container truncation logs from libav for streaming chunks
        try:
            av.logging.set_level(av.logging.PANIC)
        except Exception:
            pass

        container = av.open(io.BytesIO(audio_bytes))
        audio_stream = next((s for s in container.streams if s.type == "audio"), None)
        if not audio_stream:
            return None

        resampler = av.AudioResampler(format="fltp", layout="mono", rate=16000)
        frames = []
        try:
            for frame in container.decode(audio_stream):
                for resampled in resampler.resample(frame):
                    frames.append(resampled.to_ndarray())
            for resampled in resampler.resample(None):
                frames.append(resampled.to_ndarray())
        except (av.AVError, EOFError):
            pass

        if not frames:
            return None

        audio_np = np.concatenate(frames, axis=1).flatten().astype(np.float32)
        return audio_np
    except Exception as e:
        return None


class SpeechService:
    _instance: Optional["SpeechService"] = None
    _model: Optional[WhisperModel] = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(SpeechService, cls).__new__(cls)
        return cls._instance

    def load_model(
        self,
        model_size: str = "base",
        device: str = "cuda",
        compute_type: str = "float16"
    ):
        """
        Loads Whisper STT Model on NVIDIA GPU (CUDA float16) for high-speed speech transcription.
        """
        if self._model is not None:
            return

        target_device = device.lower()

        print("=" * 60)
        print(f"[INFO] Initializing Speech Model : {model_size}")
        print(f"[INFO] Target Device            : {target_device.upper()}")
        print("=" * 60)

        if target_device == "cuda":
            try:
                self._model = WhisperModel(
                    model_size,
                    device="cuda",
                    compute_type="float16"
                )
                print("[CUDA] SUCCESS: Faster-Whisper model loaded on GPU (CUDA float16)!\n")
                return
            except Exception as e:
                print(f"[WARN] CUDA float16 load failed ({e}); trying CUDA int8_float16...")
                try:
                    self._model = WhisperModel(
                        model_size,
                        device="cuda",
                        compute_type="int8_float16"
                    )
                    print("[CUDA] SUCCESS: Faster-Whisper model loaded on GPU (CUDA int8_float16)!\n")
                    return
                except Exception as e2:
                    print(f"[WARN] CUDA int8_float16 load failed ({e2}); falling back to CPU.")

        # CPU fallback (int8)
        self._model = WhisperModel(
            model_size,
            device="cpu",
            compute_type="int8"
        )

    def _transcribe_internal(
        self,
        audio_data: bytes,
        content_type: Optional[str] = None,
        initial_prompt: Optional[str] = None,
    ):
        if self._model is None:
            self.load_model()

        audio_target = None
        tmp_path = None

        # 1. First attempt zero-disk in-memory PyAV decoding (handles incomplete WebM streams seamlessly)
        decoded_np = _decode_audio_bytes_to_np(audio_data)
        if decoded_np is not None and len(decoded_np) > 0:
            audio_target = decoded_np
        else:
            # Fallback to temp file only if in-memory decode is unsupported
            extension_map = {
                "audio/webm": ".webm",
                "audio/wav": ".wav",
                "audio/x-wav": ".wav",
                "audio/mpeg": ".mp3",
                "audio/mp3": ".mp3",
                "audio/ogg": ".ogg",
                "audio/mp4": ".m4a",
            }
            mime_type = (content_type or "").split(";")[0].lower()
            suffix = extension_map.get(mime_type, ".webm")

            with tempfile.NamedTemporaryFile(
                delete=False,
                suffix=suffix,
            ) as tmp_file:
                tmp_file.write(audio_data)
                tmp_path = tmp_file.name
            audio_target = tmp_path

        try:
            default_prompt = (
                "Technical interview recording with candidate Karthi covering multi-agent systems, "
                "LLM, LLMs, LangChain, RAG, Vector DB, YOLO models, object detection, PyTorch, TensorFlow, "
                "FastAPI, React, Python, Java, SQL, REST API, MongoDB, PostgreSQL, Kubernetes, Docker, DSA, OOP."
            )

            prompt = (
                f"{default_prompt} {initial_prompt}"
                if initial_prompt
                else default_prompt
            )

            try:
                segments, info = self._model.transcribe(
                    audio_target,
                    language="en",
                    beam_size=1,
                    best_of=1,
                    initial_prompt=prompt,
                    temperature=0.0,
                    condition_on_previous_text=False,
                    vad_filter=True,
                    vad_parameters=dict(min_silence_duration_ms=250),
                    compression_ratio_threshold=2.4,
                    no_speech_threshold=0.6,
                    log_prob_threshold=-1.0,
                )
            except Exception as cuda_err:
                err_str = str(cuda_err).lower()
                if any(kw in err_str for kw in ["cudnn", "cuda", "dll", "library path"]):
                    print(f"[WARN] CUDA cuDNN execution encountered library error ({cuda_err}); dynamically falling back to CPU...")
                    self._model = WhisperModel("base", device="cpu", compute_type="int8")
                    segments, info = self._model.transcribe(
                        audio_target,
                        language="en",
                        beam_size=1,
                        best_of=1,
                        initial_prompt=prompt,
                        temperature=0.0,
                        condition_on_previous_text=False,
                        vad_filter=True,
                        vad_parameters=dict(min_silence_duration_ms=250),
                        compression_ratio_threshold=2.4,
                        no_speech_threshold=0.6,
                        log_prob_threshold=-1.0,
                    )
                else:
                    raise cuda_err

            no_speech_prob = getattr(info, 'no_speech_prob', 0)
            if no_speech_prob > 0.6:
                print(f"[WARN] High no-speech probability ({no_speech_prob:.2f}); treating as silent answer.")
                return "", "silent", 0.0

            seg_list = list(segments)
            if not seg_list:
                return "", "silent", 0.0

            # Confidence analysis across segments
            low_conf_segs = [
                s for s in seg_list
                if (getattr(s, 'avg_logprob', 0) < -0.6) or (getattr(s, 'no_speech_prob', 0) > 0.5)
            ]
            is_low_confidence = len(seg_list) > 0 and (len(low_conf_segs) / len(seg_list) > 0.4)

            transcript = []
            confidences = []

            for segment in seg_list:
                text = segment.text.strip()
                if text:
                    transcript.append(text)
                if segment.words:
                    for word in segment.words:
                        if word.probability is not None:
                            confidences.append(word.probability)

            raw_text = " ".join(transcript).strip()
            final_text = clean_transcript(raw_text)

            if _is_hallucinated_no_speech(final_text):
                print("[WARN] Whisper returned a no-speech hallucination; treating as empty answer.")
                return "", "silent", 0.0

            # Compute actual transcription confidence percentage from segment avg_logprobs
            avg_logprob = sum(getattr(s, 'avg_logprob', -0.5) for s in seg_list) / len(seg_list)
            calculated_confidence = max(0.0, min(100.0, (1.0 + avg_logprob) * 100.0))

            print(f"Transcript Confidence : {calculated_confidence:.1f}% (avg logprob: {avg_logprob:.3f})")
            print(f"Detected Language     : {info.language}")

            if not final_text or not final_text.strip():
                return "", "silent", 0.0

            return final_text, "ok", calculated_confidence

        except Exception as e:
            print(f"Whisper Error: {e}")
            return "", "error", 0.0

        finally:
            if tmp_path and os.path.exists(tmp_path):
                try:
                    os.remove(tmp_path)
                except Exception:
                    pass

    def transcribe_with_confidence(
        self,
        audio_data: bytes,
        content_type: Optional[str] = None,
        initial_prompt: Optional[str] = None,
    ):
        """Transcribe audio and return (text, status, confidence_score) tuple."""
        return self._transcribe_internal(audio_data, content_type, initial_prompt)

    def transcribe(
        self,
        audio_data: bytes,
        content_type: Optional[str] = None,
        initial_prompt: Optional[str] = None,
    ) -> str:
        """Backward-compatible transcribe method returning clean text string."""
        text, status, _ = self._transcribe_internal(audio_data, content_type, initial_prompt)
        return text


speech_service = SpeechService()

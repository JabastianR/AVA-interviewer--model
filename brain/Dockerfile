FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf-cache

# System packages: report charts (cairo/freetype), audio decoding (ffmpeg),
# and the compilers/runtimes that the *local* code-runner fallback uses (gcc/g++, node, java).
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ make pkg-config python3-dev \
    libcairo2 libcairo2-dev libfreetype6-dev libjpeg62-turbo-dev libpng-dev \
    ffmpeg curl \
    nodejs default-jdk-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# CPU-only PyTorch first (the default wheel pulls ~2.5 GB of CUDA libraries that Docker Desktop can't use anyway)
RUN pip install --upgrade pip && \
    pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY requirements.txt .
RUN pip install -r requirements.txt

# ── Bake the AI models into the image ───────────────────────────────────────
# FIX: .env sets HF_HUB_OFFLINE=1 (and chroma_service.py uses local_files_only), so the models MUST already be in the
# image — otherwise the container starts, tries to read a cache that does not exist, and RAG/STT never come up.
RUN HF_HUB_OFFLINE=0 python -c "\
from sentence_transformers import SentenceTransformer; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); \
from faster_whisper import WhisperModel; \
WhisperModel('base', device='cpu', compute_type='int8'); \
print('models cached')"

# Kokoro TTS weights baked in (the interviewer voice works offline, no download on the first question)
RUN mkdir -p /app/models_cache/kokoro && \
    curl -L --fail -o /app/models_cache/kokoro/kokoro-v0_19.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/kokoro-v0_19.onnx && \
    curl -L --fail -o /app/models_cache/kokoro/voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/voices.bin

COPY . .
RUN mkdir -p /app/scratch/tts_cache

EXPOSE 9001
HEALTHCHECK --interval=15s --timeout=5s --start-period=120s --retries=8 \
  CMD curl -fsS http://localhost:9001/api/health || exit 1

# One worker on purpose: interview state is kept in process memory + Redis checkpoints.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "9001"]

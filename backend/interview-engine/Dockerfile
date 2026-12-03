# Build context = repository root (see docker-compose.yml).
# The engine is assembled from two folders:  backend/interview-engine (API, database, reports)  +  ai (agents, RAG, Gemini, speech).
# Both are copied into /app, so Python imports (agents, rag, services, db, models) work unchanged.
FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    HF_HOME=/opt/hf-cache

# System packages: report charts (cairo/freetype), audio decoding (ffmpeg),
# and the compilers/runtimes that the local code-runner uses (gcc/g++, node, java).
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc g++ make pkg-config python3-dev \
    libcairo2 libcairo2-dev libfreetype6-dev libjpeg62-turbo-dev libpng-dev \
    ffmpeg curl \
    nodejs default-jdk-headless \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

# CPU-only PyTorch first (the default wheel pulls ~2.5 GB of CUDA libraries that Docker Desktop can't use)
RUN pip install --upgrade pip && \
    pip install torch --index-url https://download.pytorch.org/whl/cpu

COPY backend/interview-engine/requirements.txt .
RUN pip install -r requirements.txt

# Bake the AI models into the image (HF_HUB_OFFLINE=1 at runtime, so they must already be here)
RUN HF_HUB_OFFLINE=0 python -c "\
from sentence_transformers import SentenceTransformer; \
SentenceTransformer('sentence-transformers/all-MiniLM-L6-v2'); \
from faster_whisper import WhisperModel; \
WhisperModel('base', device='cpu', compute_type='int8'); \
print('models cached')"

# Kokoro TTS weights (the interviewer voice used by the classic room; offline, no download on the first question)
RUN mkdir -p /app/models_cache/kokoro && \
    curl -L --fail -o /app/models_cache/kokoro/kokoro-v0_19.onnx https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/kokoro-v0_19.onnx && \
    curl -L --fail -o /app/models_cache/kokoro/voices.bin https://github.com/thewh1teagle/kokoro-onnx/releases/download/model-files/voices.bin

# Application code: backend first, then the AI code on top (the two `services/` folders merge)
COPY backend/interview-engine/ /app/
COPY ai/ /app/
RUN mkdir -p /app/scratch/tts_cache && rm -f /app/requirements.txt /app/Dockerfile

EXPOSE 9001
HEALTHCHECK --interval=15s --timeout=5s --start-period=120s --retries=8 \
  CMD curl -fsS http://localhost:9001/api/health || exit 1

# One worker on purpose: interview state is kept in process memory + Redis checkpoints.
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "9001"]

"""
fake_engine.py — runs the REAL interview engine with a FAKE Gemini, for load testing without spending API credits.

Everything except the AI is real: the FastAPI app, WebSockets, state handling, Redis checkpoints, ChromaDB, session sweeper.
The AI answers after a random delay (FAKE_LLM_MIN / FAKE_LLM_MAX seconds) with plausible text.

Run from the repository root (needs the engine's Python packages, and ideally a local Redis):
    python tools/loadtest/fake_engine.py              # listens on :9001
"""
import os, random, shutil, sys, tempfile, time, types

ROOT = os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
work = tempfile.mkdtemp(prefix="loadtest_engine_")
for src in ("backend/interview-engine", "ai"):
    shutil.copytree(os.path.join(ROOT, src), work, dirs_exist_ok=True, ignore=shutil.ignore_patterns("__pycache__", "Dockerfile", "requirements.txt"))
os.chdir(work); sys.path.insert(0, work)
os.environ.update({"GEMINI_API_KEY": "fake", "HF_HUB_OFFLINE": "1", "PRELOAD_SPEECH": "false", "TTS_ENABLED": "false",
                   "CHROMA_SERVER_PORT": os.getenv("CHROMA_SERVER_PORT", "1")})
os.environ.setdefault("REDIS_URL", "redis://127.0.0.1:6379/0")
os.environ.pop("MONGODB_URI", None)

import numpy as np                       # the two heavy ML libraries are replaced by cheap stand-ins
st = types.ModuleType("sentence_transformers")
class SentenceTransformer:
    def __init__(self, *a, **k): pass
    def encode(self, xs, convert_to_numpy=True):
        time.sleep(float(os.getenv("FAKE_EMBED_SECONDS", "0.6")))   # simulates the CPU time of embedding a resume
        return np.random.rand(len(xs), 8)
st.SentenceTransformer = SentenceTransformer; sys.modules["sentence_transformers"] = st
fw = types.ModuleType("faster_whisper")
class WhisperModel:
    def __init__(self, *a, **k): pass
fw.WhisperModel = WhisperModel; sys.modules["faster_whisper"] = fw

import google.generativeai as genai
W = ["batching", "latency", "caching", "indexes", "threads", "pipelines", "embeddings", "queues", "overfitting", "recursion"]
LO, HI = float(os.getenv("FAKE_LLM_MIN", "0.8")), float(os.getenv("FAKE_LLM_MAX", "2.5"))

class _Resp:
    def __init__(self, t): self.text = t

FAIL = float(os.getenv("FAKE_FAIL_RATE", "0"))      # share of calls that fail like an overloaded API (HTTP 429)

def fake_generate(self, prompt, generation_config=None, **k):
    time.sleep(random.uniform(LO, HI))                 # network + model latency
    if FAIL and random.random() < FAIL:
        raise Exception("429 Resource exhausted: quota exceeded (simulated)")
    p = prompt if isinstance(prompt, str) else str(prompt)
    if "STYLE DIRECTIVE" in p:
        return _Resp('<control>{"action":"new_topic"}</control>\n' + f"So how did you handle {random.choice(W)} and {random.choice(W)} there, number {random.randint(1, 10**6)}?")
    if "JSON" in p or "json" in p:
        return _Resp("{}")
    return _Resp(f"Okay, tell me about {random.choice(W)} {random.randint(1, 10**6)}.")

genai.GenerativeModel.generate_content = fake_generate

import app as appmod, uvicorn
if __name__ == "__main__":
    uvicorn.run(appmod.app, host=os.getenv("HOST", "127.0.0.1"), port=int(os.getenv("PORT", "9001")), log_level="warning", ws_ping_interval=20)

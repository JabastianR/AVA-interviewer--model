# ai/
The intelligence of the interview engine.
- `agents/` — who asks, scores and decides: interviewer, coding, evaluator, feedback, resume intake, pacing, department profiles, `human_voice.py` (makes questions sound human)
- `rag/` — ChromaDB resume search and the concept graph
- `services/` — Gemini client, Whisper speech-to-text, Kokoro text-to-speech
Docker merges this folder with `backend/interview-engine/` into one app.

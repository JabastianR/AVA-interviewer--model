# Errors found in Mock-Live, and how each was fixed

## Code
1. `agents/graph.py` – `ProjectItem`, `gemini_queue`, `GeminiLane` used but never imported → NameError on "repeat the question" and on resumes with no skills/projects. Imports added. (Verified: rephrase path now returns a rephrased question.)
2. `requirements.txt` – missing `networkx`, `matplotlib`, `httpx`, `kokoro-onnx` (all added; Kokoro 0.3.9 verified to synthesize speech with the v0.19 files) (container would crash on import / no voice / no report chart). Added; `kokoro-onnx==0.3.9` matches the v0.19 model files; `chromadb` pinned to the same version as the server image.
3. `app.py` – Whisper hard-coded to CUDA. Now `WHISPER_DEVICE=auto|cpu|cuda`, `WHISPER_MODEL`.
4. `db/mongodb.py` – a failed connection left a dead client object behind. Now reset to None.
5. `graph.py` – unused `langgraph` import removed (the state machine is hand-written); `langgraph`/`langchain-core`/`gTTS` dropped from requirements because nothing imports them.
6. Added `/api/health` (redis / chroma mode / mongo) for Docker health checks.

## Docker
7. Dockerfile – models are now baked into the image (`config/engine-settings.env` forces offline mode, so they must exist), CPU-only torch, Kokoro weights downloaded at build, Node + JDK added for the local code runner, healthcheck added.
8. docker-compose – Judge0 had no Postgres (could not start) → optional profile; Chroma and Redis now persistent with volumes and health checks; Chroma image pinned; services wait for healthy dependencies.
9. Env files normalised (CRLF, `KEY = value`, quotes) and split into `config/api-keys.env` (secrets) + settings files.

## Frontend
10. Added `@heygen/liveavatar-web-sdk` for Ava's dock. (Unused LiveKit packages were left in place on purpose; nothing was removed.)
11. `config.js` – API/WS address was always `host:9001`; added same-origin mode (`VITE_SAME_ORIGIN`). `vite.config.js` – `VITE_BASE`, chunk splitting for three.js/Monaco.

## Security (not code, but important)
Original zip contained live keys in `.env` and the full `.git` history. Rotate them.

# Humanizing the interviewer (brain)
11. Question prompts forced one shape and the same openers -> replaced by `human_voice.py` (moves, reactions, lengths, anti-repeat).
12. Reactions used the previous turn's evaluation (background scoring) -> now use the live chat history.
13. Fixed phrases ("Sure! To put it simply", "No worries at all! ...", "Phase 4: HR ...") -> varied pools; persona is Ava.
14. Skip / "I don't know" / silence on the last technical question leaked `__CODING_PHASE__` -> resolved into the real coding challenge or HR round.
15. `?tts=0` on the WebSocket skips server audio when Ava speaks (about 3 s faster per question).

# How the two projects were combined
See `HOW_IT_WORKS.md`. Ava's page is the interview room; the Mock-Live engine is her brain; nginx gives one origin and a shared password; the original React room remains at `/classic/`.

16. `ai/services/gemini_queue.py` raised on non-rate-limit Gemini errors (invalid or revoked key, network down), which crashed the live interview turn. It now fails soft: callers use varied fallback questions and the report still completes. The log says to check `GEMINI_API_KEY` in `config/api-keys.env`.

# Project restructure
The project is now organised as `frontend/`, `backend/`, `ai/`, `config/` (all keys), `gateway/`, `docs/`. See `PROJECT-STRUCTURE.md`. Docker builds use the repo root as context; the engine image merges `backend/interview-engine` and `ai` into one `/app`, so no Python import was changed.

# Landing + details pages, and scale for 12,000 students a week
- Mock-Live's first two pages (landing, details) now open the site at `/` and hand over to Ava at `/interview/` (`start.html`, `src/start-main.jsx`, `vite.start.config.js`, Begin screen in Ava's page).
- Ava's page recoloured to Mock-Live's coffee palette; Home link added.
- Engine: Gemini limits configurable and no longer capped at 60 calls a minute; bounded thread pool, queue/call timeouts, jittered retries; LRU cache.
- Engine: resume parsing/indexing off the event loop and bounded; Chroma collections deleted when sessions end; idle sessions released from memory; Redis checkpoints; `/api/metrics`; upload size cap.
- Engine: fixed a lost-update race where background scoring overwrote newer session state; the last answer is now part of the report.
- Gateway: nginx tuned for thousands of connections, dynamic DNS, static serving, session-id based engine selection, 3-hour WebSocket timeout.
- `docker-compose.prod.yml` with four engines; `tools/loadtest`; `docs/SCALING.md`.
- `INTERVIEW_TOTAL_MINUTES` makes the interview length configurable (60 default, 120 for two hours).
- Ava server limits (`RATE_LIMIT`, `SESSION_RATE_LIMIT`, `DAILY_MINUTES`) raised in the production setup.

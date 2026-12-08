# Component reference

**Ava is the interviewer; the brain is Mock-Live.** The React room is kept at `/classic/`.

Containers: gateway · ava-body · ava-brain · redis · chroma (see README).

## Gateway – `gateway/`
nginx: `/` and Ava's API go to Ava, `/api/interview/*` and `/ws/*` to the brain, `/classic/` serves the original React room. WebSocket timeout 65 min, chat streaming unbuffered, shared password via Ava (`auth_request`).

## Brain (FastAPI) – `brain/`
| File (in `backend/interview-engine/` or `ai/`) | Job |
|---|---|
| `app.py` | REST + `/ws/interview/{id}` turn loop; startup of Redis/Mongo/Chroma/Whisper; `/api/health` |
| `agents/graph.py` | State machine INIT → INTRO → TECHNICAL (8) → CODING → HR (3) → COMPLETED; end conditions (time, idle, disconnect) |
| `agents/interviewer_agent.py` | Technical + HR questions, follow-ups, greeting, closing line (uses human_voice) |
| **new** `agents/human_voice.py` | Ava's persona, rotating question moves, varied reactions/lengths, anti-repetition, varied glue lines |
| `agents/coding_agent.py` | Generates the coding problem, runs code (Judge0 or built-in runner), hints, evaluation |
| `agents/evaluator_agent.py` | Background scoring of each answer |
| `agents/feedback_agent.py` | Final report, placement score, narrative |
| `agents/resume_intake.py` | PDF → profile + topic queue; indexes chunks in Chroma |
| `agents/slot_orchestrator.py`, `topic_dedup.py`, `pacing_engine.py`, `intent_classifier.py` | Topic per slot, no repeats, 60-minute budget, repeat/skip/"don't know" detection |
| `agents/department_profiles.py` | Branch curricula, coding on/off, scoring calibration, dynamic custom departments |
| `rag/chroma_service.py`, `rag/concept_graph.py` | Resume vector search; concept graph for follow-up archetypes |
| `services/gemini_queue.py` | Priority lanes, retries, JSON repair for Gemini |
| `services/speech_service.py` | Faster-Whisper speech-to-text with technical-term cleanup and confidence |
| `services/tts_service.py` | Kokoro neural voice, cached in Redis and on disk |
| `services/report_service.py`, `evaluation_service.py`, `background.py` | PDF report with radar chart, MongoDB persistence, background batch work |
| `db/redis_client.py`, `db/mongodb.py` | Redis (state, cache; in-memory fallback), MongoDB (durable results) |
| `models/*` | Session state and evaluation schemas |
| `debug_router.py` | `/debug/*` inspection endpoints (not exposed through the gateway) |

## Mock-Live room (React) – `frontend/classic-room/src`
| Component | Job |
|---|---|
| `App.jsx` | start → interview → end flow |
| `StartOverlay` | landing/setup form: name, role, department, resume upload, intro |
| `InterviewRoom` | the room; switches between **Jarvis**, **Studio** and **Code** views; renders the Ava dock |
| `AghJarvisHud` | flagship full-screen holographic HUD: captions, question, timers, graph/slot info, skip/end |
| `Agh3DCore` | the spinning 3D arc-reactor core (three.js) that reacts to speaking/listening |
| `AghNodeCard` | HUD info cards (topic graph / archetype nodes) |
| `LiveAvatarPane` | studio-view AI pane (3D core + caption bubble) |
| `CandidatePane` | your camera preview, mic state, live transcript |
| `ControlBar` | mic, captions, advance, skip, end buttons + live caption strip |
| `SessionBar` | phase progress, elapsed timer, pacing mode, department, view switch |
| `CodingQuestionPane` | coding problem, constraints, examples, 15-minute countdown, hint button |
| `CodeEditorPane` | Monaco editor, language picker, run tests, submit, result panel, paste/tab-switch proctoring |
| `EndOverlay` | scored placement report, round scores, strengths/gaps, roadmap, PDF download |
| `hooks/useInterview` | WebSocket, audio playback, mic recording, barge-in, VAD turn-taking, timers, proctoring |
| `hooks/useLiveTranscription` | browser SpeechRecognition live captions |
| `ui/*` | shared small UI pieces |
| **new** `AvaAvatarDock`, `ava/avaAvatar.js` (inside classic-room/src) | Ava's face docked into the room (see HOW_IT_WORKS) |
| `server.js` | legacy LiveKit token helper, unused in Docker |

## Ava server – `backend/ava-server/`  (page: `frontend/ava-ui/`)
`server.py` (stdlib server: HeyGen session token, credits cap, Groq chat/STT, documents), `src/main.js` → `app.js` (her original page), `personas/`, `knowledge/`.

## Ava page additions – `frontend/ava-ui/src/interview.js` + `frontend/ava-ui/index.html`
Setup form, WebSocket client, session bar, brain panel, camera preview, Monaco code workspace with 15-minute clock, anti-cheat telemetry, skip/end, reconnect, full report card with PDF link.

## Added for the landing/details pages and scale
| File | Job |
|---|---|
| `frontend/classic-room/start.html`, `src/start-main.jsx`, `vite.start.config.js` | builds Mock-Live's landing + details pages (the original `StartOverlay`) as the site's front door and hands the session to Ava |
| `frontend/ava-ui/src/interview.js` (`beginSession`, `showBegin`) | arrival screen and session start/resume in Ava's room |
| `gateway/nginx-main.conf`, `conf.d/default.conf`, `conf.d/00-brain-routing.conf`, `prod/00-brain-routing.conf` | high-connection nginx, static pages, engine selection by session id |
| `ai/agents/graph.py` (`session_lock`, `_EvalJob`, `sweep_sessions`) | no lost updates, idle-session release, Redis checkpoints |
| `ai/services/gemini_queue.py` | scalable Gemini client (limits, timeouts, thread pool, LRU cache, metrics) |
| `docker-compose.prod.yml` | four engines, tuned Redis/Chroma, voice-only Ava by default |
| `tools/loadtest/` | fake-AI engine + load generator |

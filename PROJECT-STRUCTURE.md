# Project structure

```
ava-suite/
│
├── START-AVA.bat   STOP-AVA.bat   LOGS.bat   RESET-ALL-DATA.bat    ← double-click controls (Windows)
├── start.sh        stop.sh                                         ← macOS / Linux
├── docker-compose.yml          ← the 5 containers: gateway, ava, brain, redis, chroma
├── .env.example                ← optional: ports and site password
│
├── config/                     ← 🔑 ALL API KEYS AND SETTINGS
│   ├── api-keys.env            ← the only file with secrets (Gemini, Groq, HeyGen, MongoDB)
│   ├── api-keys.env.example    ← empty template, safe to share
│   ├── ava-settings.env        ← Ava: models, avatar/voice ids, credit limits
│   └── engine-settings.env     ← interview engine: Gemini model, database name, offline flags
│
├── docker-compose.prod.yml     ← the big setup: 4 engines + tuned Redis/Chroma (12,000 students a week)
├── tools/loadtest/             ← simulate hundreds of students without AI credits
├── frontend/                   ← 🖥 WHAT THE USER SEES
│   ├── ava-ui/                 ← Ava's page: the interview room (main screen)
│   │   ├── index.html          ← layout and styles
│   │   ├── src/main.js         ← Ava: avatar, voice, microphone, captions, chat
│   │   ├── src/interview.js    ← the live interview: session bar, camera, code workspace, anti-cheat, report
│   │   └── app.js              ← built bundle (npm run build)
│   └── classic-room/           ← Mock-Live React app: landing + details pages (built as the site's front door, /) and the original room (/classic/)
│
├── backend/                    ← ⚙ SERVERS
│   ├── ava-server/             ← Ava's server: avatar session, credits, chat, speech-to-text, documents
│   │   ├── server.py   personas/   knowledge/
│   │   └── Dockerfile
│   └── interview-engine/       ← Mock-Live engine: API + WebSocket, databases, reports
│       ├── app.py              ← REST + live WebSocket
│       ├── db/                 ← Redis and MongoDB clients
│       ├── models/             ← interview session and evaluation schemas
│       ├── services/           ← background jobs, evaluation storage, PDF report
│       ├── debug_router.py   requirements.txt   Dockerfile
│
├── ai/                         ← 🧠 THE AI CODE (the brain's intelligence)
│   ├── agents/                 ← interviewer, coding, evaluator, feedback, resume reader, pacing, human_voice ...
│   ├── rag/                    ← ChromaDB resume search, concept graph
│   └── services/               ← Gemini client, speech-to-text (Whisper), text-to-speech (Kokoro)
│
├── gateway/                    ← nginx: one URL, static pages, routing, spreads students over the engines, password check
└── docs/                       ← HOW_IT_WORKS, COMPONENTS, CHANGES
```

How the folders become containers (Docker uses the repo root as the build context):
- `ava-body`   = `backend/ava-server` + `frontend/ava-ui/index.html` and `app.js`
- `ava-brain`  = `backend/interview-engine` + `ai` (merged into one app, so imports are unchanged)
- `ava-gateway` = `gateway` + a build of `frontend/classic-room`
- `ava-redis`, `ava-chroma` = ready-made images

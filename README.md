# Mock Live + Ava — AI mock interviews at scale

A student opens one web address and goes through three screens:

1. **Landing page** (Mock-Live's own first page)
2. **Details page** (Mock-Live's own second page: name, role, self-introduction, resume upload, camera)
3. **Interview room — Ava** (the avatar interviewer; Mock-Live's engine is her brain: resume-based questions, technical, coding and
   HR rounds, anti-cheat checks, scored report with PDF)

Everything runs in Docker with **Redis** (live interview state) and **ChromaDB** (resume search).

---
## Run it on your own computer (testing, up to a few dozen students)

1. Install **Docker Desktop** (WSL 2 on Windows), start it and wait for *Engine running*. Give Docker 6 GB RAM or more.
2. Unzip `ava-suite.zip` to a short path such as `C:\ava-suite`.
3. Open `config\api-keys.env` and check your keys (Gemini is required, Groq for Ava's chat and speech, HeyGen optional).
4. Double-click **`START-AVA.bat`** (first run 15–30 minutes, then under a minute). It opens http://localhost:8080.
5. Press **Start**, fill in the details page, and Ava takes over. Allow microphone and camera in Chrome or Edge.
6. **`STOP-AVA.bat`** stops everything (data is kept). `LOGS.bat` shows logs. `RESET-ALL-DATA.bat` wipes the data.

macOS / Linux: `./start.sh` and `./stop.sh`.

## Run it for 12,000 students a week (production)
Use a real server (about 16 CPU cores and 32 GB RAM) with Docker, not a laptop:

```
docker compose -f docker-compose.prod.yml up -d --build --wait
```

Read **`docs/SCALING.md`** first: it has the capacity plan, what was tested, what it costs, and the checklist you must finish
before launch (HTTPS is mandatory for microphone and camera, Gemini plan, avatar cost, password).

## Where things are
| Folder | What |
|---|---|
| `config/` | **all API keys and settings** (`api-keys.env` is the only secret file) |
| `frontend/classic-room/` | Mock-Live pages (landing + details are built from here; the original full room stays at `/classic/`) |
| `frontend/ava-ui/` | Ava's interview room |
| `backend/interview-engine/` + `ai/` | the interview engine (API/database/reports + agents/search/Gemini) |
| `backend/ava-server/` | Ava's server (avatar session, chat, speech-to-text) |
| `gateway/` | nginx: one address, routing, load spreading |
| `tools/loadtest/` | simulate hundreds of students without spending AI credits |
| `docs/` | HOW_IT_WORKS, COMPONENTS, CHANGES, SCALING |

## Addresses
| Address | Page |
|---|---|
| `/` | Mock-Live landing + details pages |
| `/interview/` | Ava's interview room (reached automatically after the details page) |
| `/classic/` | the original Mock-Live room (3D HUD) |

## Troubleshooting
| Problem | Fix |
|---|---|
| Port already allocated | `docker ps`, `docker stop <name>`, or change ports in `.env` (see `.env.example`) |
| "We could not start your interview" | engine not ready yet (first start 1–3 min) or Gemini key invalid: `LOGS.bat` |
| No microphone / camera prompt on a real server | the site must be served over **HTTPS** (browsers allow it on `localhost` only) |
| Ava's video is off | voice mode takes over automatically; check `LIVEAVATAR_API_KEY` and credits |
| Ava does not hear you | Chrome or Edge, allow the microphone |

Rotate every key that was in your earlier zips.

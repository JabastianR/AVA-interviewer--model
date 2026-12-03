# Ava, the interviewer — with the Mock-Live engine as her brain

Open one page and **Ava interviews you**. Her face and voice are the interviewer, her microphone is how she hears you, and
behind her the **Mock-Live brain** reads your resume, plans the interview, decides every question, runs the coding round,
scores your answers and writes the report. Every Mock-Live feature is on her screen.

## What you see on Ava's page
| Mock-Live feature | Where it is now |
|---|---|
| Resume upload, department, role, custom department | **🎯 Live Interview** panel |
| Interviewer, voice, lip-sync | **Ava** (HeyGen video, or her built-in voice mode) |
| Phase tracker, timer, pacing, integrity counter | session bar on the video |
| Concept-graph / topic info (the HUD data) | **🧠 Ava's brain** panel on the video |
| Candidate camera preview | 📷 picture-in-picture on the video |
| Live captions, interrupting her, hands-free turn taking | Ava's captions, mic and "Interrupt me" option |
| Monaco code editor, run tests, submit, hint, 15-minute clock | coding workspace opens beside Ava |
| Anti-cheat: tab switch, window blur, large paste | monitored automatically, shown as 🛡 n/3 |
| Skip a question / end early | ⏭ and ⏹ End |
| Scored report, roadmap, PDF | report card in the chat + PDF download |
| Original 3D Jarvis HUD room | still available at **/classic/** (with Ava docked in it) |

## What changed in the brain: it now sounds like a person
Questions used to feel samey because every prompt forced one 25-word shape with the same sample openers, the "last answer" it
reacted to was often the previous one, and skip/rephrase lines were fixed strings. Now (`ai/agents/human_voice.py`):
- Ava has one consistent personality and speaking style (contractions, curiosity, honest reactions).
- Each question uses a rotating **move** (resume story, why-decision, debug scenario, trade-off, what-if, quick check, push-back, build on what you just said ...), chosen from your last score and the topic, never repeating the last three.
- She **reacts differently** each time (sometimes not at all), at a **random length** (short quick-check to a two-sentence scenario).
- She sees the **last few exchanges** and what you literally just said, plus every opening already used.
- A **similarity check** regenerates a question that repeats an earlier idea or opening, then falls back to a varied question pool.
- Skip, rephrase, silence nudges, coding intro and goodbye lines are varied too, and the internal "Phase 4" style wording is gone.

## The 5 containers
| Container | Role |
|---|---|
| `ava-gateway` | nginx: one URL, http://localhost:8080 |
| `ava-body` | Ava's page and server: avatar session, voice, credits, documents |
| `ava-brain` | Mock-Live interview engine (FastAPI, Gemini, Whisper, Kokoro) |
| `ava-redis` | live interview state |
| `ava-chroma` | resume vector memory |

## Step by step
1. **Install Docker Desktop** (WSL 2 on Windows), start it, wait for *Engine running*. Give Docker 6 GB RAM or more; keep 12 GB disk free.
2. **Unzip** `ava-suite.zip` to a short path such as `C:\ava-suite`.
3. **Keys:** open `config\api-keys.env`. Your Gemini, Groq, HeyGen and MongoDB keys are already in it (one file for all keys). Rotate the keys from your earlier zips. Settings that are not secret are in `config\ava-settings.env` and `config\engine-settings.env`.
4. **Double-click `START-AVA.bat`.** First run 15 to 30 minutes (about 5 GB). It opens http://localhost:8080 when everything is healthy.
5. In **Chrome or Edge** allow microphone and camera. Click **🎯 Live Interview**, fill the form, choose your resume PDF, **Start interview**.
6. Answer by voice or typing. In the coding round the workspace opens beside Ava: write code, ▶ Run tests, ✔ Submit, 💡 Hint.
7. **STOP-AVA.bat** stops everything and keeps your data. `LOGS.bat` shows logs. `RESET-ALL-DATA.bat` wipes it.

## Redis and ChromaDB
`docker exec -it ava-redis redis-cli` then `KEYS *` · Chroma heartbeat http://localhost:18001/api/v2/heartbeat · `docker compose ps`

## Troubleshooting
| Problem | Fix |
|---|---|
| Port already allocated | `docker ps`, `docker stop <name>`, or change ports in `.env` (see `.env.example`) |
| No "Live Interview" button | `ava-body` not running with `LIVE_INTERVIEW=true`; check `docker compose ps` |
| "Could not start the interview" | `ava-brain` not healthy yet (first start 1 to 3 min) or `GEMINI_API_KEY` invalid: `LOGS.bat` |
| Ava's video is off | Voice mode takes over automatically; check `LIVEAVATAR_API_KEY` / credits in `config\api-keys.env` |
| She does not hear you | Chrome or Edge, allow the mic, or switch Voice to Whisper |
| Monaco editor does not load | You are offline: a plain code box is used instead |

Public link: set `ACCESS_PASSWORD` in `.env` first, then tunnel port 8080.
Folder map: `PROJECT-STRUCTURE.md`. More: `docs/HOW_IT_WORKS.md`, `docs/COMPONENTS.md`, `docs/CHANGES.md`.

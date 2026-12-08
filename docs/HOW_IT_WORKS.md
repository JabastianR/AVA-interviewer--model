# How it works

```
 Student's browser
   1. /            Mock-Live landing page            (static, nginx)
   2. /            Mock-Live details page            (same app): name, role, intro, resume, camera
          |  presses Start -> POST /api/interview/start  ->  the engine reads the resume and creates the session
          v  browser moves to  /interview/?session=<id>
   3. /interview/  Ava's room: she asks every question out loud, listens, shows the code workspace, camera, report
          |  WebSocket /ws/interview/<id>
          v
   gateway (nginx) --picks the engine from the session id--> brain1..4 (interview engine)
                                                              |-- Gemini (questions, scoring, report)
                                                              |-- Redis (live session state, shared by all engines)
                                                              '-- ChromaDB (resume search)
```

**Pages 1 and 2** are Mock-Live's own `StartOverlay` component, unchanged, built as a small separate app
(`frontend/classic-room/start.html`, `src/start-main.jsx`). It only does what the original did before the room opened: it sends the
form to the engine. Then it stores the session id and moves the browser to Ava.

**Page 3 (Ava)** shows a "Begin interview" screen (one click, which also lets the browser play her voice), connects the WebSocket
and runs the interview. Mock-Live's features are on her screen: session bar, brain panel, camera, Monaco code workspace with run /
submit / hint, anti-cheat alerts, skip/end and the scored report with PDF.

**One interview, many machines.** The last character of the session id decides which engine container serves the student, so the
same student always reaches the same engine. All session state is also kept in Redis (checkpoint every 20 s and at every phase
change), so a refresh, a dropped connection or a restarted engine resumes on the same question.

**The interview engine** is split in two folders that Docker merges: `backend/interview-engine` (API, WebSocket, Redis/Mongo, PDF reports)
and `ai` (agents, ChromaDB search, Gemini client). Question wording comes from `ai/agents/human_voice.py` (varied question
styles and reactions, no repeated openings).

**Safety nets** (see `docs/SCALING.md`): Gemini calls have timeouts, retries and a queue limit; if the AI is slow or down, Ava continues
with built-in questions. Resume reading runs in worker threads. Idle sessions are saved to Redis and released from memory.

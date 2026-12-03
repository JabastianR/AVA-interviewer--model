# How Ava and the Mock-Live brain work together

```
 You ──voice/typing──► Ava's page (ava-body) ── interview.js ──WebSocket──► gateway ──► BRAIN (ava-brain)
  ▲                         │ face, voice, captions, camera, code workspace            Gemini · Redis · ChromaDB
  └─────── Ava speaks ◄─────┘◄── question / code result / report ◄─────────────────────┘
```
1. **Start.** The form posts your resume to `/api/interview/start`. The brain parses it, builds the topic plan, stores resume chunks in ChromaDB and the session in Redis. The page opens `WS /ws/interview/{id}?tts=0` (`tts=0` = Ava speaks, the brain skips its own Kokoro audio) and sends `ready_signal`.
2. **Ears.** Whatever you say or type reaches `ask()` in `main.js`; while an interview runs it is forwarded as `{answer_text}` instead of going to the normal chat model. Extra speech while the brain is thinking is ignored.
3. **Mouth.** Each `question` message goes through Ava's normal speaking path, so lip-sync, captions, interrupt and voice-mode fallback all work.
4. **Coding.** Phase `CODING` opens the workspace (Monaco from jsDelivr, plain editor if offline). Run, Submit and Hint are `code_run`, `code_submission`, `request_hint`; results come back as `code_result`.
5. **Integrity.** Tab switch, blur during coding and large pastes send `proctor_event` (at most one per 15 s); the brain answers `proctor_warning` and the 🛡 counter updates.
6. **Report.** `completed` carries the report; Ava says the closing line, the report card appears, PDF at `/api/interview/{id}/download-pdf`.
7. **Resilience.** Three automatic reconnects; session state lives in Redis.

## The human-voice layer (brain/agents/human_voice.py)
Persona, rotating question moves, varied reactions and lengths, real conversation context, anti-repetition with regeneration and
a varied fallback pool. It is used by technical questions, HR questions, the greeting, the coding introduction, rephrase, skip
and silence lines and the goodbye.

## Bugs fixed in the brain while doing this
`graph.py` missing imports; internal `__CODING_PHASE__` marker could be spoken when a candidate said "I don't know" or stayed
silent on the last technical question; reactions referred to the previous answer because scoring runs in the background.

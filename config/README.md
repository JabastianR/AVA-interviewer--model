# config/ — every key and setting in one place

| File | What | Secret? |
|---|---|---|
| `api-keys.env` | Gemini, Groq, HeyGen LiveAvatar, MongoDB keys | **YES — never share or commit** |
| `api-keys.env.example` | the same file with empty values (safe template) | no |
| `ava-settings.env` | Ava: Groq model, avatar/voice ids, credit limits, speech model | no |
| `engine-settings.env` | interview engine: Gemini model, database name, offline-model flags | no |

Change a key: edit `api-keys.env`, then run `STOP-AVA.bat` and `START-AVA.bat` (Docker reads these files when containers start).
The site password (`ACCESS_PASSWORD`) and the ports are in the `.env` file next to `docker-compose.yml` (see `.env.example` there).

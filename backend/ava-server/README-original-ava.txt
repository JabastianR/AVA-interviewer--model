AVA - always-on human AI avatar
HeyGen LiveAvatar (face + voice) + OpenAI gpt-oss on Groq (brain)

RUN
1. Your keys are already in ".env" (Groq + LiveAvatar). Open it with Notepad to change anything.
2. Double-click start.bat -> http://localhost:8000. Ava connects by herself and says hello.
   If the browser blocks sound, click anywhere once.
3. Double-click stop.bat to shut the server down.

WHAT YOU CAN DO IN THE PAGE
- Role (top): General assistant, Interview coach, College helpdesk, Product guide. Add your own by
  copying a file in the "personas" folder (NAME:, GREETING:, SUGGEST: lines, then the instructions).
- Language (top): 19 languages. Ava listens, answers and greets in it.
- Starter questions: clickable chips under the chat.
- Captions (CC), Fit, Fullscreen and a Stop button sit on the video.
- Mic on/off. "Voice: Whisper" = more accurate speech recognition (good for Tamil/Hindi/accents).
  "Interrupt me" lets you talk over Ava (use headphones with the Browser voice option).
- Chat: scrollable. Download the conversation, clear it, thumbs up/down on answers
  (saved to feedback.jsonl).
- Knowledge: add .txt / .md files (or .pdf after:  pip install pypdf). Ava searches them before
  answering and shows the file name under the answer. Sample: knowledge/about-ava.md.
  Best when documents and questions are in the same language.
- Tools: Ava can check the weather, tell the time in any city and do arithmetic (free Open-Meteo, no key).
- Credit meter (top): minutes used today. DAILY_MINUTES in .env is a hard daily limit (default 60).
  Ava also rests after IDLE_MINUTES (default 15) and wakes on any click.

TEST MODE vs REAL MODE
LIVEAVATAR_SANDBOX=true  -> free, fixed test avatar, sessions end after ~1 minute (Ava reconnects).
LIVEAVATAR_SANDBOX=false -> a real, fixed FEMALE human avatar, continuous conversation, uses credits.
  Ava's avatar is chosen automatically the first time (a female HeyGen avatar) and remembered in avatar.json,
  so she always looks the same. There is no avatar picker in the page. The chat tells you her name once.
  To use a specific avatar instead, copy its ID from app.liveavatar.com into LIVEAVATAR_AVATAR_ID= in .env.
  To make the app choose again, delete avatar.json.

SHARING A LIVE LINK (optional, protect your credits)
- Quick: double-click start-public.bat, choose a password, and use a tunnel such as
  "cloudflared tunnel --url http://localhost:8000" (gives an https link; the microphone needs https).
  Anyone opening the link must enter the password. Your DAILY_MINUTES limit still applies.
- Hosting: the included Dockerfile runs on Render / Railway / Fly. Set the keys and ACCESS_PASSWORD as
  environment variables in the host's dashboard (do not upload .env). Free hosts forget usage.json and
  uploaded documents when they restart.

MODEL: GROQ_MODEL=openai/gpt-oss-120b in .env (openai/gpt-oss-20b is faster). STT_MODEL for Whisper.
SAFETY: .env holds secret keys. Do not share this zip or upload .env anywhere (.gitignore blocks it).
Needs Python 3 and Chrome or Edge. Rebuild after editing src/main.js:  npm install && npm run build

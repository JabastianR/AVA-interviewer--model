# Scaling to 12,000 students a week (up to 2 hours each)

## 1. What load that is
- 12,000 students × up to 2 hours = **24,000 student-hours a week**.
- If most use falls in the weekday daytime (about 40 busy hours), that is **~600 interviews running at the same time on average and
  ~1,000–1,500 at the peak**. A college that schedules a whole batch at 10:00 can put 500+ students in the same minute.
- The stack is built so that you add engine containers as the peak grows. One engine container comfortably carries **300–400
  simultaneous interviews**; `docker-compose.prod.yml` runs **four** (1,200–1,600).

## 2. What was tested (and what was not)
Tested on a small sandbox (1 CPU core, shared with the test program, nginx and Redis), with the real engine, real nginx, real Redis and a
**simulated Gemini** (0.8–2.5 s per answer, no credits spent). Reproduce with `tools/loadtest/`.

| Test | Result |
|---|---|
| 1 engine, 600 simultaneous interviews | 600 / 600 completed, **0 errors**, question delay 2.3 s median / 3.2 s p95 (that is the simulated AI time), 300 MB RAM |
| 1 engine, 800 interviews (earlier build) | 800 / 800 completed, 0 errors |
| 4 engines behind nginx, 240 interviews | 240 / 240 completed, 0 errors, load split evenly (about 25 % each) |
| 100 students upload a resume in the same 5 seconds | all started (10 s median wait, 18 s worst, in line) and the interviews already running were **not slowed down** |
| 30 % of Gemini calls fail with "429 quota" | 120 / 120 completed, 0 errors (retries + built-in fallback questions) |
| Gemini capacity far below demand | 100 / 100 completed, 0 errors, nobody waited more than a few seconds (fallback questions) |
| Browser reconnect in the middle of an interview, 20 times | 20 / 20 resumed on the exact same question |
| Finished session dropped from memory, report requested later | PDF still served (loaded back from Redis) |

**Not tested here (you must test with your real accounts before launch):** the real Gemini speed and quota, HeyGen avatars, real
resume embedding time on your CPU, real student networks and browsers, Docker itself, and HTTPS in front of the gateway.

## 3. Bugs found and fixed while preparing this
| Problem | Effect at scale | Fix |
|---|---|---|
| Gemini calls capped at **60 per minute and 15 at once per process** | the whole engine stalled at about 30 interviews | limits now come from your Gemini plan (`GEMINI_MAX_CONCURRENT`, `GEMINI_RPM`), own thread pool, timeouts, jittered retries |
| Resume reading and search indexing ran **on the main thread** | every running interview froze while someone uploaded a resume | they run in bounded worker threads (`RESUME_WORKERS`) |
| Finished sessions were **never removed** from memory, ChromaDB collections were never deleted | memory and Chroma grew forever | idle/finished sessions are saved to Redis and released; their Chroma collection is deleted |
| Answer scoring saved an **old copy** of the session after the next question | wrong or repeated question, lost progress (1 in 12 reconnects in testing) | per-session lock; results are added to the latest state; the last answer is now also in the report |
| Only phase changes were written to Redis | a restart lost progress | checkpoint every 20 s and on every phase change, so any engine can resume a session |
| `DAILY_MINUTES=60` is a **global** avatar cap, and per-address rate limits | everyone blocked after an hour; a college behind one address blocked | production sets the cap to 0 (off) and raises the limits |
| Gemini cache grew without limit | slow memory leak | small LRU cache |
| Fixed 60-minute limits | 2-hour sessions would be cut | `INTERVIEW_TOTAL_MINUTES` (default 60; set 120); nginx 3 h, Redis 8 h |

## 4. Capacity plan
| Resource | Guide for ~1,000–1,500 at peak |
|---|---|
| Server | one machine with 16 CPU cores and 32 GB RAM (4 engines × 2 CPU / 3 GB, Redis 4 GB, Chroma 3 GB, gateway + Ava 2 GB). For more, add engines (`brain5`...) **and** the matching line in `gateway/prod/00-brain-routing.conf`; a second machine needs shared Redis/Chroma (Kubernetes or Swarm; not included) |
| Gemini | measured ≈ **2 calls per question + ~7 for the report ≈ 30–35 calls per interview hour**. 1,000 simultaneous interviews ≈ **600 calls a minute**. Use a **paid** Gemini plan whose quota is well above that (the free tier allows only ~15 a minute). Cost: roughly 100k input tokens per interview hour (estimate), so about 2.5 billion tokens a week; at flash-lite-class prices that is on the order of a few hundred US dollars a week. **Check today's price.** |
| Avatar video (HeyGen) | **the expensive part.** 24,000 hours = 1.44 million minutes a week; at the `CREDITS_PER_MINUTE=2` in your settings that is **~2.9 million credits a week**, and HeyGen plans may also limit simultaneous sessions (check yours). So production runs **voice mode** (Ava's free built-in voice) unless you set `LIVEAVATAR_API_KEY_PROD` in `.env` for a limited group |
| Start-up bursts | each engine processes `RESUME_WORKERS` (3) resumes at once, about 1 s each (estimate). 500 students pressing Start in the same minute wait up to ~40 s across 4 engines. **Stagger batches by 10–15 minutes** or raise `RESUME_WORKERS` on bigger machines |
| Disk | Redis keeps sessions 8 h (reports 24 h); keep results long-term with the optional MongoDB (`MONGODB_URI`) |

## 5. Launch checklist
1. **HTTPS is mandatory.** Browsers only allow the microphone and camera on `https://` (or localhost). Put a TLS terminator in front
   of port 8080 (Cloudflare, a cloud load balancer, or Caddy/nginx with a certificate).
2. Rotate every API key from the old zips; keep them only in `config/api-keys.env`.
3. Set a Gemini plan with enough quota; test with 20 real interviews first.
4. Set `ACCESS_PASSWORD` in `.env` (one shared password for the whole site). For per-student login you need your college's login system; not included.
5. Decide video avatar vs voice (section 4). Production default is voice.
6. Run `docker compose -f docker-compose.prod.yml up -d --build --wait` and check `docker compose -f docker-compose.prod.yml ps` (all healthy).
7. Watch it: `docker stats`; per engine `docker exec ava-brain1 curl -s localhost:9001/api/metrics` shows sessions in memory,
   Gemini calls in flight, failures and queue timeouts (`gemini_queue_timeouts` above 0 means your Gemini quota or `GEMINI_MAX_CONCURRENT` is too low).
8. Test a reconnect (refresh the page mid-interview) and a full interview from a phone on mobile data.
9. Tell colleges to avoid starting thousands in the same minute.

## 6. Settings that matter (`config/engine-settings.env`, `.env`)
`INTERVIEW_TOTAL_MINUTES` (60, or 120) · `GEMINI_MAX_CONCURRENT` · `GEMINI_RPM` · `GEMINI_QUEUE_WAIT_SECONDS` · `RESUME_WORKERS` ·
`MAX_RESUME_MB` · `STATE_TTL_HOURS` · `STATE_IDLE_EVICT_MINUTES` · `PUBLIC_PORT` · `ACCESS_PASSWORD` · `LIVEAVATAR_API_KEY_PROD` · `AVATAR_DAILY_MINUTES`.

## 7. Load testing yourself
```
python tools/loadtest/fake_engine.py                       # real engine, fake AI, no credits (needs Redis on localhost)
python tools/loadtest/load_test.py --students 300 --ramp 30 --turns 5 --think 2.5
python tools/loadtest/load_test.py --url https://your-site --students 20 --turns 3     # against the real stack (spends credits)
```

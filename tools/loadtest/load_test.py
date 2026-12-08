"""
load_test.py — simulates many students taking an interview at the same time.

    python tools/loadtest/load_test.py --url http://127.0.0.1:9001 --students 300 --ramp 30 --turns 8 --think 3

Each student: starts a session, opens the WebSocket, answers `--turns` questions (waiting `--think` seconds like a person
speaking), then ends the interview and receives the report. Prints success rate and latency percentiles.
Needs:  pip install httpx websockets
"""
import argparse, asyncio, json, random, statistics, time
import httpx, websockets

ANS = ["I built a detector with FastAPI and batched the frames to cut latency.", "We cached the results in Redis and measured the hit rate.",
       "I would log the inputs and compare the confidence scores first.", "Honestly I would profile it before changing anything.",
       "We split the work into a pipeline with a queue between the stages."]


async def student(i, a, stats, client):
    t_start = time.time()
    try:
        data = {"username": f"Load{i}", "role": "Intern", "domain": random.choice(["CSE", "AI_ML", "IT"])}
        files = {"file": ("r.pdf", a.resume, "application/pdf")} if a.resume else None
        r = await client.post(a.url + "/api/interview/start", data=data, files=files, timeout=120)
        if r.status_code != 200:
            raise RuntimeError(f"start {r.status_code}")
        sid = r.json()["sessionId"]; stats["started"] += 1
        stats["start_lat"].append(time.time() - t_start)
        ws_url = a.url.replace("http", "ws") + f"/ws/interview/{sid}?tts=0"
        async with websockets.connect(ws_url, max_size=8_000_000, open_timeout=30) as ws:
            await ws.send(json.dumps({"type": "ready_signal"}))
            turns = 0
            while True:
                t0 = time.time()
                while True:
                    m = json.loads(await asyncio.wait_for(ws.recv(), timeout=90))
                    if m["type"] in ("question", "completed", "error"):
                        break
                if m["type"] == "error":
                    raise RuntimeError("engine error: " + str(m.get("message"))[:80])
                if m["type"] == "completed":
                    stats["completed"] += 1; return
                stats["turn_lat"].append(time.time() - t0)
                turns += 1
                if turns > a.turns:
                    await ws.send(json.dumps({"type": "end_requested"}))
                    continue
                await asyncio.sleep(a.think * random.uniform(0.6, 1.4))          # the student speaks
                if m["phase"] == "CODING" and m.get("question_type") == "coding_challenge":
                    await ws.send(json.dumps({"type": "code_submission", "code": "print(1)", "language": "python"}))
                else:
                    await ws.send(json.dumps({"answer_text": random.choice(ANS)}))
    except Exception as e:
        stats["errors"].append(f"{type(e).__name__}: {str(e)[:80]}")


async def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--url", default="http://127.0.0.1:9001"); ap.add_argument("--students", type=int, default=100)
    ap.add_argument("--ramp", type=float, default=20, help="seconds over which students arrive")
    ap.add_argument("--turns", type=int, default=6); ap.add_argument("--think", type=float, default=3.0)
    ap.add_argument("--resume", help="optional PDF every student uploads")
    a = ap.parse_args()
    a.resume = open(a.resume, "rb").read() if a.resume else None
    stats = {"started": 0, "completed": 0, "errors": [], "turn_lat": [], "start_lat": []}
    limits = httpx.Limits(max_connections=a.students + 10)
    async with httpx.AsyncClient(limits=limits) as client:
        t0 = time.time(); tasks = []
        for i in range(a.students):
            tasks.append(asyncio.create_task(student(i, a, stats, client)))
            await asyncio.sleep(a.ramp / max(1, a.students))
        await asyncio.gather(*tasks)
        try:
            m = (await client.get(a.url + "/api/metrics")).json()
        except Exception:
            m = {}
    el = time.time() - t0
    pct = lambda xs, p: (sorted(xs)[min(len(xs) - 1, int(len(xs) * p))] if xs else 0)
    print(f"\nstudents {a.students} | started {stats['started']} | completed {stats['completed']} | errors {len(stats['errors'])} | {el:.0f}s")
    print(f"question latency (s): median {statistics.median(stats['turn_lat']) if stats['turn_lat'] else 0:.2f}  p95 {pct(stats['turn_lat'], .95):.2f}  max {max(stats['turn_lat'] or [0]):.2f}")
    print(f"start latency   (s): median {statistics.median(stats['start_lat']) if stats['start_lat'] else 0:.2f}  p95 {pct(stats['start_lat'], .95):.2f}")
    print("engine metrics:", m)
    for e in sorted(set(stats["errors"]))[:6]:
        print("  error:", e, "x", stats["errors"].count(e))


asyncio.run(main())

# Load test tools
`fake_engine.py` runs the real interview engine with a simulated Gemini (set `FAKE_LLM_MIN`, `FAKE_LLM_MAX`, `FAKE_FAIL_RATE`).
`load_test.py` simulates many students (start, WebSocket interview, report) and prints success rate and delay percentiles.
Needs `pip install httpx websockets` plus the engine's packages and a Redis on localhost. See `docs/SCALING.md`.

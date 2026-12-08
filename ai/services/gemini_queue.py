import os
import asyncio
import functools
import random
from collections import OrderedDict
from concurrent.futures import ThreadPoolExecutor
import logging
import hashlib
import json
from typing import Optional, Dict, Any, Union
import google.generativeai as genai

logger = logging.getLogger(__name__)

class GeminiLane:
    INTERACTIVE = "interactive"  # Highest priority for InterviewerAgent / CodingAgent turns
    EVALUATION = "evaluation"    # Asynchronous per-turn EvaluatorAgent calls
    REPORT = "report"            # Deep batch synthesis by FeedbackAgent / ReportAgent

class GeminiRateLimiter:
    """
    Shared async rate limiter with decoupled priority lanes for Gemini API calls.
    Dedicated semaphores ensure background evaluations and heavy report generations
    never block low-latency interactive conversational turns.
    """
    _instance: Optional["GeminiRateLimiter"] = None

    def __init__(self):
        # ── Scale settings (all overridable in config/engine-settings.env) ──────────────────────────────────────────
        # The old defaults (15 calls at once, 60 per minute, per process) capped the WHOLE engine at about 30 live
        # interviews. Real limits now come from your Gemini plan, not from this code.
        max_concurrent = int(os.getenv("GEMINI_MAX_CONCURRENT", "300"))
        rpm = int(os.getenv("GEMINI_RPM", "0"))                  # 0 = no client-side limit, the API enforces its own
        self.lane_semaphores = {
            GeminiLane.INTERACTIVE: asyncio.Semaphore(max(4, int(max_concurrent * 0.6))),
            GeminiLane.EVALUATION: asyncio.Semaphore(max(2, int(max_concurrent * 0.3))),
            GeminiLane.REPORT: asyncio.Semaphore(max(2, int(max_concurrent * 0.15))),
        }
        self.global_semaphore = asyncio.Semaphore(max_concurrent)
        self.min_spacing = (60.0 / rpm) if rpm > 0 else 0.0
        self.last_call_time = 0.0
        self._lock = asyncio.Lock()
        # A student must never stare at a frozen screen: if a live question waits longer than this for a free slot,
        # the interview continues with a built-in question instead.
        self.interactive_wait = float(os.getenv("GEMINI_QUEUE_WAIT_SECONDS", "20"))
        self.background_wait = float(os.getenv("GEMINI_BACKGROUND_WAIT_SECONDS", "180"))
        self.call_timeout = float(os.getenv("GEMINI_CALL_TIMEOUT_SECONDS", "40"))
        # Blocking SDK calls run in their own big thread pool (the default asyncio pool has only ~5-8 threads)
        self._pool = ThreadPoolExecutor(max_workers=int(os.getenv("GEMINI_THREADS", str(max_concurrent + 8))),
                                        thread_name_prefix="gemini")
        # monitoring counters (see /api/metrics)
        self.in_flight = 0
        self.total_calls = 0
        self.total_failures = 0
        self.queue_timeouts = 0

        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.warning("GEMINI_API_KEY environment variable not set!")
        else:
            genai.configure(api_key=api_key)

        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
        self._cache: "OrderedDict[str, str]" = OrderedDict()          # small LRU: never grows without limit
        self._cache_max = int(os.getenv("GEMINI_CACHE_ENTRIES", "300"))

    @classmethod
    def get_instance(cls) -> "GeminiRateLimiter":
        if cls._instance is None:
            cls._instance = GeminiRateLimiter()
        return cls._instance

    def _hash_prompt(self, prompt: str) -> str:
        return hashlib.sha256(prompt.encode("utf-8")).hexdigest()

    async def generate_content(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        use_cache: bool = False,
        temperature: float = 0.7,
        max_retries: int = 4,
        max_tokens: int = 150,   # 150 is fast for 2-line question responses; pass higher for JSON
        lane: str = GeminiLane.INTERACTIVE,
    ) -> str:
        prompt_hash = self._hash_prompt(f"{system_instruction or ''}::{prompt}")
        if use_cache and prompt_hash in self._cache:
            self._cache.move_to_end(prompt_hash)
            return self._cache[prompt_hash]

        lane_sem = self.lane_semaphores.get(lane, self.lane_semaphores[GeminiLane.INTERACTIVE])
        wait = self.interactive_wait if lane == GeminiLane.INTERACTIVE else self.background_wait

        # 1) wait for a free slot, but not forever
        got_lane = got_global = False
        try:
            got_lane = await self._acquire(lane_sem, wait)
            if got_lane:
                got_global = await self._acquire(self.global_semaphore, wait)
            if not (got_lane and got_global):
                self.queue_timeouts += 1
                logger.warning(f"Gemini queue busy for {wait:.0f}s in lane '{lane}': using the built-in fallback for this turn")
                return ""

            if self.min_spacing:
                async with self._lock:
                    now = asyncio.get_event_loop().time()
                    gap = now - self.last_call_time
                    if gap < self.min_spacing:
                        await asyncio.sleep(self.min_spacing - gap)
                    self.last_call_time = asyncio.get_event_loop().time()

            model = genai.GenerativeModel(model_name=self.model_name, system_instruction=system_instruction)
            loop = asyncio.get_running_loop()
            backoff = 0.5
            self.in_flight += 1
            self.total_calls += 1
            try:
                for attempt in range(max_retries):
                    try:
                        call = functools.partial(model.generate_content, prompt,
                                                 generation_config={"temperature": temperature, "max_output_tokens": max_tokens})
                        response = await asyncio.wait_for(loop.run_in_executor(self._pool, call), timeout=self.call_timeout)
                        text = response.text if response and hasattr(response, "text") else ""
                        if use_cache and text:
                            self._cache[prompt_hash] = text
                            while len(self._cache) > self._cache_max:
                                self._cache.popitem(last=False)
                        return text
                    except Exception as e:
                        err_str = str(e).lower()
                        timed_out = isinstance(e, asyncio.TimeoutError)
                        transient = timed_out or any(x in err_str for x in ("429", "503", "500", "quota", "resource_exhausted", "unavailable", "deadline"))
                        if any(x in err_str for x in ("api key not valid", "api_key_invalid", "permission_denied", "403", "unauthenticated")):
                            logger.error("Gemini rejected the API key: check GEMINI_API_KEY in config/api-keys.env")
                            self.total_failures += 1
                            return ""                                  # retrying a bad key only wastes time
                        if transient:
                            logger.warning(f"Gemini {'timeout' if timed_out else 'rate limit / overload'} in lane '{lane}' (attempt {attempt+1}/{max_retries}): {str(e)[:120]}")
                        else:
                            logger.error(f"Gemini API error in lane '{lane}': {e}")
                        if attempt == max_retries - 1:
                            # never crash a live interview because of an AI error; callers use fallback questions
                            logger.error("Gemini unavailable after retries")
                            self.total_failures += 1
                            return ""
                        await asyncio.sleep(backoff * (0.5 + random.random()))      # jitter so a burst does not retry in lock-step
                        backoff *= 1.6
            finally:
                self.in_flight -= 1
        finally:
            if got_global:
                self.global_semaphore.release()
            if got_lane:
                lane_sem.release()
        return ""

    @staticmethod
    async def _acquire(sem: asyncio.Semaphore, timeout: float) -> bool:
        try:
            await asyncio.wait_for(sem.acquire(), timeout=timeout)
            return True
        except asyncio.TimeoutError:
            return False

    async def generate_json(
        self,
        prompt: str,
        system_instruction: Optional[str] = None,
        use_cache: bool = False,
        lane: str = GeminiLane.INTERACTIVE,
    ) -> Dict[str, Any]:
        """Generate content and parse JSON response reliably.
        Uses 1500 max_tokens — evaluator/feedback JSON objects need room.
        Includes JSON repair for truncated responses and a single retry.
        """
        json_prompt = (
            f"{prompt}\n\n"
            "IMPORTANT: Respond ONLY with a SINGLE valid, COMPACT JSON object on as few lines as possible. "
            "No markdown fences, no commentary, no trailing text."
        )

        for attempt in range(2):  # 1 try + 1 retry
            raw_response = await self.generate_content(
                prompt=json_prompt,
                system_instruction=system_instruction,
                use_cache=use_cache and attempt == 0,
                temperature=0.2,
                max_tokens=1500,
                lane=lane,
            )

            clean_text = self._extract_json_text(raw_response)

            try:
                return json.loads(clean_text)
            except json.JSONDecodeError:
                # Attempt JSON repair for truncated responses
                repaired = self._repair_truncated_json(clean_text)
                if repaired:
                    try:
                        return json.loads(repaired)
                    except json.JSONDecodeError:
                        pass

                if attempt == 0:
                    logger.warning(f"JSON parse failed (attempt 1), retrying with higher tokens. Raw: {clean_text[:150]}")
                else:
                    logger.error(f"Failed to parse JSON from Gemini after retry. Raw text: {clean_text[:200]}")

        return {}

    @staticmethod
    def _extract_json_text(raw: str) -> str:
        """Strip markdown fences, double-braces {{ }}, and isolate valid JSON object from raw model output."""
        text = raw.strip()
        # Remove ```json ... ``` wrapping
        if text.startswith("```"):
            lines = text.splitlines()
            if lines[0].startswith("```"):
                lines = lines[1:]
            if lines and lines[-1].strip() == "```":
                lines = lines[:-1]
            text = "\n".join(lines).strip()

        # Fix double-brace formatting if present
        if text.startswith("{{"):
            text = text[1:]
        if text.endswith("}}"):
            text = text[:-1]

        text = text.strip()

        # Isolate from first { to last }
        first_brace = text.find("{")
        last_brace = text.rfind("}")
        if first_brace != -1 and last_brace != -1 and last_brace >= first_brace:
            text = text[first_brace:last_brace + 1]

        return text

    @staticmethod
    def _repair_truncated_json(text: str) -> Optional[str]:
        """
        Attempt to repair JSON that was truncated mid-generation.
        Handles: unclosed strings, missing closing braces/brackets.
        """
        if not text or not text.strip().startswith("{"):
            return None

        repaired = text.rstrip()

        # Close any unclosed string (odd number of unescaped quotes)
        quote_count = 0
        i = 0
        while i < len(repaired):
            if repaired[i] == '"' and (i == 0 or repaired[i-1] != '\\'):
                quote_count += 1
            i += 1
        if quote_count % 2 == 1:
            repaired += '"'

        # Remove trailing comma
        repaired = repaired.rstrip().rstrip(",")

        # Close open brackets/braces
        open_braces = repaired.count("{") - repaired.count("}")
        open_brackets = repaired.count("[") - repaired.count("]")
        repaired += "]" * max(open_brackets, 0)
        repaired += "}" * max(open_braces, 0)

        return repaired


gemini_queue = GeminiRateLimiter.get_instance()


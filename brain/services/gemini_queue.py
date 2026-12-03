import os
import asyncio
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

    def __init__(self, max_concurrent: int = 15, requests_per_minute: int = 60):
        # Lane-specific semaphores
        self.lane_semaphores = {
            GeminiLane.INTERACTIVE: asyncio.Semaphore(10),
            GeminiLane.EVALUATION: asyncio.Semaphore(6),
            GeminiLane.REPORT: asyncio.Semaphore(4),
        }
        self.global_semaphore = asyncio.Semaphore(max_concurrent)
        self.rpm_delay = 60.0 / requests_per_minute
        self.last_call_time = 0.0
        self._lock = asyncio.Lock()
        
        api_key = os.getenv("GEMINI_API_KEY")
        if not api_key:
            logger.warning("GEMINI_API_KEY environment variable not set!")
        else:
            genai.configure(api_key=api_key)

        self.model_name = os.getenv("GEMINI_MODEL", "gemini-2.5-flash-lite")
        self._cache: Dict[str, str] = {}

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
            logger.info("Serving Gemini response from cache")
            return self._cache[prompt_hash]

        lane_sem = self.lane_semaphores.get(lane, self.lane_semaphores[GeminiLane.INTERACTIVE])

        async with lane_sem:
            async with self.global_semaphore:
                async with self._lock:
                    # Minimal spacing delay (0.015s) to prevent request bursts
                    now = asyncio.get_event_loop().time()
                    elapsed = now - self.last_call_time
                    min_delay = 0.015
                    if elapsed < min_delay:
                        await asyncio.sleep(min_delay - elapsed)
                    self.last_call_time = asyncio.get_event_loop().time()

                model = genai.GenerativeModel(
                    model_name=self.model_name,
                    system_instruction=system_instruction
                )

                backoff = 0.5
                for attempt in range(max_retries):
                    try:
                        response = await asyncio.to_thread(
                            model.generate_content,
                            prompt,
                            generation_config={
                                "temperature": temperature,
                                "max_output_tokens": max_tokens,
                            }
                        )
                        text = response.text if response and hasattr(response, "text") else ""
                        if use_cache and text:
                            self._cache[prompt_hash] = text
                        return text
                    except Exception as e:
                        err_str = str(e).lower()
                        if "429" in err_str or "503" in err_str or "quota" in err_str or "resource_exhausted" in err_str:
                            logger.warning(f"Gemini API rate limit hit in lane '{lane}' (Attempt {attempt+1}/{max_retries}): {e}. Retrying in {backoff:.2f}s...")
                            await asyncio.sleep(backoff)
                            backoff *= 1.5
                        else:
                            logger.error(f"Gemini API error in lane '{lane}': {e}")
                            if attempt == max_retries - 1:
                                raise e
                            await asyncio.sleep(backoff)

        return ""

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


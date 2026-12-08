import time
import logging
from typing import Dict, Any, List, Optional
from models.interview_state import InterviewSessionState, TopicUnit

logger = logging.getLogger(__name__)

# Total interview budget: 60 minutes (1-hour live interview)
import os
TOTAL_INTERVIEW_SECONDS = int(os.getenv("INTERVIEW_TOTAL_MINUTES", "60")) * 60   # one setting shared with graph.py

# Phase duration budgets (seconds)
_SCALE = TOTAL_INTERVIEW_SECONDS / 3600.0          # 1.0 for a 60-minute interview, 2.0 for a 2-hour one
PHASE_BUDGETS: Dict[str, float] = {
    "INTRO":     3  * 60 * _SCALE,   # 3 min  (at 60 minutes total)
    "TECHNICAL": 30 * 60 * _SCALE,   # 30 min (slots 1–8)
    "CODING":    15 * 60 * _SCALE,   # 15 min (slot 9)
    "HR":        9  * 60 * _SCALE,   # 9 min  (slots 10–12)
    "WRAP_UP":   3  * 60 * _SCALE,   # 3 min
}

PHASE_WEIGHTS: Dict[str, float] = {
    "INTRO":     0.05,
    "TECHNICAL": 0.50,
    "CODING":    0.25,
    "HR":        0.15,
    "WRAP_UP":   0.05,
}

# Time-alert thresholds
YELLOW_THRESHOLD_SECONDS = 5 * 60   # 5 minutes remaining → [TIME: YELLOW]
RED_THRESHOLD_SECONDS    = 2 * 60   # 2 minutes remaining → [TIME: RED]

MIN_SECONDS_PER_TOPIC    = 120.0
COMFORTABLE_SECONDS_PER_TOPIC = 270.0   # ~4.5 min per topic

class PacingEngine:
    """
    Dynamic Rolling Time Budget & Pre-Question Pacing Engine.
    Manages 60-minute 1-hour live interview across 4 phases.
    """

    @staticmethod
    def time_elapsed_seconds(state: InterviewSessionState) -> float:
        """Total seconds since interview started."""
        if not state.started_at:
            return 0.0
        return max(0.0, time.time() - state.started_at)

    @staticmethod
    def time_elapsed_minutes(state: InterviewSessionState) -> float:
        """Total minutes since interview started (for prompt injection)."""
        return round(PacingEngine.time_elapsed_seconds(state) / 60.0, 1)

    @staticmethod
    def phase_budget_seconds(state: InterviewSessionState) -> float:
        """
        Dynamically calculates current phase budget from total remaining time
        and remaining phase weights. Time saved in earlier phases flows into later phases.
        """
        now = time.time()
        started_at = state.started_at or now
        elapsed_total = now - started_at
        remaining_total = max(30.0, TOTAL_INTERVIEW_SECONDS - elapsed_total)

        remaining_weight = sum(
            weight for phase_name, weight in PHASE_WEIGHTS.items()
            if not state.is_phase_done(phase_name)
        )

        if remaining_weight <= 0:
            return 60.0

        current_weight = PHASE_WEIGHTS.get(state.phase, 0.10)
        allocated = remaining_total * (current_weight / remaining_weight)
        return max(45.0, allocated)

    @staticmethod
    def phase_time_remaining(state: InterviewSessionState) -> float:
        """Seconds remaining in the current phase budget."""
        now = time.time()
        phase_start = state.phase_started_at or now
        phase_elapsed = now - phase_start
        budget = PacingEngine.phase_budget_seconds(state)
        return budget - phase_elapsed

    @staticmethod
    def phase_remaining_minutes(state: InterviewSessionState) -> float:
        """Phase time remaining in minutes (for prompt injection)."""
        return round(max(0.0, PacingEngine.phase_time_remaining(state)) / 60.0, 1)

    @staticmethod
    def get_time_tag(state: InterviewSessionState) -> str:
        """
        Returns the time-alert tag to inject into agent prompts.
        [TIME: OK]     → Continue normally.
        [TIME: YELLOW] → Finish current question, don't start new one.
        [TIME: RED]    → Stop immediately.
        """
        remaining = PacingEngine.phase_time_remaining(state)
        if remaining <= RED_THRESHOLD_SECONDS:
            return "[TIME: RED]"
        elif remaining <= YELLOW_THRESHOLD_SECONDS:
            return "[TIME: YELLOW]"
        return "[TIME: OK]"

    @staticmethod
    def evaluate_pacing(state: InterviewSessionState) -> str:
        """
        Evaluates pacing before generating every question.
        Returns: "normal" | "trim" | "expand" | "advance_phase"
        """
        if state.phase in ["INIT", "WRAP_UP", "COMPLETED"]:
            return "normal"

        rem_time = PacingEngine.phase_time_remaining(state)

        # Phase time exhausted → force phase advancement
        if rem_time <= 0:
            logger.info(f"Phase '{state.phase}' budget exhausted ({rem_time:.1f}s remaining). Triggering advance_phase.")
            return "advance_phase"

        # TECHNICAL phase pacing: compare remaining time vs pending questions
        if state.phase == "TECHNICAL":
            completed_tech = state.question_count
            remaining_slots = max(1, state.max_technical_questions - completed_tech)
            per_slot_sec = rem_time / remaining_slots

            if per_slot_sec < MIN_SECONDS_PER_TOPIC:
                return "trim"
            elif per_slot_sec > COMFORTABLE_SECONDS_PER_TOPIC:
                return "expand"
            return "normal"

        # CODING phase pacing
        elif state.phase == "CODING":
            if rem_time < 120.0:  # < 2 min remaining for coding
                return "trim"
            return "normal"

        # HR phase pacing
        elif state.phase == "HR":
            rem_hr_questions = max(1, state.max_hr_questions - state.current_hr_index)
            per_hr_sec = rem_time / rem_hr_questions
            if per_hr_sec < 60.0:
                return "trim"
            elif per_hr_sec > 200.0:
                return "expand"
            return "normal"

        return "normal"

    @staticmethod
    def apply_degradation_ladder(state: InterviewSessionState, pacing_mode: str) -> InterviewSessionState:
        """
        Executes the degradation ladder when pacing mode is "trim":
          Stage 1: Omit conversational flourishes (direct 1-sentence questions)
          Stage 2: Skip optional slot 8 bonus question
          Stage 3: Skip lowest-priority pending topics
          Stage 4: Cap HR to 2 questions if severely behind
          Stage 5: Force advance_phase if budget is zero
        """
        state.pacing_mode = pacing_mode

        if pacing_mode == "trim":
            state.skip_flourish = True

            # Stage 3: Skip optional slot 8 bonus question if behind
            if state.phase == "TECHNICAL" and state.slot_index == 8:
                rem = PacingEngine.phase_time_remaining(state)
                if rem < YELLOW_THRESHOLD_SECONDS:
                    logger.info("Pacing Engine: Skipping optional slot 8 bonus (< 5 min remaining in Technical phase).")
                    state.question_count = state.max_technical_questions  # triggers coding transition

            # Stage 4: Cap HR to 2 questions under severe time pressure
            if state.phase == "HR" and state.max_hr_questions > 2:
                rem = PacingEngine.phase_time_remaining(state)
                if rem < 3 * 60:  # < 3 min remaining in HR
                    state.max_hr_questions = 2
                    logger.info("Pacing Engine: Capped HR to 2 questions under time pressure.")

        elif pacing_mode == "expand":
            state.skip_flourish = False

        else:
            state.skip_flourish = False

        return state

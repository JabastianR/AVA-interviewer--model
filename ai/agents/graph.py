import os
import time
import asyncio
import logging
from typing import Dict, Any, Tuple, Optional, List
from models.interview_state import (
    InterviewSessionState,
    TopicUnit,
    CandidateProfile,
    AnswerEvaluation,
    ProjectItem,          # FIX: was used in initialize_session() but never imported
)
from services.gemini_queue import gemini_queue, GeminiLane   # FIX: used for the 'repeat / rephrase' path but never imported
from agents import human_voice as hv
from agents.resume_intake import ResumeIntakeAgent
from agents.interviewer_agent import InterviewerAgent
from agents.coding_agent import CodingAgent
from agents.evaluator_agent import EvaluatorAgent
from agents.feedback_agent import FeedbackAgent
from agents.pacing_engine import PacingEngine
from agents.intent_classifier import IntentClassifier
from db.redis_client import RedisClient

logger = logging.getLogger(__name__)

# ── End-condition limits ─────────────────────────────────────────────────────
MAX_DURATION_SECONDS    = (int(os.getenv("INTERVIEW_TOTAL_MINUTES", "60")) + 2) * 60   # hard cap = planned length + 2 min buffer
IDLE_LIMIT_SECONDS      = 180       # 3-minute silence timeout
RECONNECT_GRACE_SECONDS = 45        # 45-second disconnect grace period
MAX_CONSECUTIVE_ERRORS  = 3

_in_memory_state_store: Dict[str, Dict[str, Any]] = {}
_redis_synced_sessions: set = set()


# ── Scale: the in-memory copy is a cache in front of Redis. It must not grow forever (12,000 students a week).
#   * Redis is checkpointed at most every CHECKPOINT_SECONDS per session (and always on phase changes / completion),
#     so a crashed or restarted replica loses at most that much progress and any replica can resume a session.
#   * Sessions that are idle (disconnected / finished) are flushed to Redis and dropped from memory by sweep_sessions().
CHECKPOINT_SECONDS = int(os.getenv("STATE_CHECKPOINT_SECONDS", "20"))
ACTIVE_STATE_TTL = int(os.getenv("STATE_TTL_HOURS", "8")) * 3600            # must exceed the longest interview
FINISHED_STATE_TTL = int(os.getenv("FINISHED_STATE_TTL_HOURS", "24")) * 3600   # keep the report available for a day
IDLE_EVICT_SECONDS = int(os.getenv("STATE_IDLE_EVICT_MINUTES", "20")) * 60
MAX_CACHED_SESSIONS = int(os.getenv("MAX_CACHED_SESSIONS", "3000"))
_state_touched: Dict[str, float] = {}
_last_redis_write: Dict[str, float] = {}


# One lock per live session. A turn (load state -> think -> save state) and the background answer-scoring both change the
# same session. Without a lock, the scoring task could save an OLD copy of the session after the turn saved the NEW one,
# silently rolling the interview back (wrong or repeated question, lost progress).
_session_locks: Dict[str, asyncio.Lock] = {}


def session_lock(session_id: str) -> asyncio.Lock:
    lock = _session_locks.get(session_id)
    if lock is None:
        lock = _session_locks[session_id] = asyncio.Lock()
    return lock


class _EvalJob:
    """One background answer-scoring job. `fut` completes when the slow AI part is done; `applied` guards against
    applying the same result twice (the final report may apply it early so the LAST answer is included in the report)."""
    __slots__ = ("fut", "applied", "result", "slot", "phase", "question")

    def __init__(self, slot: int, phase: str, question: str):
        self.fut = asyncio.get_running_loop().create_future()
        self.applied = False
        self.result = None
        self.slot, self.phase, self.question = slot, phase, question


_eval_jobs: Dict[str, List["_EvalJob"]] = {}


def _apply_eval(state: "InterviewSessionState", job: "_EvalJob") -> None:
    """Add one finished scoring result to a session state (pure, no awaits)."""
    r = job.result
    if not r:
        return
    eval_obj = r["eval_obj"]
    state.scores[job.slot] = eval_obj
    if eval_obj not in state.evaluations:
        state.evaluations.append(eval_obj)
    for n in r["d_mastered"]:
        if n not in state.graph_nodes_mastered:
            state.graph_nodes_mastered.append(n)
    for n in r["d_struggled"]:
        if n not in state.graph_nodes_struggled:
            state.graph_nodes_struggled.append(n)
    if r["d_topic"] > 0:
        state.current_topic_index += r["d_topic"]
    if job.phase == "TECHNICAL":
        state.tech_slot_scores.append({
            "slot": job.slot, "question_asked": job.question[:120], "slot_score": eval_obj.quality_score,
            "follow_up_triggered": eval_obj.needs_followup, "notes_for_report": eval_obj.feedback[:100],
        })
        if state.tech_slot_scores:
            state.cumulative_tech_score = round(sum(x["slot_score"] for x in state.tech_slot_scores) / len(state.tech_slot_scores), 1)
    elif job.phase == "HR":
        state.hr_slot_scores.append({
            "slot": job.slot, "question_asked": job.question[:120], "question_score": eval_obj.quality_score,
            "notes_for_report": eval_obj.feedback[:100],
        })
    job.applied = True


async def drain_pending_evals(session_id: Optional[str], state: "InterviewSessionState", timeout: float = 20.0) -> None:
    """Called before the final report: wait (briefly) for answers still being scored and add them to `state`,
    so the report includes the candidate's LAST answer too."""
    jobs = [j for j in _eval_jobs.get(session_id or "", []) if not j.applied]
    if not jobs:
        return
    try:
        await asyncio.wait_for(asyncio.gather(*[j.fut for j in jobs], return_exceptions=True), timeout=timeout)
    except asyncio.TimeoutError:
        pass
    for j in jobs:
        if j.result and not j.applied:
            _apply_eval(state, j)


def forget_session(session_id: str) -> None:
    _eval_jobs.pop(session_id, None)
    lock = _session_locks.get(session_id)
    if lock is not None and not lock.locked():
        _session_locks.pop(session_id, None)
    _in_memory_state_store.pop(session_id, None)
    _redis_synced_sessions.discard(session_id)
    _state_touched.pop(session_id, None)
    _last_redis_write.pop(session_id, None)


async def save_session_state(session_id: str, state: InterviewSessionState, force_redis: bool = False) -> bool:
    state_dict = state.dict()
    _in_memory_state_store[session_id] = state_dict
    now = time.time()
    _state_touched[session_id] = now
    finished = state_dict.get("phase") in ("COMPLETED", "EVALUATION")
    due = (now - _last_redis_write.get(session_id, 0.0)) >= CHECKPOINT_SECONDS
    # Write to Redis on phase transitions, completions, first sync, and at most every CHECKPOINT_SECONDS otherwise
    if force_redis or session_id not in _redis_synced_sessions or due:
        _redis_synced_sessions.add(session_id)
        _last_redis_write[session_id] = now
        key = f"session_state:{session_id}"
        return await RedisClient.set_json(key, state_dict, ttl=FINISHED_STATE_TTL if finished else ACTIVE_STATE_TTL)
    return True


async def flush_session_state(session_id: str) -> bool:
    """Explicitly flush in-memory state to Redis (e.g. on disconnect or teardown)."""
    state_dict = _in_memory_state_store.get(session_id)
    if state_dict:
        key = f"session_state:{session_id}"
        finished = state_dict.get("phase") in ("COMPLETED", "EVALUATION")
        _last_redis_write[session_id] = time.time()
        return await RedisClient.set_json(key, state_dict, ttl=FINISHED_STATE_TTL if finished else ACTIVE_STATE_TTL)
    return False


async def load_session_state(session_id: str) -> Optional[InterviewSessionState]:
    state_dict = _in_memory_state_store.get(session_id)
    if not state_dict:
        key = f"session_state:{session_id}"
        state_dict = await RedisClient.get_json(key)
        if state_dict:
            _in_memory_state_store[session_id] = state_dict
            _state_touched[session_id] = time.time()
    if state_dict:
        return InterviewSessionState(**state_dict)
    return None


async def sweep_sessions() -> int:
    """Drop idle sessions from memory (after saving them to Redis) and delete their ChromaDB collection.
    Called every few minutes by the engine. Returns how many sessions were released."""
    now = time.time()
    released = 0
    redis_ok = RedisClient.client is not None
    for sid, touched in list(_state_touched.items()):
        d = _in_memory_state_store.get(sid) or {}
        finished = d.get("phase") in ("COMPLETED", "EVALUATION")
        idle_limit = IDLE_EVICT_SECONDS if not finished else min(IDLE_EVICT_SECONDS, 600)
        if now - touched < idle_limit:
            continue
        if redis_ok:
            await flush_session_state(sid)
            # The flush above awaits Redis. If the student answered in the meantime, the state is newer than what was just
            # flushed, so it must stay in memory: only forget the session when nothing was saved during the flush.
            if _state_touched.get(sid) == touched:
                forget_session(sid)
                released += 1
            else:
                continue
        # no Redis: keep the state (it is the only copy), memory is bounded by MAX_CACHED_SESSIONS below
        if finished or redis_ok:
            try:
                from rag.chroma_service import ChromaService
                await asyncio.to_thread(ChromaService.get_instance().delete_session_collection, sid)
            except Exception:
                pass
    if len(_in_memory_state_store) > MAX_CACHED_SESSIONS:       # last-resort bound
        for sid, touched_at in sorted(_state_touched.items(), key=lambda kv: kv[1])[: len(_in_memory_state_store) - MAX_CACHED_SESSIONS]:
            if redis_ok:
                await flush_session_state(sid)
                if _state_touched.get(sid) != touched_at:
                    continue
            forget_session(sid)
            released += 1
    return released


def check_end_conditions(state: InterviewSessionState) -> Optional[str]:
    """
    Gating pre-check evaluated before every turn.
    Returns "WRAP_UP" if an end condition is met, else None.
    """
    now = time.time()
    if state.end_requested:
        state.end_reason = state.end_reason or "user_requested"
        return "WRAP_UP"
    if state.started_at and (now - state.started_at > MAX_DURATION_SECONDS):
        state.end_reason = "time_limit"
        return "WRAP_UP"
    if state.idle_seconds > IDLE_LIMIT_SECONDS:
        state.end_reason = "idle_timeout"
        return "WRAP_UP"
    if state.disconnected_at and (now - state.disconnected_at > RECONNECT_GRACE_SECONDS):
        state.end_reason = "disconnect_timeout"
        return "WRAP_UP"
    if state.repeated_errors >= MAX_CONSECUTIVE_ERRORS:
        state.end_reason = "error"
        return "WRAP_UP"
    return None



async def _resolve_coding_marker(state, next_q, q_type):
    """The question generator returns the internal marker "__CODING_PHASE__" when the technical budget is used up.
    FIX: some paths (skip / "I don't know" / silence) sent that marker to the client as if it were a question.
    This turns it into the real next step: the coding challenge, or the HR round for non-coding branches."""
    if next_q != "__CODING_PHASE__":
        return next_q, q_type, state
    state.slot_index = max(state.slot_index, 9)
    state.phase_started_at = time.time()
    await InterviewerAgent.generate_tech_summary(state)
    if state.coding_enabled:
        state.phase = "CODING"
        return await CodingAgent.generate_coding_challenge(state)
    state.phase = "HR"
    state.slot_index = 10
    return await InterviewerAgent._generate_hr_question(state, "")


class InterviewGraphOrchestrator:
    """
    LangGraph StateGraph Manager for the 1-Hour Live Mock Interview System.

    Phase flow:
        INIT → INTRO → TECHNICAL (8 slots) → CODING (slot 9) → HR (slots 10-12) → WRAP_UP → COMPLETED

    Agent mapping:
        Agent 1 (TechnicalAgent) — slots 1-8   — InterviewerAgent.generate_next_question()
        Agent 2 (CodingAgent)    — slot 9       — CodingAgent.generate_coding_challenge()
        Agent 3 (HRAgent)        — slots 10-12  — InterviewerAgent._generate_hr_question()
        Agent 4 (ReportAgent)    — post-slot 12 — FeedbackAgent.generate_report()
    """

    @staticmethod
    async def initialize_session(
        session_id: str,
        resume_pdf_bytes: Optional[bytes] = None,
        self_intro_text: str = "",
        role: str = "Software Engineer",
        username: str = "Candidate",
        domain: str = "CSE",
        department: Optional[str] = None,
        userId: Optional[str] = None,
        mockTestId: Optional[str] = None,
        maxViolationsAllowed: int = 3,
        violationsDone: int = 0,
    ) -> InterviewSessionState:
        from agents.department_profiles import (
            detect_department,
            get_department_profile,
            should_run_coding_round,
            get_coding_language_and_difficulty,
            DEPT_QUESTION_SEEDS,
            DEPARTMENT_PROFILES,
            DEPARTMENT_ALIASES,
            synthesize_dynamic_department
        )

        # 1. Process Resume immediately (blocking for high accuracy)
        profile = CandidateProfile()
        coverage_queue = []
        resume_text_for_dept = ""
        if resume_pdf_bytes:
            try:
                profile, coverage_queue = await ResumeIntakeAgent.process_resume(
                    session_id, resume_pdf_bytes, role=role
                )
                logger.info(f"✅ Resume processed successfully: {len(profile.skills)} skills, {len(profile.projects)} projects found.")
                # Compile quick text summary for department matcher
                resume_text_for_dept = f"{' '.join(profile.skills)} {' '.join(p.name for p in profile.projects)} {' '.join(p.description or '' for p in profile.projects)}"
            except Exception as e:
                logger.error(f"❌ Error during resume intake: {e}")

        # 2. Detect & normalize engineering department (or dynamically synthesize in RAM for any custom dept/role)
        raw_dept_input = department or domain or role
        detected_dept = detect_department(raw_dept_input, role=role, resume_text=resume_text_for_dept)
        if raw_dept_input and (raw_dept_input.lower() not in DEPARTMENT_ALIASES and raw_dept_input.upper() not in DEPARTMENT_PROFILES):
            logger.info(f"✨ Custom department/role detected ('{raw_dept_input}'). Synthesizing dynamic curriculum...")
            dept_profile = await synthesize_dynamic_department(raw_dept_input, role=role, resume_text=resume_text_for_dept)
            detected_dept = dept_profile.get("key", detected_dept)
        else:
            dept_profile = get_department_profile(detected_dept)

        coding_enabled = should_run_coding_round(detected_dept)
        coding_lang, coding_diff = get_coding_language_and_difficulty(detected_dept)

        # 3. If no projects/skills extracted, provide branch-specific fresher defaults
        if not profile.skills and not profile.projects:
            profile.skills = list(dept_profile.get("core_topics", ["Core Engineering Concepts"]))[:5]
            seeds = DEPT_QUESTION_SEEDS.get(detected_dept, DEPT_QUESTION_SEEDS["CSE"])
            warm_ups = seeds.get("warm_up", [])
            profile.projects = [
                ProjectItem(
                    name=f"Final Year Engineering Project ({dept_profile.get('label', detected_dept)})",
                    stack=profile.skills[:3],
                    description=warm_ups[0] if warm_ups else "Comprehensive capstone engineering build."
                )
            ]

        state = InterviewSessionState(
            session_id=session_id,
            username=username,
            role=role,
            domain=detected_dept,
            department=detected_dept,
            dept_profile=dept_profile,
            coding_enabled=coding_enabled,
            coding_language=coding_lang,
            fresher_mode=True,
            userId=userId,
            mockTestId=mockTestId,
            maxViolationsAllowed=maxViolationsAllowed,
            violationsDone=violationsDone,
            phase="INIT",
            ready_signal_received=False,
            intro_completed=False,
            self_intro_text=self_intro_text,
            profile=profile,
            coverage_queue=coverage_queue,
            chat_history=[],
        )

        await save_session_state(session_id, state)
        return state

    @staticmethod
    async def set_ready_signal(session_id: str) -> InterviewSessionState:
        """Called when candidate sends ready signal over WebSocket / DataChannel."""
        state = await load_session_state(session_id)
        if state:
            state.ready_signal_received = True
            if state.phase == "INIT":
                state.started_at = time.time()
                state.phase_started_at = time.time()
                state.phase = "INTRO"
            await save_session_state(session_id, state)
        return state

    @staticmethod
    async def _run_async_evaluation(
        session_id: str,
        question: str,
        answer: str,
        topic_unit: Optional[TopicUnit],
        slot_index: int,
        phase: str,
        job: "_EvalJob",
    ):
        """Scores one answer in the background without blocking the conversation.
        Stage 1 (slow, no lock): ask the AI on a private snapshot.  Stage 2 (instant, under the session lock): add the
        result to the LATEST state. This never overwrites progress the interview made while the AI was thinking."""
        try:
            snap = await load_session_state(session_id)
            if not snap:
                return
            before = (len(snap.graph_nodes_mastered), len(snap.graph_nodes_struggled), snap.current_topic_index)
            eval_obj, snap = await EvaluatorAgent.evaluate_answer(
                state=snap, question=question, answer=answer, topic_unit=topic_unit,
            )
            job.result = {
                "eval_obj": eval_obj,
                "d_mastered": list(snap.graph_nodes_mastered[before[0]:]),
                "d_struggled": list(snap.graph_nodes_struggled[before[1]:]),
                "d_topic": snap.current_topic_index - before[2],
            }
        except Exception as eval_err:
            logger.warning(f"Background evaluation error on slot {slot_index}: {eval_err}")
        finally:
            if not job.fut.done():
                job.fut.set_result(True)                 # lets a waiting final report continue even if scoring failed
        if not job.result:
            return
        try:
            async with session_lock(session_id):
                if not job.applied:
                    curr_state = await load_session_state(session_id)
                    if curr_state:
                        _apply_eval(curr_state, job)
                        await save_session_state(session_id, curr_state, force_redis=True)
                        logger.info(f"⚡ [Async Evaluator]: Background scoring completed for slot {slot_index} (Quality: {job.result['eval_obj'].quality_score}/10)")
        finally:
            jobs = _eval_jobs.get(session_id)
            if jobs and job in jobs and job.applied:
                jobs.remove(job)

    @staticmethod
    async def step_turn(session_id: str, *args, **kwargs):
        """One candidate turn, executed while holding the session's lock (see session_lock)."""
        async with session_lock(session_id):
            return await InterviewGraphOrchestrator._step_turn_locked(session_id, *args, **kwargs)

    @staticmethod
    async def _step_turn_locked(
        session_id: str,
        candidate_answer: str = "",
        code_submission: Optional[Dict[str, Any]] = None,
        is_ready_signal: bool = False,
        is_end_request: bool = False,
        transcript_status: str = "ok",
        is_hint_request: bool = False,
    ) -> Tuple[str, str, InterviewSessionState, Optional[Dict[str, Any]], Optional[Dict[str, Any]]]:

        state = await load_session_state(session_id)
        if not state:
            raise ValueError(f"Session {session_id} not found.")

        initial_phase = state.phase
        state.last_transcript_status = transcript_status

        # ── 1. Update signal flags ────────────────────────────────────────────
        if is_ready_signal:
            state.ready_signal_received = True
            if state.phase == "INIT":
                state.started_at = time.time()
                state.phase_started_at = time.time()
                state.phase = "INTRO"

        if is_end_request:
            state.end_requested = True
            state.end_reason = "user_requested"

        if not state.phase_started_at:
            state.phase_started_at = time.time()

        # ── 2. Handle Silence Escalation Ladder ────────────────────────────────
        is_silent = (transcript_status == "silent") or (not is_ready_signal and not is_end_request and not code_submission and not candidate_answer.strip())
        if is_silent and state.phase in ["INTRO", "TECHNICAL", "HR"] and state.current_question:
            state.consecutive_silence_count += 1
            silence_level = state.consecutive_silence_count
            logger.info(f"Candidate silence detected (Strike {silence_level}/3) in phase {state.phase}.")

            # INTRO phase silence handling
            if state.phase == "INTRO":
                if silence_level == 1:
                    nudge_text = f"Take your time, {state.username} — tell me a bit about your background and what you enjoy working on."
                    await save_session_state(session_id, state)
                    return nudge_text, "silence_nudge", state, None, None
                else:
                    # Strike 2+: Transition directly into TECHNICAL
                    state.consecutive_silence_count = 0
                    state.intro_completed = True
                    state.phase = "TECHNICAL"
                    state.slot_index = 1
                    logger.info("Intro completed via silence timeout. Transitioning to TECHNICAL phase (slot 1).")
                    next_q, q_type, state = await InterviewerAgent.generate_next_question(state)
                    transition_prefix = hv.pick(["Alright, let's get into it. ", "Okay, no problem. ", "Sure thing. ", ""])
                    final_q = transition_prefix + next_q if next_q and not next_q.startswith("__") else next_q
                    await save_session_state(session_id, state)
                    return final_q, q_type, state, None, None

            # Tier 1: Short pause — candidate may be thinking
            if silence_level == 1:
                nudge_text = hv.pick(hv.SILENCE_NUDGE)
                await save_session_state(session_id, state)
                return nudge_text, "silence_nudge", state, None, None

            # Tier 2: Longer pause — offer rephrase / alternative angle
            elif silence_level == 2:
                nudge_text = hv.pick(hv.SILENCE_REPHRASE)
                await save_session_state(session_id, state)
                return nudge_text, "silence_nudge", state, None, None

            # Tier 3: Confirmed silence — skip question, stay in same phase
            else:
                state.consecutive_silence_count = 0
                state.skipped_topics_count += 1
                logger.info(f"Slot {state.slot_index} marked skipped due to silence (3-tier limit reached). Advancing to next question in {state.phase}.")

                # Record 0-score evaluation
                silent_eval = AnswerEvaluation(
                    question=state.current_question,
                    answer="[Candidate was silent / question skipped]",
                    topic_id=state.current_slot_topic.id if state.current_slot_topic else f"slot_{state.slot_index}",
                    topic_title=state.current_slot_topic.title if state.current_slot_topic else "Technical Topic",
                    relevance_score=0.0,
                    depth_score=0.0,
                    quality_score=0.0,
                    feedback="Candidate was silent / question skipped.",
                    needs_followup=False,
                )
                state.scores[state.slot_index] = silent_eval
                state.evaluations.append(silent_eval)

                if state.current_slot_topic:
                    state.current_slot_topic.status = "covered"

                next_slot = state.slot_index + 1
                next_phase = InterviewSessionState.get_phase_for_slot(next_slot)
                if next_phase == state.phase:
                    state.slot_index = next_slot
                state.question_count += 1

                # Generate the next question in the current phase
                if state.phase == "TECHNICAL":
                    next_q, q_type, state = await InterviewerAgent.generate_next_question(state)
                    next_q, q_type, state = await _resolve_coding_marker(state, next_q, q_type)
                    transition_prefix = "" if q_type == "coding_challenge" else hv.pick(["Alright, let's keep going. ", "Okay, moving along. ", "No problem. ", ""])
                    final_q = transition_prefix + next_q if next_q and not next_q.startswith("__") else next_q
                    await save_session_state(session_id, state)
                    return final_q, q_type, state, None, None
                elif state.phase == "HR":
                    next_q, q_type, state = await InterviewerAgent._generate_hr_question(state, "")
                    transition_prefix = "No problem, let's look at another question. "
                    final_q = transition_prefix + next_q
                    await save_session_state(session_id, state)
                    return final_q, q_type, state, None, None

        # Reset silence counter if candidate gave an actual response
        if not is_silent:
            state.consecutive_silence_count = 0

        # ── 3. Inject live time context into state ────────────────────────────
        state.time_tag = PacingEngine.get_time_tag(state)

        # ── 4. Run Pre-Check End Conditions & Pacing Engine ──────────────────
        forced_phase = check_end_conditions(state)
        if forced_phase == "WRAP_UP":
            state.phase = "WRAP_UP"

        pacing_status = PacingEngine.evaluate_pacing(state)
        if pacing_status == "advance_phase":
            if state.phase == "TECHNICAL":
                if state.coding_enabled:
                    state.phase = "CODING"
                    state.phase_started_at = time.time()
                    logger.info("Pacing Engine: Forced TECHNICAL -> CODING.")
                else:
                    state.phase = "HR"
                    state.slot_index = 10
                    state.phase_started_at = time.time()
                    logger.info("Pacing Engine: Forced TECHNICAL -> HR (Non-coding branch).")
            elif state.phase == "CODING":
                state.phase = "HR"
                state.phase_started_at = time.time()
                state.slot_index = 10
                logger.info("Pacing Engine: Forced CODING -> HR.")
            elif state.phase == "HR":
                state.phase = "WRAP_UP"
                state.phase_started_at = time.time()
                logger.info("Pacing Engine: Forced HR -> WRAP_UP.")

        state = PacingEngine.apply_degradation_ladder(state, pacing_status)

        # ── 5. Handle WRAP_UP / COMPLETED ─────────────────────────────────────
        if state.phase in ["WRAP_UP", "EVALUATION", "COMPLETED"]:
            closing_line = await InterviewerAgent.generate_wrap_up(state)
            final_report = await FeedbackAgent.generate_report(state)
            state.phase = "COMPLETED"
            state.final_report = final_report
            await save_session_state(session_id, state, force_redis=True)
            return closing_line, "completed", state, final_report, None

        # ── 6. Handle INIT Phase ──────────────────────────────────────────────
        if state.phase == "INIT":
            if not state.ready_signal_received:
                await save_session_state(session_id, state, force_redis=False)
                return "Waiting for candidate readiness signal...", "init_waiting", state, None, None
              # ── 7. CODING Phase — Handle Approach + Code Submission ───────────────
        if state.phase == "CODING":
            exec_result = None

            # A. On-demand hint request
            if is_hint_request:
                code_text = (code_submission.get("code", "") if code_submission else "") or state.candidate_code
                hint_text, q_type = await CodingAgent.get_coding_hint(state, code_text)
                state.current_question = hint_text
                state.current_question_type = q_type
                await save_session_state(session_id, state)
                return hint_text, q_type, state, None, None

            # B. Candidate code execution (Test Run vs Final Submission)
            if code_submission:
                code = code_submission.get("code", "")
                language = code_submission.get("language", state.coding_language or "python")
                is_test_run = code_submission.get("is_test_run", False)
                state.coding_language = language

                if is_test_run:
                    # Run sample test cases only without advancing the interview turn
                    sample_tests = state.coding_sample_tests or []
                    exec_result = await CodingAgent.run_code(language, code, test_cases=sample_tests, is_submission=False)
                    state.candidate_code = code
                    await save_session_state(session_id, state)
                    return state.current_question, "code_test_result", state, None, exec_result
                else:
                    # Final submission: evaluate against all test cases (sample + hidden)
                    all_tests = (state.coding_sample_tests or []) + (state.coding_hidden_tests or [])
                    exec_result = await CodingAgent.run_code(language, code, test_cases=all_tests, is_submission=True)
                    state.candidate_code = code
                    state.code_execution_result = exec_result.get("stdout", "") or exec_result.get("stderr", "")
                    state.code_execution_passed = exec_result.get("passed", False)

                    question_text, q_type, state = await CodingAgent.react_to_code(
                        state, code, exec_result
                    )
                    await save_session_state(session_id, state)
                    return question_text, q_type, state, None, exec_result

            # If candidate requested skip during coding
            if candidate_answer:
                intent = await IntentClassifier.classify_intent(candidate_answer)
                if intent == "skip":
                    logger.info("Candidate skipped coding phase.")
                    state.coding_completed = True
                    state.phase = "HR"
                    state.slot_index = 10
                    state.current_hr_index = 0
                    eval_obj = AnswerEvaluation(
                        question=f"Coding Challenge: {state.coding_challenge_title}",
                        answer="[Candidate skipped coding challenge]",
                        topic_id="coding_challenge",
                        topic_title="Live Coding Challenge",
                        relevance_score=0.0,
                        depth_score=0.0,
                        quality_score=0.0,
                        feedback="Candidate chose to skip the coding problem.",
                        needs_followup=True,
                    )
                    state.evaluations.append(eval_obj)
                    state.scores[9] = eval_obj
                    closing = hv.pick(hv.CODING_SKIP, name=state.username)
                    state.current_question = closing
                    state.current_question_type = "hr_transition"
                    await save_session_state(session_id, state)
                    return closing, "hr_transition", state, None, None

            # If candidate provided verbal approach before coding
            if candidate_answer and not state.coding_approach_stated and state.coding_challenge:
                question_text, q_type, state = await CodingAgent.evaluate_approach(state, candidate_answer)
                await save_session_state(session_id, state)
                return question_text, q_type, state, None, None

            # Coding challenge not yet generated — generate it
            if not state.coding_challenge:
                await InterviewerAgent.generate_tech_summary(state)
                question_text, q_type, state = await CodingAgent.generate_coding_challenge(state)
                await save_session_state(session_id, state)
                return question_text, q_type, state, None, None

            # Candidate gave verbal response during coding (e.g., questions or clarifications)
            if candidate_answer:
                # Prompt them to code in the editor on their right
                guidance = f"I hear you, {state.username} — the compiler is open on your right side. Go ahead and write your implementation there, then click 'Run & Submit Code'."
                state.current_question = guidance
                state.current_question_type = "coding_guidance"
                await save_session_state(session_id, state)
                return guidance, "coding_guidance", state, None, None

        # ── 8. Normal Turn Answer Path ────────────────────────────────────────
        if candidate_answer.strip() and state.current_question:
            # Record turn in conversation memory
            state.chat_history.append({
                "role": "assistant",
                "content": state.current_question,
                "slot": state.slot_index,
                "phase": state.phase
            })
            state.chat_history.append({
                "role": "user",
                "content": candidate_answer,
                "slot": state.slot_index,
                "phase": state.phase
            })

            intent = await IntentClassifier.classify_intent(candidate_answer)

            # ── A. Candidate asks to Repeat / Rephrase the question ──
            if intent == "repeat":
                logger.info(f"Slot {state.slot_index} Candidate requested REPEAT / REPHRASE.")
                state.consecutive_silence_count = 0
                rephrase_prompt = f"""
Candidate: {state.username} | Target Role: {state.role}
The question you just asked: "{state.current_question}"

They asked you to repeat it or say it differently. Say it again in different words, maybe with a tiny example if that helps,
the way a person would when someone looks confused. Keep it short (one or two sentences). Say only the question.
"""
                rephrased = await gemini_queue.generate_content(
                    rephrase_prompt,
                    system_instruction=hv.PERSONA,
                    temperature=0.8,
                    use_cache=False,
                    lane=GeminiLane.INTERACTIVE
                )
                rephrase_text = hv.clean_spoken(rephrased) if (rephrased and rephrased.strip()) else state.current_question
                clean_rephrase = hv.pick(hv.REPHRASE_LEADS) + rephrase_text
                state.current_question = clean_rephrase
                await save_session_state(session_id, state)
                return clean_rephrase, "rephrase", state, None, None

            # ── B. Candidate Skips or says "I don't know" ──────────────
            elif intent in ["skip", "dont_know"]:
                logger.info(f"Slot {state.slot_index} SKIPPED / DONT_KNOW by candidate ('{candidate_answer[:60]}').")
                state.consecutive_silence_count = 0
                skip_eval = AnswerEvaluation(
                    question=state.current_question,
                    answer=candidate_answer if candidate_answer.strip() else "[Candidate skipped / did not know]",
                    topic_id=state.current_slot_topic.id if state.current_slot_topic else f"slot_{state.slot_index}",
                    topic_title=state.current_slot_topic.title if state.current_slot_topic else "Topic",
                    relevance_score=0.0,
                    depth_score=0.0,
                    quality_score=0.0,
                    feedback="Candidate was not familiar with this topic / requested skip.",
                    needs_followup=False,
                )
                state.scores[state.slot_index] = skip_eval
                state.evaluations.append(skip_eval)

                if state.current_slot_topic:
                    state.current_slot_topic.status = "covered"

                state.skipped_topics_count += 1
                next_slot = state.slot_index + 1
                next_phase = InterviewSessionState.get_phase_for_slot(next_slot)
                if next_phase == state.phase:
                    state.slot_index = next_slot
                state.question_count += 1

                if state.phase in ["INIT", "INTRO"] or not state.intro_completed:
                    state.intro_completed = True
                    state.phase = "TECHNICAL"
                    state.slot_index = 1
                    logger.info("Intro skipped. Transitioning to TECHNICAL phase (slot 1).")

                # Generate the next question immediately with an encouraging human bridge
                if state.phase == "TECHNICAL":
                    next_q, q_type, state = await InterviewerAgent.generate_next_question(state)
                    next_q, q_type, state = await _resolve_coding_marker(state, next_q, q_type)
                    transition_prefix = hv.pick(hv.SKIP_TECH)
                    final_q = transition_prefix + next_q if next_q and not next_q.startswith("__") and q_type not in ("coding_challenge",) else next_q
                    await save_session_state(session_id, state)
                    return final_q, q_type, state, None, None
                elif state.phase == "HR":
                    next_q, q_type, state = await InterviewerAgent._generate_hr_question(state, "")
                    transition_prefix = hv.pick(hv.SKIP_HR)
                    final_q = transition_prefix + next_q
                    await save_session_state(session_id, state)
                    return final_q, q_type, state, None, None
            else:
                # Handle INTRO completion
                is_intro_turn = (state.phase == "INTRO" and not state.intro_completed)
                if is_intro_turn:
                    state.self_intro_text = candidate_answer
                    state.intro_completed = True
                    state.self_intro_topics = await InterviewerAgent._extract_topics_from_intro(
                        candidate_answer, state.role, dept=state.department
                    )
                    # Register intro topic titles into used_topics exclusion set
                    for sit in state.self_intro_topics:
                        if sit.title and sit.title not in state.used_topics:
                            state.used_topics.append(sit.title)

                    # Prepare and deduplicate resume pool against self-intro & Chroma vectors
                    if state.profile:
                        from agents.topic_dedup import TopicDedupEngine
                        _, raw_resume_pool = TopicDedupEngine.extract_and_prepare_pools(state.profile)
                        state.resume_topics = TopicDedupEngine.deduplicate_topics(
                            raw_resume_pool, state.used_topics, session_id=session_id
                        )

                # ── Asynchronous Background Evaluation ─────────────────────────
                # Spawns deep scoring in background worker so next question starts generating immediately (cuts latency by 50%)
                current_topic = state.current_slot_topic
                eval_slot = state.slot_index
                eval_phase = state.phase
                eval_job = _EvalJob(eval_slot, eval_phase, state.current_question or "")
                _eval_jobs.setdefault(session_id, []).append(eval_job)
                asyncio.create_task(
                    InterviewGraphOrchestrator._run_async_evaluation(
                        session_id=session_id,
                        question=state.current_question,
                        answer=candidate_answer,
                        topic_unit=current_topic,
                        slot_index=eval_slot,
                        phase=eval_phase,
                        job=eval_job,
                    )
                )

                # If completing INTRO, transition to TECHNICAL at Slot 1
                if is_intro_turn:
                    state.phase = "TECHNICAL"
                    state.slot_index = 1
                    state.phase_started_at = time.time()
                    logger.info("Intro completed. Transitioning to TECHNICAL phase (slot 1).")
                else:
                    if state.phase == "HR" and len(candidate_answer) > 50:
                        state.notable_quotes.append(f"[Slot {state.slot_index}] {candidate_answer[:120]}")
                    state.slot_index += 1

        # ── 9. Synchronize phase with slot_index ──────────────────────────────
        new_phase = InterviewSessionState.get_phase_for_slot(state.slot_index, state.coding_enabled)
        if new_phase != state.phase and state.phase not in ["INIT", "INTRO", "WRAP_UP", "COMPLETED"]:
            if new_phase == "CODING" and state.phase == "TECHNICAL":
                if state.coding_enabled:
                    state.phase = "CODING"
                    state.phase_started_at = time.time()
                    logger.info(f"Phase transition: TECHNICAL -> CODING (slot {state.slot_index})")
                else:
                    state.phase = "HR"
                    state.slot_index = 10
                    state.phase_started_at = time.time()
                    logger.info(f"Phase transition: TECHNICAL -> HR (Non-coding branch, slot {state.slot_index})")
            elif new_phase == "HR" and state.phase in ["TECHNICAL", "CODING"]:
                state.phase = "HR"
                state.phase_started_at = time.time()
                logger.info(f"Phase transition: {state.phase} -> HR (slot {state.slot_index})")
            elif new_phase == "WRAP_UP":
                state.phase = "WRAP_UP"

        # ── 10. Generate Next Question / Challenge by Phase ───────────────────
        if state.phase == "CODING":
            if not state.coding_challenge:
                await InterviewerAgent.generate_tech_summary(state)
                state.phase_started_at = time.time()
                question_text, q_type, state = await CodingAgent.generate_coding_challenge(state)
            else:
                question_text = state.current_question
                q_type = state.current_question_type or "coding_challenge"

        elif state.phase == "HR":
            question_text, q_type, state = await InterviewerAgent._generate_hr_question(state, "")

        elif state.phase == "TECHNICAL":
            question_text, q_type, state = await InterviewerAgent.generate_next_question(state)
            if question_text == "__CODING_PHASE__" or state.phase == "CODING":
                if state.coding_enabled:
                    state.phase = "CODING"
                    state.slot_index = 9
                    state.phase_started_at = time.time()
                    await InterviewerAgent.generate_tech_summary(state)
                    question_text, q_type, state = await CodingAgent.generate_coding_challenge(state)
                else:
                    state.phase = "HR"
                    state.slot_index = 10
                    state.phase_started_at = time.time()
                    await InterviewerAgent.generate_tech_summary(state)
                    question_text, q_type, state = await InterviewerAgent._generate_hr_question(state, "")

        elif state.phase in ["WRAP_UP", "EVALUATION"]:
            closing_line = await InterviewerAgent.generate_wrap_up(state)
            report = await FeedbackAgent.generate_report(state)
            state.phase = "COMPLETED"
            state.final_report = report
            question_text = closing_line
            q_type = "completed"

        else:
            question_text, q_type, state = await InterviewerAgent.generate_next_question(state)

        # ── 11. Final Wrap-Up check ───────────────────────────────────────────
        report = None
        if state.phase in ["WRAP_UP", "EVALUATION", "COMPLETED"]:
            if not state.final_report:
                closing_line = await InterviewerAgent.generate_wrap_up(state)
                report = await FeedbackAgent.generate_report(state)
                state.phase = "COMPLETED"
                state.final_report = report
                question_text = closing_line
                q_type = "completed"
            else:
                report = state.final_report

        phase_changed = (state.phase != initial_phase)
        force_redis_flush = phase_changed or (state.phase in ["COMPLETED", "WRAP_UP"])
        await save_session_state(session_id, state, force_redis=force_redis_flush)
        return question_text, q_type, state, report, None

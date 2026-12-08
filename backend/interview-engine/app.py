import os
import io
import uuid
import base64
import logging
import traceback
from datetime import datetime
from typing import Optional
from contextlib import asynccontextmanager

from fastapi import FastAPI, UploadFile, File, Form, HTTPException, Request, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse, JSONResponse
from pydantic import BaseModel
from dotenv import load_dotenv

load_dotenv()

# System Services & Agents
from db.mongodb import MongoDB
from db.redis_client import RedisClient
from rag.chroma_service import ChromaService
from services.speech_service import speech_service
from services.tts_service import tts_service
from services.evaluation_service import EvaluationService
from services.report_service import ReportService, ReportData
from agents.feedback_agent import FeedbackAgent
from agents.graph import InterviewGraphOrchestrator, load_session_state, save_session_state, flush_session_state, sweep_sessions, _in_memory_state_store
from services.gemini_queue import gemini_queue
import asyncio
import time as _time
from debug_router import router as debug_router

# Logging configuration
logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(name)s: %(message)s")
logger = logging.getLogger("app")

# ================= Lifespan Manager =================
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("="*60)
    logger.info("STARTING LIVE MOCK INTERVIEW BACKEND SYSTEM")
    logger.info("="*60)

    # 1. Connect Redis
    await RedisClient.connect()

    # 2. Connect MongoDB
    try:
        await MongoDB.connect_db()
        logger.info("✅ Connected to MongoDB")
    except Exception as e:
        logger.error(f"❌ MongoDB Connection Failed: {e}")

    # 3. Initialize Chroma Vector Service
    try:
        ChromaService.get_instance()
        logger.info("✅ Chroma Vector Service Ready")
    except Exception as e:
        logger.error(f"❌ Chroma Vector Service Failed: {e}")

    # 4. Preload Speech Service (Faster-Whisper)
    # FIX: the device was hard-coded to "cuda". Docker Desktop containers normally have no GPU,
    # so we now pick it from WHISPER_DEVICE (auto | cpu | cuda). "auto" = CUDA only if one is really visible.
    try:
        if os.getenv("PRELOAD_SPEECH", "true").strip().lower() in ("0", "false", "no", "off"):
            raise RuntimeError("PRELOAD_SPEECH=false (Ava does speech-to-text in the browser / Groq, so the server model is skipped)")
        whisper_model = os.getenv("WHISPER_MODEL", "base")
        whisper_device = os.getenv("WHISPER_DEVICE", "auto").lower()
        if whisper_device == "auto":
            try:
                import ctranslate2
                whisper_device = "cuda" if ctranslate2.get_cuda_device_count() > 0 else "cpu"
            except Exception:
                whisper_device = "cpu"
        speech_service.load_model(model_size=whisper_model, device=whisper_device, compute_type="float16")
        logger.info(f"🚀 Faster-Whisper Speech Service Ready (model={whisper_model}, device={whisper_device})")
    except Exception as e:
        logger.warning(f"Speech Service not preloaded: {e}")

    logger.info("="*60)
    logger.info("ALL SYSTEMS OPERATIONAL — READY FOR CONCURRENT INTERVIEWS")
    logger.info("="*60)

    # 5. Housekeeping: every few minutes release idle / finished sessions from memory (state stays in Redis)
    async def _housekeeping():
        while True:
            try:
                await asyncio.sleep(int(os.getenv("SWEEP_INTERVAL_SECONDS", "300")))
                n = await sweep_sessions()
                if n:
                    logger.info(f"🧹 Released {n} idle session(s) from memory")
            except asyncio.CancelledError:
                raise
            except Exception as e:
                logger.warning(f"housekeeping error: {e}")
    sweeper = asyncio.create_task(_housekeeping())
    app.state.started_at = _time.time()

    yield

    sweeper.cancel()
    logger.info("Shutting down services...")
    await RedisClient.close()
    await MongoDB.close_db()
    logger.info("Shutdown complete.")


# ================= FastAPI Application =================
app = FastAPI(
    title="Live Mock Interview Engine API",
    description="Scale-ready agentic live mock interview backend powered by LangGraph, Redis, Chroma, & Gemini",
    version="2.0.0",
    lifespan=lifespan
)

app.include_router(debug_router)

# CORS Setup
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:5173",
        "http://localhost:3000",
        "http://127.0.0.1:5173",
        "http://127.0.0.1:3000",
        "http://localhost:9001",
    ],
    allow_origin_regex=r"http://.*",
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Request Tracing Middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    req_id = str(uuid.uuid4())
    request.state.request_id = req_id
    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = req_id
        return response
    except Exception as exc:
        logger.error(f"Unhandled error processing request {request.url}: {exc}")
        return JSONResponse(
            status_code=500,
            content={"detail": "Internal Server Error", "error": str(exc)},
            headers={"Access-Control-Allow-Origin": "*", "X-Request-ID": req_id}
        )


@app.get("/api/metrics")
async def metrics(request: Request):
    """Numbers for monitoring one engine replica (sessions in memory, AI calls in flight, failures, uptime)."""
    return {
        "uptime_seconds": int(_time.time() - getattr(request.app.state, "started_at", _time.time())),
        "sessions_in_memory": len(_in_memory_state_store),
        "gemini_in_flight": gemini_queue.in_flight,
        "gemini_calls": gemini_queue.total_calls,
        "gemini_failures": gemini_queue.total_failures,
        "gemini_queue_timeouts": gemini_queue.queue_timeouts,
    }


@app.get("/api/health")
async def health():
    """Used by Docker healthchecks and the gateway. Reports every dependency, never raises."""
    redis_ok = False
    try:
        redis_ok = bool(RedisClient.client and await RedisClient.client.ping())
    except Exception:
        pass
    chroma_mode = "unavailable"
    try:
        svc = ChromaService._instance
        if svc and svc.client:
            chroma_mode = "server" if getattr(svc, "using_server", False) else "ephemeral"
    except Exception:
        pass
    mongo_ok = MongoDB.client is not None
    return {"status": "ok", "redis": redis_ok, "chroma": chroma_mode, "mongo": mongo_ok}


# ================= Pydantic Request Models =================
class StartInterviewRequest(BaseModel):
    username: str = "Candidate"
    role: str = "Software Engineer"
    domain: str = "SWE"   # SWE | AI/ML | UX | MechEng | DataScience | Cyber
    self_intro_text: Optional[str] = ""
    userId: Optional[str] = None
    mockTestId: Optional[str] = None
    maxViolationsAllowed: int = 3

class AnswerPayload(BaseModel):
    session_id: str
    answer_text: str


# ================= REST API Endpoints =================

@app.get("/")
async def root_health_check():
    return {
        "status": "online",
        "service": "Live Mock Interview Engine API",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat()
    }


@app.post("/api/interview/start")
async def start_interview_session(
    username: str = Form("Candidate"),
    role: str = Form("Software Engineer"),
    domain: str = Form("CSE"),
    department: Optional[str] = Form(None),
    self_intro_text: str = Form(""),
    userId: Optional[str] = Form(None),
    mockTestId: Optional[str] = Form(None),
    maxViolationsAllowed: int = Form(3),
    file: Optional[UploadFile] = File(None)
):
    """
    Starts a new live interview session.
    Reads candidate resume PDF, runs Resume Intake Agent to extract CandidateProfile & priority topic coverage queue,
    and returns initial interview question + TTS audio.
    """
    session_id = str(uuid.uuid4())
    logger.info(f"🚀 Initializing new interview session: {session_id} for user '{username}' (Role: {role}, Dept: {department or domain})")

    pdf_bytes = None
    if file:
        pdf_bytes = await file.read(MAX_RESUME_BYTES + 1)
        if len(pdf_bytes) > MAX_RESUME_BYTES:
            raise HTTPException(status_code=413, detail=f"The resume file is too large (limit {MAX_RESUME_BYTES // 1048576} MB).")

    # 1. Initialize LangGraph State & Resume Intake
    state = await InterviewGraphOrchestrator.initialize_session(
        session_id=session_id,
        resume_pdf_bytes=pdf_bytes,
        self_intro_text=self_intro_text,
        role=role,
        domain=domain,
        department=department,
        username=username,
        userId=userId,
        mockTestId=mockTestId,
        maxViolationsAllowed=maxViolationsAllowed
    )

    # 2. Save Session Document in MongoDB for tracking (best-effort)
    try:
        db = MongoDB.get_db()
        await db.interview_sessions.insert_one({
            "sessionId": session_id,
            "username": username,
            "role": role,
            "domain": state.domain,
            "department": state.department,
            "userId": userId,
            "mockTestId": mockTestId,
            "status": "INIT",
            "createdAt": datetime.utcnow()
        })
    except Exception as ex:
        logger.warning(f"Failed to record session in MongoDB: {ex}")

    return {
        "sessionId": session_id,
        "status": "INIT",
        "phase": state.phase,
        "domain": state.domain,
        "department": state.department,
        "department_label": (state.dept_profile or {}).get("label", state.department),
        "coding_enabled": state.coding_enabled,
        "total_topics_queued": len(state.coverage_queue or []),
        "candidate_profile": state.profile.dict() if state.profile else {},
        "resume_topics": [t.dict() for t in (state.resume_topics or [])],
    }


@app.get("/api/interview/{session_id}/state")
async def get_session_state(session_id: str):
    """Retrieves current interview state from Redis checkpoint."""
    state = await load_session_state(session_id)
    if not state:
        raise HTTPException(status_code=404, detail="Session state not found")
    return state.dict()


@app.get("/api/interview/{session_id}/report")
async def get_interview_report(session_id: str):
    """Retrieves final evaluation report from Redis state, MongoDB, or generates dynamically on the fly."""
    state = await load_session_state(session_id)
    if state:
        if state.final_report:
            return state.final_report
        # If report not generated yet but session exists, generate dynamically
        report = await FeedbackAgent.generate_report(state)
        state.final_report = report
        await save_session_state(session_id, state)
        return report

    # Check MongoDB fallback
    eval_doc = await EvaluationService.get_evaluation_by_session(session_id)
    if eval_doc:
        return eval_doc

    raise HTTPException(status_code=404, detail="Evaluation report not available yet")


MAX_RESUME_BYTES = int(os.getenv("MAX_RESUME_MB", "8")) * 1024 * 1024
_pdf_slots = asyncio.Semaphore(int(os.getenv("PDF_WORKERS", "2")))


@app.get("/api/interview/{session_id}/download-pdf")
async def download_interview_pdf(session_id: str):
    """Generates and streams structured PDF feedback report."""
    report_dict = await get_interview_report(session_id)
    
    report_data = ReportData(
        session_id=session_id,
        candidate_name=report_dict.get("candidate_name") or report_dict.get("username", "Candidate"),
        role=report_dict.get("role", "Software Engineer"),
        department=report_dict.get("department", "CSE"),
        department_label=report_dict.get("department_label", "Computer Science & Engineering"),
        fps=report_dict.get("fps") or report_dict.get("freshers_placement_score"),
        campus_verdict=report_dict.get("campus_verdict"),
        overall=float(report_dict.get("overall_score", 0.0)),
        technical_score=float(report_dict.get("technical_score", 0.0)),
        hr_score=float(report_dict.get("hr_score", 0.0)),
        role_marks=round((float(report_dict.get("technical_score", 0.0)) / 100.0) * 35.0, 1),
        resume_marks=round((float(report_dict.get("technical_score", 0.0)) / 100.0) * 40.0, 1),
        technical_marks=round((float(report_dict.get("technical_score", 0.0)) / 100.0) * 75.0, 1),
        hr_marks=round((float(report_dict.get("hr_score", 0.0)) / 100.0) * 25.0, 1),
        total_marks=float(report_dict.get("overall_score", 0.0)),
        performance_summary=report_dict.get("performance_summary", ""),
        strengths=report_dict.get("strengths", []),
        improvements=report_dict.get("areas_for_improvement", []),
        technical_feedback=report_dict.get("technical_feedback", []),
        hr_feedback=report_dict.get("hr_behavioral_feedback", []),
        communication_feedback=report_dict.get("communication_feedback", []),
        tips_to_improve=report_dict.get("tips_to_improve", []),
        career_roadmaps=report_dict.get("career_roadmaps", []),
        questions_answers=report_dict.get("questions_answers", []),
        intro_performance=report_dict.get("intro_performance", ""),
        technical_performance=report_dict.get("technical_performance", ""),
        coding_performance=report_dict.get("coding_performance", ""),
        hr_performance=report_dict.get("hr_performance", ""),
        topic_coverage_summary=report_dict.get("topic_coverage_summary")
    )

    async with _pdf_slots:                                   # PDF + chart rendering is CPU heavy: a few at a time, off the event loop
        pdf_bytes = await asyncio.to_thread(ReportService.generate_pdf, report_data)
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type="application/pdf",
        headers={"Content-Disposition": f"attachment; filename=Mock_Interview_Report_{session_id[:8]}.pdf"}
    )


# ================= Live Real-Time WebSocket Gateway =================

@app.websocket("/ws/interview/{session_id}")
async def websocket_interview_gateway(websocket: WebSocket, session_id: str):
    """
    Real-time WebSocket endpoint for candidate interview turn handling.
    Supports connection reconnects, streaming candidate voice/text answers,
    parallel answer evaluation, and TTS question audio delivery.
    """
    # ?tts=0 -> the client (Ava) speaks with her own voice, so skip the server-side Kokoro synthesis (saves ~3 s per question)
    server_tts = websocket.query_params.get("tts", "1") not in ("0", "false", "no")
    import json as _json

    await websocket.accept()
    logger.info(f"🔌 WebSocket connected for session: {session_id}")

    # ── Safe send helper ─────────────────────────────────────────
    # Prevents "send after close" RuntimeErrors when the client
    # disconnects mid-turn while the backend is still processing.
    async def ws_send(payload: dict) -> bool:
        """Send JSON; returns False (silently) if the socket is already closed."""
        try:
            if websocket.client_state.value >= 2:   # DISCONNECTED or higher
                return False
            await websocket.send_json(payload)
            return True
        except (RuntimeError, WebSocketDisconnect, Exception):
            return False

    state = await load_session_state(session_id)
    if not state:
        await ws_send({"type": "error", "message": f"Session {session_id} not initialized."})
        await websocket.close()
        return

    # ── Session Resumption & Reconnection Handshake ───────────────
    # If client reconnected after a brief network drop, restore active state immediately
    if state.current_question and state.phase in ["TECHNICAL", "CODING", "HR", "INTRO"]:
        logger.info(f"🔄 Reconnection handshake for active session {session_id} (Phase: {state.phase}, Slot: {state.slot_index})")
        await ws_send({
            "type": "reconnected",
            "question": state.current_question,
            "slot_index": state.slot_index,
            "phase": state.phase,
            "pacing_mode": state.pacing_mode,
            "department": state.department,
            "coding_enabled": state.coding_enabled,
            "coding_language": state.coding_language,
            "coding_starter_code": state.coding_starter_code,
            "coding_sample_tests": state.coding_sample_tests,
            "coding_challenge_data": state.coding_challenge_data,
            "candidate_profile": state.profile.dict() if state.profile else {},
        })

    try:
        while True:
            # 1. Receive candidate input (Text JSON or Binary Audio Bytes)
            try:
                message = await websocket.receive()
            except WebSocketDisconnect:
                logger.info(f"🔌 Client disconnected (receive) for session: {session_id}")
                break

            # Detect client-initiated close
            if message.get("type") == "websocket.disconnect":
                logger.info(f"🔌 Client sent disconnect frame for session: {session_id}")
                break

            candidate_answer = ""
            code_submission = None
            is_ready_signal = False
            is_end_request = False
            is_hint_request = False
            transcription_status = "ok"

            if "text" in message and message["text"]:
                try:
                    payload = _json.loads(message["text"])
                    if isinstance(payload, dict):
                        msg_type = payload.get("type", "")
                        if msg_type == "interrupt":
                            # ── Candidate barge-in interruption: stop AI speech, start listening ──
                            logger.info(f"⚡ Candidate barge-in INTERRUPT received for session {session_id}")
                            await ws_send({"type": "status", "message": "Listening… speak your answer"})
                            continue
                        elif msg_type == "ready_signal":
                            # ── Candidate mic/camera preview is live ───────────
                            is_ready_signal = True
                            logger.info(f"🟢 Candidate READY SIGNAL received for session {session_id}")
                        elif msg_type == "end_requested":
                            # ── Candidate clicked End Interview ────────────────
                            is_end_request = True
                            logger.info(f"🛑 Candidate END REQUESTED for session {session_id}")
                        elif msg_type == "skip_slot":
                            candidate_answer = "[Candidate requested skip]"
                            logger.info(f"⏭ Candidate requested SKIP SLOT for session {session_id}")
                        elif msg_type == "interim_audio":
                            # ── Live real-time speech streaming via Faster-Whisper ────
                            audio_b64 = payload.get("audio_b64", "")
                            if audio_b64:
                                try:
                                    raw_chunk = base64.b64decode(audio_b64)
                                    interim_transcript = speech_service.transcribe(
                                        raw_chunk,
                                        content_type="audio/webm"
                                    )
                                    if interim_transcript and interim_transcript.strip() and interim_transcript != "...":
                                        logger.info(f"🎙️ [Live Streaming Whisper]: '{interim_transcript[:60]}...'")
                                        # Reset silence tracking count on active candidate spoken input
                                        curr_state = await load_session_state(session_id)
                                        if curr_state and curr_state.consecutive_silence_count > 0:
                                            curr_state.consecutive_silence_count = 0
                                            await save_session_state(session_id, curr_state)

                                        await ws_send({
                                            "type": "user_transcription",
                                            "text": interim_transcript.strip(),
                                            "is_interim": True
                                        })
                                except Exception as e_int:
                                    logger.debug(f"Interim transcription skipped: {e_int}")
                            # Hard guard: NEVER advance graph state machine for interim chunks
                            continue
                        elif msg_type == "code_run":
                            # ── Code execution test run (sample test cases only) ────
                            code_submission = {
                                "code":        payload.get("code", ""),
                                "language":    payload.get("language", "python"),
                                "is_test_run": True,
                            }
                            logger.info(f"▶ Code test run requested for session {session_id}")
                        elif msg_type == "code_submission":
                            # ── Final code submission (all test cases + evaluation) ──
                            code_submission = {
                                "code":        payload.get("code", ""),
                                "language":    payload.get("language", "python"),
                                "is_test_run": False,
                            }
                            logger.info(f"🧩 Final code submission received for session {session_id}")
                        elif msg_type == "request_hint":
                            # ── On-demand mentor hint request from AGH ───────────────
                            is_hint_request = True
                            code_submission = {
                                "code": payload.get("code", ""),
                            }
                            logger.info(f"💡 On-demand hint requested for session {session_id}")
                        elif msg_type == "proctor_event":
                            # ── Anti-cheat proctor telemetry event (paste/blur) ───────
                            event_name = payload.get("event", "warning")
                            details = payload.get("details", "Suspicious activity detected")
                            logger.warning(f"🚨 Proctor Telemetry [{event_name}]: {details} (Session: {session_id})")
                            curr_state = await load_session_state(session_id)
                            if curr_state:
                                curr_state.violationsDone += 1
                                curr_state.proctor_telemetry.append({
                                    "event": event_name,
                                    "details": details,
                                    "time": datetime.utcnow().isoformat()
                                })
                                await save_session_state(session_id, curr_state)
                            await ws_send({
                                "type": "proctor_warning",
                                "message": f"Proctor Alert: {details}",
                                "violations": curr_state.violationsDone if curr_state else 1
                            })
                            continue
                        else:
                            candidate_answer = payload.get("answer_text", "")
                    else:
                        candidate_answer = str(message["text"])
                except Exception:
                    candidate_answer = message["text"]

            elif "bytes" in message and message["bytes"]:
                # Transcribe audio chunk via Faster-Whisper with confidence scoring
                audio_data = message["bytes"]
                candidate_answer, transcription_status, avg_conf = speech_service.transcribe_with_confidence(
                    audio_data,
                    content_type="audio/webm"
                )
                logger.info(f"📝 Transcribed spoken answer: '{candidate_answer[:80]}...' (status: {transcription_status}, confidence: {avg_conf:.1f}%)")

                # Send live transcribed text to frontend so user sees their spoken words immediately
                if candidate_answer and candidate_answer.strip() and candidate_answer != "...":
                    await ws_send({
                        "type": "user_transcription",
                        "text": candidate_answer
                    })


            # Send processing acknowledgement
            status_msg = "Starting interview..." if is_ready_signal else "Analyzing hint request..." if is_hint_request else "Running code in sandbox..." if code_submission else "Ending interview & compiling report..." if is_end_request else "Evaluating response & preparing next question..."
            sent = await ws_send({"type": "status", "message": status_msg})
            if not sent:
                logger.info(f"Client already disconnected before status ack — session {session_id}")
                break

            # 2. Step LangGraph forward
            result = await InterviewGraphOrchestrator.step_turn(
                session_id=session_id,
                candidate_answer=candidate_answer,
                code_submission=code_submission,
                is_ready_signal=is_ready_signal,
                is_end_request=is_end_request,
                transcript_status=transcription_status,
                is_hint_request=is_hint_request,
            )
            next_question, q_type, updated_state, report = result[0], result[1], result[2], result[3]
            exec_result = result[4] if len(result) > 4 else None

            # 2a. If code was executed, send execution result first
            if exec_result is not None:
                await ws_send({
                    "type":         "code_result",
                    "stdout":       exec_result.get("stdout", ""),
                    "stderr":       exec_result.get("stderr", ""),
                    "status":       exec_result.get("status", ""),
                    "time":         exec_result.get("time"),
                    "passed":       exec_result.get("passed", False),
                    "passed_count": exec_result.get("passed_count", 0),
                    "total_count":  exec_result.get("total_count", 0),
                    "test_results": exec_result.get("test_results", []),
                    "is_test_run":  exec_result.get("is_submission") is False,
                })

            # 3. Check if interview reached completion
            if updated_state.phase == "COMPLETED" or report:
                # Save durable evaluation to MongoDB
                if report:
                    try:
                        await EvaluationService.save_evaluation(
                            username=updated_state.username,
                            session_id=session_id,
                            role=updated_state.role,
                            result=report,
                            userId=updated_state.userId or "000000000000000000000000",
                            mockTestId=updated_state.mockTestId or "000000000000000000000000",
                            maxViolationsAllowed=updated_state.maxViolationsAllowed,
                            violationsDone=updated_state.violationsDone
                        )
                        db = MongoDB.get_db()
                        await db.interview_sessions.update_one(
                            {"sessionId": session_id},
                            {"$set": {"status": "COMPLETED", "completedAt": datetime.utcnow()}}
                        )
                    except Exception as ex:
                        logger.error(f"Error saving final evaluation doc: {ex}")

                # Send TTS closing audio line first
                audio_bytes, _ = await tts_service.synthesize_question(next_question) if server_tts else (None, False)
                audio_b64 = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else None

                await ws_send({
                    "type": "completed",
                    "message": "Interview completed successfully!",
                    "closing_text": next_question,
                    "audio_base64": audio_b64,
                    "report": report
                })
                break

            # 4. Synthesize TTS for AGH's next question
            tts_text = next_question
            if q_type == "coding_challenge" and "\n---\n" in next_question:
                tts_text = next_question.split("\n---\n")[0]  # Speak intro line only

            audio_bytes, _ = await tts_service.synthesize_question(tts_text) if server_tts else (None, False)
            audio_b64 = base64.b64encode(audio_bytes).decode("utf-8") if audio_bytes else None

            # 5. Deliver question payload to client
            sent = await ws_send({
                "type": "question",
                "phase": updated_state.phase,
                "question": next_question,
                "question_type": q_type,
                "audio_base64": audio_b64,
                "question_index": updated_state.question_count,
                "slot_index": updated_state.slot_index,
                "slot_source": updated_state.current_slot_source,
                "pacing_mode": updated_state.pacing_mode,
                "department": updated_state.department,
                "department_label": (updated_state.dept_profile or {}).get("label", updated_state.department),
                "coding_enabled": updated_state.coding_enabled,
                "coding_language": updated_state.coding_language,
                "coding_starter_code": updated_state.coding_starter_code,
                "coding_sample_tests": updated_state.coding_sample_tests,
                "coding_challenge_data": updated_state.coding_challenge_data,
                "graph_archetype": updated_state.graph_active_archetype,
                "graph_node": updated_state.graph_current_node,
                "graph_depth_level": updated_state.graph_depth_level,
                "graph_path_traversed": updated_state.graph_path_traversed,
                "candidate_profile": updated_state.profile.dict() if updated_state.profile else {},
            })
            if not sent:
                logger.info(f"Client disconnected before question delivery — session {session_id}")
                break

    except WebSocketDisconnect:
        logger.info(f"🔌 WebSocket disconnected (outer) for session: {session_id}")
        import time as _time
        state = await load_session_state(session_id)
        if state:
            state.disconnected_at = _time.time()
            await save_session_state(session_id, state, force_redis=True)
            await flush_session_state(session_id)
    except Exception as e:
        logger.error(f"WebSocket error for session {session_id}: {e}")
        traceback.print_exc()
        # Best-effort error notification — ignore if socket is already closed
        await ws_send({"type": "error", "message": str(e)})



# ================= Legacy Endpoint Compatibility Handlers =================

@app.post("/transcribe-audio")
async def legacy_transcribe(file: UploadFile = File(...)):
    audio_data = await file.read()
    text = speech_service.transcribe(audio_data, content_type=file.content_type)
    return {"text": text}

@app.post("/extract-pdf")
async def legacy_extract_pdf(session_id: str = Form(...), file: UploadFile = File(...)):
    pdf_bytes = await file.read()
    state = await InterviewGraphOrchestrator.initialize_session(session_id=session_id, resume_pdf_bytes=pdf_bytes)
    return {"session_id": session_id, "chunks_indexed": len(state.coverage_queue)}

if __name__ == "__main__":
    import uvicorn
    port = int(os.getenv("PORT", 9001))
    uvicorn.run("app:app", host="0.0.0.0", port=port, reload=True)
"""
services/background.py
Async background processing: download audio from GridFS, transcribe,
evaluate via RAG engine and save the result. No Redis/Celery required.
"""
import traceback
from datetime import datetime
from typing import Optional
from db.mongodb import MongoDB
from services.speech_service import speech_service
from services.evaluation_service import EvaluationService
from services.report_service import ReportService, ReportData
import asyncio
from datetime import timedelta
from bson import ObjectId


def infer_question_type(question: Optional[str], raw_type: Optional[str] = None) -> str:
    """Infer whether a question chunk belongs to the technical or HR section."""
    normalized_type = str(raw_type or "").strip().lower()
    if normalized_type in {"technical", "tech", "t", "role", "resume", "coding", "programming"}:
        return "technical"
    if normalized_type in {"hr", "behavioral", "behavioural", "behavior", "interview", "softskill", "soft-skill"}:
        return "hr"

    lower_question = (question or "").lower()
    hr_keywords = [
        "tell me about yourself",
        "describe a time",
        "behavioral",
        "behavioural",
        "leadership",
        "team",
        "conflict",
        "challenge",
        "strength",
        "weakness",
        "failure",
        "feedback",
        "situation",
        "experience",
        "story",
    ]
    if any(keyword in lower_question for keyword in hr_keywords):
        return "hr"

    return "technical"


def get_fallback_text(chunk: dict) -> str:
    """Use a stored text answer when transcription is empty or audio is missing."""
    for key in ("answerText", "transcript", "transcribedText", "text", "answer", "response"):
        value = chunk.get(key)
        if isinstance(value, str) and value.strip():
            return value.strip()
    return ""


async def process_interview_session(session_id: str, rag_engine):
    """
    Steps:
      1. Download each audio chunk from GridFS
      2. Transcribe with Whisper (CPU)
      3. Evaluate with RAG engine -> Gemini (Network dependent)
      4. Save result & Generate PDF
      5. Set status -> COMPLETED
    """
    db = MongoDB.get_db()
    fs = MongoDB.get_fs()
    MAX_RETRIES = 3

    try:
        # 2. Fetch session document
        session = await db.testremainings.find_one({"mockInterviewSessionId": session_id})
        if not session:
            print(f"[ERROR] Session {session_id} not found in background task.")
            return

        print(f"[INFO] Background processing started for session: {session_id}")

        # 4. Process audio chunks one by one (serial, CPU-friendly)
        technical_answers = []
        hr_answers = []

        audio_chunks = session.get("mockInterviewQuestions")
        
        for chunk in audio_chunks:
            question = chunk.get("question", "")
            q_type = infer_question_type(question, chunk.get("type"))

            print(f"[INFO] Transcribing Q{chunk.get('order')}: {question[:40]}...")
            text = ""
            transcription_source = "empty"

            # Transcribe the audio chunk using CPU-only Whisper.
            if chunk.get("fileId") or chunk.get("audio_data"):
                try:
                    text = speech_service.transcribe(
                        chunk.get("audio_data") or b"",
                        chunk.get("content_type")
                    )
                    transcription_source = "whisper"
                except Exception as exc:
                    print(f"[WARN] Whisper transcription failed for chunk {chunk.get('order')}: {exc}")
                    text = ""
                    transcription_source = "whisper_error"

            if not text.strip():
                fallback_text = get_fallback_text(chunk)
                if fallback_text:
                    text = fallback_text
                    transcription_source = "fallback_text"
                else:
                    transcription_source = "empty"

            answer_obj = {
                "question": question,
                "answer": text,
                "transcription_source": transcription_source,
                "type": q_type,
            }
            if q_type == "technical":
                technical_answers.append(answer_obj)
            else:
                hr_answers.append(answer_obj)

        print(f"[INFO] Collected technical answers: {len(technical_answers)}")
        print(f"[INFO] Collected HR answers: {len(hr_answers)}")
                
        userId = session.get("userDetails")
        mockTestId = session.get("mockInterviewScheduledToStudents")
        maxViolationsAllowed = session.get("maxViolationsAllowed")
        violationsDone = session.get("tabSwitchCount")
        # 5. Run RAG evaluation
        print(f"[INFO] Running evaluation for session {session_id}...")
        result = await rag_engine.evaluate_answers(
            session_id=session_id,
            role=session.get("role", ""),
            name=session.get("username", "Candidate"),
            technical_answers=technical_answers,
            hr_answers=hr_answers
        )

        # 6. Persist evaluation result
        await EvaluationService.save_evaluation(
            username=session.get("username", ""),
            session_id=session_id,
            role=session.get("role", ""),
            result=result,
            userId=userId,
            mockTestId=mockTestId,
            maxViolationsAllowed = maxViolationsAllowed,
            violationsDone = violationsDone,
        )

        # 7. Generate and Save PDF Report
        print(f"[INFO] Storage: Generating and saving PDF for {session_id}...")
        try:
            feedback = result.get("feedback_summary", {})
            tech_eval = result.get("technical_evaluation", {})
            hr_eval = result.get("hr_evaluation", {})
            
            report_data = ReportData(
                session_id=session_id,
                candidate_name=session.get("username", "Candidate"),
                role=session.get("role", "N/A"),
                overall=result.get("overall_percent", 0),
                technical_score=tech_eval.get("technical_percent", 0),
                hr_score=hr_eval.get("hr_percent", 0),
                role_marks=tech_eval.get("role_score", 0),
                resume_marks=tech_eval.get("resume_score", 0),
                technical_marks=tech_eval.get("score", 0),
                hr_marks=hr_eval.get("score", 0),
                total_marks=result.get("overall_score", 0),
                industry_readiness=feedback.get("industry_readiness"),
                recruiter_perspective=feedback.get("recruiter_perspective"),
                strengths=feedback.get("strengths", []),
                technical_feedback=feedback.get("technical_feedback", []),
                hr_feedback=feedback.get("hr_feedback", []),
                communication_feedback=feedback.get("communication_feedback", []),
                tips_to_improve=feedback.get("tips_to_improve", []),
                tech_stack_recommendations=feedback.get("tech_stack_recommendations", []),
                career_roadmaps=feedback.get("career_roadmaps", []),
                questions_answers=result.get("technical_evaluation", {}).get("answers", []) + result.get("hr_evaluation", {}).get("answers", [])
            )
            
            pdf_bytes = ReportService.generate_pdf(report_data)
            await ReportService.save_report_to_db(session_id, pdf_bytes)
            ReportService.save_report_locally(session_id, pdf_bytes)
            print(f"[INFO] PDF saved to MongoDB and locally for {session_id}")
        except Exception as e:
            print(f"[WARNING] PDF generation failed (non-critical): {e}")

        # 8. Mark session as COMPLETED
        await db.testremainings.update_one(
            {"mockInterviewSessionId": session_id},
            {"$set": {"status": "COMPLETED", "completedAt": datetime.now()}}
        )
        
        ai_usage = await db.ai_usages.find_one({"sessionId":session_id})
        
        ai_usage_id = ai_usage.get("_id")
        
        await db.users.find_one_and_update({"_id":ObjectId(userId)}, {
             "$pull": {
                 "mockInterviewResultOnProcessing": ObjectId(mockTestId)
             },
             "$addToSet": {
                 "completedMockInterviewTests" : ObjectId(ai_usage_id)
             }
        })
        
        
        
        print(f"[SUCCESS] Session {session_id} complete.")

    except Exception as e:
        print(f"[ERROR] Background task failed for session {session_id}: {e}")
        
        # Smart Retry Logic for "Low Internet" / Network issues
        session = await db.testremainings.find_one({"mockInterviewSessionId": session_id})
        current_retries = session.get("retryCount", 0) if session else 0

        if current_retries < MAX_RETRIES:
            new_retry_count = current_retries + 1
            # Exponential backoff: 2m, 10m, 30m
            backoff_map = {1: 2, 2: 10, 3: 30}
            delay_mins = backoff_map.get(new_retry_count, 60)
            next_retry = datetime.now() + timedelta(minutes=delay_mins)
            
            print(f"[QUEUE] Scheduling retry #{new_retry_count} for {session_id} at {next_retry}")
            await db.testremainings.update_one(
                {"mockInterviewSessionId": session_id},
                {
                    "$set": {
                        "status": "RETRY_PENDING",
                        "retryCount": new_retry_count,
                        "nextRetryTime": next_retry,
                        "lastError": str(e)
                    }
                }
            )
        else:
            print(f"[QUEUE] Max retries reached for {session_id}. Marking as FAILED.")
            await db.testremainings.update_one(
                {"mockInterviewSessionId": session_id},
                {
                    "$set": {
                        "status": "FAILED",
                        "lastError": f"Max retries ({MAX_RETRIES}) reached. Last error: {str(e)}"
                    }
                }
            )
        
        traceback.print_exc() 

from fastapi import APIRouter
from db.mongodb import MongoDB
from bson import ObjectId
import json

router = APIRouter(prefix="/debug")

def serialize_doc(doc):
    """Recursively convert ObjectId to string for JSON serialization."""
    if doc is None:
        return None
    result = {}
    for k, v in doc.items():
        if isinstance(v, ObjectId):
            result[k] = str(v)
        elif isinstance(v, dict):
            result[k] = serialize_doc(v)
        elif isinstance(v, list):
            result[k] = [serialize_doc(i) if isinstance(i, dict) else (str(i) if isinstance(i, ObjectId) else i) for i in v]
        else:
            result[k] = v
    return result

@router.get("/session/{session_id:path}")
async def debug_session(session_id: str):
    session_id = session_id.strip()
    db = MongoDB.get_db()

    session = await db.interview_sessions.find_one({"sessionId": session_id})
    evaluation = await db.interview_evaluations.find_one({"sessionId": session_id})

    # List recent sessions
    recent_sessions = await db.interview_sessions.find({}, {"sessionId": 1}).sort("_id", -1).to_list(10)
    session_list = [s.get("sessionId") for s in recent_sessions]

    return {
        "searched_id": session_id,
        "session_found": session is not None,
        "session_status": session.get("status") if session else None,
        "evaluation_exists": evaluation is not None,
        "evaluation_keys": list(evaluation.keys()) if evaluation else None,
        "recent_session_ids_in_db": session_list
    }

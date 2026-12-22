from fastapi import APIRouter, Depends
from core.auth import get_current_user
import uuid

router = APIRouter(prefix="/api/random-connect", tags=["random-connect"])

# In-memory queue
_queue: list[dict] = []


@router.post("/start")
def start_random_connect(user_id: str = Depends(get_current_user)):
    session_id = f"rc-{uuid.uuid4().hex[:8]}"
    _queue.append({"userId": user_id, "sessionId": session_id})
    return {"sessionId": session_id, "status": "SEARCHING"}


@router.get("/status/{session_id}")
def random_connect_status(session_id: str, _: str = Depends(get_current_user)):
    # Prototype: always return SEARCHING
    return {"sessionId": session_id, "status": "SEARCHING", "callId": None}


@router.delete("/cancel/{session_id}")
def cancel_random_connect(session_id: str, _: str = Depends(get_current_user)):
    global _queue
    _queue = [q for q in _queue if q["sessionId"] != session_id]
    return {"success": True}

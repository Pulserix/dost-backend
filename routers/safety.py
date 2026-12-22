from fastapi import APIRouter, Depends
from sqlmodel import Session
from pydantic import BaseModel
from core.db import get_session
from core.auth import get_current_user

router = APIRouter(prefix="/api/safety", tags=["safety"])

# In-memory for prototype
_blocked: dict[str, set[str]] = {}  # user_id -> set of blocked user_ids


class ReportBody(BaseModel):
    reportedUserId: str
    reason: str
    description: str | None = None


class BlockBody(BaseModel):
    userId: str


@router.get("/resources")
def safety_resources(_: str = Depends(get_current_user)):
    return {"resources": [
        {"title": "iCall", "description": "Free counselling helpline", "phone": "9152987821"},
        {"title": "Vandrevala Foundation", "description": "24/7 mental health helpline", "phone": "1860-2662-345"},
        {"title": "Emergency", "description": "Police", "phone": "100"},
    ]}


@router.get("/blocked-users")
def blocked_users(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    ids = list(_blocked.get(user_id, set()))
    return {"blockedUsers": [{"userId": uid, "displayName": f"User {uid[:6]}"} for uid in ids]}


@router.post("/report")
def report_user(body: ReportBody, _: str = Depends(get_current_user)):
    return {"success": True}


@router.post("/block")
def block_user(body: BlockBody, user_id: str = Depends(get_current_user)):
    _blocked.setdefault(user_id, set()).add(body.userId)
    return {"success": True}


@router.delete("/unblock/{target_id}")
def unblock_user(target_id: str, user_id: str = Depends(get_current_user)):
    _blocked.get(user_id, set()).discard(target_id)
    return {"success": True}

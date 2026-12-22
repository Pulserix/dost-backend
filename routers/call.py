from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from pydantic import BaseModel
from core.db import get_session
from core.auth import get_current_user
from models.call import Call
from models.host import Host
from models.user import User
from models.wallet import Wallet, WalletTransaction
from datetime import datetime
import uuid

router = APIRouter(prefix="/api/call", tags=["call"])

RESERVE_MINUTES = 5  # reserve 5 min upfront


class CallRequestBody(BaseModel):
    hostId: str


class FeedbackBody(BaseModel):
    callId: str
    rating: int
    comment: str | None = None


@router.post("/request")
def request_call(body: CallRequestBody, session: Session = Depends(get_session),
                 user_id: str = Depends(get_current_user)):
    host = session.exec(select(Host).where(Host.user_id == body.hostId)).first()
    if not host:
        raise HTTPException(404, "Host not found")

    wallet = session.exec(select(Wallet).where(Wallet.user_id == user_id)).first()
    if not wallet:
        raise HTTPException(400, "Wallet not found")

    reserve = host.rate_per_minute * RESERVE_MINUTES
    available = wallet.total_balance - wallet.reserved_balance
    if available < reserve:
        raise HTTPException(400, "Insufficient balance")

    user = session.exec(select(User).where(User.uid == user_id)).first()
    call_id = f"call-{uuid.uuid4().hex[:8]}"
    call = Call(
        call_id=call_id,
        caller_id=user_id,
        caller_name=user.display_name if user else "",
        host_id=body.hostId,
        host_name=host.display_name,
        rate_per_minute_paise=host.rate_per_minute,
        state="REQUESTED",
    )
    wallet.reserved_balance += reserve
    session.add(call)
    session.add(WalletTransaction(user_id=user_id, type="RESERVE", amount=reserve,
                                   description=f"Reserved for call {call_id}"))
    session.add(wallet)
    session.commit()

    return {
        "callId": call_id,
        "state": "REQUESTED",
        "hostId": body.hostId,
        "hostName": host.display_name,
        "ratePerMinutePaise": host.rate_per_minute,
        "reservedBalancePaise": reserve,
    }


@router.get("/status/{call_id}")
def call_status(call_id: str, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    call = session.exec(select(Call).where(Call.call_id == call_id)).first()
    if not call:
        raise HTTPException(404, "Call not found")

    wallet = session.exec(select(Wallet).where(Wallet.user_id == call.caller_id)).first()
    remaining = (wallet.total_balance - wallet.reserved_balance) if wallet else 0

    return {
        "callId": call.call_id,
        "state": call.state,
        "hostId": call.host_id,
        "hostName": call.host_name,
        "callerId": call.caller_id,
        "callerName": call.caller_name,
        "ratePerMinutePaise": call.rate_per_minute_paise,
        "durationSeconds": call.duration_seconds,
        "accruedCostPaise": call.accrued_cost_paise,
        "remainingBalancePaise": remaining,
        "lowBalanceWarning": remaining < call.rate_per_minute_paise * 2,
    }


@router.post("/accept/{call_id}")
def accept_call(call_id: str, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    call = session.exec(select(Call).where(Call.call_id == call_id)).first()
    if not call:
        raise HTTPException(404, "Call not found")
    call.state = "ACTIVE"
    session.add(call)
    session.commit()
    return {"success": True, "state": "ACTIVE"}


@router.post("/end/{call_id}")
def end_call(call_id: str, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    call = session.exec(select(Call).where(Call.call_id == call_id)).first()
    if not call:
        raise HTTPException(404, "Call not found")
    call.state = "ENDED"
    call.ended_at = datetime.utcnow()

    # release reserved balance, deduct actual cost
    wallet = session.exec(select(Wallet).where(Wallet.user_id == call.caller_id)).first()
    if wallet:
        reserve = call.rate_per_minute_paise * RESERVE_MINUTES
        wallet.reserved_balance = max(0, wallet.reserved_balance - reserve)
        wallet.total_balance = max(0, wallet.total_balance - call.accrued_cost_paise)
        session.add(WalletTransaction(user_id=call.caller_id, type="DEBIT",
                                       amount=call.accrued_cost_paise,
                                       description=f"Call {call_id}"))
        session.add(wallet)

    session.add(call)
    session.commit()
    return {"success": True, "state": "ENDED", "durationSeconds": call.duration_seconds,
            "totalCostPaise": call.accrued_cost_paise}


@router.get("/receipt/{call_id}")
def call_receipt(call_id: str, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    call = session.exec(select(Call).where(Call.call_id == call_id)).first()
    if not call:
        raise HTTPException(404, "Call not found")
    return {
        "callId": call.call_id,
        "hostName": call.host_name,
        "durationSeconds": call.duration_seconds,
        "totalCostPaise": call.accrued_cost_paise,
        "ratePerMinutePaise": call.rate_per_minute_paise,
        "startedAt": call.created_at.isoformat(),
        "endedAt": call.ended_at.isoformat() if call.ended_at else None,
    }


@router.post("/feedback")
def submit_feedback(body: FeedbackBody, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    call = session.exec(select(Call).where(Call.call_id == body.callId)).first()
    if not call:
        raise HTTPException(404, "Call not found")
    call.caller_rating = body.rating
    call.caller_feedback = body.comment
    session.add(call)
    session.commit()
    return {"success": True}


@router.get("/history")
def call_history(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    calls = session.exec(select(Call).where(Call.caller_id == user_id)).all()
    return {"calls": [
        {
            "callId": c.call_id,
            "hostName": c.host_name,
            "durationSeconds": c.duration_seconds,
            "totalCostPaise": c.accrued_cost_paise,
            "state": c.state,
            "timestamp": c.created_at.isoformat(),
        } for c in reversed(calls)
    ]}

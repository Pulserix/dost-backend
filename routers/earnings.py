from fastapi import APIRouter, Depends
from sqlmodel import Session, select
from core.db import get_session
from core.auth import get_current_user
from models.call import Call

router = APIRouter(prefix="/api/earnings", tags=["earnings"])


@router.get("/dashboard")
def earnings_dashboard(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    calls = session.exec(select(Call).where(Call.host_id == user_id, Call.state == "ENDED")).all()
    total_paise = sum(c.accrued_cost_paise for c in calls)
    commission = int(total_paise * 0.30)
    net = total_paise - commission
    return {
        "totalEarningsPaise": total_paise,
        "commissionPaise": commission,
        "netEarningsPaise": net,
        "totalCalls": len(calls),
        "pendingPayoutPaise": net,
    }


@router.get("/history")
def earnings_history(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    calls = session.exec(select(Call).where(Call.host_id == user_id, Call.state == "ENDED")).all()
    return {"earnings": [
        {
            "callId": c.call_id,
            "callerName": c.caller_name,
            "durationSeconds": c.duration_seconds,
            "grossPaise": c.accrued_cost_paise,
            "netPaise": int(c.accrued_cost_paise * 0.70),
            "timestamp": c.created_at.isoformat(),
        } for c in reversed(calls)
    ]}


@router.get("/payout-account")
def payout_account(_: str = Depends(get_current_user)):
    # Prototype: return empty payout info
    return {"accountNumber": None, "ifscCode": None, "accountHolderName": None, "isSetup": False}


@router.post("/withdraw")
def request_withdrawal(_: str = Depends(get_current_user)):
    return {"success": True, "withdrawalId": "wd-mock-001", "status": "PENDING"}


@router.get("/withdrawal/{withdrawal_id}")
def withdrawal_status(withdrawal_id: str, _: str = Depends(get_current_user)):
    return {"withdrawalId": withdrawal_id, "status": "PENDING", "amountPaise": 0}

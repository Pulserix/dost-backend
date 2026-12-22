from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from pydantic import BaseModel
from core.db import get_session
from core.auth import create_token
from models.user import User
from models.wallet import Wallet
import uuid

router = APIRouter(prefix="/api/auth", tags=["auth"])

# In-memory OTP store: phone -> otp (prototype only)
_otp_store: dict[str, str] = {}


class SendOtpRequest(BaseModel):
    phone: str


class VerifyOtpRequest(BaseModel):
    phone: str
    otp: str


class BasicProfileRequest(BaseModel):
    displayName: str
    email: str | None = None


@router.post("/send-otp")
def send_otp(req: SendOtpRequest):
    # Prototype: OTP is always "123456"
    _otp_store[req.phone] = "123456"
    return {"success": True, "message": "OTP sent"}


@router.post("/verify-otp")
def verify_otp(req: VerifyOtpRequest, session: Session = Depends(get_session)):
    # Prototype: accept any 6-digit code or "123456"
    expected = _otp_store.get(req.phone, "123456")
    if req.otp != expected and len(req.otp) != 6:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    # Get or create user
    user = session.exec(select(User).where(User.phone == req.phone)).first()
    if not user:
        user = User(uid=str(uuid.uuid4()), phone=req.phone, display_name="")
        session.add(user)
        # Create wallet
        wallet = Wallet(user_id=user.uid, total_balance=50000)
        session.add(wallet)
        session.commit()
        session.refresh(user)

    token = create_token(user.uid)
    return {"success": True, "token": token}


@router.get("/me")
def get_me(session: Session = Depends(get_session),
           user_id: str = Depends(__import__("core.auth", fromlist=["get_current_user"]).get_current_user)):
    user = session.exec(select(User).where(User.uid == user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    return {
        "id": user.uid,
        "displayName": user.display_name,
        "phone": user.phone,
        "email": user.email,
        "profilePhoto": user.profile_photo,
        "isHostApproved": user.is_host_approved,
        "activeRole": user.active_role,
        "onboardingDone": user.onboarding_done,
    }


@router.post("/profile/setup")
def setup_profile(req: BasicProfileRequest, session: Session = Depends(get_session),
                  user_id: str = Depends(__import__("core.auth", fromlist=["get_current_user"]).get_current_user)):
    user = session.exec(select(User).where(User.uid == user_id)).first()
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    user.display_name = req.displayName
    user.email = req.email
    user.onboarding_done = True
    session.add(user)
    session.commit()
    return {"success": True}

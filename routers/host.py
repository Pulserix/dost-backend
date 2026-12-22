from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from pydantic import BaseModel
from core.db import get_session
from core.auth import get_current_user
from models.host import Host
from models.user import User
import json

router = APIRouter(prefix="/api/host", tags=["host"])


class HostProfileBody(BaseModel):
    displayName: str
    bio: str
    shortIntro: str
    categories: list[str]
    languages: list[str]


class HostIdentityBody(BaseModel):
    fullName: str
    idType: str
    idNumber: str


class HostPayoutBody(BaseModel):
    accountNumber: str
    ifscCode: str
    accountHolderName: str


class HostPricingBody(BaseModel):
    ratePerMinute: int


class HostAvailabilityBody(BaseModel):
    isOnline: bool


def _get_or_create_host(user_id: str, session: Session) -> Host:
    host = session.exec(select(Host).where(Host.user_id == user_id)).first()
    if not host:
        host = Host(user_id=user_id)
        session.add(host)
        session.commit()
        session.refresh(host)
    return host


@router.get("/application/status")
def application_status(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    return {
        "identityVerified": host.identity_verified,
        "payoutSetup": host.payout_setup,
        "termsAccepted": host.terms_accepted,
        "profileCompleted": host.profile_completed,
        "credentialsVerified": host.credentials_verified,
    }


@router.post("/profile/create")
def create_profile(body: HostProfileBody, session: Session = Depends(get_session),
                   user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.display_name = body.displayName
    host.bio = body.bio
    host.short_intro = body.shortIntro
    host.categories = json.dumps(body.categories)
    host.languages = json.dumps(body.languages)
    host.profile_completed = True
    session.add(host)
    session.commit()
    return {"success": True}


@router.put("/profile")
def update_profile(body: HostProfileBody, session: Session = Depends(get_session),
                   user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.display_name = body.displayName
    host.bio = body.bio
    host.short_intro = body.shortIntro
    host.categories = json.dumps(body.categories)
    host.languages = json.dumps(body.languages)
    session.add(host)
    session.commit()
    return {"success": True}


@router.get("/profile")
def get_profile(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    return {
        "userId": host.user_id,
        "displayName": host.display_name,
        "bio": host.bio,
        "shortIntro": host.short_intro,
        "profilePhoto": host.profile_photo,
        "categories": json.loads(host.categories),
        "languages": json.loads(host.languages),
        "ratePerMinute": host.rate_per_minute,
        "commissionPercent": host.commission_percent,
        "onlineStatus": host.online_status,
        "rating": host.rating,
        "reviewCount": host.review_count,
        "isIdentityVerified": host.is_identity_verified,
    }


@router.post("/identity/submit")
def submit_identity(body: HostIdentityBody, session: Session = Depends(get_session),
                    user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.identity_verified = True  # auto-approve for prototype
    host.is_identity_verified = True
    session.add(host)
    session.commit()
    return {"success": True}


@router.post("/payout/setup")
def setup_payout(body: HostPayoutBody, session: Session = Depends(get_session),
                 user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.payout_setup = True
    session.add(host)
    session.commit()
    return {"success": True}


@router.post("/application/submit")
def submit_application(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.terms_accepted = True
    host.application_submitted = True
    host.credentials_verified = True  # auto-approve for prototype
    host.profile_completed = True
    session.add(host)

    # Mark user as host-approved
    user = session.exec(select(User).where(User.uid == user_id)).first()
    if user:
        user.is_host_approved = True
        session.add(user)

    session.commit()
    return {"success": True}


@router.put("/pricing")
def update_pricing(body: HostPricingBody, session: Session = Depends(get_session),
                   user_id: str = Depends(get_current_user)):
    if body.ratePerMinute < 500 or body.ratePerMinute > 50000:
        raise HTTPException(400, "Rate must be between 500 and 50000 paise")
    host = _get_or_create_host(user_id, session)
    host.rate_per_minute = body.ratePerMinute
    session.add(host)
    session.commit()
    return {"success": True}


@router.put("/availability")
def update_availability(body: HostAvailabilityBody, session: Session = Depends(get_session),
                        user_id: str = Depends(get_current_user)):
    host = _get_or_create_host(user_id, session)
    host.online_status = "ONLINE" if body.isOnline else "OFFLINE"
    session.add(host)
    session.commit()
    return {"success": True}

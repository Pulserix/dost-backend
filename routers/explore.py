from fastapi import APIRouter, Depends, Query
from sqlmodel import Session, select
from core.db import get_session
from core.auth import get_current_user
from models.host import Host
import json

router = APIRouter(prefix="/api/explore", tags=["explore"])


def host_to_dict(h: Host, full: bool = False) -> dict:
    base = {
        "userId": h.user_id,
        "displayName": h.display_name,
        "shortIntro": h.short_intro,
        "profilePhoto": h.profile_photo,
        "categories": json.loads(h.categories),
        "languages": json.loads(h.languages),
        "ratePerMinute": h.rate_per_minute,
        "onlineStatus": h.online_status,
        "rating": h.rating,
        "reviewCount": h.review_count,
        "isIdentityVerified": h.is_identity_verified,
    }
    if full:
        base["bio"] = h.bio
    return base


@router.get("/hosts")
def list_hosts(
    page: int = Query(1, ge=1),
    limit: int = Query(20, ge=1, le=100),
    category: str | None = None,
    language: str | None = None,
    max_rate: int | None = None,
    online_only: bool = False,
    session: Session = Depends(get_session),
    _: str = Depends(get_current_user),
):
    hosts = session.exec(select(Host).where(Host.profile_completed == True)).all()

    if online_only:
        hosts = [h for h in hosts if h.online_status == "ONLINE"]
    if category:
        hosts = [h for h in hosts if category in json.loads(h.categories)]
    if language:
        hosts = [h for h in hosts if language in json.loads(h.languages)]
    if max_rate:
        hosts = [h for h in hosts if h.rate_per_minute <= max_rate]

    total = len(hosts)
    start = (page - 1) * limit
    paged = hosts[start: start + limit]

    return {"hosts": [host_to_dict(h) for h in paged], "total": total, "page": page}


@router.get("/hosts/{host_id}")
def get_host(host_id: str, session: Session = Depends(get_session), _: str = Depends(get_current_user)):
    host = session.exec(select(Host).where(Host.user_id == host_id)).first()
    if not host:
        from fastapi import HTTPException
        raise HTTPException(status_code=404, detail="Host not found")
    return host_to_dict(host, full=True)

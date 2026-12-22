from sqlmodel import SQLModel, Field
from typing import Optional


class Host(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(unique=True, index=True)
    display_name: str = ""
    bio: str = ""
    short_intro: str = ""
    profile_photo: Optional[str] = None
    categories: str = "[]"       # JSON string list
    languages: str = "[]"        # JSON string list
    rate_per_minute: int = 2000  # paise
    commission_percent: int = 30
    online_status: str = "OFFLINE"
    rating: float = 0.0
    review_count: int = 0
    is_identity_verified: bool = False
    # application steps
    identity_verified: bool = False
    payout_setup: bool = False
    terms_accepted: bool = False
    profile_completed: bool = False
    credentials_verified: bool = False
    application_submitted: bool = False

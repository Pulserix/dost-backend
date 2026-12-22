from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class Call(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    call_id: str = Field(unique=True, index=True)
    caller_id: str
    caller_name: str = ""
    host_id: str
    host_name: str = ""
    rate_per_minute_paise: int = 2000
    state: str = "REQUESTED"  # REQUESTED | ACTIVE | ENDED | DECLINED
    duration_seconds: int = 0
    accrued_cost_paise: int = 0
    created_at: datetime = Field(default_factory=datetime.utcnow)
    ended_at: Optional[datetime] = None
    caller_rating: Optional[int] = None
    caller_feedback: Optional[str] = None

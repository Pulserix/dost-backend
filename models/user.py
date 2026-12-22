from sqlmodel import SQLModel, Field
from typing import Optional


class User(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    uid: str = Field(unique=True, index=True)
    phone: str = Field(unique=True, index=True)
    display_name: str = ""
    email: Optional[str] = None
    profile_photo: Optional[str] = None
    is_host_approved: bool = False
    active_role: str = "CALLER"  # CALLER | HOST
    onboarding_done: bool = False

from sqlmodel import SQLModel, Field
from typing import Optional
from datetime import datetime


class Wallet(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(unique=True, index=True)
    total_balance: int = 0       # paise
    reserved_balance: int = 0    # paise


class WalletTransaction(SQLModel, table=True):
    id: Optional[int] = Field(default=None, primary_key=True)
    user_id: str = Field(index=True)
    type: str  # CREDIT | DEBIT | RESERVE | RELEASE
    amount: int  # paise
    description: str = ""
    created_at: datetime = Field(default_factory=datetime.utcnow)

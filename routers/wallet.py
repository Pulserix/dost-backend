from fastapi import APIRouter, Depends, HTTPException
from sqlmodel import Session, select
from pydantic import BaseModel
from core.db import get_session
from core.auth import get_current_user
from models.wallet import Wallet, WalletTransaction
import uuid

router = APIRouter(prefix="/api/wallet", tags=["wallet"])


class AddFundsBody(BaseModel):
    amountPaise: int


class VerifyPaymentBody(BaseModel):
    orderId: str
    paymentId: str
    signature: str


@router.get("")
def get_wallet(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    wallet = session.exec(select(Wallet).where(Wallet.user_id == user_id)).first()
    if not wallet:
        wallet = Wallet(user_id=user_id)
        session.add(wallet)
        session.commit()
        session.refresh(wallet)
    return {
        "totalBalance": wallet.total_balance,
        "availableBalance": wallet.total_balance - wallet.reserved_balance,
        "reservedBalance": wallet.reserved_balance,
        "currency": "INR",
    }


@router.get("/balance")
def get_balance(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    wallet = session.exec(select(Wallet).where(Wallet.user_id == user_id)).first()
    if not wallet:
        return {"totalBalance": 0, "availableBalance": 0, "reservedBalance": 0, "currency": "INR"}
    return {
        "totalBalance": wallet.total_balance,
        "availableBalance": wallet.total_balance - wallet.reserved_balance,
        "reservedBalance": wallet.reserved_balance,
        "currency": "INR",
    }


@router.post("/create-order")
def create_order(body: AddFundsBody, _: str = Depends(get_current_user)):
    # Prototype: return fake Razorpay order
    return {
        "orderId": f"order_{uuid.uuid4().hex[:16]}",
        "amountPaise": body.amountPaise,
        "currency": "INR",
        "keyId": "rzp_test_placeholder",
    }


@router.post("/verify-payment")
def verify_payment(body: VerifyPaymentBody, session: Session = Depends(get_session),
                   user_id: str = Depends(get_current_user)):
    # Prototype: always succeed, credit the wallet based on order
    # In prod: verify Razorpay signature here
    # For now we credit a fixed amount — client should pass amount separately in real impl
    amount = 50000  # default 500 INR in paise for prototype

    wallet = session.exec(select(Wallet).where(Wallet.user_id == user_id)).first()
    if not wallet:
        wallet = Wallet(user_id=user_id)
        session.add(wallet)

    wallet.total_balance += amount
    session.add(WalletTransaction(user_id=user_id, type="CREDIT", amount=amount,
                                   description=f"Razorpay {body.payment_id if hasattr(body,'payment_id') else body.paymentId}"))
    session.add(wallet)
    session.commit()
    return {"success": True}


@router.get("/transactions")
def transactions(session: Session = Depends(get_session), user_id: str = Depends(get_current_user)):
    txns = session.exec(select(WalletTransaction).where(WalletTransaction.user_id == user_id)).all()
    return {"transactions": [
        {
            "id": t.id,
            "type": t.type,
            "amountPaise": t.amount,
            "description": t.description,
            "createdAt": t.created_at.isoformat(),
        } for t in reversed(txns)
    ]}

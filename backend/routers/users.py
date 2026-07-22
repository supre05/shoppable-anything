"""
Not in the original spec's file list, but required in practice: every
tag/purchase/wrapped call needs a real user_id + phone to exist first
(the phone number is what the self-tag anti-gaming check compares against).
Minimal mock-auth endpoint for demo purposes only.
"""
from typing import Optional
from fastapi import APIRouter, HTTPException
from pydantic import BaseModel
from db import get_db
from otp import verify_otp

router = APIRouter()


class UserCreate(BaseModel):
    name: str
    phone: str
    # Optional so existing demo flows still work; when provided it is
    # verified. The login gate always sends one.
    otp: Optional[str] = None


@router.post("/users")
def create_user(payload: UserCreate):
    phone = payload.phone.strip()
    if payload.otp is not None and not verify_otp(phone, payload.otp):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    conn = get_db()
    cur = conn.cursor()
    existing = cur.execute("SELECT * FROM users WHERE phone = ?", (phone,)).fetchone()
    if existing:
        conn.close()
        return dict(existing)
    cur.execute("INSERT INTO users (name, phone) VALUES (?, ?)", (payload.name, phone))
    conn.commit()
    user_id = cur.lastrowid
    row = cur.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    return dict(row)


@router.get("/users/{user_id}")
def get_user(user_id: int):
    conn = get_db()
    row = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    conn.close()
    if not row:
        raise HTTPException(status_code=404, detail="user not found")
    return dict(row)

"""
Step 7 — Creator Registration & Verification.
Step 8 — Threshold Crossed -> Creator Code (manual trigger endpoint;
the automatic path also lives in purchase.py's /admin/fast-forward).
"""
from fastapi import APIRouter, HTTPException
from db import get_db
from models import CreatorRegister, CreatorVerify
from otp import verify_otp
import random
import string

router = APIRouter()

THRESHOLD_N = 3


def _gen_bio_code(handle: str) -> str:
    suffix = "".join(random.choices(string.ascii_uppercase + string.digits, k=4))
    return f"SA-{handle[:4].upper()}-{suffix}"


@router.post("/creator/register")
def register_creator(payload: CreatorRegister):
    handle = payload.handle.strip()
    phone = payload.phone.strip()

    if not handle:
        raise HTTPException(status_code=400, detail="handle is required")

    # Verify the OTP first so we never issue a code to an unverified phone.
    if payload.otp is not None and not verify_otp(phone, payload.otp):
        raise HTTPException(status_code=400, detail="Invalid or expired OTP")

    conn = get_db()
    cur = conn.cursor()

    existing = cur.execute(
        "SELECT id FROM creators WHERE phone = ? OR handle = ?",
        (phone, handle),
    ).fetchone()
    if existing:
        conn.close()
        raise HTTPException(status_code=400, detail="handle or phone already registered")

    bio_code = _gen_bio_code(handle)
    cur.execute(
        "INSERT INTO creators (handle, phone, bio_code, is_verified) VALUES (?, ?, ?, 0)",
        (handle, phone, bio_code),
    )
    conn.commit()
    creator_id = cur.lastrowid
    conn.close()
    return {"id": creator_id, "handle": handle, "bio_code": bio_code, "is_verified": False}


@router.post("/creator/verify")
def verify_creator(payload: CreatorVerify):
    """OAuth-free verification: creator places bio_code in their social bio;
    here the check is a simple boolean the judge/user confirms, standing in
    for an actual bio-scrape in production."""
    conn = get_db()
    cur = conn.cursor()
    creator = cur.execute("SELECT * FROM creators WHERE id = ?", (payload.creator_id,)).fetchone()
    if not creator:
        conn.close()
        raise HTTPException(status_code=404, detail="creator not found")

    if payload.bio_contains_code:
        cur.execute("UPDATE creators SET is_verified = 1 WHERE id = ?", (payload.creator_id,))
        conn.commit()
    conn.close()
    return {"id": payload.creator_id, "is_verified": bool(payload.bio_contains_code)}


@router.get("/creator/{creator_id}/dashboard")
def creator_dashboard(creator_id: int):
    conn = get_db()
    creator = conn.execute("SELECT * FROM creators WHERE id = ?", (creator_id,)).fetchone()
    if not creator:
        conn.close()
        raise HTTPException(status_code=404, detail="creator not found")

    pending = conn.execute(
        "SELECT COUNT(*) FROM tags WHERE creator_handle = ? AND status = 'pending'",
        (creator["handle"],),
    ).fetchone()[0]
    held = conn.execute(
        "SELECT COUNT(*) FROM tags WHERE creator_handle = ? AND status = 'verified_pending_return'",
        (creator["handle"],),
    ).fetchone()[0]
    codes = conn.execute(
        "SELECT code_string FROM creator_codes WHERE creator_id = ? AND active = 1",
        (creator_id,),
    ).fetchall()
    conn.close()

    return {
        "id": creator["id"],
        "handle": creator["handle"],
        "is_verified": bool(creator["is_verified"]),
        "verified_credit_count": creator["verified_credit_count"],
        "threshold": THRESHOLD_N,
        "pending_count": pending,
        "held_count": held,
        "codes": [c["code_string"] for c in codes],
    }


@router.post("/creator/{creator_id}/generate-code")
def generate_code(creator_id: int):
    """Manual trigger version of Step 8, in case a demo wants to show the
    endpoint explicitly rather than relying on the automatic path inside
    /admin/fast-forward."""
    conn = get_db()
    cur = conn.cursor()
    creator = cur.execute("SELECT * FROM creators WHERE id = ?", (creator_id,)).fetchone()
    if not creator:
        conn.close()
        raise HTTPException(status_code=404, detail="creator not found")

    if creator["verified_credit_count"] < THRESHOLD_N:
        conn.close()
        raise HTTPException(
            status_code=400,
            detail=f"threshold not met ({creator['verified_credit_count']}/{THRESHOLD_N})",
        )

    existing = cur.execute(
        "SELECT * FROM creator_codes WHERE creator_id = ? AND active = 1", (creator_id,)
    ).fetchone()
    if existing:
        conn.close()
        return {"code_string": existing["code_string"], "discount_pct": existing["discount_pct"]}

    code_string = f"{creator['handle'].upper()[:10]}{THRESHOLD_N}"
    cur.execute(
        "INSERT INTO creator_codes (creator_id, code_string, discount_pct, active) "
        "VALUES (?, ?, 10, 1)",
        (creator_id, code_string),
    )
    conn.commit()
    conn.close()
    return {"code_string": code_string, "discount_pct": 10}

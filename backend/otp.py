"""
Lightweight OTP store for phone verification (customer login + creator
registration).

Hackathon/demo mode: there is no SMS gateway. `request_otp()` generates a
6-digit code, stores it in-process keyed by phone, prints it to the server
console, and the request endpoint returns it in the response so the UI can
show a "dev OTP" banner. To go to real SMS later, keep these same functions
and swap the print/return for a provider call (Twilio/MSG91) — the API
contract (request -> verify) does not change.
"""
import random
import time

# phone -> {"code": str, "expires_at": float}
_STORE = {}

OTP_TTL_SECONDS = 300  # 5 minutes


def request_otp(phone: str) -> str:
    """Generate + store a fresh OTP for a phone number, return the code."""
    code = f"{random.randint(0, 999999):06d}"
    _STORE[phone] = {"code": code, "expires_at": time.time() + OTP_TTL_SECONDS}
    print(f"[OTP] {phone} -> {code} (valid {OTP_TTL_SECONDS}s)")
    return code


def verify_otp(phone: str, code: str) -> bool:
    """Check a submitted OTP. Consumes the code on success so it can't be
    replayed."""
    entry = _STORE.get(phone)
    if not entry:
        return False
    if time.time() > entry["expires_at"]:
        _STORE.pop(phone, None)
        return False
    if entry["code"] != str(code).strip():
        return False
    _STORE.pop(phone, None)  # single-use
    return True

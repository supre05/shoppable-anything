"""
Generic OTP request endpoint, shared by customer login and creator
registration. Verification happens inside the consuming endpoints
(/users, /creator/register) via otp.verify_otp so a code can only be spent
once and is bound to the action it authorizes.
"""
from fastapi import APIRouter
from pydantic import BaseModel

from otp import request_otp

router = APIRouter()


class OtpRequest(BaseModel):
    phone: str


@router.post("/otp/request")
def send_otp(payload: OtpRequest):
    code = request_otp(payload.phone.strip())
    # `dev_otp` is only returned because there is no real SMS gateway in the
    # demo. Remove this field (and rely on the SMS) when wiring a provider.
    return {"sent": True, "phone": payload.phone.strip(), "dev_otp": code}

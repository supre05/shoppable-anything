"""
Pydantic request/response models.
"""
from pydantic import BaseModel
from typing import Optional, List


class ProductOut(BaseModel):
    id: int
    name: str
    item_type: str
    price: float
    image_url: str
    similarity: Optional[float] = None  # populated only on /search results


class TagCreate(BaseModel):
    user_id: int
    product_id: int
    creator_handle: str


class TagOut(BaseModel):
    id: int
    user_id: int
    product_id: int
    creator_handle: str
    status: str
    created_at: str


class PurchaseCreate(BaseModel):
    user_id: int
    product_id: int
    creator_code: Optional[str] = None


class PurchaseOut(BaseModel):
    id: int
    user_id: int
    product_id: int
    creator_code_used: Optional[str]
    discount_applied_pct: int
    tag_converted: bool
    message: str


class CreatorRegister(BaseModel):
    handle: str
    phone: str
    # OTP verifying the creator owns this phone number. Optional so the
    # seed/demo path still works, but the UI always sends it.
    otp: Optional[str] = None


class CreatorVerify(BaseModel):
    creator_id: int
    # In production this would be a real bio scrape; here the judge/user
    # just confirms the code is present (no OAuth, no scraping dependency).
    bio_contains_code: bool


class CreatorDashboardOut(BaseModel):
    id: int
    handle: str
    is_verified: bool
    verified_credit_count: int
    pending_count: int
    held_count: int
    codes: List[str]


class WrappedOut(BaseModel):
    user_id: int
    unlocked: bool
    purchases_count: int
    tags_given_count: int
    verifications_received_count: int
    most_tagged_creators: List[dict]
    style_circle_nodes: List[dict]
    style_circle_edges: List[dict]

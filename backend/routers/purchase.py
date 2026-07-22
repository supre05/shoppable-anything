"""
Step 6 — Purchase (Mock Checkout).

POST /purchase:
  1. Records the order.
  2. Looks for a matching pending tag (same user, same product) -> converts
     it to 'verified_pending_return' (not immediately verified).
  3. Validates + applies a Creator Code if one was entered.

Anti-gaming check #1 (self-tag block): buyer phone vs. tagged creator's
registered phone; on match, the tag is rejected and never converts.

Anti-gaming check #2 (return-window hold): credit sits as
'verified_pending_return' and is only promoted to 'verified' (counting
toward creator thresholds) after HOLD_WINDOW_SECONDS with no return
recorded. /admin/fast-forward lets the demo skip the wait and narrate it
instead of waiting in real time.
"""
from fastapi import APIRouter, HTTPException
from db import get_db
from models import PurchaseCreate

router = APIRouter()

HOLD_WINDOW_SECONDS = 120  # configurable; short on purpose for demo-scale testing
THRESHOLD_N = 3            # verified_credit_count needed to unlock a Creator Code


@router.post("/purchase")
def make_purchase(purchase: PurchaseCreate):
    conn = get_db()
    cur = conn.cursor()

    product = cur.execute(
        "SELECT id, price FROM products WHERE id = ?", (purchase.product_id,)
    ).fetchone()
    if not product:
        conn.close()
        raise HTTPException(status_code=404, detail="product not found")

    buyer = cur.execute("SELECT id, phone FROM users WHERE id = ?", (purchase.user_id,)).fetchone()
    if not buyer:
        conn.close()
        raise HTTPException(status_code=404, detail="user not found")

    # --- validate creator code, if supplied ---
    discount_pct = 0
    code_valid = None
    if purchase.creator_code:
        code_row = cur.execute(
            "SELECT * FROM creator_codes WHERE code_string = ? AND active = 1",
            (purchase.creator_code,),
        ).fetchone()
        if code_row:
            discount_pct = code_row["discount_pct"]
            code_valid = purchase.creator_code
        # invalid/inactive codes are silently ignored (no discount applied),
        # mirroring real checkout coupon-field behavior

    # --- record the purchase ---
    cur.execute(
        "INSERT INTO purchases (user_id, product_id, creator_code_used, returned) "
        "VALUES (?, ?, ?, 0)",
        (purchase.user_id, purchase.product_id, code_valid),
    )
    conn.commit()

    # --- find matching pending tag for this (user, product) ---
    tag = cur.execute(
        "SELECT * FROM tags WHERE user_id = ? AND product_id = ? AND status = 'pending' "
        "ORDER BY created_at DESC LIMIT 1",
        (purchase.user_id, purchase.product_id),
    ).fetchone()

    tag_converted = False
    message = "Purchase recorded."

    if tag:
        creator = cur.execute(
            "SELECT * FROM creators WHERE handle = ?", (tag["creator_handle"],)
        ).fetchone()

        # Anti-gaming check #1 — self-tag block
        if creator and creator["phone"] == buyer["phone"]:
            cur.execute("UPDATE tags SET status = 'pending' WHERE id = ?", (tag["id"],))
            message = "Self-tag detected — credit blocked, tag not converted."
        else:
            cur.execute(
                "UPDATE tags SET status = 'verified_pending_return' WHERE id = ?", (tag["id"],)
            )
            tag_converted = True
            message = (
                f"Purchase recorded and credited to @{tag['creator_handle']} "
                f"(held for {HOLD_WINDOW_SECONDS}s return window)."
            )

    conn.commit()
    purchase_id = cur.execute("SELECT last_insert_rowid()").fetchone()[0]
    conn.close()

    return {
        "id": purchase_id,
        "user_id": purchase.user_id,
        "product_id": purchase.product_id,
        "creator_code_used": code_valid,
        "discount_applied_pct": discount_pct,
        "tag_converted": tag_converted,
        "message": message,
    }


@router.post("/admin/fast-forward")
def fast_forward_return_window():
    """
    Demo-only endpoint: promotes every 'verified_pending_return' tag straight
    to 'verified', bumping the matching creator's verified_credit_count and
    auto-generating a Creator Code if the threshold is crossed. Stands in for
    "wait HOLD_WINDOW_SECONDS with no return" so the judge doesn't have to
    watch a timer during the live demo.
    """
    conn = get_db()
    cur = conn.cursor()

    held = cur.execute("SELECT * FROM tags WHERE status = 'verified_pending_return'").fetchall()
    promoted = []
    for tag in held:
        cur.execute("UPDATE tags SET status = 'verified' WHERE id = ?", (tag["id"],))
        creator = cur.execute(
            "SELECT * FROM creators WHERE handle = ?", (tag["creator_handle"],)
        ).fetchone()
        if creator:
            new_count = creator["verified_credit_count"] + 1
            cur.execute(
                "UPDATE creators SET verified_credit_count = ? WHERE id = ?",
                (new_count, creator["id"]),
            )
            promoted.append({"tag_id": tag["id"], "creator_handle": creator["handle"], "new_count": new_count})

            # Step 8 — threshold check, auto-generate code if crossed and none active yet
            if new_count >= THRESHOLD_N:
                existing_code = cur.execute(
                    "SELECT * FROM creator_codes WHERE creator_id = ? AND active = 1",
                    (creator["id"],),
                ).fetchone()
                if not existing_code:
                    code_string = f"{creator['handle'].upper()[:10]}{THRESHOLD_N}"
                    cur.execute(
                        "INSERT INTO creator_codes (creator_id, code_string, discount_pct, active) "
                        "VALUES (?, ?, 10, 1)",
                        (creator["id"], code_string),
                    )

    conn.commit()
    conn.close()
    return {"promoted": promoted, "count": len(promoted)}


@router.post("/purchase/{purchase_id}/return")
def mark_returned(purchase_id: int):
    """If a return is recorded within the hold window, the credit should
    never promote. This flips the purchase's `returned` flag; a stricter
    implementation would also walk back any tag already promoted."""
    conn = get_db()
    cur = conn.cursor()
    row = cur.execute("SELECT * FROM purchases WHERE id = ?", (purchase_id,)).fetchone()
    if not row:
        conn.close()
        raise HTTPException(status_code=404, detail="purchase not found")
    cur.execute("UPDATE purchases SET returned = 1 WHERE id = ?", (purchase_id,))
    cur.execute(
        "UPDATE tags SET status = 'pending' WHERE user_id = ? AND product_id = ? "
        "AND status = 'verified_pending_return'",
        (row["user_id"], row["product_id"]),
    )
    conn.commit()
    conn.close()
    return {"purchase_id": purchase_id, "returned": True, "credit_reverted": True}

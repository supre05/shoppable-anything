"""
Step 5 — Give Credit.

POST /tags creates a pending tag row. Free-typed creator_handle only —
no scraping, no external API dependency. Credit is inert until Step 6
(purchase) converts it.
"""
from fastapi import APIRouter, HTTPException
from db import get_db
from models import TagCreate

router = APIRouter()


@router.post("/tags")
def create_tag(tag: TagCreate):
    conn = get_db()
    cur = conn.cursor()

    product = cur.execute("SELECT id FROM products WHERE id = ?", (tag.product_id,)).fetchone()
    if not product:
        conn.close()
        raise HTTPException(status_code=404, detail="product not found")

    cur.execute(
        "INSERT INTO tags (user_id, product_id, creator_handle, status) "
        "VALUES (?, ?, ?, 'pending')",
        (tag.user_id, tag.product_id, tag.creator_handle.strip().lstrip("@")),
    )
    conn.commit()
    tag_id = cur.lastrowid
    row = cur.execute("SELECT * FROM tags WHERE id = ?", (tag_id,)).fetchone()
    conn.close()
    return dict(row)


@router.get("/tags/product/{product_id}")
def tags_for_product(product_id: int):
    """Used by the (non-BART) product page to show raw tag activity if wanted."""
    conn = get_db()
    rows = conn.execute(
        "SELECT * FROM tags WHERE product_id = ? ORDER BY created_at DESC", (product_id,)
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]

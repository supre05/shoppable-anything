from fastapi import APIRouter
from db import get_db

router = APIRouter()


@router.get("/products")
def list_products():
    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, item_type, price, image_url FROM products"
    ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


@router.get("/products/{product_id}")
def get_product(product_id: int):
    conn = get_db()
    row = conn.execute(
        "SELECT id, name, item_type, price, image_url FROM products WHERE id = ?",
        (product_id,),
    ).fetchone()
    conn.close()
    if not row:
        return {"error": "not found"}
    return dict(row)

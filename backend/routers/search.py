"""
Step 3 — Visual Similarity Search (CLIP Embeddings).

POST /search receives an uploaded image, encodes it with CLIP, compares it
via cosine similarity against every precomputed product embedding, and
returns the top-N matches ranked by similarity score. Also runs a
lightweight zero-shot item-type classification so the frontend can show
"detected: top, bag" chips before results render.
"""
from fastapi import APIRouter, UploadFile, File, Query
from PIL import Image
import io

from db import get_db
from embeddings import (
    embed_image_from_bytes,
    deserialize_vector,
    cosine_similarity,
    detect_item_types,
)

router = APIRouter()


@router.post("/search")
async def search(file: UploadFile = File(...), top_n: int = Query(default=8, le=20)):
    image_bytes = await file.read()

    query_vec = embed_image_from_bytes(image_bytes)

    # Zero-shot item-type detection (Step 3 "multi-item visibility upgrade")
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")
    detections = detect_item_types(img, top_k=3)

    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, item_type, price, image_url, embedding_vector FROM products"
    ).fetchall()
    conn.close()

    results = []
    for row in rows:
        if not row["embedding_vector"]:
            continue
        product_vec = deserialize_vector(row["embedding_vector"])
        score = cosine_similarity(query_vec, product_vec)
        results.append(
            {
                "id": row["id"],
                "name": row["name"],
                "item_type": row["item_type"],
                "price": row["price"],
                "image_url": row["image_url"],
                "similarity": round(score, 4),
            }
        )

    results.sort(key=lambda r: r["similarity"], reverse=True)

    return {
        "detections": detections,     # e.g. [{"label": "top", "score": 0.31}, ...]
        "results": results[:top_n],
    }

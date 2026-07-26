"""
Step 3 — Visual Similarity Search.

POST /search receives an uploaded image and finds matching catalog products
per garment, not per whole-image blend.

Pipeline:
  1. OWL-ViT (open-vocabulary detector) finds bounding boxes for each
     garment type present in the photo ("top", "bottom", "dress", "bag",
     "shoes"), each with its own confidence score.
  2. Each box is cropped out of the original image.
  3. Each crop is embedded independently with CLIP and compared via cosine
     similarity against the product catalog, so a multi-item outfit photo
     (top + pants + shoes) returns separate, correctly-typed matches for
     each item instead of one blended whole-image match.
  4. If OWL-ViT finds nothing (e.g. an unusual photo/angle), the pipeline
     falls back to the old whole-image CLIP search so results are never
     empty.

The response shape is unchanged from before ({"detections": [...],
"results": [...]}) so the existing frontend (DetectionOverlay, item_type
filter chips) works without modification.
"""
from fastapi import APIRouter, UploadFile, File, Query
from PIL import Image
import io

from db import get_db
from embeddings import (
    embed_image,
    embed_image_from_bytes,
    deserialize_vector,
    cosine_similarity,
)
from detection import detect_garments, crop

router = APIRouter()


def _search_catalog(query_vec, rows, item_type_filter=None, top_n=8):
    results = []
    for row in rows:
        if not row["embedding_vector"]:
            continue
        if item_type_filter and row["item_type"] != item_type_filter:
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
    return results[:top_n]


@router.post("/search")
async def search(file: UploadFile = File(...), top_n: int = Query(default=8, le=20)):
    image_bytes = await file.read()
    img = Image.open(io.BytesIO(image_bytes)).convert("RGB")

    conn = get_db()
    rows = conn.execute(
        "SELECT id, name, item_type, price, image_url, embedding_vector FROM products"
    ).fetchall()
    conn.close()

    garments = detect_garments(img)

    if not garments:
        # Fallback: no garment detected (unusual angle/occlusion) — behave
        # like the old whole-image search so we never return nothing.
        query_vec = embed_image_from_bytes(image_bytes)
        results = _search_catalog(query_vec, rows, top_n=top_n)
        return {"detections": [], "results": results}

    detections = []
    all_results = []
    seen_product_ids = set()

    # Give each garment a fair share of the requested result count, biased
    # toward however many distinct garments were actually found.
    per_item_n = max(2, top_n // len(garments))

    for garment in garments:
        crop_img = crop(img, garment["box"])
        crop_vec = embed_image(crop_img)

        matches = _search_catalog(
            crop_vec, rows, item_type_filter=garment["label"], top_n=per_item_n
        )
        # If nothing of that exact type is in the catalog, don't force a
        # mismatched result — fall back to an unfiltered search on this crop.
        if not matches:
            matches = _search_catalog(crop_vec, rows, top_n=per_item_n)

        detections.append({"label": garment["label"], "score": round(garment["score"], 3)})

        for m in matches:
            if m["id"] in seen_product_ids:
                continue
            seen_product_ids.add(m["id"])
            all_results.append(m)

    all_results.sort(key=lambda r: r["similarity"], reverse=True)

    return {
        "detections": detections,      # e.g. [{"label": "top", "score": 0.41}, ...]
        "results": all_results[:top_n],
    }

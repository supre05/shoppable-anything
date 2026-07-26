"""
CLIP embedding utilities.

Model: sentence-transformers wrapper around CLIP ViT-B/32 (open-clip family).
CPU inference, no training required — matches the "Visual Search" row in
the tech stack table.

Used for:
  1. One-time precompute of a vector per catalog product (seed time).
  2. Encoding an uploaded screenshot at query time (POST /search).
  3. Lightweight zero-shot item-type labeling ("detected: top, bag") using
     CLIP's native text-image similarity instead of a separate detector —
     kept simple on purpose for hackathon scope.
"""
import json
import io
import numpy as np
import requests
from PIL import Image
from functools import lru_cache

_MODEL = None

ITEM_TYPE_LABELS = ["top", "bottom", "dress", "bag", "shoes", "accessory"]


def get_model():
    """Lazy-load the CLIP model once per process."""
    global _MODEL
    if _MODEL is None:
        from sentence_transformers import SentenceTransformer
        _MODEL = SentenceTransformer("clip-ViT-B-32")
    return _MODEL


def embed_image(image: Image.Image) -> np.ndarray:
    model = get_model()
    vec = model.encode(image, convert_to_numpy=True, normalize_embeddings=True)
    return vec


def embed_image_from_url(url: str) -> np.ndarray:
    resp = requests.get(url, timeout=10)
    resp.raise_for_status()
    img = Image.open(io.BytesIO(resp.content)).convert("RGB")
    return embed_image(img)


def embed_image_from_bytes(data: bytes) -> np.ndarray:
    img = Image.open(io.BytesIO(data)).convert("RGB")
    return embed_image(img)


def embed_image_from_path(path: str) -> np.ndarray:
    img = Image.open(path).convert("RGB")
    return embed_image(img)


def serialize_vector(vec: np.ndarray) -> str:
    return json.dumps(vec.tolist())


def deserialize_vector(text: str) -> np.ndarray:
    return np.array(json.loads(text), dtype=np.float32)


def cosine_similarity(a: np.ndarray, b: np.ndarray) -> float:
    a_n = a / (np.linalg.norm(a) + 1e-8)
    b_n = b / (np.linalg.norm(b) + 1e-8)
    return float(np.dot(a_n, b_n))


@lru_cache(maxsize=1)
def get_label_text_embeddings():
    """Precompute text embeddings for the item_type zero-shot labels."""
    model = get_model()
    prompts = [f"a photo of a {label}" for label in ITEM_TYPE_LABELS]
    vecs = model.encode(prompts, convert_to_numpy=True, normalize_embeddings=True)
    return dict(zip(ITEM_TYPE_LABELS, vecs))


def detect_item_types(image: Image.Image, top_k: int = 2):
    """
    Zero-shot classification of the uploaded image against ITEM_TYPE_LABELS.
    Returns a simple list of {label, score} — a full bounding-box detector is
    out of scope for the hackathon build, so this gives a whole-image label
    set that DetectionOverlay.jsx renders as chips over the image
    (documented simplification vs. true per-region bounding boxes).
    """
    img_vec = embed_image(image)
    label_vecs = get_label_text_embeddings()
    scores = {label: cosine_similarity(img_vec, vec) for label, vec in label_vecs.items()}
    ranked = sorted(scores.items(), key=lambda kv: kv[1], reverse=True)
    return [{"label": label, "score": round(score, 3)} for label, score in ranked[:top_k]]
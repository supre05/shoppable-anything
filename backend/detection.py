"""
Garment detection using a YOLOv8 model fine-tuned on DeepFashion2 (13 native
classes), remapped down to this project's 6 catalog categories at inference
time only.

Replaces the old OWL-ViT open-vocabulary detector. Keeps the exact same
output interface — a list of {"label", "score", "box"} dicts — so
`search.py` (and anything else importing from this module) requires no
changes.

Why name-based mapping instead of a fixed class-index dict:
The model was trained on all 13 original DeepFashion2 classes (not
remapped — see remap_classes.py, which is a *separate*, unused-for-this-
model script for a different 6-class training run). Ultralytics stores the
class-index -> class-name mapping used during training inside the
checkpoint itself (`model.names`), and that index order depends on
whatever data.yaml was used at training time. Hardcoding "index 7 = skirt"
would silently break if that order ever differs. Instead we hardcode the
mapping by class *name* (stable, human-readable, matches DeepFashion2's
standard category names) and resolve it against `model.names` at load
time. If any class name shows up that we don't recognize, it's logged
once and skipped rather than mis-mapped.
"""
from PIL import Image

# DeepFashion2's 13 standard category names -> this project's 6 catalog
# categories (top, bottom, dress, bag, shoes, accessory).
DF2_NAME_TO_CATALOG = {
    "short sleeve top": "top",
    "long sleeve top": "top",
    "short sleeve outwear": "top",
    "long sleeve outwear": "top",
    "vest": "top",
    "sling": "top",
    "shorts": "bottom",
    "trousers": "bottom",
    "skirt": "bottom",
    "short sleeve dress": "dress",
    "long sleeve dress": "dress",
    "vest dress": "dress",
    "sling dress": "dress",
}

# Canonical output labels (used elsewhere in the app: item_type filtering,
# frontend chips, etc). bag/shoes/accessory have no DF2 training examples
# yet (per remap_classes.py notes) so they never appear from this model,
# but they stay in the catalog's vocabulary for anything downstream that
# enumerates it.
ITEM_TYPE_LABELS = ["top", "bottom", "dress", "bag", "shoes", "accessory"]

WEIGHTS_PATH = "best.pt"

# Minimum detector confidence to keep a box.
SCORE_THRESHOLD = 0.25

_MODEL = None
_CLASS_ID_TO_CATALOG = None  # built once from model.names at load time
_WARNED_UNMAPPED = set()


def _get_model():
    global _MODEL, _CLASS_ID_TO_CATALOG
    if _MODEL is None:
        from ultralytics import YOLO

        _MODEL = YOLO(WEIGHTS_PATH)
        _CLASS_ID_TO_CATALOG = {}
        for class_id, raw_name in _MODEL.names.items():
            name = raw_name.strip().lower()
            catalog_label = DF2_NAME_TO_CATALOG.get(name)
            if catalog_label is None:
                # Not one of the 13 DF2 names we know how to map (or
                # already a catalog name like "bag"/"shoes"/"accessory"
                # from a future fine-tuning pass) — pass through as-is if
                # it's already a recognized catalog label, else skip.
                if name in ITEM_TYPE_LABELS:
                    catalog_label = name
                else:
                    print(f"[detection.py] warning: unmapped YOLO class '{raw_name}' (id={class_id}), detections of this class will be dropped")
                    continue
            _CLASS_ID_TO_CATALOG[class_id] = catalog_label
    return _MODEL


def detect_garments(image: Image.Image, score_threshold: float = SCORE_THRESHOLD, max_items: int = 6):
    """
    Runs the YOLOv8 garment detector against `image`.

    Returns a list of dicts:
      {"label": "top", "score": 0.41, "box": (x0, y0, x1, y1)}
    sorted by score descending, deduplicated so near-identical overlapping
    boxes for the same catalog label don't produce duplicate crops.
    """
    model = _get_model()

    results = model.predict(image, conf=score_threshold, verbose=False)[0]

    detections = []
    for box in results.boxes:
        class_id = int(box.cls.item())
        catalog_label = _CLASS_ID_TO_CATALOG.get(class_id)
        if catalog_label is None:
            continue  # unmapped class (already warned once at load time)

        score = float(box.conf.item())
        x0, y0, x1, y1 = [float(v) for v in box.xyxy[0].tolist()]
        x0, y0 = max(0, x0), max(0, y0)
        x1, y1 = min(image.width, x1), min(image.height, y1)
        if x1 - x0 < 10 or y1 - y0 < 10:
            continue  # degenerate box, skip

        detections.append({"label": catalog_label, "score": score, "box": (x0, y0, x1, y1)})

    detections.sort(key=lambda d: d["score"], reverse=True)
    # Dedupe boxes that collapse onto the same catalog label after
    # remapping (e.g. "vest" and "sling" both -> "top" firing on the same
    # torso region) since two different DF2 classes can now mean the same
    # catalog item.
    detections = _dedupe_overlapping(detections, cross_label=True)
    return detections[:max_items]


def _iou(a, b):
    ax0, ay0, ax1, ay1 = a
    bx0, by0, bx1, by1 = b
    ix0, iy0 = max(ax0, bx0), max(ay0, by0)
    ix1, iy1 = min(ax1, bx1), min(ay1, by1)
    inter = max(0, ix1 - ix0) * max(0, iy1 - iy0)
    if inter == 0:
        return 0.0
    area_a = (ax1 - ax0) * (ay1 - ay0)
    area_b = (bx1 - bx0) * (by1 - by0)
    return inter / (area_a + area_b - inter)


def _dedupe_overlapping(detections, iou_threshold: float = 0.6, cross_label: bool = False):
    """Keep highest-scoring box per overlapping cluster.

    cross_label=True also collapses overlapping boxes that ended up with
    *different* labels after remapping (e.g. "vest" vs "sling" both -> "top"
    on the same region) since detections are already sorted by score
    descending, so the first one seen per region wins.
    """
    kept = []
    for det in detections:
        if any(
            (cross_label or det["label"] == k["label"]) and _iou(det["box"], k["box"]) > iou_threshold
            for k in kept
        ):
            continue
        kept.append(det)
    return kept


def crop(image: Image.Image, box) -> Image.Image:
    x0, y0, x1, y1 = box
    return image.crop((int(x0), int(y0), int(x1), int(y1)))
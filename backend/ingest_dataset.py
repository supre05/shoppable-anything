"""
Build the CLIP search dataset from YOUR OWN images, ahead of running the app.

WHY THIS EXISTS
---------------
Out of the box the catalog is seeded with placeholder images (seed_data.py),
so visual search has nothing meaningful to match against. This script lets you
drop real product photos into backend/dataset/, describe them in a small
catalog.json, and precompute a CLIP embedding for each so that at query time
POST /search compares an uploaded screenshot against a real inventory.

HOW TO USE  (see the step-by-step in README / the chat for full detail)
------------------------------------------------------------------------
1. Put image files in  backend/dataset/   (jpg / jpeg / png / webp).
2. Create             backend/dataset/catalog.json   describing them, e.g.:

     [
       {"file": "red_dress.jpg",  "name": "Scarlet Slip Dress", "item_type": "top",    "price": 2499},
       {"file": "white_kicks.png","name": "Court Sneakers",     "item_type": "shoes",  "price": 3299}
     ]

   item_type should be one of: top, bottom, dress, bag, shoes
   (If you omit catalog.json the script auto-discovers every image, guesses
    item_type from the filename, and uses a default price — good enough to try
    things quickly, but a catalog.json gives clean names/prices.)

3. From the backend/ folder, run:

     python ingest_dataset.py            # add these products to the catalog
     python ingest_dataset.py --reset    # wipe existing products first

The images are served by the API at /api/dataset/<file>, so they render in the
frontend exactly like any other product.
"""
import argparse
import json
import os
import sys

from db import get_db, init_db
from embeddings import embed_image_from_path, serialize_vector

DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")
CATALOG_PATH = os.path.join(DATASET_DIR, "catalog.json")
IMAGE_EXTS = (".jpg", ".jpeg", ".png", ".webp")
VALID_TYPES = {"top", "bottom", "dress", "bag", "shoes"}


def _guess_type(filename: str) -> str:
    name = filename.lower()
    if any(k in name for k in ("shoe", "sneaker", "boot", "heel", "kick", "sandal")):
        return "shoes"
    if any(k in name for k in ("bag", "tote", "clutch", "backpack", "purse")):
        return "bag"
    if any(k in name for k in ("jean", "pant", "trouser", "skirt", "short", "bottom", "cargo")):
        return "bottom"
    if any(k in name for k in ("dress", "bodycon", "gown", "frock")):
        return "dress"
    return "top"


def _load_manifest():
    """Return a list of {file, name, item_type, price} entries."""
    if os.path.exists(CATALOG_PATH):
        with open(CATALOG_PATH, "r", encoding="utf-8") as f:
            entries = json.load(f)
        normalized = []
        for e in entries:
            fname = e["file"]
            normalized.append(
                {
                    "file": fname,
                    "name": e.get("name") or os.path.splitext(fname)[0].replace("_", " ").title(),
                    "item_type": (e.get("item_type") or _guess_type(fname)).lower(),
                    "price": float(e.get("price", 1999)),
                }
            )
        return normalized

    # No catalog.json -> auto-discover every image in the folder.
    print("No catalog.json found; auto-discovering images and guessing types.")
    discovered = []
    for fname in sorted(os.listdir(DATASET_DIR)):
        if fname.lower().endswith(IMAGE_EXTS):
            discovered.append(
                {
                    "file": fname,
                    "name": os.path.splitext(fname)[0].replace("_", " ").title(),
                    "item_type": _guess_type(fname),
                    "price": 1999.0,
                }
            )
    return discovered


def main():
    parser = argparse.ArgumentParser(description="Ingest a CLIP dataset from local images.")
    parser.add_argument("--reset", action="store_true", help="Delete existing products first.")
    args = parser.parse_args()

    os.makedirs(DATASET_DIR, exist_ok=True)
    init_db()

    entries = _load_manifest()
    if not entries:
        print(f"No images found in {DATASET_DIR}. Add some files (and optionally catalog.json) and re-run.")
        sys.exit(1)

    conn = get_db()
    cur = conn.cursor()

    if args.reset:
        # tags/purchases have FOREIGN KEY(product_id) -> products(id) with
        # PRAGMA foreign_keys = ON, so any product that's ever been tagged
        # or purchased (e.g. during testing) blocks a plain DELETE. --reset
        # means "start over," so clear the dependents first, then products.
        cur.execute("DELETE FROM tags")
        cur.execute("DELETE FROM purchases")
        cur.execute("DELETE FROM products")
        conn.commit()
        print("Cleared existing products (and their tags/purchases).")

    added, skipped = 0, 0
    for e in entries:
        path = os.path.join(DATASET_DIR, e["file"])
        if not os.path.exists(path):
            print(f"  SKIP {e['file']} (file not found in dataset/)")
            skipped += 1
            continue
        if e["item_type"] not in VALID_TYPES:
            print(f"  WARN {e['file']}: item_type '{e['item_type']}' not in {sorted(VALID_TYPES)}; keeping anyway")

        try:
            vec = embed_image_from_path(path)
            vec_json = serialize_vector(vec)
        except Exception as ex:  # noqa: BLE001 - report and continue
            print(f"  ERROR embedding {e['file']}: {ex}")
            skipped += 1
            continue

        image_url = f"/api/dataset/{e['file']}"
        cur.execute(
            "INSERT INTO products (name, item_type, price, image_url, embedding_vector) "
            "VALUES (?, ?, ?, ?, ?)",
            (e["name"], e["item_type"], e["price"], image_url, vec_json),
        )
        added += 1
        print(f"  + {e['name']}  ({e['item_type']}, ₹{e['price']:.0f})")

    conn.commit()
    total = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    conn.close()
    print(f"\nDone. Added {added}, skipped {skipped}. Catalog now holds {total} products.")


if __name__ == "__main__":
    main()
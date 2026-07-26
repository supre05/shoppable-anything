"""
One-off script: turn Kaggle's "Fashion Product Images Dataset" styles.csv
into a catalog.json in the exact shape ingest_dataset.py expects, plus a
manifest of which image files you actually need to copy over (so you don't
have to move all 44K images — just the ~200 this script picks).

USAGE
-----
1. Download the dataset from Kaggle (paramaggarwal/fashion-product-images-small).
   Keep it OUTSIDE your project, e.g. ~/Downloads/fashion-dataset/
   (contains images/ and styles.csv)

2. Run this script, pointing it at styles.csv:

     python build_catalog_from_kaggle.py --csv ~/Downloads/fashion-dataset/styles.csv

   This writes two files into backend/dataset/:
     - catalog.json           (ready for ingest_dataset.py)
     - IMAGES_NEEDED.txt      (list of image filenames to copy)

3. Copy just those files from the Kaggle images/ folder into backend/dataset/:

     cd ~/Downloads/fashion-dataset
     while read f; do cp "images/$f" /path/to/project/backend/dataset/; done < \
       /path/to/project/backend/dataset/IMAGES_NEEDED.txt

4. From backend/, run:

     python ingest_dataset.py --reset

WHAT IT PICKS
-------------
Random-samples a fixed count per articleType (capped so no single item type
like "Tshirts" dominates), maps Kaggle's masterCategory/subCategory/articleType
onto your app's 5 item_types (top/bottom/dress/bag/shoes), and skips anything
outside apparel/footwear/bags (no watches, sunglasses, home goods, etc).
"""
import argparse
import csv
import json
import os
import random

DATASET_DIR = os.path.join(os.path.dirname(__file__), "dataset")

# Maps Kaggle's articleType -> your app's item_type.
# Only article types listed here are included; everything else (watches,
# sunglasses, belts, home goods, personal care, ...) is skipped entirely.
ARTICLE_TYPE_MAP = {
    # top
    "Tshirts": "top", "Shirts": "top", "Tops": "top", "Kurtas": "top",
    "Kurtis": "top", "Tunics": "top", "Sweatshirts": "top", "Sweaters": "top",
    "Jackets": "top",
    # bottom
    "Jeans": "bottom", "Trousers": "bottom", "Track Pants": "bottom",
    "Shorts": "bottom", "Leggings": "bottom", "Capris": "bottom",
    "Skirts": "bottom", "Jeggings": "bottom",
    # dress
    "Dresses": "dress", "Jumpsuit": "dress",
    # shoes
    "Casual Shoes": "shoes", "Sports Shoes": "shoes", "Heels": "shoes",
    "Flip Flops": "shoes", "Sandals": "shoes", "Formal Shoes": "shoes",
    "Flats": "shoes", "Sports Sandals": "shoes",
    # bag
    "Handbags": "bag", "Backpacks": "bag", "Clutches": "bag",
    "Duffel Bag": "bag",
}

# Cap per articleType so e.g. "Tshirts" (7000+ rows) doesn't crowd out
# everything else in the sample.
MAX_PER_ARTICLE_TYPE = 12

# Roughly even budget across your 5 item_types so search results don't
# skew toward whichever category happened to have the most Kaggle rows.
TARGET_PER_ITEM_TYPE = 40

# Fake but plausible price range (Kaggle doesn't include prices), in the
# same unit (paise/cents-style integer) your seed data already uses.
PRICE_RANGE = (799, 4999)


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--csv", required=True, help="Path to Kaggle styles.csv")
    parser.add_argument("--seed", type=int, default=42, help="Random seed for reproducible sampling")
    args = parser.parse_args()

    random.seed(args.seed)
    os.makedirs(DATASET_DIR, exist_ok=True)

    with open(args.csv, encoding="utf-8", errors="replace") as f:
        rows = list(csv.DictReader(f))

    # Bucket eligible rows by articleType.
    by_article_type = {}
    for row in rows:
        item_type = ARTICLE_TYPE_MAP.get(row.get("articleType", ""))
        if not item_type:
            continue
        by_article_type.setdefault(row["articleType"], []).append(row)

    # Sample per articleType, capped, then group by item_type so we can
    # trim/pad toward TARGET_PER_ITEM_TYPE per bucket.
    picked_by_item_type = {t: [] for t in set(ARTICLE_TYPE_MAP.values())}
    for article_type, article_rows in by_article_type.items():
        random.shuffle(article_rows)
        item_type = ARTICLE_TYPE_MAP[article_type]
        picked_by_item_type[item_type].extend(article_rows[:MAX_PER_ARTICLE_TYPE])

    catalog = []
    images_needed = []
    for item_type, item_rows in picked_by_item_type.items():
        random.shuffle(item_rows)
        selected = item_rows[:TARGET_PER_ITEM_TYPE]
        for row in selected:
            filename = f"{row['id']}.jpg"
            name = row.get("productDisplayName", "").strip() or f"{row['baseColour']} {row['articleType']}"
            catalog.append(
                {
                    "file": filename,
                    "name": name,
                    "item_type": item_type,
                    "subcategory": row.get("articleType", "").lower(),
                    "price": random.randint(*PRICE_RANGE),
                }
            )
            images_needed.append(filename)

    catalog_path = os.path.join(DATASET_DIR, "catalog.json")
    with open(catalog_path, "w") as f:
        json.dump(catalog, f, indent=2)

    manifest_path = os.path.join(DATASET_DIR, "IMAGES_NEEDED.txt")
    with open(manifest_path, "w") as f:
        f.write("\n".join(images_needed) + "\n")

    print(f"Wrote {len(catalog)} products to {catalog_path}")
    for item_type in sorted(picked_by_item_type):
        count = min(len(picked_by_item_type[item_type]), TARGET_PER_ITEM_TYPE)
        print(f"  {item_type:8s} {count}")
    print(f"\nWrote {len(images_needed)} filenames to {manifest_path}")
    print("Next: copy those files from the Kaggle images/ folder into backend/dataset/,")
    print("then run:  python ingest_dataset.py --reset")


if __name__ == "__main__":
    main()

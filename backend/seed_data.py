"""
Seeds 15-20 mock fashion products + precomputes CLIP embeddings for each.
Run once at startup if the products table is empty.

NOTE: image_url values below use picsum.photos placeholders keyed by a
fixed seed so they're stable across runs. For a real demo, swap these for
actual fashion product photos (the CLIP matching quality is only as good
as the seed images) — the field is just a URL, so any hosted image works.
"""
from db import get_db
from embeddings import embed_image_from_url, serialize_vector

PRODUCTS = [
    {"name": "Classic White Sneakers", "item_type": "shoes", "price": 2499, "image_url": "https://picsum.photos/seed/shoes1/400"},
    {"name": "Chunky Trail Runners", "item_type": "shoes", "price": 3299, "image_url": "https://picsum.photos/seed/shoes2/400"},
    {"name": "Black Ankle Boots", "item_type": "shoes", "price": 3999, "image_url": "https://picsum.photos/seed/shoes3/400"},
    {"name": "Strappy Block Heels", "item_type": "shoes", "price": 2799, "image_url": "https://picsum.photos/seed/shoes4/400"},
    {"name": "Oversized Denim Jacket", "item_type": "top", "price": 3499, "image_url": "https://picsum.photos/seed/top1/400"},
    {"name": "Ribbed Crop Top", "item_type": "top", "price": 999, "image_url": "https://picsum.photos/seed/top2/400"},
    {"name": "Graphic Print Tee", "item_type": "top", "price": 799, "image_url": "https://picsum.photos/seed/top3/400"},
    {"name": "Satin Wrap Blouse", "item_type": "top", "price": 1799, "image_url": "https://picsum.photos/seed/top4/400"},
    {"name": "Oversized Hoodie", "item_type": "top", "price": 1999, "image_url": "https://picsum.photos/seed/top5/400"},
    {"name": "High-Rise Wide Leg Jeans", "item_type": "bottom", "price": 2299, "image_url": "https://picsum.photos/seed/bottom1/400"},
    {"name": "Pleated Mini Skirt", "item_type": "bottom", "price": 1499, "image_url": "https://picsum.photos/seed/bottom2/400"},
    {"name": "Cargo Parachute Pants", "item_type": "bottom", "price": 2599, "image_url": "https://picsum.photos/seed/bottom3/400"},
    {"name": "Bike Shorts", "item_type": "bottom", "price": 699, "image_url": "https://picsum.photos/seed/bottom4/400"},
    {"name": "Structured Tote Bag", "item_type": "bag", "price": 2999, "image_url": "https://picsum.photos/seed/bag1/400"},
    {"name": "Mini Crossbody Bag", "item_type": "bag", "price": 1599, "image_url": "https://picsum.photos/seed/bag2/400"},
    {"name": "Woven Straw Bag", "item_type": "bag", "price": 1299, "image_url": "https://picsum.photos/seed/bag3/400"},
    {"name": "Puffer Sling Bag", "item_type": "bag", "price": 1899, "image_url": "https://picsum.photos/seed/bag4/400"},
]

FAKE_CREATORS = [
    {"handle": "ravi_streetstyle", "phone": "+919800000001"},
    {"handle": "dana_kicks", "phone": "+919800000002"},
    {"handle": "minimalfitscasey", "phone": "+919800000003"},
]


def seed_if_empty():
    conn = get_db()
    cur = conn.cursor()
    count = cur.execute("SELECT COUNT(*) FROM products").fetchone()[0]
    if count == 0:
        print("Seeding products + computing CLIP embeddings (first run only)...")
        for p in PRODUCTS:
            try:
                vec = embed_image_from_url(p["image_url"])
                vec_json = serialize_vector(vec)
            except Exception as e:
                print(f"  WARN: could not embed {p['name']} ({e}); storing null vector")
                vec_json = None
            cur.execute(
                "INSERT INTO products (name, item_type, price, image_url, embedding_vector) "
                "VALUES (?, ?, ?, ?, ?)",
                (p["name"], p["item_type"], p["price"], p["image_url"], vec_json),
            )
        conn.commit()
        print(f"  Seeded {len(PRODUCTS)} products.")

    creator_count = cur.execute("SELECT COUNT(*) FROM creators").fetchone()[0]
    if creator_count == 0:
        for c in FAKE_CREATORS:
            cur.execute(
                "INSERT INTO creators (handle, phone, bio_code, is_verified) VALUES (?, ?, ?, 1)",
                (c["handle"], c["phone"], f"SA-{c['handle'][:4].upper()}"),
            )
        conn.commit()
        print(f"  Seeded {len(FAKE_CREATORS)} demo creators.")

    conn.close()

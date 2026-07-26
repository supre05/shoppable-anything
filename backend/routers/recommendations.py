"""
PageRank recommendation feed.

Standard "based on your purchases" recs score by CONTENT similarity (CLIP
embeddings of items you've bought). This endpoint scores by a different,
genuinely distinct signal: SOCIAL PROXIMITY in the tag graph you're already
building for Wrapped's Style Circle / Influence Rank.

How it works:
  1. Run Personalized PageRank restarted from the requesting user's own
     node over the shared tag graph (graph_utils.build_tag_graph). This
     gives every other node a score that decays with graph distance —
     your cousin scores high, your cousin's friend scores lower, a
     stranger ten hops away scores ~0.
  2. For every product OTHER users have purchased (excluding the
     requester's own purchases), sum the personalized-PageRank scores of
     everyone who bought it. A product one hop away outranks a product
     with more total buyers but no path back to you.
  3. Attach a human-readable "via @handle / via Name" explanation using
     whichever purchaser contributed the most score, so the feed reads
     as "your cousin's friend bought this" instead of an opaque number.
  4. If the requester has no outgoing tag edges yet (brand new account,
     hasn't tagged anyone), personalized PageRank has nothing to restart
     from — fall back to globally most-purchased products instead of
     returning an empty feed.
"""
from collections import defaultdict

from fastapi import APIRouter, HTTPException

from db import get_db
from graph_utils import personalized_pagerank

router = APIRouter()

MIN_SCORE_TO_COUNT = 1e-6  # ignore essentially-zero (unreachable) contributions


def _node_id_for_user(conn, user_id):
    return f"u{user_id}"


def _display_label(conn, node_id):
    """node_id is 'u<id>' or 'c_<handle>' — resolve to something human-readable."""
    if node_id.startswith("u"):
        row = conn.execute("SELECT name FROM users WHERE id = ?", (int(node_id[1:]),)).fetchone()
        return row["name"] if row else node_id
    return f"@{node_id[2:]}"


def _fallback_popular_products(conn, exclude_product_ids, limit):
    rows = conn.execute(
        "SELECT p.id, p.name, p.item_type, p.price, p.image_url, COUNT(*) AS buyers "
        "FROM purchases pu JOIN products p ON p.id = pu.product_id "
        "GROUP BY p.id ORDER BY buyers DESC"
    ).fetchall()
    out = []
    for r in rows:
        if r["id"] in exclude_product_ids:
            continue
        out.append({
            "id": r["id"], "name": r["name"], "item_type": r["item_type"],
            "price": r["price"], "image_url": r["image_url"],
            "score": None, "via": None,
            "reason": "Popular right now",
        })
        if len(out) >= limit:
            break
    return out


@router.get("/recommendations/{user_id}")
def get_recommendations(user_id: int, limit: int = 10):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="user not found")

    already_owned = {
        r["product_id"] for r in conn.execute(
            "SELECT product_id FROM purchases WHERE user_id = ?", (user_id,)
        ).fetchall()
    }

    my_node = _node_id_for_user(conn, user_id)
    scores = personalized_pagerank(conn, my_node)

    # Nothing to restart from (no tags given/received yet anywhere connecting
    # this user) — don't return an empty feed, fall back to popular items.
    reachable_scores = {
        node: s for node, s in scores.items() if node != my_node and s > MIN_SCORE_TO_COUNT
    }
    if not reachable_scores:
        items = _fallback_popular_products(conn, already_owned, limit)
        conn.close()
        return {
            "user_id": user_id,
            "mode": "popular_fallback",
            "items": items,
        }

    # Map every OTHER user's node -> their purchased products
    purchase_rows = conn.execute(
        "SELECT pu.user_id AS buyer_id, p.id AS product_id, p.name, p.item_type, "
        "p.price, p.image_url "
        "FROM purchases pu JOIN products p ON p.id = pu.product_id"
    ).fetchall()

    product_score = defaultdict(float)
    product_info = {}
    product_top_contributor = {}  # product_id -> (node_id, score)

    for row in purchase_rows:
        if row["product_id"] in already_owned:
            continue
        buyer_node = f"u{row['buyer_id']}"
        if buyer_node == my_node:
            continue
        contribution = reachable_scores.get(buyer_node, 0.0)
        if contribution <= 0:
            continue

        product_score[row["product_id"]] += contribution
        product_info[row["product_id"]] = row
        current_best = product_top_contributor.get(row["product_id"])
        if current_best is None or contribution > current_best[1]:
            product_top_contributor[row["product_id"]] = (buyer_node, contribution)

    ranked = sorted(product_score.items(), key=lambda kv: kv[1], reverse=True)[:limit]

    items = []
    for product_id, score in ranked:
        row = product_info[product_id]
        via_node, _ = product_top_contributor[product_id]
        via_label = _display_label(conn, via_node)
        items.append({
            "id": row["product_id"],
            "name": row["name"],
            "item_type": row["item_type"],
            "price": row["price"],
            "image_url": row["image_url"],
            "score": round(score, 5),
            "via": via_label,
            "reason": f"Because {via_label} is in your style circle",
        })

    conn.close()

    # If literally every candidate product had zero reachable-purchaser
    # overlap (small demo dataset), fall back rather than return nothing.
    if not items:
        conn2 = get_db()
        result = {
            "user_id": user_id,
            "mode": "popular_fallback",
            "items": _fallback_popular_products(conn2, already_owned, limit),
        }
        conn2.close()
        return result

    return {
        "user_id": user_id,
        "mode": "pagerank",
        "items": items,
    }
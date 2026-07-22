"""
Step 9 — Myntra Wrapped.

GET /wrapped/{user_id} aggregates directly from existing tables (purchases,
tags, creator verifications) — no new data model required. Unlock is an
OR-gate across three thresholds so nobody gets a sparse recap.
Also returns the Style Circle graph data (nodes/edges) for D3 to render.
"""
from fastapi import APIRouter, HTTPException
from db import get_db

router = APIRouter()

UNLOCK_PURCHASES_N = 2
UNLOCK_TAGS_GIVEN_X = 2
UNLOCK_VERIFICATIONS_Y = 1

# Playful "style personality" derived from the most-shopped category.
STYLE_PERSONALITY = {
    "top": {"title": "The Layer Alchemist", "blurb": "Tops and statement pieces are your signature."},
    "bottom": {"title": "The Silhouette Seeker", "blurb": "It's all in the cut — you build looks from the ground up."},
    "shoes": {"title": "Sole Obsessed", "blurb": "Every fit starts (and ends) with the right shoes."},
    "bag": {"title": "The Arm-Candy Curator", "blurb": "The bag makes the look, and you know it."},
}
DEFAULT_PERSONALITY = {"title": "The Style Explorer", "blurb": "You mix it up — no single lane can hold you."}


@router.get("/wrapped/{user_id}")
def get_wrapped(user_id: int):
    conn = get_db()
    user = conn.execute("SELECT * FROM users WHERE id = ?", (user_id,)).fetchone()
    if not user:
        conn.close()
        raise HTTPException(status_code=404, detail="user not found")

    purchases_count = conn.execute(
        "SELECT COUNT(*) FROM purchases WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

    tags_given_count = conn.execute(
        "SELECT COUNT(*) FROM tags WHERE user_id = ?", (user_id,)
    ).fetchone()[0]

    # "verifications received" = this user is a registered creator whose
    # tags from OTHERS have been verified
    creator_row = conn.execute(
        "SELECT * FROM creators WHERE phone = (SELECT phone FROM users WHERE id = ?)",
        (user_id,),
    ).fetchone()
    verifications_received_count = creator_row["verified_credit_count"] if creator_row else 0

    unlocked = (
        purchases_count >= UNLOCK_PURCHASES_N
        or tags_given_count >= UNLOCK_TAGS_GIVEN_X
        or verifications_received_count >= UNLOCK_VERIFICATIONS_Y
    )

    most_tagged = conn.execute(
        "SELECT creator_handle, COUNT(*) as cnt FROM tags WHERE user_id = ? "
        "GROUP BY creator_handle ORDER BY cnt DESC LIMIT 5",
        (user_id,),
    ).fetchall()

    # --- Richer recap stats (Spotify-Wrapped style) ---
    total_spend = conn.execute(
        "SELECT COALESCE(SUM(p.price), 0) FROM purchases pu "
        "JOIN products p ON p.id = pu.product_id WHERE pu.user_id = ?",
        (user_id,),
    ).fetchone()[0]

    category_rows = conn.execute(
        "SELECT p.item_type AS item_type, COUNT(*) AS cnt FROM purchases pu "
        "JOIN products p ON p.id = pu.product_id WHERE pu.user_id = ? "
        "GROUP BY p.item_type ORDER BY cnt DESC",
        (user_id,),
    ).fetchall()
    top_categories = [{"item_type": r["item_type"], "cnt": r["cnt"]} for r in category_rows]

    unique_creators_tagged = conn.execute(
        "SELECT COUNT(DISTINCT creator_handle) FROM tags WHERE user_id = ?",
        (user_id,),
    ).fetchone()[0]

    # Earliest activity across purchases + tags = a "member since" moment.
    first_activity = conn.execute(
        "SELECT MIN(ts) FROM ("
        "  SELECT timestamp AS ts FROM purchases WHERE user_id = ? "
        "  UNION ALL SELECT created_at AS ts FROM tags WHERE user_id = ?"
        ")",
        (user_id, user_id),
    ).fetchone()[0]

    top_category = top_categories[0]["item_type"] if top_categories else None
    personality = STYLE_PERSONALITY.get(top_category, DEFAULT_PERSONALITY)
    top_creator = most_tagged[0]["creator_handle"] if most_tagged else None

    # Style Circle graph: nodes = this user + everyone they tagged +
    # everyone who tagged them (if they're a creator); edges = tag relationships
    nodes = {user_id: {"id": f"u{user_id}", "label": user["name"], "type": "self"}}
    edges = []

    tagged_by_user = conn.execute(
        "SELECT DISTINCT creator_handle FROM tags WHERE user_id = ?", (user_id,)
    ).fetchall()
    for row in tagged_by_user:
        node_id = f"c_{row['creator_handle']}"
        nodes[node_id] = {"id": node_id, "label": f"@{row['creator_handle']}", "type": "creator"}
        edges.append({"source": f"u{user_id}", "target": node_id, "relation": "tagged"})

    if creator_row:
        taggers = conn.execute(
            "SELECT DISTINCT user_id FROM tags WHERE creator_handle = ?",
            (creator_row["handle"],),
        ).fetchall()
        for row in taggers:
            other = conn.execute("SELECT * FROM users WHERE id = ?", (row["user_id"],)).fetchone()
            if other and other["id"] != user_id:
                node_id = f"u{other['id']}"
                nodes[node_id] = {"id": node_id, "label": other["name"], "type": "tagger"}
                edges.append({"source": node_id, "target": f"u{user_id}", "relation": "tagged"})

    conn.close()

    return {
        "user_id": user_id,
        "name": user["name"],
        "unlocked": unlocked,
        "purchases_count": purchases_count,
        "tags_given_count": tags_given_count,
        "verifications_received_count": verifications_received_count,
        "total_spend": round(total_spend or 0),
        "top_categories": top_categories,
        "unique_creators_tagged": unique_creators_tagged,
        "first_activity": first_activity,
        "top_creator": top_creator,
        "style_personality": personality,
        "most_tagged_creators": [dict(r) for r in most_tagged],
        "style_circle_nodes": list(nodes.values()),
        "style_circle_edges": edges,
    }

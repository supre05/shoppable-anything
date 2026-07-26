"""
Step 9 — Myntra Wrapped.

GET /wrapped/{user_id} aggregates directly from existing tables (purchases,
tags, creator verifications) — no new data model required. Unlock is an
OR-gate across three thresholds so nobody gets a sparse recap.

v2 additions:
  - Percentile ranks vs. every user (Spotify-Wrapped-style "Top X%" badges)
  - Style DNA donut data (category breakdown reshaped with pct + fixed colors)
  - Style drift: chronological first-half vs second-half CLIP embedding
    centroids for this user's purchases, cosine-distance apart = how much
    their taste actually moved, in vector space, not copywriting
  - Most active month + "member since" day count
  - PageRank over the GLOBAL tag graph (every user's tags, not just this
    user's) via the shared graph module, so each Style Circle node carries
    a real influence score, and this user's own network-wide rank shows up
    as "Influence Rank." The same graph module backs the recommendation
    feed (routers/recommendations.py) so both features share one
    definition of "the graph" instead of drifting apart.
"""
from collections import defaultdict

from fastapi import APIRouter, HTTPException

from db import get_db
from embeddings import deserialize_vector, cosine_similarity
from graph_utils import global_pagerank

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
    "dress": {"title": "The Main Character", "blurb": "One piece, full statement — that's your whole thing."},
}
DEFAULT_PERSONALITY = {"title": "The Style Explorer", "blurb": "You mix it up — no single lane can hold you."}

# Fixed, Spotify-Wrapped-style palette for the category donut so colors are
# stable across users/renders instead of randomly assigned each load.
CATEGORY_COLORS = {
    "top": "#FF3F6C",
    "bottom": "#282C3F",
    "dress": "#7C3AED",
    "shoes": "#F59E0B",
    "bag": "#10B981",
}
FALLBACK_COLOR = "#94969F"

MONTH_NAMES = [
    "Jan", "Feb", "Mar", "Apr", "May", "Jun",
    "Jul", "Aug", "Sep", "Oct", "Nov", "Dec",
]


def _percentile(value, all_values):
    """% of users this value is >= to. 100 = top of the pack."""
    if not all_values:
        return 100
    n = len(all_values)
    n_at_or_below = sum(1 for v in all_values if v <= value)
    return round((n_at_or_below / n) * 100)


def _style_drift(conn, user_id):
    """
    Split this user's purchases chronologically into two halves, embed the
    centroid (mean CLIP vector) of each half's products, and compute the
    cosine distance between the two centroids. This is an actual vector-space
    computation on data we already store per-product at ingest time — not a
    copywriting trick — so it only fires when there's enough purchase history
    to say something real.
    """
    rows = conn.execute(
        "SELECT p.embedding_vector AS vec, p.item_type AS item_type, pu.timestamp AS ts "
        "FROM purchases pu JOIN products p ON p.id = pu.product_id "
        "WHERE pu.user_id = ? AND p.embedding_vector IS NOT NULL "
        "ORDER BY pu.timestamp ASC",
        (user_id,),
    ).fetchall()

    if len(rows) < 4:
        return None  # not enough history for a meaningful "then vs now" split

    mid = len(rows) // 2
    early, recent = rows[:mid], rows[mid:]

    def centroid(chunk):
        vecs = [deserialize_vector(r["vec"]) for r in chunk]
        stacked = sum(vecs) / len(vecs)
        return stacked

    def dominant_category(chunk):
        counts = defaultdict(int)
        for r in chunk:
            counts[r["item_type"]] += 1
        return max(counts.items(), key=lambda kv: kv[1])[0]

    early_vec, recent_vec = centroid(early), centroid(recent)
    similarity = cosine_similarity(early_vec, recent_vec)
    drift_pct = round((1 - max(0, min(1, similarity))) * 100)

    early_cat, recent_cat = dominant_category(early), dominant_category(recent)

    if drift_pct >= 40:
        label = "A Full Reinvention"
    elif drift_pct >= 18:
        label = "A Real Glow-Up"
    else:
        label = "Consistently You"

    return {
        "drift_pct": drift_pct,
        "label": label,
        "from_category": early_cat,
        "to_category": recent_cat,
        "changed_lane": early_cat != recent_cat,
    }


def _most_active_month(conn, user_id):
    rows = conn.execute(
        "SELECT ts FROM ("
        "  SELECT timestamp AS ts FROM purchases WHERE user_id = ? "
        "  UNION ALL SELECT created_at AS ts FROM tags WHERE user_id = ?"
        ")",
        (user_id, user_id),
    ).fetchall()
    if not rows:
        return None
    counts = defaultdict(int)
    for r in rows:
        ts = r["ts"] or ""
        if len(ts) >= 7:
            counts[ts[:7]] += 1  # "YYYY-MM"
    if not counts:
        return None
    best = max(counts.items(), key=lambda kv: kv[1])
    year, month = best[0].split("-")
    return {"label": f"{MONTH_NAMES[int(month) - 1]} {year}", "activity_count": best[1]}


def _label_for_user_node(conn, node_id):
    """node_id is 'u<id>' — look up that user's display name."""
    user_id = int(node_id[1:])
    row = conn.execute("SELECT name FROM users WHERE id = ?", (user_id,)).fetchone()
    return row["name"] if row else node_id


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
    total_items = sum(r["cnt"] for r in category_rows) or 1
    top_categories = [
        {
            "item_type": r["item_type"],
            "cnt": r["cnt"],
            "pct": round((r["cnt"] / total_items) * 100),
            "color": CATEGORY_COLORS.get(r["item_type"], FALLBACK_COLOR),
        }
        for r in category_rows
    ]

    unique_creators_tagged = conn.execute(
        "SELECT COUNT(DISTINCT creator_handle) FROM tags WHERE user_id = ?",
        (user_id,),
    ).fetchone()[0]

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

    # --- Percentile ranks vs every user (Spotify-Wrapped "Top X%" badges) ---
    all_purchase_counts = [
        r[0] for r in conn.execute(
            "SELECT COUNT(*) FROM purchases GROUP BY user_id"
        ).fetchall()
    ]
    all_tag_counts = [
        r[0] for r in conn.execute(
            "SELECT COUNT(*) FROM tags GROUP BY user_id"
        ).fetchall()
    ]
    all_verified_counts = [
        r["verified_credit_count"] for r in conn.execute(
            "SELECT verified_credit_count FROM creators"
        ).fetchall()
    ]
    percentiles = {
        "purchases": _percentile(purchases_count, all_purchase_counts),
        "tags_given": _percentile(tags_given_count, all_tag_counts),
        "verifications_received": _percentile(verifications_received_count, all_verified_counts),
    }

    style_drift = _style_drift(conn, user_id)
    most_active_month = _most_active_month(conn, user_id)

    # --- Style Circle graph, now carrying real PageRank influence scores ---
    pagerank_scores = global_pagerank(conn)

    # Resolve a creator_handle to the SAME node id the graph uses: if the
    # handle belongs to a registered creator whose phone matches a user
    # account, that's one identity (their user node), not two.
    all_creators = conn.execute("SELECT handle, phone FROM creators").fetchall()
    all_users_by_phone = {
        r["phone"]: r["id"] for r in conn.execute("SELECT id, phone FROM users").fetchall()
    }
    creator_phone_by_handle = {r["handle"]: r["phone"] for r in all_creators}

    def resolve_handle_node(handle):
        phone = creator_phone_by_handle.get(handle)
        matched_user_id = all_users_by_phone.get(phone) if phone else None
        if matched_user_id:
            return f"u{matched_user_id}", None  # folded onto a real user node
        return f"c_{handle}", handle  # stays a standalone creator-handle node

    nodes = {user_id: {"id": f"u{user_id}", "label": user["name"], "type": "self"}}
    edges = []

    tagged_by_user = conn.execute(
        "SELECT DISTINCT creator_handle FROM tags WHERE user_id = ?", (user_id,)
    ).fetchall()
    for row in tagged_by_user:
        handle = row["creator_handle"]
        node_id, standalone_handle = resolve_handle_node(handle)
        if node_id == f"u{user_id}":
            continue  # skip a self-referential edge if someone tagged their own linked handle
        if node_id not in nodes:
            label = f"@{handle}" if standalone_handle else _label_for_user_node(conn, node_id)
            node_type = "creator" if standalone_handle else "tagger"
            nodes[node_id] = {"id": node_id, "label": label, "type": node_type}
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

    for node_id, node in nodes.items():
        node["influence"] = round(pagerank_scores.get(node["id"], 0.0), 5)

    # This user's own influence rank across the WHOLE network, not just
    # their local Style Circle — a genuinely graph-derived stat, distinct
    # from "verifications_received" (a raw count) since it accounts for
    # how influential the people tagging *them* are, transitively.
    my_score = pagerank_scores.get(f"u{user_id}", 0.0)
    all_scores = sorted(pagerank_scores.values(), reverse=True)
    my_rank = (all_scores.index(my_score) + 1) if my_score in all_scores else len(all_scores)
    influence_percentile = _percentile(my_score, list(pagerank_scores.values()))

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
        "percentiles": percentiles,
        "style_drift": style_drift,
        "most_active_month": most_active_month,
        "influence": {
            "score": round(my_score, 5),
            "rank": my_rank,
            "out_of": len(all_scores),
            "percentile": influence_percentile,
        },
    }
"""
Shared "who inspired whom" graph utilities.

Both Wrapped (Style Circle + Influence Rank) and the recommendation feed
need the same underlying directed graph: an edge user -> creator_handle for
every tag ever created, with creator handles that resolve to a registered
user (matching phone) folded onto that user's own node so influence/
proximity flows through one identity instead of splitting across a
"u12" and a "c_someonesname" that are actually the same person.

Building this in one place means Wrapped's Influence Rank and the
recommendation feed's "how close is this purchaser to me" score are always
computed from the exact same graph — no drift between the two features.
"""
import networkx as nx


def build_tag_graph(conn) -> nx.DiGraph:
    tag_rows = conn.execute("SELECT user_id, creator_handle FROM tags").fetchall()
    user_rows = conn.execute("SELECT id, name, phone FROM users").fetchall()
    creator_rows = conn.execute("SELECT handle, phone FROM creators").fetchall()

    user_id_by_phone = {r["phone"]: r["id"] for r in user_rows}
    creator_phone_by_handle = {r["handle"]: r["phone"] for r in creator_rows}

    g = nx.DiGraph()
    for r in user_rows:
        g.add_node(f"u{r['id']}")

    for r in tag_rows:
        source = f"u{r['user_id']}"
        handle = r["creator_handle"]
        creator_phone = creator_phone_by_handle.get(handle)
        target_user_id = user_id_by_phone.get(creator_phone) if creator_phone else None
        target = f"u{target_user_id}" if target_user_id else f"c_{handle}"
        g.add_node(target)
        g.add_edge(source, target)

    return g


def global_pagerank(conn, alpha: float = 0.85) -> dict:
    """Plain PageRank over the whole graph — 'how influential is this node,
    period', used for Wrapped's Influence Rank."""
    g = build_tag_graph(conn)
    if g.number_of_nodes() == 0:
        return {}
    try:
        return nx.pagerank(g, alpha=alpha)
    except nx.PowerIterationFailedConvergence:
        return {n: 1.0 / g.number_of_nodes() for n in g.nodes}


def personalized_pagerank(conn, user_node: str, alpha: float = 0.85) -> dict:
    """
    PageRank restarted from a single node — 'how close/relevant is every
    other node, relative to ME'. Used for the PageRank recommendation feed:
    people near you in the inspo graph score high, strangers ten hops away
    score near zero.

    Unlike global_pagerank (which stays directed — incoming tags are what
    make a node influential), proximity here needs to be symmetric: two
    users who both tagged the same creator are "in the same circle" even
    though neither tagged the *other* directly (this mirrors what Wrapped's
    Style Circle already does with its own manual "who else tagged this
    creator" query). build_tag_graph only stores user -> creator edges, so
    a creator node that isn't itself a registered user is a dead end with
    no outgoing edges — on the raw directed graph, PageRank restarted at
    user1 can reach creator1 but has nowhere to go *from* creator1, so a
    sibling tagger (user3, who also tagged creator1) would incorrectly
    score 0 even though they share a creator. Running this on the
    undirected view fixes that: mass flows user1 -> creator1 -> user3.

    IMPORTANT: we restrict the computation to user_node's own connected
    component before running PageRank, rather than running it over the
    whole graph and filtering by a score threshold afterward. nx.pagerank
    is an iterative numerical solver, not exact — on small graphs (a
    handful of demo users), a node with ZERO real path to you can still
    come back with a nonzero residual score (e.g. ~4e-06) purely from
    floating-point convergence noise, which is easily larger than a naive
    "is this basically zero" epsilon. That produces false-positive circle
    connections between users who share no creator at all. Restricting to
    the actual connected component sidesteps the epsilon-tuning problem
    entirely: someone either has a real path to you or they don't.
    """
    g = build_tag_graph(conn)
    if user_node not in g:
        return {}
    g_undirected = g.to_undirected()
    component = nx.node_connected_component(g_undirected, user_node)
    if len(component) <= 1:
        return {}  # user_node is isolated -- nobody else shares a creator with them yet
    subgraph = g_undirected.subgraph(component)
    try:
        return nx.pagerank(subgraph, alpha=alpha, personalization={user_node: 1.0})
    except nx.PowerIterationFailedConvergence:
        return {}
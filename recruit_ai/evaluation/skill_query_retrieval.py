"""Search precision for queries made of each order's title and skills."""

from ..ingest.candidate_ranking import load_orders, order_text
from ..search.hybrid_search import MODES, search
from .shortlist_size import TOP


def retrieval(store, embedder, orders_path, truth):
    """Free-text search with each order's title and skills, no filters: the share of
    the top results whose true skills include every must-have."""
    result = {}
    orders = load_orders(orders_path)
    for mode in MODES:
        hits = shown = 0
        for _, _, order in orders:
            for row in search(store, order_text(order), embedder=embedder, mode=mode, limit=TOP):
                shown += 1
                hits += set(order["must_have"] or []) <= set(truth[row["candidate_id"]]["skills"])
        result[mode] = hits / shown if shown else 0.0
    holders = sum(set(o["must_have"] or []) <= set(t["skills"])
                  for _, _, o in orders for t in truth.values())
    result["chance"] = holders / (len(orders) * len(truth)) if orders else 0.0
    return result

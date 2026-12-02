"""The candidate database read once per run, and retrieval of one search plan from it."""

from ..search.hybrid_search import RRF_K, search
from ..search.search_filters import Filters


class Pool:
    """The candidate database, read once per run."""

    def __init__(self, store, embedder):
        self.store, self.embedder = store, embedder
        self.records = {r["candidate_id"]: r for r in store.records()}
        self.chunks = {}
        for candidate, text, _ in zip(*store.chunks()):
            self.chunks.setdefault(candidate, []).append(text)

    def retrieve(self, plan, limit, emit, number):
        """Up to `limit` people, the plan's queries combined by reciprocal rank fusion."""
        filters = Filters(**plan.filters)
        fused, rows = {}, {}
        for query in plan.queries:
            found = search(self.store, query, filters, self.embedder, limit=limit)
            emit("retrieve.query", f"{len(found)} people for one query", round=number,
                 query=query, filters=plan.filters, mode="hybrid", results=len(found))
            for position, row in enumerate(found, 1):
                person = row["person_id"]
                fused[person] = fused.get(person, 0) + 1 / (RRF_K + position)
                rows.setdefault(person, row)
        return [rows[p] for p in sorted(fused, key=lambda p: (-fused[p], p))[:limit]]

"""Hybrid keyword and embedding retrieval with reciprocal rank fusion."""

from .keyword_query import keyword_expression
from .person_results import _one_per_person, _row
from .search_filters import Filters

RRF_K = 60  # reciprocal rank fusion: score = sum of 1 / (K + rank)
SNIPPET_CHARS = 160
MODES = ("hybrid", "keyword", "semantic")


def _ranks(scores):
    ordered = sorted(scores, key=lambda c: (-scores[c], c))
    return {candidate: position for position, candidate in enumerate(ordered, 1)}


def search(store, query="", filters=None, embedder=None, mode="hybrid", limit=10):
    """Best matching people. Without a query, everyone who passes the filters,
    most experienced first."""
    filters = filters or Filters()
    records = {r["candidate_id"]: r for r in store.records()}
    allowed = {c for c, r in records.items() if filters.accepts(r["profile"])}
    if not query.strip():
        rows = [_row(records[c], score=None, keyword_rank=None, semantic_rank=None, snippet="")
                for c in sorted(allowed, key=lambda c: (
                    -(records[c]["profile"].value("experience_years") or 0), c))]
        return _one_per_person(rows, records, limit)

    keyword, semantic, snippets = {}, {}, {}
    expression = keyword_expression(query)
    if mode != "semantic" and expression:
        keyword = {c: s for c, s in store.keyword_scores(expression).items() if c in allowed}
    if mode != "keyword" and allowed:
        ids, texts, vectors = store.chunks()
        for candidate, text, score in zip(ids, texts, vectors @ embedder.query(query)):
            if candidate in allowed and score > semantic.get(candidate, -2):
                semantic[candidate], snippets[candidate] = float(score), text
    keyword_rank, semantic_rank = _ranks(keyword), _ranks(semantic)
    fused = {c: sum(1 / (RRF_K + r[c]) for r in (keyword_rank, semantic_rank) if c in r)
             for c in {*keyword, *semantic}}
    rows = [_row(records[c], score=round(fused[c], 5), keyword_rank=keyword_rank.get(c),
                 semantic_rank=semantic_rank.get(c),
                 snippet=" ".join(snippets.get(c, "").split())[:SNIPPET_CHARS])
            for c in sorted(fused, key=lambda c: (-fused[c], c))]
    return _one_per_person(rows, records, limit)

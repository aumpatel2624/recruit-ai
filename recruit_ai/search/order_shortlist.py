"""The shortlist of a job order, from the matches saved at ingestion."""

from ..ingest.candidate_ranking import sort_key
from .person_results import _one_per_person, _row


def shortlist(store, order_id, limit=10):
    """People ranked for one job order, from the matches saved at ingestion."""
    records = {r["candidate_id"]: r for r in store.records()}
    matches = sorted(store.matches(order_id=order_id),
                     key=lambda m: (*sort_key(m), m["candidate_id"]))
    rows = [_row(records[m["candidate_id"]],
                 **{k: m[k] for k in ("verdict", "score", "similarity", "checks",
                                      "missing_skills")}) for m in matches]
    return _one_per_person(rows, records, limit)

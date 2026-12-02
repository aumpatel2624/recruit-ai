"""Scores of ranked candidate lists against the true labels, and their totals."""

from ..synth.fit_labelling import PARTIAL, STRONG
from .ranking_metrics import RECALL_AT, SHORTLIST_AT, average, first_rank, hits, middle, reciprocal


def score_ranking(candidate_ids, labels):
    """One ranked list of candidate records against one order's labels."""
    people = [labels.person[c] for c in candidate_ids]
    strong, fit = labels.strong, labels.fit
    found = hits(people, strong, RECALL_AT)
    top = [labels.by_candidate[c] for c in candidate_ids[:SHORTLIST_AT]]
    return {"strong_people": len(strong), "fit_people": len(fit), "strong_found": found,
            "recall_at_20": found / len(strong) if strong else None,
            "first_strong_rank": first_rank(people[:RECALL_AT], strong),
            "first_fit_rank": first_rank(people[:RECALL_AT], fit),
            "shortlist_rows": len(top), "shortlist_strong": top.count(STRONG),
            "shortlist_fit": top.count(STRONG) + top.count(PARTIAL)}


def aggregate(rows):
    """Totals over scored orders. Recall and first rank use the orders that have a truly
    strong person; precision uses the shortlist rows that were shown."""
    scorable = [r for r in rows if r["strong_people"]]
    ranks = [r["first_strong_rank"] for r in scorable]
    total = {name: sum(r[name] for r in rows)
             for name in ("shortlist_rows", "shortlist_strong", "shortlist_fit")}
    # the strong people ten places per order could hold: the ceiling for strong rows
    total["shortlist_strong_possible"] = sum(min(SHORTLIST_AT, r["strong_people"]) for r in rows)
    strong = sum(r["strong_people"] for r in scorable)
    found = sum(r["strong_found"] for r in scorable)
    return {
        "orders": len(rows), "orders_with_a_strong_person": len(scorable),
        "strong_people": strong, "strong_found": found,
        "max_strong_people_in_an_order": max((r["strong_people"] for r in rows), default=0),
        "recall_at_20_mean": average(r["recall_at_20"] for r in scorable),
        "recall_at_20_pooled": found / strong if strong else None,
        "first_strong_ranked_first": sum(r == 1 for r in ranks),
        "first_strong_missing": sum(r is None for r in ranks),
        "first_strong_median_rank": middle(r for r in ranks if r is not None),
        "first_strong_worst_rank": max((r for r in ranks if r is not None), default=None),
        "first_strong_mrr": average(reciprocal(r) for r in ranks),
        **total,
        "shortlist_slots": SHORTLIST_AT * len(rows),
        "orders_without_a_shortlist": sum(not r["shortlist_rows"] for r in rows),
        "precision_strong": (total["shortlist_strong"] / total["shortlist_rows"]
                             if total["shortlist_rows"] else None),
        "precision_fit": (total["shortlist_fit"] / total["shortlist_rows"]
                          if total["shortlist_rows"] else None),
    }

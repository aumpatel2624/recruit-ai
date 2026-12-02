"""Hand-written paraphrased and vague search queries: keyword, hybrid and embedding search."""

from recruit_ai.ingest import skills
from recruit_ai.search.engine import MODES, search
from recruit_ai.synth.files import read_jsonl

from .ranking_metrics import (RECALL_AT, SHORTLIST_AT, average, first_rank, hits,
                              paired_difference, reciprocal)

QUERIES = "search_queries.jsonl"
METRICS = ("precision_at_10", "family_precision_at_10", "recall_at_20", "capped_recall_at_20",
           "reciprocal_rank")


def relevant_people(query, profiles):
    """People with a record whose true skills include every skill the query asks for."""
    wanted = set(query["relevant_skills"])
    return {p["person_id"] for p in profiles if wanted <= set(p["skills"])}


def score_query(found, query, relevant, profiles):
    """One result list of candidate ids. `profiles` maps id to the true profile."""
    people = [profiles[c]["person_id"] for c in found]
    top = found[:SHORTLIST_AT]
    in_recall = hits(people, relevant, RECALL_AT)
    rank = first_rank(people[:RECALL_AT], relevant)
    return {
        "precision_at_10": sum(p in relevant for p in people[:SHORTLIST_AT]) / SHORTLIST_AT,
        "family_precision_at_10": sum(profiles[c]["role_family"] == query["role_family"]
                                      for c in top) / SHORTLIST_AT,
        "recall_at_20": in_recall / len(relevant) if relevant else 0.0,
        # of the relevant people that 20 places could hold
        "capped_recall_at_20": (in_recall / min(RECALL_AT, len(relevant))) if relevant else 0.0,
        "first_relevant_rank": rank,
        "reciprocal_rank": reciprocal(rank),
        "top": top,
    }


def _mode_summary(rows, mode):
    scores = [r["modes"][mode] for r in rows]
    return {**{name: average(s[name] for s in scores) for name in METRICS},
            "nothing_relevant_in_top_10": sum(not s["precision_at_10"] for s in scores)}


def summarise(rows):
    """Per query kind and overall: every mode's means, the chance level, and the paired
    difference in precision@10 between hybrid and each single signal."""
    groups = {"all": rows}
    for row in rows:
        groups.setdefault(row["kind"], []).append(row)
    report = {}
    for name, members in groups.items():
        precision = {m: [r["modes"][m]["precision_at_10"] for r in members] for m in MODES}
        report[name] = {
            "queries": len(members),
            "chance": average(r["chance"] for r in members),
            "modes": {mode: _mode_summary(members, mode) for mode in MODES},
            "differences": {
                f"{a} - {b}": paired_difference(precision[a], precision[b])
                for a, b in (("hybrid", "keyword"), ("hybrid", "semantic"),
                             ("semantic", "keyword"))},
        }
    return report


def evaluate_queries(heldout, profiles, pool):
    by_id = {p["candidate_id"]: p for p in profiles}
    everyone = len({p["person_id"] for p in profiles})
    rows = []
    for query in read_jsonl(heldout / QUERIES):
        relevant = relevant_people(query, profiles)
        modes = {}
        for mode in MODES:
            found = search(pool.store, query["query"], embedder=pool.embedder, mode=mode,
                           limit=RECALL_AT)
            modes[mode] = score_query([r["candidate_id"] for r in found], query, relevant, by_id)
        rows.append({**query, "relevant_people": len(relevant),
                     "chance": len(relevant) / everyone,
                     # a query that names a known skill alias is not much of a paraphrase
                     "skill_aliases_named": skills.mentioned(query["query"]), "modes": modes})
    return {"summary": summarise(rows), "queries": rows}

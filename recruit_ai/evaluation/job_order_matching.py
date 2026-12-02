"""Run the matching loop over job orders and score each shortlist against the true labels:
recall@20, rank of the first strong candidate, shortlist precision, retries and latency."""

import json

from recruit_ai.ingest import rank
from recruit_ai.match import quality
from recruit_ai.match.backends import RuleMatcher
from recruit_ai.match.loop import BLOCKED, TRACE, run
from recruit_ai.search.engine import MODES, search, shortlist
from recruit_ai.synth.labels import PARTIAL, STRONG

from .ranking_metrics import (RECALL_AT, SHORTLIST_AT, average, first_rank, hits, middle,
                              reciprocal, spread)
from .truth_briefs import parsed_key, truth_key

NOT_PARSED = "not_parsed"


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


def _seconds_by_order(trace):
    events = map(json.loads, trace.read_text(encoding="utf-8").splitlines())
    return {e["order_id"]: e["data"]["seconds"] for e in events if e["step"] == "order.end"}


def match_orders(jobs, labels, records, pool, out, matcher=None):
    """Match `records` and score them against the true orders `jobs`. A true order with no
    record counts as a failure: nothing found, no shortlist. `out` receives the run files."""
    wanted = {truth_key(j) for j in jobs}
    by_key = {parsed_key(r): r for r in records if parsed_key(r) in wanted}
    chosen = [by_key[k] for k in map(truth_key, jobs) if k in by_key]
    chosen.sort(key=lambda r: (not r["vms"], r["position"]))
    results, _ = run(chosen, pool, matcher or RuleMatcher(), out, top=RECALL_AT)
    results = {r["order_id"]: r for r in results}
    seconds = _seconds_by_order(out / TRACE)
    rows = []
    for job in jobs:
        record = by_key.get(truth_key(job))
        result = results[record["order_id"]] if record else None
        ranked = [e["candidate_id"] for e in result["shortlist"]] if result else []
        status = NOT_PARSED if result is None else (
            BLOCKED if result["status"] == BLOCKED else "matched")
        rounds = len(result["rounds"]) if result else 0
        rows.append({
            "job_id": job["job_id"], "client_ref": job["client_ref"], "title": job["title"],
            "style": job.get("style"), "status": status,
            **score_ranking(ranked, labels[job["job_id"]]),
            "rounds": rounds, "retries": max(0, rounds - 1),
            "thin": result["thin"] if result else None,
            "qualified": result["qualified"] if result else 0,
            "target": result["target"] if result else None,
            "seconds": seconds.get(record["order_id"]) if record else None,
            "shortlist": ranked[:SHORTLIST_AT],
        })
    return rows


def loop_totals(rows):
    """Retries and latency over the orders that ran."""
    ran = [r for r in rows if r["status"] == "matched"]
    return {"ran": len(ran), "rounds": sum(r["rounds"] for r in ran),
            "retries": sum(r["retries"] for r in ran),
            "orders_retried": sum(r["retries"] > 0 for r in ran),
            "round_cap": quality.MAX_ROUNDS,
            "thin": sum(bool(r["thin"]) for r in ran),
            "not_parsed": sum(r["status"] == NOT_PARSED for r in rows),
            "blocked": sum(r["status"] == BLOCKED for r in rows),
            "seconds": spread(r["seconds"] for r in ran)}


def matching_report(jobs, labels, records, pool, out):
    rows = match_orders(jobs, labels, records, pool, out)
    return {"summary": aggregate(rows), "loop": loop_totals(rows), "orders": rows}


def search_baselines(jobs, labels, pool):
    """The same orders ranked by one unfiltered search of title and skills, per mode."""
    report = {}
    for mode in MODES:
        rows = []
        for job in jobs:
            found = search(pool.store, rank.order_text(job), embedder=pool.embedder, mode=mode,
                           limit=RECALL_AT)
            rows.append(score_ranking([r["candidate_id"] for r in found], labels[job["job_id"]]))
        report[mode] = aggregate(rows)
    return report


def ingestion_ranking(jobs, labels, records, pool):
    """The ranking saved while resumes were ingested; it covers the orders known then."""
    ids = {parsed_key(r): r["order_id"] for r in records}
    return aggregate([score_ranking(
        [r["candidate_id"] for r in shortlist(pool.store, ids.get(truth_key(j)), RECALL_AT)]
        if truth_key(j) in ids else [], labels[j["job_id"]]) for j in jobs])

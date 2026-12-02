"""Run the matching loop over job orders and compare it with other rankings of the same orders."""

import json

from ..ingest.candidate_ranking import order_text
from ..match.backends.rule_matcher import RuleMatcher
from ..match.matching_run import run
from ..match.order_matching import BLOCKED
from ..match.qualification_rule import MAX_ROUNDS
from ..match.run_files import TRACE
from ..search.hybrid_search import MODES, search
from ..search.order_shortlist import shortlist
from .ranking_metrics import RECALL_AT, SHORTLIST_AT, spread
from .ranking_scores import aggregate, score_ranking
from .truth_order_records import parsed_key, truth_key

NOT_PARSED = "not_parsed"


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
            "round_cap": MAX_ROUNDS,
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
            found = search(pool.store, order_text(job), embedder=pool.embedder, mode=mode,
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

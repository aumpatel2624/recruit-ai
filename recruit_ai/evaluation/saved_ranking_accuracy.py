"""The matches saved at ingestion against the pair labels."""

from ..ingest.candidate_ranking import load_orders
from ..search.order_shortlist import shortlist
from ..synth.jsonl_files import read_jsonl
from .shortlist_size import TOP


def ranking(store, orders_path, dataset):
    """Saved matches against the pair labels. job_id is joined to the parsed
    order on source file and client reference."""
    jobs = {(j["source_file"], j["client_ref"]): j["job_id"]
            for j in read_jsonl(dataset / "job_profiles.jsonl")}
    labels = {(g["job_id"], g["candidate_id"]): g["label"]
              for g in read_jsonl(dataset / "ground_truth.jsonl")}
    candidates = sorted({c for _, c in labels})
    people = {r["candidate_id"]: r["person_id"] for r in store.records()}
    agree = total = true_strong = said_strong = both = 0
    top_strong = possible = top_fit = shown = 0
    orders = 0
    for order_id, _, values in load_orders(orders_path):
        source = order_id.rsplit("#", 1)[0]
        job = jobs.get((f"job_orders/{source}", values["client_ref"]))
        if job is None:
            continue
        orders += 1
        verdicts = {m["candidate_id"]: m["verdict"] for m in store.matches(order_id=order_id)}
        for candidate in candidates:
            said, true = verdicts.get(candidate, "poor"), labels[job, candidate]
            agree += said == true
            total += 1
            said_strong += said == "strong"
            true_strong += true == "strong"
            both += said == true == "strong"
        strong_people = {people[c] for c in candidates
                         if c in people and labels[job, c] == "strong"}
        possible += min(TOP, len(strong_people))
        for row in shortlist(store, order_id, TOP):
            shown += 1
            top_strong += labels[job, row["candidate_id"]] == "strong"
            top_fit += labels[job, row["candidate_id"]] != "poor"
    return {"orders": orders, "pairs": total, "agreement": agree / total if total else 0.0,
            "strong_precision": both / said_strong if said_strong else 0.0,
            "strong_recall": both / true_strong if true_strong else 0.0,
            "shown": shown, "top_strong": top_strong, "possible_strong": possible,
            "top_fit": top_fit / shown if shown else 0.0}

"""Measure ingestion against the answer key: python -m recruit_ai.evaluation.ingest_accuracy

Builds a throwaway index with the rule backend from `dataset`/resumes, or reads
one given with --index, then compares it with profiles.jsonl, job_profiles.jsonl
and ground_truth.jsonl.
"""

import argparse
import tempfile
from itertools import combinations
from pathlib import Path

from recruit_ai.ingest import AS_OF, ORDERS, dedup
from recruit_ai.ingest.embed import EMBEDDERS, make_embedder
from recruit_ai.ingest.extractors import make_extractor
from recruit_ai.ingest.pipeline import ingest
from recruit_ai.ingest.rank import load_orders, order_text
from recruit_ai.ingest.store import Store
from recruit_ai.search.engine import MODES, search, shortlist
from recruit_ai.synth.files import DEFAULT_OUT, read_jsonl

YEARS_TOLERANCE = 0.15
TOP = 10
# field -> (answer-key reader, the resume_omits entry that removes it)
FIELDS = {
    "name": (lambda t: t["name"].casefold(), None),
    "email": (lambda t: t["email"].lower(), "email"),
    "phone": (lambda t: t["phone"], "phone"),
    "headline": (lambda t: t["headline"].casefold(), None),
    "current_city": (lambda t: t["current_city"], "location"),
    "preferred_cities": (lambda t: sorted(t["preferred_cities"]), "location"),
    "open_to_relocate": (lambda t: t["open_to_relocate"], "location"),
    "skills": (lambda t: sorted(t["skills"]), None),
    "experience_years": (lambda t: t["total_experience_years"], None),
    "notice_period_days": (lambda t: t["notice_period_days"], "notice_period"),
    "current_ctc_lpa": (lambda t: t["current_ctc_lpa"], "current_ctc"),
    "expected_ctc_lpa": (lambda t: t["expected_ctc_lpa"], "expected_ctc"),
    "history": (lambda t: sorted((j["company"].casefold(), j["start"], j["end"] or "")
                                 for j in t["history"]), None),
    "education": (lambda t: (t["education"]["institution"].casefold(), t["education"]["year"]),
                  "education"),
}


def _read(name, value):
    """A stored value in the form the answer key is compared in."""
    if name == "open_to_relocate":
        return bool(value)
    if name == "preferred_cities":
        return sorted(value or [])
    if value is None:
        return None
    if name in ("name", "headline"):
        return value.casefold()
    if name == "skills":
        return sorted(value)
    if name == "history":
        return sorted(((j["company"] or "").casefold(), j["start"], j["end"] or "") for j in value)
    if name == "education":
        return (str(value["institution"]).casefold(), value["year"])
    return value


def extraction(records, truth):
    """Per field: correct out of the resumes that state it, over all and messy records.
    `invented` counts values reported for fields the resume leaves out."""
    report = {n: {"correct": 0, "total": 0, "messy_correct": 0, "messy_total": 0, "invented": 0}
              for n in FIELDS}
    for candidate_id, expected in truth.items():
        record = records.get(candidate_id)
        for name, (want, omit) in FIELDS.items():
            score = report[name]
            got = _read(name, record["profile"].value(name)) if record else None
            if omit in expected["resume_omits"]:
                score["invented"] += bool(got)
                continue
            if name == "experience_years":
                right = got is not None and abs(got - want(expected)) <= YEARS_TOLERANCE
            else:
                right = record is not None and got == want(expected)
            for prefix in ("", "messy_") if expected["messy"] else ("",):
                score[prefix + "total"] += 1
                score[prefix + "correct"] += right
    return report


def _pairs(groups):
    return {pair for members in groups.values() for pair in combinations(sorted(members), 2)}


def _grouped(items):
    groups = {}
    for candidate_id, person in items:
        groups.setdefault(person, []).append(candidate_id)
    return groups


def _score(predicted, actual):
    hit = len(predicted & actual)
    precision = hit / len(predicted) if predicted else 0.0
    recall = hit / len(actual) if actual else 0.0
    return {"predicted": len(predicted), "correct": hit, "actual": len(actual),
            "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if hit else 0.0}


def _cluster(links, ids):
    parent = {i: i for i in ids}

    def root(i):
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    for a, b in links:
        parent[root(a)] = root(b)
    return _grouped((i, root(i)) for i in ids)


def duplicates(records, truth):
    """Pairwise precision and recall of the stored persons, and of each signal alone."""
    actual = _pairs(_grouped((c, t["person_id"]) for c, t in truth.items()))
    result = {"stored": _score(_pairs(_grouped(
        (c, r["person_id"]) for c, r in records.items())), actual)}
    index = dedup.DedupIndex()
    for c, r in records.items():
        index.add(dedup.Keys.of(c, r["text_hash"], r["profile"]))
    found = {tuple(sorted((c, other))): set(reasons)
             for c, keys in index.records.items() for other, reasons in index.find(keys)[0]}
    for label, allowed in (("contact only", {"email", "phone"}),
                           ("identical text only", {"identical_text"}),
                           ("fuzzy only", {"name_and_history", "name_education_skills"})):
        links = [pair for pair, reasons in found.items() if reasons & allowed]
        result[label] = _score(_pairs(_cluster(links, records)), actual)
    # the baseline that shows why a matching name is not enough
    links = [(a, b) for a, b in combinations(sorted(records), 2)
             if dedup.names_match(index.records[a].name, index.records[b].name)]
    result["compatible name only"] = _score(_pairs(_cluster(links, records)), actual)
    return result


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


def evaluate(dataset=DEFAULT_OUT, orders=ORDERS, index=None, embedder="fastembed"):
    dataset = Path(dataset)
    truth = {t["candidate_id"]: t for t in read_jsonl(dataset / "profiles.jsonl")}
    with tempfile.TemporaryDirectory() as scratch:
        if index is None:
            index = Path(scratch)
            ingest([dataset / "resumes"], index, make_extractor("rules", as_of=AS_OF),
                   make_embedder(embedder), orders)
        store = Store(index)
        try:
            records = {r["candidate_id"]: r for r in store.records()}
            unknown = set(records) - set(truth)
            if unknown:
                raise ValueError(f"records not in the answer key: {sorted(unknown)[:5]}")
            truth_here = {c: t for c, t in truth.items() if c in records}
            partial = len(truth_here) < len(truth)
            report = {"records": len(records), "resumes": len(truth),
                      "extractors": sorted({r["extractor"] for r in records.values()}),
                      "embedder": store.meta("embedder"),
                      # a limited run (--limit) is scored on what it ingested
                      "extraction": extraction(records, truth_here if partial else truth),
                      "duplicates": duplicates(records, truth_here)}
            if not partial:
                report["ranking"] = ranking(store, orders, dataset)
                report["retrieval"] = retrieval(store, make_embedder(report["embedder"]),
                                                orders, truth)
        finally:
            store.close()
    return report


def show(report):
    def share(correct, total):
        return f"{correct}/{total} ({100 * correct / total:.1f}%)" if total else "-"

    print(f"{report['records']} of {report['resumes']} resumes, extractor "
          f"{', '.join(report['extractors'])}, embedder {report['embedder']}\n")
    print("| Field | Resumes that state it | Messy records among them | Invented when omitted |")
    print("|---|---|---|---|")
    for name, s in report["extraction"].items():
        print(f"| `{name}` | {share(s['correct'], s['total'])} | "
              f"{share(s['messy_correct'], s['messy_total'])} | {s['invented']} |")
    print("\n| De-duplication (record pairs) | Found | Correct | True | Precision | Recall | F1 |")
    print("|---|---|---|---|---|---|---|")
    for label, s in report["duplicates"].items():
        precision = f"{s['precision']:.3f}" if s["predicted"] else "-"
        print(f"| {label} | {s['predicted']} | {s['correct']} | {s['actual']} | "
              f"{precision} | {s['recall']:.3f} | {s['f1']:.3f} |")
    if "ranking" not in report:
        print("\npartial index: ranking and retrieval are not measured")
        return
    r = report["ranking"]
    print(f"\nranking, {r['orders']} orders, {r['pairs']} pairs: verdict agreement "
          f"{r['agreement']:.3f}; strong precision {r['strong_precision']:.3f}, recall "
          f"{r['strong_recall']:.3f}\ntop {TOP} shortlists ({r['shown']} rows): "
          f"{r['top_fit']:.3f} truly strong or partial; {r['top_strong']} truly strong rows "
          f"of {r['possible_strong']} that could fit")
    found = report["retrieval"]
    print(f"\nsearch precision@{TOP} (true skills cover the must-haves): "
          + ", ".join(f"{m} {found[m]:.3f}" for m in MODES)
          + f"; a random record {found['chance']:.3f}")


def main():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.evaluation.ingest_accuracy",
                                     description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=DEFAULT_OUT)
    parser.add_argument("--orders", type=Path, default=ORDERS)
    parser.add_argument("--index", type=Path, help="evaluate this index instead of building one")
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="fastembed")
    args = parser.parse_args()
    show(evaluate(args.dataset, args.orders, args.index, args.embedder))


if __name__ == "__main__":
    main()

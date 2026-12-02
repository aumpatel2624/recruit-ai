"""Measure ingestion against the answer key: python -m recruit_ai.evaluation.ingest_accuracy

Builds a throwaway index with the rule backend from `dataset`/resumes, or reads
one given with --index, then compares it with profiles.jsonl, job_profiles.jsonl
and ground_truth.jsonl.
"""

import argparse
import tempfile
from pathlib import Path

from ..ingest.candidate_database import Store
from ..ingest.experience_years import AS_OF
from ..ingest.extractors.extractor_selection import make_extractor
from ..ingest.ingestion_run import ingest
from ..ingest.text_embedding import EMBEDDERS, make_embedder
from ..project_paths import PARSED_ORDERS, SYNTHETIC_DATA
from ..search.hybrid_search import MODES
from ..synth.jsonl_files import read_jsonl
from .duplicate_accuracy import duplicates
from .extraction_accuracy import extraction
from .saved_ranking_accuracy import ranking
from .shortlist_size import TOP
from .skill_query_retrieval import retrieval


def evaluate(dataset=SYNTHETIC_DATA, orders=PARSED_ORDERS, index=None, embedder="fastembed"):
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
    parser.add_argument("dataset", nargs="?", type=Path, default=SYNTHETIC_DATA)
    parser.add_argument("--orders", type=Path, default=PARSED_ORDERS)
    parser.add_argument("--index", type=Path, help="evaluate this index instead of building one")
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="fastembed")
    args = parser.parse_args()
    show(evaluate(args.dataset, args.orders, args.index, args.embedder))


if __name__ == "__main__":
    main()

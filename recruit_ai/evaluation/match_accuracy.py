"""Compare a matching run with the answer key: python -m recruit_ai.evaluation.match_accuracy

Reads a run directory (data/match/rules by default) and the answer key. A "fit" is a
candidate record labelled strong or partial for the order.
"""

import argparse
import json
from pathlib import Path

from ..match.run_files import TRACE, read_results
from ..project_paths import MATCH_RUNS, SYNTHETIC_DATA
from ..synth.jsonl_files import read_jsonl


def evaluate(dataset=SYNTHETIC_DATA, run=MATCH_RUNS / "rules", top=None):
    """`top` scores only the first rows of each shortlist, for a run that saved more."""
    jobs = {(j["source_file"], j["client_ref"]): j["job_id"]
            for j in read_jsonl(dataset / "job_profiles.jsonl")}
    labels = {(g["job_id"], g["candidate_id"]): g["label"]
              for g in read_jsonl(dataset / "ground_truth.jsonl")}
    person = {p["candidate_id"]: p["person_id"] for p in read_jsonl(dataset / "profiles.jsonl")}
    scored = {}
    for line in (Path(run) / TRACE).read_text(encoding="utf-8").splitlines():
        event = json.loads(line)
        if event["step"] == "score.candidate":
            scored.setdefault(event["order_id"], set()).add(event["data"]["candidate_id"])

    report = dict.fromkeys((
        "orders", "shown", "shown_strong", "shown_fit", "qualified", "qualified_strong",
        "qualified_fit", "top_possible", "top_found", "strong_people", "strong_scored",
        "fit_people", "fit_scored", "thin", "thin_truly_short", "met", "met_truly"), 0)
    for result in read_results(run):
        result["shortlist"] = result["shortlist"][:top]
        source, reference = result["order_id"].rsplit("#", 1)
        job = jobs[f"job_orders/{source}", reference.split("~")[0]]
        strong = {person[c] for c in person if labels[job, c] == "strong"}
        fit = {person[c] for c in person if labels[job, c] != "poor"}
        report["orders"] += 1
        for row in result["shortlist"]:
            label = labels[job, row["candidate_id"]]
            report["shown"] += 1
            report["shown_strong"] += label == "strong"
            report["shown_fit"] += label != "poor"
            if row["qualifies"]:
                report["qualified"] += 1
                report["qualified_strong"] += label == "strong"
                report["qualified_fit"] += label != "poor"
        listed = {person[r["candidate_id"]] for r in result["shortlist"]}
        report["top_possible"] += min(len(result["shortlist"]) or 0, len(strong))
        report["top_found"] += len(listed & strong)
        reached = {person[c] for c in scored.get(result["order_id"], ())}
        report["strong_people"] += len(strong)
        report["strong_scored"] += len(strong & reached)
        report["fit_people"] += len(fit)
        report["fit_scored"] += len(fit & reached)
        truly = {person[r["candidate_id"]] for r in result["shortlist"]
                 if r["qualifies"] and labels[job, r["candidate_id"]] != "poor"}
        if result["thin"]:
            report["thin"] += 1
            report["thin_truly_short"] += len(fit) < result["target"]
        else:
            report["met"] += 1
            # the shortlist holds at most `top` rows, never fewer than the largest target
            report["met_truly"] += len(truly) >= result["target"]
    return report


def _share(part, whole):
    return f"{part}/{whole} ({part / whole:.1%})" if whole else "-"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.evaluation.match_accuracy",
                                     description=__doc__)
    parser.add_argument("--dataset", type=Path, default=SYNTHETIC_DATA)
    parser.add_argument("--run", type=Path, default=MATCH_RUNS / "rules")
    args = parser.parse_args(argv)
    r = evaluate(args.dataset, args.run)
    print(f"orders                              {r['orders']}")
    for label, part, whole in (
            ("shortlist rows truly strong", "shown_strong", "shown"),
            ("shortlist rows truly a fit", "shown_fit", "shown"),
            ("qualified rows truly strong", "qualified_strong", "qualified"),
            ("qualified rows truly a fit", "qualified_fit", "qualified"),
            ("strong people on the shortlist", "top_found", "top_possible"),
            ("all truly strong people scored", "strong_scored", "strong_people"),
            ("all truly fitting people scored", "fit_scored", "fit_people"),
            ("target met, confirmed by labels", "met_truly", "met"),
            ("thin orders with too few real fits", "thin_truly_short", "thin")):
        print(f"{label:<36}{_share(r[part], r[whole])}")


if __name__ == "__main__":
    main()

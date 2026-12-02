"""Where the Claude and rule backends disagree on the same job orders, against the true labels."""

from ..synth.fit_labelling import PARTIAL, POOR, STRONG

SIDES = ("claude", "rules")
ORDER_FIELDS = ("recall_at_20", "first_strong_rank", "strong_people", "shortlist_rows",
                "shortlist_strong", "shortlist_fit", "rounds", "qualified", "target", "thin")


def _scored(trace, order_id):
    return {e["data"]["candidate_id"]: e["data"] for e in trace
            if e["step"] == "score.candidate" and e["order_id"] == order_id}


def _side(row, result, scored, truth):
    qualified = [truth[c] for c, s in scored.items() if s["qualifies"]]
    return {**{name: row[name] for name in ORDER_FIELDS}, "scored": len(scored),
            "stop_reason": result["stop_reason"],
            "qualified_by_truth": {name: qualified.count(name)
                                   for name in (STRONG, PARTIAL, POOR)}}


def _order(job, record, truth, claude, rules):
    """`claude` and `rules` are (scored row, run result, candidates scored)."""
    top = {name: side[0]["shortlist"] for name, side in zip(SIDES, (claude, rules))}
    model, offline = claude[2], rules[2]
    both = sorted(set(model) & set(offline))

    def listed(ids):
        return [{"candidate_id": c, "truth": truth[c]} for c in ids]

    return {
        "client_ref": job["client_ref"], "title": job["title"], "order_id": record["order_id"],
        "claude": _side(*claude, truth), "rules": _side(*rules, truth),
        "top10_shared": len(set(top["claude"]) & set(top["rules"])),
        "top10_only_claude": listed(c for c in top["claude"] if c not in top["rules"]),
        "top10_only_rules": listed(c for c in top["rules"] if c not in top["claude"]),
        "scored_by_both": len(both),
        "verdicts_differ": [{
            "candidate_id": c, "truth": truth[c],
            **{f"{name}_{key}": side[c][key] for name, side in zip(SIDES, (model, offline))
               for key in ("score", "qualifies")},
            "claude_gaps": model[c]["gaps"], "claude_unsupported": model[c]["unsupported"],
        } for c in both if model[c]["qualifies"] != offline[c]["qualifies"]],
        "vetoes": [{"candidate_id": c, "truth": truth[c], "unsupported": s["unsupported"]}
                   for c, s in sorted(model.items()) if s["unsupported"]],
    }


def compare(jobs, labels, records, claude, rules):
    """One entry per order. Each side is (scored rows, run results, trace events)."""
    found = []
    for number, (job, record) in enumerate(zip(jobs, records)):
        sides = []
        for rows, results, trace in (claude, rules):
            result = next(r for r in results if r["order_id"] == record["order_id"])
            sides.append((rows[number], result, _scored(trace, record["order_id"])))
        found.append(_order(job, record, labels[job["job_id"]].by_candidate, *sides))
    return found

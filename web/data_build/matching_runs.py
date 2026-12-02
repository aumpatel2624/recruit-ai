"""Split each committed matching run into one file per job order."""

from .json_files import read_json, read_json_lines, write_json
from .order_references import order_reference
from .repository_paths import CLAUDE_TRACES, RULES_RUN

# URL name of a run -> where its committed files are
RUNS = {
    "rules": RULES_RUN,
    "claude": CLAUDE_TRACES / "matching_claude",
    "rules-same-orders": CLAUDE_TRACES / "matching_rules_same_orders",
}


def read_results(directory):
    return {r["order_id"]: r for r in read_json_lines(directory / "results.jsonl")}


def write_matching_runs(out):
    """Returns {run name: {order_id: result}}."""
    results = {}
    index = {}
    for name, directory in RUNS.items():
        results[name] = read_results(directory)
        trace = read_json_lines(directory / "trace.jsonl")
        for order_id, result in results[name].items():
            write_json(out / "runs" / name / f"{order_reference(order_id)}.json", {
                "run": name,
                "result": result,
                "events": [e for e in trace if e["order_id"] == order_id],
            })
        index[name] = {"summary": read_json(directory / "run.json"),
                       "orders": [order_reference(order_id) for order_id in results[name]]}
    write_json(out / "runs.json", index)
    return results

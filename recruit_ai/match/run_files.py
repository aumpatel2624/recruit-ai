"""The files of a matching run, and reading its results."""

import json
from pathlib import Path

RESULTS, TRACE, RUN = "results.jsonl", "trace.jsonl", "run.json"


def read_results(out):
    path = Path(out) / RESULTS
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]

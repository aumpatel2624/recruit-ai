"""Write the parsed orders, the queue and the trace to files."""

import json
from pathlib import Path


def _jsonl(records):
    return "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in records)


def write_outputs(result, out):
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    files = {
        "job_orders.jsonl": _jsonl(o.to_dict() for o in result.orders),
        "queue.json": json.dumps(result.queue, indent=2, ensure_ascii=False) + "\n",
        "trace.jsonl": _jsonl(result.trace),
    }
    for name, text in files.items():
        (out / name).write_bytes(text.encode("utf-8"))

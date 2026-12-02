"""Job orders in processing order."""

import json
from pathlib import Path


def load_queue(orders):
    """Orders in the parser's queue order, VMS orders first.

    `orders` is job_orders.jsonl; queue.json is read from the same directory.
    """
    orders = Path(orders)
    lines = orders.read_text(encoding="utf-8").splitlines()
    records = {r["order_id"]: r for r in map(json.loads, filter(None, lines))}
    queue = json.loads(orders.with_name("queue.json").read_text(encoding="utf-8"))
    if sorted(e["order_id"] for e in queue) != sorted(records):
        raise ValueError("queue.json and job_orders.jsonl list different orders; run the parser")
    ordered = sorted(queue, key=lambda e: (not e["vms"], e["position"]))
    return [dict(records[e["order_id"]], position=e["position"]) for e in ordered]


def select(records, names):
    """The orders named by id or client reference, keeping queue order."""
    chosen = set()
    for name in names:
        found = [r["order_id"] for r in records
                 if name in (r["order_id"], r["order_id"].split("#")[-1])]
        if len(found) != 1:
            raise ValueError(f"not exactly one job order named {name}")
        chosen.add(found[0])
    return [r for r in records if r["order_id"] in chosen]

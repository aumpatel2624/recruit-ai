"""The inbox list, and one page of source, record and parser steps per job order."""

from .json_files import read_json, read_json_lines, write_json
from .order_references import unique_references
from .repository_paths import JOB_ORDER_SOURCES, PARSED
from .source_documents import source_blocks


def _field_counts(order):
    statuses = [field["status"] for field in order["fields"].values()]
    return {"parsed": sum(s != "not_found" for s in statuses),
            "not_found": sum(s == "not_found" for s in statuses)}


def _steps_for(trace, order):
    """The parser's steps for the order's file, leaving out those of its sibling orders."""
    file, order_id = order["source"]["file"], order["order_id"]
    return [e for e in trace
            if e["order_id"] == order_id
            or (e["source_file"] == file and e["order_id"] is None)]


def _inbox_row(entry, order, reference, match, claude_references):
    return {
        **{k: entry[k] for k in ("position", "order_id", "vms", "urgent", "urgency_reasons",
                                 "deadline", "immediate_joiner", "received_on", "client",
                                 "title")},
        "reference": reference,
        "format": order["source"]["format"],
        "file": order["source"]["file"],
        "positions": order["fields"]["positions"]["value"],
        "fields": _field_counts(order),
        "match": {
            "status": match["status"], "stop_reason": match["stop_reason"],
            "rounds": len(match["rounds"]), "shortlisted": len(match["shortlist"]),
            "qualified": match["qualified"], "target": match["target"],
            "thin": match["thin"], "external": bool(match["external"]),
        } if match else None,
        "has_claude_run": reference in claude_references,
    }


def write_job_order_pages(out, matches, claude_references):
    """`matches` is {order_id: result of the committed rules run}."""
    orders = {o["order_id"]: o for o in read_json_lines(PARSED / "job_orders.jsonl")}
    queue = read_json(PARSED / "queue.json")
    trace = read_json_lines(PARSED / "trace.jsonl")
    references = unique_references(orders)
    rows = []
    for entry in queue:
        order = orders[entry["order_id"]]
        reference = references[order["order_id"]]
        rows.append(_inbox_row(entry, order, reference, matches.get(order["order_id"]),
                               claude_references))
        write_json(out / "orders" / f"{reference}.json", {
            "reference": reference,
            "order": order,
            "source": source_blocks(JOB_ORDER_SOURCES / order["source"]["file"]),
            "steps": _steps_for(trace, order),
        })
    end = next(e for e in reversed(trace) if e["step"] == "run.end")
    write_json(out / "inbox.json", {
        "orders": rows,
        "sources": sum(e["step"] == "source.open" for e in trace),
        "failed_files": end["data"]["failed_files"],
    })

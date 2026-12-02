"""Read every job-order file under a directory and build the queue."""

import json
from dataclasses import dataclass
from pathlib import Path

from . import email_source, excel_source, vms_source
from .queue import build_queue
from .records import NOT_FOUND
from .trace import Trace

# folder -> (reader, file suffixes)
SOURCES = {
    "email": (email_source, (".eml",)),
    "excel": (excel_source, (".xlsx",)),
    "vms": (vms_source, (".json", ".csv")),
}


@dataclass
class Result:
    orders: list
    queue: list
    trace: list
    failed: list  # source files that could not be parsed


def parse_directory(directory):
    """Parse `directory`/{email,excel,vms}. Only files in those folders are read."""
    directory = Path(directory)
    trace, orders, failed, seen = Trace(), [], [], set()
    trace.emit("run.start", "parser run started")
    for folder, (reader, suffixes) in SOURCES.items():
        if not (directory / folder).is_dir():
            continue
        for path in sorted((directory / folder).iterdir()):
            if not path.is_file() or path.name.startswith((".", "~$")):
                continue
            file = f"{folder}/{path.name}"
            if path.suffix.lower() not in suffixes:
                trace.emit("source.skip", "unsupported file type", source_file=file,
                           level="warning")
                continue
            trace.emit("source.open", f"reading {file}", source_file=file, channel=folder)
            try:
                found = reader.parse(path, file, trace)
            except Exception as error:  # one bad file must not stop the run
                failed.append(file)
                trace.emit("source.error", "file could not be parsed", source_file=file,
                           level="error", error=type(error).__name__, detail=str(error)[:200])
                continue
            if not found:
                trace.emit("source.empty", "no job orders found", source_file=file,
                           level="warning")
            for order in found:
                base, copy = order.order_id, 1
                while order.order_id in seen:
                    copy += 1
                    order.order_id = f"{base}~{copy}"
                if copy > 1:
                    trace.emit("order.duplicate", "reference repeats within the file",
                               source_file=file, order_id=order.order_id, level="warning")
                seen.add(order.order_id)
                missing = [n for n, f in order.fields.items() if f.status == NOT_FOUND]
                trace.emit("order.parsed", f"parsed {order.value('title')}", source_file=file,
                           order_id=order.order_id, order=order.to_dict(), not_found=missing)
                orders.append(order)
    queue = build_queue(orders)
    for entry in queue:
        trace.emit("queue.place", f"position {entry['position']}", order_id=entry["order_id"],
                   **{k: entry[k] for k in ("position", "vms", "urgent", "deadline")})
    trace.emit("run.end", "parser run finished", orders=len(orders), failed_files=len(failed))
    return Result(orders, queue, trace.events, failed)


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

"""Build everything the evaluation measures, fresh, in a scratch directory: parsed orders
and the candidate database. Each build step is timed."""

from dataclasses import dataclass
from pathlib import Path

from ..call_timing import timed
from ..ingest.experience_years import AS_OF
from ..ingest.extractors.extractor_selection import make_extractor
from ..ingest.ingestion_run import ingest
from ..ingest.text_embedding import make_embedder
from ..match.order_queue import load_queue
from ..parser.directory_parsing import parse_directory
from ..parser.parsed_output_files import write_outputs

ORDERS_FILE = "job_orders.jsonl"


@dataclass
class Workspace:
    index: Path
    orders: Path           # parsed synthetic orders (job_orders.jsonl)
    records: list          # the same, in queue order
    heldout_records: list  # parsed held-out orders
    embedder: object
    timings: dict


def _parse(source, out):
    def parse():
        write_outputs(parse_directory(source / "job_orders"), out)

    _, seconds = timed(parse)
    return load_queue(out / ORDERS_FILE), seconds


def build(scratch, dataset, heldout, embedder_name):
    records, parse_seconds = _parse(dataset, scratch / "parsed")
    heldout_records, heldout_seconds = _parse(heldout, scratch / "heldout_parsed")
    embedder, load_seconds = timed(lambda: make_embedder(embedder_name))
    orders = scratch / "parsed" / ORDERS_FILE
    index = scratch / "index"

    def fill():
        return ingest([dataset / "resumes"], index, make_extractor("rules", as_of=AS_OF),
                      embedder, orders)

    (counts, people), ingest_seconds = timed(fill)
    return Workspace(index, orders, records, heldout_records, embedder, {
        "parse_synthetic_seconds": parse_seconds, "parsed_synthetic_orders": len(records),
        "parse_heldout_seconds": heldout_seconds, "embedder_load_seconds": load_seconds,
        "ingest_seconds": ingest_seconds, "resumes_added": counts["added"],
        "resumes_failed": counts["failed"], "people": people})

"""Build every data file of the web UI."""

import shutil
from pathlib import Path

from .extraction_comparison import write_extraction_comparison
from .ingestion_pages import write_ingestion_pages
from .ingestion_replay import replay_ingestion
from .job_order_pages import write_job_order_pages
from .json_files import read_json, write_json
from .matching_runs import write_matching_runs
from .order_references import order_reference
from .repository_paths import EVALUATION_REPORT


def build_web_data(out):
    """Rewrites `out` and returns the number of files written."""
    out = Path(out)
    if out.exists() and any(out.iterdir()) and not (out / "inbox.json").is_file():
        raise ValueError(f"refusing to delete a directory this build did not write: {out}")
    shutil.rmtree(out, ignore_errors=True)
    runs = write_matching_runs(out)
    claude = {order_reference(order_id) for order_id in runs["claude"]}
    write_job_order_pages(out, runs["rules"], claude)
    write_ingestion_pages(out, replay_ingestion())
    write_extraction_comparison(out)
    write_json(out / "evaluation.json", read_json(EVALUATION_REPORT))
    return sum(1 for p in out.rglob("*.json"))

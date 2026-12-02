"""Resume ingestion: text, structured profile, de-duplication, index and ranking."""

import datetime as dt
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RESUMES = ROOT / "data" / "synthetic" / "resumes"
ORDERS = ROOT / "data" / "parsed" / "job_orders.jsonl"
INDEX = ROOT / "data" / "index"    # rebuildable, not in git
CACHE = ROOT / "data" / "cache"    # model files and model answers, not in git

# Open-ended jobs ("Present") are counted up to this day. It is the reference
# date of the synthetic set; pass --as-of for other data.
AS_OF = dt.date(2026, 11, 30)

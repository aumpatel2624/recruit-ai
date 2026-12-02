"""Where the pipeline's inputs and outputs live in the repository."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "data"
SYNTHETIC_DATA = DATA / "synthetic"
RESUMES = SYNTHETIC_DATA / "resumes"
PARSED_ORDERS = DATA / "parsed" / "job_orders.jsonl"
CANDIDATE_INDEX = DATA / "index"          # rebuildable, not in git
CACHE = DATA / "cache"                    # model files and model answers, not in git
MATCH_RUNS = DATA / "match"               # run outputs, one directory per backend
MATCH_CACHE = CACHE / "match"             # matching model answers, not in git

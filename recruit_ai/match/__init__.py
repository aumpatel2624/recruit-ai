"""Matching loop: write queries, retrieve, gate on evidence, score, judge, retry, hand to a
recruiter. Reads the parsed job orders and the candidate database only."""

from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
RUNS = ROOT / "data" / "match"            # run outputs, one directory per backend
CACHE = ROOT / "data" / "cache" / "match"  # model answers, not in git

"""CLI: python -m recruit_ai.synth --seed 42"""

import argparse
import collections
from pathlib import Path

from .files import DEFAULT_OUT, read_jsonl
from .generate import generate


def main():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.synth", description=__doc__)
    parser.add_argument("--seed", type=int, default=42)
    parser.add_argument("--out", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    profiles, jobs = generate(args.seed, args.out)
    counts = collections.Counter(r["label"] for r in read_jsonl(args.out / "ground_truth.jsonl"))
    messy = sum(1 for p in profiles if p["messy"])
    print(f"seed {args.seed}: {len(profiles)} resumes ({messy} messy), {len(jobs)} job orders")
    print("labels: " + ", ".join(f"{k} {counts[k]}" for k in ("strong", "partial", "poor")))
    print(f"written to {args.out}")


if __name__ == "__main__":
    main()

"""CLI: python -m recruit_ai.ingest [files or folders]"""

import argparse
import datetime as dt
import sys
import time
from pathlib import Path

from ..claude_sdk.credentials import CredentialError
from ..project_paths import CANDIDATE_INDEX, PARSED_ORDERS, RESUMES
from .experience_years import AS_OF
from .extractors.extractor_selection import BACKENDS, make_extractor
from .ingestion_run import ingest
from .resume_ingestor import TRACE_NAME, IndexMismatch
from .resume_text import SUFFIXES
from .text_embedding import EMBEDDERS, make_embedder


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.ingest", description=__doc__)
    parser.add_argument("paths", nargs="*", type=Path, default=[RESUMES])
    parser.add_argument("--index", type=Path, default=CANDIDATE_INDEX)
    parser.add_argument("--orders", type=Path, default=PARSED_ORDERS, help="parsed job orders")
    parser.add_argument("--extractor", choices=BACKENDS, default="rules")
    parser.add_argument("--model", help="model for the claude extractor")
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="fastembed")
    parser.add_argument("--limit", type=int, help="ingest at most this many files")
    parser.add_argument("--rebuild", action="store_true", help="delete the database first")
    parser.add_argument("--as-of", type=dt.date.fromisoformat, default=AS_OF)
    args = parser.parse_args(argv)

    paths = args.paths
    missing = [p for p in paths if not p.exists()]
    if missing:
        parser.error(f"not found: {', '.join(map(str, missing))}")
    if args.limit is not None:
        found = [f for p in paths for f in (sorted(p.iterdir()) if p.is_dir() else [p])]
        paths = [f for f in found if f.suffix.lower() in SUFFIXES][:max(args.limit, 0)]
    options = {"as_of": args.as_of}
    if args.extractor == "claude":
        options["model"] = args.model
    try:
        extractor = make_extractor(args.extractor, **options)
    except CredentialError as error:
        parser.error(str(error))
    if not args.orders.is_file():
        print(f"NOTICE: {args.orders} not found; profiles will not be ranked")

    def progress(number, total):
        if number % 100 == 0 or number == total:
            print(f"  {number}/{total}", flush=True)

    started = time.monotonic()
    try:
        counts, people = ingest(paths, args.index, extractor, make_embedder(args.embedder),
                                args.orders, args.rebuild, progress)
    except IndexMismatch as error:
        parser.error(f"{error} (--rebuild or --embedder)")
    print(", ".join(f"{n} {name}" for name, n in counts.items()))
    print(f"{people} people in {args.index} ({time.monotonic() - started:.0f}s)")
    print(f"trace: {args.index / TRACE_NAME}")
    stats = getattr(extractor, "stats", None)
    if stats:
        print(f"model {extractor.model}: {stats['calls']} calls, {stats['cache_hits']} cached, "
              f"{stats['failures']} failed, {stats['fallbacks']} fell back to rules, "
              f"{stats['input_tokens']} input and {stats['output_tokens']} output tokens, "
              f"${stats['cost_usd']:.4f}, {stats['seconds']:.1f}s")
    return 1 if counts["failed"] or (stats and stats["fallbacks"]) else 0


if __name__ == "__main__":
    sys.exit(main())

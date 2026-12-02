"""CLI: python -m recruit_ai.parser"""

import argparse
import sys
from pathlib import Path

from ..project_paths import DATA
from .directory_parsing import parse_directory
from .parsed_output_files import write_outputs


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.parser", description=__doc__)
    parser.add_argument("--input", type=Path, default=DATA / "synthetic" / "job_orders")
    parser.add_argument("--out", type=Path, default=DATA / "parsed")
    args = parser.parse_args(argv)
    result = parse_directory(args.input)
    write_outputs(result, args.out)
    warnings = sum(1 for e in result.trace if e["level"] == "warning")
    print(f"{len(result.orders)} job orders ({sum(o.vms for o in result.orders)} VMS, "
          f"{sum(o.urgent for o in result.orders)} flagged urgent)")
    print(f"{len(result.failed)} failed files, {warnings} warnings, {len(result.trace)} trace events")
    print(f"written to {args.out}")
    if not result.orders:
        print(f"FAIL: no job orders found under {args.input}")
    return 1 if result.failed or not result.orders else 0


if __name__ == "__main__":
    sys.exit(main())

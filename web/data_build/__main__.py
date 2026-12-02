"""CLI: PYTHONPATH=<repository>:<repository>/web python -m data_build [--out DIR]"""

import argparse
import sys
from pathlib import Path

from .repository_paths import WEB_DATA
from .web_data import build_web_data


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m data_build", description=__doc__)
    parser.add_argument("--out", type=Path, default=WEB_DATA)
    args = parser.parse_args(argv)
    count = build_web_data(args.out)
    print(f"{count} JSON files in {args.out}")
    return 0


if __name__ == "__main__":
    sys.exit(main())

"""Fail if the generated output holds anything that looks like real contact data.

    python -m recruit_ai.synth.safety [directory]

Contact details must use reserved example domains and the fake 00000 phone
range. Names that must never appear are read from the file named by the
RECRUIT_AI_DENYLIST environment variable (one term per line). That file is kept
outside the repository; when the variable is unset the name check is skipped.
"""

import argparse
import os
import sys
from pathlib import Path

from ..project_paths import SYNTHETIC_DATA
from .contact_data_findings import findings, load_denylist
from .readable_file_text import extract

DENYLIST_ENV = "RECRUIT_AI_DENYLIST"


def scan(directory, denylist=()):
    """Return (files scanned, [problem strings])."""
    paths = sorted(p for p in Path(directory).rglob("*") if p.is_file())
    problems = []
    for path in paths:
        text = f"{path.relative_to(directory)}\n{extract(path.name, path.read_bytes())}"
        problems += [f"{path}: {p}" for p in findings(text, denylist)]
    return len(paths), problems


def main():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.synth.safety", description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=SYNTHETIC_DATA)
    args = parser.parse_args()
    source = os.environ.get(DENYLIST_ENV)
    if source:
        denylist = load_denylist(source)
        print(f"name check: {len(denylist)} denylisted terms")
    else:
        denylist = []
        print(f"NOTICE: {DENYLIST_ENV} is not set; denylisted-name check SKIPPED")
    count, problems = scan(args.directory, denylist)
    for problem in problems:
        print(problem)
    if not count:
        print(f"FAIL: no files found under {args.directory}")
        return 1
    print(f"{'FAIL' if problems else 'OK'}: {count} files scanned, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

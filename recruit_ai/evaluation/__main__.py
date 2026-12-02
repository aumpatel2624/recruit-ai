"""Evaluate the whole pipeline and write the report: python -m recruit_ai.evaluation

Offline unless --claude is given.
"""

import argparse
import sys
from pathlib import Path

from ..claude_sdk.credentials import CredentialError
from ..ingest.text_embedding import EMBEDDERS
from ..project_paths import CACHE, SYNTHETIC_DATA
from .claude_extraction_trial import MAX_RESUMES
from .claude_matching_trial import INCOMPLETE, MAX_ORDERS
from .full_evaluation import HELDOUT, evaluate
from .report.headline_markdown import claude_line, matching_table, parser_line, query_table
from .report.report_files import (
    README, REPORT_JSON, REPORT_MARKDOWN, saved_claude_section, write_report)


TRACES = "claude_traces"


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.evaluation", description=__doc__)
    parser.add_argument("--dataset", type=Path, default=SYNTHETIC_DATA)
    parser.add_argument("--heldout", type=Path, default=HELDOUT)
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="fastembed")
    parser.add_argument("--claude", action="store_true",
                        help=f"also run the Claude backends on {MAX_RESUMES} resumes and "
                             f"{MAX_ORDERS} job orders (costs money)")
    parser.add_argument("--out", type=Path,
                        help="write report.json and evaluation.md here and leave the repository "
                             "files alone")
    args = parser.parse_args(argv)
    # only a run with the real embedder on the committed data may replace the committed report
    standard = (args.dataset, args.heldout, args.embedder) == (SYNTHETIC_DATA, HELDOUT, "fastembed")
    if not (standard or args.out):
        parser.error("a run with other data or another embedder needs --out")
    traces = (args.out or REPORT_JSON.parent) / TRACES if args.claude else None
    try:
        report = evaluate(args.dataset, args.heldout, args.embedder, args.claude,
                          progress=lambda message: print(f"  {message}", flush=True),
                          traces=traces, cache=None if args.out else CACHE)
    except CredentialError as error:
        parser.error(str(error))
    if args.out:
        written = write_report(report, args.out / "report.json", args.out / "evaluation.md")
    else:
        if not args.claude:  # an offline rerun must not lose the last live run
            report["claude"] = saved_claude_section() or report["claude"]
        written = write_report(report, REPORT_JSON, REPORT_MARKDOWN, README)
    print(f"\n{matching_table(report)}\n\nParser, {parser_line(report)}.\n")
    print(f"{query_table(report, 'all')}\n\n{claude_line(report)}")
    print("written: " + ", ".join(map(str, written)))
    found = report["claude"]
    statuses = (found["status"], found.get("extraction", {}).get("status"))
    return 1 if args.claude and INCOMPLETE in statuses else 0


if __name__ == "__main__":
    sys.exit(main())

"""Evaluate the whole pipeline and write the report: python -m recruit_ai.evaluation

Offline unless --claude is given.
"""

import argparse
import sys
from pathlib import Path

from ..claude_sdk.credentials import CredentialError
from ..ingest.text_embedding import EMBEDDERS
from ..project_paths import SYNTHETIC_DATA
from .claude_trial import INCOMPLETE, MAX_ORDERS
from .full_evaluation import HELDOUT, evaluate
from .report.headline_markdown import claude_line, matching_table, parser_line, query_table
from .report.report_files import README, REPORT_JSON, REPORT_MARKDOWN, write_report


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.evaluation", description=__doc__)
    parser.add_argument("--dataset", type=Path, default=SYNTHETIC_DATA)
    parser.add_argument("--heldout", type=Path, default=HELDOUT)
    parser.add_argument("--embedder", choices=sorted(EMBEDDERS), default="fastembed")
    parser.add_argument("--claude", action="store_true",
                        help=f"also run the Claude backend on {MAX_ORDERS} job orders (costs money)")
    parser.add_argument("--out", type=Path,
                        help="write report.json and evaluation.md here and leave the repository "
                             "files alone")
    args = parser.parse_args(argv)
    # only a run with the real embedder on the committed data may replace the committed report
    standard = (args.dataset, args.heldout, args.embedder) == (SYNTHETIC_DATA, HELDOUT, "fastembed")
    if not (standard or args.out):
        parser.error("a run with other data or another embedder needs --out")
    try:
        report = evaluate(args.dataset, args.heldout, args.embedder, args.claude,
                          progress=lambda message: print(f"  {message}", flush=True))
    except CredentialError as error:
        parser.error(str(error))
    if args.out:
        written = write_report(report, args.out / "report.json", args.out / "evaluation.md")
    else:
        written = write_report(report, REPORT_JSON, REPORT_MARKDOWN, README)
    print(f"\n{matching_table(report)}\n\nParser, {parser_line(report)}.\n")
    print(f"{query_table(report, 'all')}\n\n{claude_line(report)}")
    print("written: " + ", ".join(map(str, written)))
    return 1 if report["claude"]["status"] == INCOMPLETE else 0


if __name__ == "__main__":
    sys.exit(main())

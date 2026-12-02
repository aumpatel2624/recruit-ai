"""CLI: python -m recruit_ai.search "snowflake developer with dbt" --city Pune --max-notice 30"""

import argparse
import json
import sys
from pathlib import Path

from ..ingest import INDEX
from ..ingest.embed import make_embedder
from ..ingest.pipeline import TRACE_NAME
from ..ingest.store import DB_NAME, Store
from ..ingest.trace import FileTrace
from .engine import MODES, Filters, search, shortlist


def _line(position, row):
    def shown(value, unit=""):
        return "?" if value is None else f"{value:g}{unit}"

    extra = f"  also {', '.join(row['other_records'])}" if row["other_records"] else ""
    first = (f"{position:>2}. {row['candidate_id']}  {row['name'] or '(no name)'}  "
             f"{row['headline'] or ''}{extra}")
    second = (f"    {shown(row['experience_years'], ' yrs')} | {row['current_city'] or '?'} | "
              f"notice {shown(row['notice_period_days'], 'd')} | "
              f"expects {shown(row['expected_ctc_lpa'], ' LPA')}")
    lines = [first, second, f"    {', '.join(row['skills'] or [])}"]
    if "verdict" in row:
        doubts = [f"{k} {v}" for k, v in row["checks"].items() if v != "pass"]
        missing = f"; missing {', '.join(row['missing_skills'])}" if row["missing_skills"] else ""
        lines.insert(1, f"    {row['verdict']} {row['score']:.2f}"
                        f"{' (' + ', '.join(doubts) + ')' if doubts else ''}{missing}")
    return "\n".join(lines)


def main(argv=None):
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.search", description=__doc__)
    parser.add_argument("query", nargs="?", default="")
    parser.add_argument("--order", help="shortlist for a parsed job order (id or client reference)")
    parser.add_argument("--skill", action="append", default=[], help="required; repeatable")
    parser.add_argument("--min-exp", type=float)
    parser.add_argument("--max-exp", type=float)
    parser.add_argument("--city", action="append", default=[], help="current or preferred")
    parser.add_argument("--relocation", action="store_true", help="with --city: accept movers")
    parser.add_argument("--max-notice", type=int, help="days")
    parser.add_argument("--max-pay", type=float, help="expected pay in LPA")
    parser.add_argument("--include-unknown", action="store_true")
    parser.add_argument("--mode", choices=MODES, default="hybrid")
    parser.add_argument("--limit", type=int, default=10)
    parser.add_argument("--index", type=Path, default=INDEX)
    parser.add_argument("--json", action="store_true")
    args = parser.parse_args(argv)
    filters = Filters(args.skill, args.min_exp, args.max_exp, args.city, args.relocation,
                      args.max_notice, args.max_pay, args.include_unknown)
    if not (args.index / DB_NAME).is_file():
        parser.error(f"no database in {args.index}; run python -m recruit_ai.ingest first")
    if args.order and (args.query or filters != Filters()):
        parser.error("--order cannot be combined with a query or filters")

    store = Store(args.index)
    try:
        if args.order:
            known = [r[0] for r in store.db.execute("SELECT DISTINCT order_id FROM matches")]
            found = [o for o in known if o == args.order or o.split("#")[-1] == args.order]
            if len(found) != 1:
                print(f"no saved matches for exactly one order named {args.order}")
                return 1
            rows = shortlist(store, found[0], args.limit)
        else:
            needs_model = args.query.strip() and args.mode != "keyword"
            embedder = make_embedder(store.meta("embedder")) if needs_model else None
            rows = search(store, args.query, filters, embedder, args.mode, args.limit)
    finally:
        store.close()

    trace = FileTrace(args.index / TRACE_NAME)
    trace.emit("search.query", f"{len(rows)} results",
               order_id=found[0] if args.order else None, query=args.query, mode=args.mode,
               filters={k: v for k, v in vars(filters).items() if v not in (None, False, [])},
               results=[r["candidate_id"] for r in rows])
    trace.flush()
    if args.json:
        print(json.dumps(rows, indent=2, ensure_ascii=False))
    else:
        print("\n".join(_line(n, r) for n, r in enumerate(rows, 1)) or "no matches")
    return 0


if __name__ == "__main__":
    sys.exit(main())

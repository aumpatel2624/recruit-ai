"""CLI: python -m recruit_ai.match {run,show,decide,forward}"""

import argparse
import sys
from pathlib import Path

from ..ingest import INDEX, ORDERS
from ..ingest.embed import make_embedder
from ..ingest.store import DB_NAME, Store
from . import RUNS, decisions, quality
from .backends import BACKENDS, CredentialError, make_matcher
from .brief import load_queue, select
from .loop import RESULTS, TRACE, Pool, run

CLAUDE_DEFAULT_LIMIT = 3  # a model run costs money; ask for more explicitly


def _parser():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.match", description=__doc__)
    commands = parser.add_subparsers(dest="command", required=True)

    sub = commands.add_parser("run", help="match job orders against the candidate database")
    sub.add_argument("--order", action="append", default=[], help="id or client reference")
    sub.add_argument("--limit", type=int, help="first N orders of the queue "
                     f"(claude backend default: {CLAUDE_DEFAULT_LIMIT})")
    sub.add_argument("--backend", choices=BACKENDS, default="rules")
    sub.add_argument("--model", help="model for the claude backend")
    sub.add_argument("--index", type=Path, default=INDEX)
    sub.add_argument("--orders", type=Path, default=ORDERS, help="parsed job orders")
    sub.add_argument("--rounds", type=int, default=quality.MAX_ROUNDS)
    sub.add_argument("--top", type=int, default=quality.SHORTLIST)
    sub.add_argument("--out", type=Path, help="default: data/match/<backend>")

    for name, text in (("show", "one order's shortlist and decisions"),
                       ("decide", "record the recruiter's accept or reject"),
                       ("forward", "release the accepted candidates of an order")):
        sub = commands.add_parser(name, help=text)
        sub.add_argument("--order", required=True, help="id or client reference")
        sub.add_argument("--out", type=Path, default=RUNS / "rules", help="run directory")
        if name == "decide":
            sub.add_argument("--candidate", required=True)
            choice = sub.add_mutually_exclusive_group(required=True)
            choice.add_argument("--accept", dest="decision", action="store_const",
                                const=decisions.ACCEPT)
            choice.add_argument("--reject", dest="decision", action="store_const",
                                const=decisions.REJECT)
            sub.add_argument("--by", required=True, help="who decided")
            sub.add_argument("--note", default="", help="required with --reject")
    return parser


def _run(args, parser):
    if not (args.index / DB_NAME).is_file():
        parser.error(f"no database in {args.index}; run python -m recruit_ai.ingest first")
    if args.rounds < 1 or args.top < 1 or (args.limit is not None and args.limit < 1):
        parser.error("--rounds, --top and --limit must be at least 1")
    try:
        records = load_queue(args.orders)
        if args.order:
            records = select(records, args.order)
        options = {"model": args.model} if args.backend == "claude" else {}
        matcher = make_matcher(args.backend, **options)
    except (CredentialError, ValueError, OSError) as error:
        parser.error(str(error))
    limit = args.limit
    if limit is None and args.backend == "claude" and not args.order:
        limit = CLAUDE_DEFAULT_LIMIT
    records = records[:limit]
    out = args.out or RUNS / args.backend

    def progress(result):
        print(f"  {result['position']:>2}. {result['order_id']}: {len(result['rounds'])} rounds, "
              f"{result['scored']} scored, {result['qualified']}/{result['target']} qualified"
              f"{', thin' if result['thin'] else ''}", flush=True)

    store = Store(args.index)
    try:
        pool = Pool(store, make_embedder(store.meta("embedder")))
        _, summary = run(records, pool, matcher, out, args.rounds, args.top, progress)
    finally:
        store.close()
    print(f"{summary['orders']} orders, {summary['target_met']} met their target, "
          f"{summary['thin']} thin; {summary['scored']} candidates scored in "
          f"{summary['rounds']} rounds, {summary['seconds']}s")
    stats = matcher.stats
    if stats:
        print(f"model {matcher.model}: {stats['calls']} calls, {stats['cache_hits']} cached, "
              f"{stats['failures']} failed, {stats['fallbacks']} fell back to rules, "
              f"{stats['input_tokens']} input and {stats['output_tokens']} output tokens, "
              f"${stats['cost_usd']:.4f}, {stats['seconds']:.1f}s")
    print(f"written to {out} ({RESULTS}, {TRACE}); every shortlist awaits a recruiter decision")
    return 1 if stats and stats["fallbacks"] else 0


def _show(out, name):
    result = decisions.order(out, name)
    states = decisions.status(out, result)
    brief = result["brief"]
    print(f"{result['order_id']}  {result['client']}  {brief['title']}"
          f"{'  [VMS]' if result['vms'] else ''}")
    print(f"must have: {', '.join(brief['must_have'] or [])}")
    print(f"{result['qualified']}/{result['target']} qualified, {result['scored']} scored in "
          f"{len(result['rounds'])} rounds ({result['stop_reason']})")
    for entry in result["shortlist"]:
        state, event = states[entry["candidate_id"]]
        who = f" by {event['data']['by']}" if event else ""
        print(f"{entry['rank']:>2}. {entry['candidate_id']}  score {entry['score']}  "
              f"{'qualified' if entry['qualifies'] else 'stretch'}  [{state}{who}]  "
              f"{entry['headline'] or ''}")
        print(f"    reasons: {'; '.join(entry['reasons'])}")
        if entry["gaps"]:
            print(f"    gaps: {'; '.join(entry['gaps'])}")
    if result["external"]:
        searches = result["external"]
        print("internal match is thin; searches to run by hand:")
        print(f"  LinkedIn: {searches['linkedin']['boolean']}")
        if searches["linkedin"]["location_filter"]:
            print(f"    location filter: {searches['linkedin']['location_filter']}")
        print("  Naukri: " + "; ".join(f"{k}={v}" for k, v in searches["naukri"].items()
                                       if v not in (None, [], False)))


def main(argv=None):
    parser = _parser()
    args = parser.parse_args(argv)
    if args.command == "run":
        return _run(args, parser)
    if not (args.out / RESULTS).is_file():
        parser.error(f"no run in {args.out}; run python -m recruit_ai.match run first")
    try:
        if args.command == "show":
            _show(args.out, args.order)
        elif args.command == "decide":
            decisions.record(args.out, args.order, args.candidate, args.decision, args.by,
                             args.note)
            print(f"recorded: {args.decision} {args.candidate} for {args.order}")
        else:
            result, accepted = decisions.forward(args.out, args.order)
            for entry in accepted:
                print(f"{entry['candidate_id']}  score {entry['score']}  "
                      f"accepted by {entry['decided_by']}")
            print(f"{len(accepted)} released for {result['order_id']}")
    except decisions.DecisionError as error:
        print(f"REFUSED: {error}")
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())

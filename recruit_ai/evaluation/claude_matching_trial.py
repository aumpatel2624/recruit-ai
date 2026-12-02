"""The Claude matching backend on at most three job orders, run only on request and only
when the environment already holds a credential."""

import datetime as dt

from ..claude_sdk import credentials
from ..claude_sdk.credentials import CREDENTIAL_ENV
from ..match.backends.claude_matcher import ClaudeMatcher
from ..match.run_files import RESULTS, TRACE
from ..synth.jsonl_files import read_jsonl
from .claude_matching_comparison import compare
from .claude_model_calls import call_latency, events, failures, usage_by
from .job_order_matching import loop_totals, match_orders
from .ranking_scores import aggregate
from .truth_order_records import parsed_key, truth_key

MAX_ORDERS = 3
VARIABLES = " or ".join(CREDENTIAL_ENV)
COMMAND = "python -m recruit_ai.evaluation --claude"
MEASURED, INCOMPLETE, UNVERIFIED = "measured", "incomplete", "unverified"
CLAUDE_RUN, RULES_RUN = "matching_claude", "matching_rules_same_orders"


def require_credential():
    credentials.require_credential("--claude")


def unverified():
    return {"status": UNVERIFIED, "command": COMMAND,
            "reason": f"this run was made without --claude, so no job order was sent to a "
                      f"model. It needs {VARIABLES} in the environment."}


def claude_report(jobs, labels, records, pool, scratch, ask=None, traces=None, cache_dir=None):
    """The first MAX_ORDERS orders of the queue, with the rule backend on the same orders.
    Both runs are written under `traces`. Without `cache_dir` the answer cache starts empty;
    an answer read from a cache adds no call, tokens, cost or time. `ask` replaces the model
    call in tests."""
    by_key = {truth_key(j): j for j in jobs}
    records = [r for r in records if parsed_key(r) in by_key][:MAX_ORDERS]
    chosen = [by_key[parsed_key(r)] for r in records]
    matcher = ClaudeMatcher(cache_dir=cache_dir or scratch / "claude_cache", ask=ask)
    claude_out, rules_out = ((traces or scratch) / name for name in (CLAUDE_RUN, RULES_RUN))
    rows = match_orders(chosen, labels, records, pool, claude_out, matcher)
    trace = events(claude_out / TRACE)
    usage = usage_by(trace, "order_id")
    for row, record in zip(rows, records):
        row["usage"] = usage.get(record["order_id"])
    rules = match_orders(chosen, labels, records, pool, rules_out)
    stats = dict(matcher.stats)
    clean = not (stats["failures"] or stats["fallbacks"])
    sides = [(found, read_jsonl(out / RESULTS), events(out / TRACE))
             for found, out in ((rows, claude_out), (rules, rules_out))]
    return {"status": MEASURED if clean else INCOMPLETE, "command": COMMAND,
            "measured_on": dt.date.today().isoformat(),
            "model": matcher.model, "usage": stats,
            "cost_per_order_usd": stats["cost_usd"] / len(rows) if rows else None,
            "call_seconds": call_latency(trace), "failures": failures(trace),
            "summary": aggregate(rows), "loop": loop_totals(rows), "orders": rows,
            "rules_on_the_same_orders": {"summary": aggregate(rules), "loop": loop_totals(rules),
                                         "orders": rules},
            "comparison": compare(chosen, labels, records, *sides)}

"""The Claude matching backend on at most three job orders, run only on request and only
when the environment already holds a credential."""

import json

from ..claude_sdk import credentials
from ..claude_sdk.credentials import CREDENTIAL_ENV
from ..match.backends.claude_matcher import ClaudeMatcher
from ..match.run_files import TRACE
from .job_order_matching import loop_totals, match_orders
from .ranking_scores import aggregate
from .truth_order_records import parsed_key, truth_key

MAX_ORDERS = 3
VARIABLES = " or ".join(CREDENTIAL_ENV)
COMMAND = "ANTHROPIC_API_KEY=your-key python -m recruit_ai.evaluation --claude"
MEASURED, INCOMPLETE, UNVERIFIED = "measured", "incomplete", "unverified"


def require_credential():
    credentials.require_credential("--claude")


def unverified():
    return {"status": UNVERIFIED, "command": COMMAND,
            "reason": f"this run was made without --claude, so no job order was sent to a "
                      f"model. It needs {VARIABLES} in the environment."}


def _usage_by_order(trace):
    usage = {}
    for event in map(json.loads, trace.read_text(encoding="utf-8").splitlines()):
        if event["step"] == "llm.call":
            total = usage.setdefault(event["order_id"], dict.fromkeys(
                ("calls", "input_tokens", "output_tokens", "cost_usd"), 0))
            total["calls"] += not event["data"]["cached"]
            for name in ("input_tokens", "output_tokens", "cost_usd"):
                total[name] += event["data"][name] or 0
    return usage


def claude_report(jobs, labels, records, pool, scratch, ask=None):
    """The first MAX_ORDERS orders of the queue, with the rule backend on the same orders.
    The answer cache starts empty, so calls, tokens, cost and time are those of real requests.
    `ask` replaces the model call in tests."""
    by_key = {truth_key(j): j for j in jobs}
    records = [r for r in records if parsed_key(r) in by_key][:MAX_ORDERS]
    chosen = [by_key[parsed_key(r)] for r in records]
    matcher = ClaudeMatcher(cache_dir=scratch / "claude_cache", ask=ask)
    rows = match_orders(chosen, labels, records, pool, scratch / "claude_run", matcher)
    usage = _usage_by_order(scratch / "claude_run" / TRACE)
    for row, record in zip(rows, records):
        row["usage"] = usage.get(record["order_id"])
    rules = match_orders(chosen, labels, records, pool, scratch / "claude_rules")
    stats = dict(matcher.stats)
    clean = not (stats["failures"] or stats["fallbacks"])
    return {"status": MEASURED if clean else INCOMPLETE, "command": COMMAND,
            "model": matcher.model, "usage": stats,
            "cost_per_order_usd": stats["cost_usd"] / len(rows) if rows else None,
            "summary": aggregate(rows), "loop": loop_totals(rows), "orders": rows,
            "rules_on_the_same_orders": {"summary": aggregate(rules), "loop": loop_totals(rules)}}

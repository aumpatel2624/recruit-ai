"""Model calls, latency and failures read back from the trace of a Claude run."""

import json

from .ranking_metrics import spread

TOTALS = ("input_tokens", "output_tokens", "cost_usd")


def events(trace):
    return [json.loads(line) for line in trace.read_text(encoding="utf-8").splitlines()]


def _calls(trace):
    return [e for e in trace if e["step"] == "llm.call"]


def usage_by(trace, key):
    """{order_id or candidate_id: calls, tokens and cost of the requests made for it}."""
    found = {}
    for event in _calls(trace):
        name = event[key] if key in event else event["data"][key]
        total = found.setdefault(name, dict.fromkeys(("calls", *TOTALS), 0))
        total["calls"] += not event["data"]["cached"]
        for field in TOTALS:
            total[field] += event["data"].get(field) or 0
    return found


def call_latency(trace):
    """Seconds per answered request."""
    return spread(e["data"]["seconds"] for e in _calls(trace)
                  if not e["data"]["cached"] and e["data"].get("seconds") is not None)


def failures(trace):
    """Every step or file that did not get the model's answer, with the reason."""
    return [{"order_id": e["order_id"], "candidate_id": e["data"].get("candidate_id"),
             "task": e["data"].get("task"),
             "reason": e["data"].get("reason") or e["data"].get("detail")}
            for e in trace if e["step"] in ("match.fallback", "extract.fallback", "source.error")]

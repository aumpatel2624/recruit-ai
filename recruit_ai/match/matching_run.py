"""A matching run over the queue, writing results, trace and summary."""

import json
import os
import time
from pathlib import Path

from ..tracing.trace_file import FileTrace
from .order_matching import match_order
from .qualification_rule import MAX_ROUNDS, SHORTLIST, rule
from .run_files import RESULTS, RUN, TRACE


def _replace(path, text):
    partial = path.with_name(path.name + ".tmp")
    partial.write_bytes(text.encode("utf-8"))
    os.replace(partial, path)


def run(records, pool, matcher, out, max_rounds=MAX_ROUNDS, top=SHORTLIST,
        progress=None):
    """Match the orders in the order given and write results, trace and run summary to
    `out`, replacing an earlier run. Decision records there are kept."""
    out = Path(out)
    out.mkdir(parents=True, exist_ok=True)
    for name in (RESULTS, TRACE, RUN):
        (out / name).unlink(missing_ok=True)
    trace = FileTrace(out / TRACE)
    started = time.monotonic()
    summary = {"backend": matcher.name, "model": matcher.model,
               "embedder": pool.embedder.name, "records": len(pool.records),
               "rule": dict(rule(), max_rounds=max_rounds), "shortlist": top}
    trace.emit("run.start", "matching run started", orders=len(records), **summary)
    results = []
    for record in records:
        def emit(step, message, level="info", _order=record["order_id"], **data):
            trace.emit(step, message, order_id=_order, level=level, **data)

        results.append(match_order(record, pool, matcher, emit, max_rounds, top))
        trace.flush()
        _replace(out / RESULTS,
                 "".join(json.dumps(r, ensure_ascii=False) + "\n" for r in results))
        if progress:
            progress(results[-1])
    stats = matcher.stats or {"calls": 0, "cache_hits": 0, "failures": 0, "fallbacks": 0,
                              "input_tokens": 0, "output_tokens": 0, "cost_usd": 0.0,
                              "seconds": 0.0}
    summary.update(
        orders=len(results), rounds=sum(len(r["rounds"]) for r in results),
        scored=sum(r["scored"] for r in results),
        qualified=sum(r["qualified"] for r in results),
        target_met=sum(not r["thin"] for r in results),
        thin=sum(r["thin"] for r in results), llm=stats,
        seconds=round(time.monotonic() - started, 1))
    trace.emit("run.end", "matching run finished", **summary)
    trace.flush()
    _replace(out / RUN, json.dumps(summary, indent=2) + "\n")
    return results, summary

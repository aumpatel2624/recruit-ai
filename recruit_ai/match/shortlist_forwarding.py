"""The gate behind the decision record.

Nothing leaves a shortlist without a decision: `forward` returns only candidates whose
latest decision is accept and was made on the shortlist entry as it stands now."""

from pathlib import Path

from ..tracing.trace_file import FileTrace
from .recruiter_decisions import ACCEPT, FORWARDED, DecisionError, order, status


def forward(out, order_name):
    """Write and return the accepted candidates of one order. Raises when there is none."""
    result = order(out, order_name)
    states = status(out, result)
    accepted = [dict(e, decided_by=states[e["candidate_id"]][1]["data"]["by"])
                for e in result["shortlist"] if states[e["candidate_id"]][0] == ACCEPT]
    if not accepted:
        raise DecisionError(f"nothing to forward: no candidate of {result['order_id']} has a "
                            "current accept decision")
    trace = FileTrace(Path(out) / FORWARDED)
    trace.emit("forward.release", f"{len(accepted)} accepted candidates",
               order_id=result["order_id"],
               candidates=[{k: e[k] for k in ("candidate_id", "score", "decided_by")}
                           for e in accepted])
    trace.flush()
    return result, accepted

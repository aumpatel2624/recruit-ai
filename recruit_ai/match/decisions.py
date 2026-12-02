"""The recruiter's accept or reject record, and the gate behind it.

Nothing leaves a shortlist without a decision: `forward` returns only candidates whose
latest decision is accept and was made on the shortlist entry as it stands now.
"""

import hashlib
import json
from pathlib import Path

from ..ingest.trace import FileTrace
from .loop import read_results

DECISIONS, FORWARDED = "decisions.jsonl", "forwarded.jsonl"
ACCEPT, REJECT, PENDING, STALE = "accept", "reject", "pending", "stale"


class DecisionError(ValueError):
    pass


def digest(result, entry):
    """What the recruiter saw: the role and this candidate's entry, apart from rank."""
    seen = [result["order_id"], result["brief"],
            {k: v for k, v in entry.items() if k != "rank"}]
    return hashlib.sha256(json.dumps(seen, sort_keys=True).encode()).hexdigest()[:16]


def order(out, name):
    found = [r for r in read_results(out)
             if name in (r["order_id"], r["order_id"].split("#")[-1])]
    if len(found) != 1:
        raise DecisionError(f"not exactly one job order named {name} in this run")
    return found[0]


def _entry(result, candidate_id):
    for entry in result["shortlist"]:
        if entry["candidate_id"] == candidate_id:
            return entry
    raise DecisionError(f"{candidate_id} is not on the shortlist of {result['order_id']}")


def record(out, order_name, candidate_id, decision, by, note=""):
    """Append one decision. A later decision on the same candidate replaces an earlier."""
    if decision not in (ACCEPT, REJECT):
        raise DecisionError(f"decision must be {ACCEPT} or {REJECT}")
    if not by.strip():
        raise DecisionError("say who decided")
    if decision == REJECT and not note.strip():
        raise DecisionError("a rejection needs a reason")
    result = order(out, order_name)
    entry = _entry(result, candidate_id)
    trace = FileTrace(Path(out) / DECISIONS)
    trace.emit("decision.record", f"{decision} {candidate_id}", order_id=result["order_id"],
               candidate_id=candidate_id, decision=decision, by=by.strip(), note=note.strip(),
               score=entry["score"], qualifies=entry["qualifies"],
               entry=digest(result, entry))
    trace.flush()


def status(out, result):
    """{candidate_id: (state, decision event or None)} for one order's shortlist."""
    latest = {}
    path = Path(out) / DECISIONS
    if path.is_file():
        for line in path.read_text(encoding="utf-8").splitlines():
            event = json.loads(line)
            if event["order_id"] == result["order_id"]:
                latest[event["data"]["candidate_id"]] = event
    states = {}
    for entry in result["shortlist"]:
        event = latest.get(entry["candidate_id"])
        if event is None:
            state = PENDING
        elif event["data"]["entry"] != digest(result, entry):
            state = STALE  # the shortlist changed after the decision
        else:
            state = event["data"]["decision"]
        states[entry["candidate_id"]] = (state, event)
    return states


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

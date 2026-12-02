"""The matching loop for one job order: plan, retrieve, gate on evidence, score, judge, retry."""

import json
import time
from dataclasses import asdict

from ..ingest.order_fit_checks import FAIL
from .backends.matcher_interface import Candidate
from .qualification_rule import (
    CHECKS, MAX_ROUNDS, RETRIEVE, SHORTLIST, checks_of, qualifies, shortfall, target)
from .role_brief import brief_of
from .skill_evidence import find

AWAITING = "awaiting_recruiter"
BLOCKED = "blocked_no_must_have"


def _order_key(entry):
    failed = sum(r == FAIL for r in entry["checks"].values())
    return (not entry["qualifies"], bool(entry["unsupported"]), failed, -entry["score"],
            entry["found_in_round"], entry["candidate_id"])


def _entry(candidate, assessment):
    value = candidate.profile.value
    return {
        "candidate_id": candidate.candidate_id, "person_id": candidate.person_id,
        "other_records": candidate.other_records,
        **{n: value(n) for n in ("headline", "experience_years", "current_city",
                                 "notice_period_days", "expected_ctc_lpa")},
        "score": assessment["score"],
        "qualifies": qualifies(assessment["score"], candidate.checks,
                               assessment["unsupported"]),
        "checks": candidate.checks, "evidence": candidate.evidence,
        "reasons": assessment["reasons"], "gaps": assessment["gaps"],
        "unsupported": assessment["unsupported"], "scored_by": assessment["scored_by"],
        "found_in_round": candidate.found_in_round,
    }


def match_order(record, pool, matcher, emit, max_rounds=MAX_ROUNDS,
                top=SHORTLIST):
    """Run the rounds for one job order and return its result. `emit` takes trace events."""
    started = time.monotonic()
    brief = brief_of(record)
    wanted = target(brief)
    emit("order.start", f"matching {brief['title']}", position=record["position"],
         vms=record["vms"], urgent=record["urgent"], brief=brief, target=wanted)
    result = {"order_id": record["order_id"], "position": record["position"],
              "vms": record["vms"], "urgent": record["urgent"],
              "client": record["fields"]["client"]["value"], "brief": brief, "target": wanted,
              "status": AWAITING, "stop_reason": None, "rounds": [], "scored": 0,
              "qualified": 0, "thin": True, "shortlist": [], "external": None}
    must = brief.get("must_have") or []
    if not must:
        result.update(status=BLOCKED, stop_reason="the job order has no must-have skill")
        emit("loop.stop", result["stop_reason"], level="warning", rounds=0,
             reason=result["stop_reason"])
        return result

    seen, entries, history, tried = set(), [], [], set()
    stop = f"round cap of {max_rounds} reached"
    for number in range(1, max_rounds + 1):
        plan = matcher.plan(brief, history, emit)
        key = plan and json.dumps([plan.queries, plan.filters], sort_keys=True)
        if plan is None or key in tried:
            stop = "no new search to try"
            break
        tried.add(key)
        emit("plan.write", f"round {number} search plan", round=number, **asdict(plan))

        clock = time.monotonic()
        rows = pool.retrieve(plan, RETRIEVE, emit, number)
        new = [r for r in rows if r["person_id"] not in seen]
        seen.update(r["person_id"] for r in new)
        emit("retrieve.done", f"{len(rows)} people retrieved, {len(new)} new", round=number,
             retrieved=len(rows), new=len(new),
             candidates=[r["candidate_id"] for r in rows],
             seconds=round(time.monotonic() - clock, 3))

        passed, excluded = [], []
        for row in new:
            cid = row["candidate_id"]
            profile, chunks = pool.records[cid]["profile"], pool.chunks.get(cid, [])
            found = find(profile, chunks, must)
            if len(found) < len(must):
                excluded.append({"candidate_id": cid,
                                 "missing": [s for s in must if s not in found]})
                continue
            passed.append(Candidate(cid, row["person_id"], row["other_records"], profile, chunks,
                                    found, checks_of(profile, brief), number))
        emit("evidence.gate", f"{len(passed)} of {len(new)} have evidence for every must-have",
             round=number, checked=len(new), passed=len(passed), excluded=excluded)

        clock = time.monotonic()
        scored = [_entry(c, a) for c, a in zip(passed, matcher.score(brief, passed, emit))]
        for item in scored:
            emit("score.candidate", f"{item['candidate_id']} scored {item['score']}",
                 round=number, **{k: item[k] for k in (
                     "candidate_id", "score", "qualifies", "checks", "reasons", "gaps",
                     "unsupported", "scored_by")},
                 evidence={s: e["how"] for s, e in item["evidence"].items()})
        entries += scored
        qualified = sum(e["qualifies"] for e in entries)
        emit("score.done", f"{len(scored)} scored", round=number, scored=len(scored),
             seconds=round(time.monotonic() - clock, 3))

        funnel = {"round": number, "retrieved": len(rows), "new": len(new),
                  "without_evidence": len(excluded), "scored": len(scored),
                  "newly_qualified": sum(e["qualifies"] for e in scored),
                  "qualified": qualified, "target": wanted,
                  "failed_checks": {n: sum(e["checks"][n] == FAIL for e in scored)
                                    for n in CHECKS}}
        history.append(dict(funnel, queries=plan.queries, filters=plan.filters))
        good = qualified >= wanted
        emit("quality.judge", f"{qualified} of {wanted} qualified: "
             f"{'good' if good else 'not enough'}", good=good, **funnel)
        result["rounds"].append(dict(history[-1], rationale=plan.rationale,
                                     written_by=plan.written_by, retry_reason=None))
        if good:
            stop = "target met"
            break
        if number < max_rounds:
            reason = shortfall(funnel)
            result["rounds"][-1]["retry_reason"] = reason
            emit("loop.retry", "rewriting the search", round=number, reason=reason)

    # a retry that never happened has no reason to report
    if result["rounds"]:
        result["rounds"][-1]["retry_reason"] = None
    qualified = sum(e["qualifies"] for e in entries)
    emit("loop.stop", stop, rounds=len(result["rounds"]), reason=stop)
    entries.sort(key=_order_key)
    shortlist = [dict(e, rank=n) for n, e in enumerate(entries[:top], 1)]
    result.update(stop_reason=stop, scored=len(entries), qualified=qualified,
                  thin=qualified < wanted, shortlist=shortlist)
    if result["thin"]:
        result["external"] = matcher.external(brief, history, emit)
        emit("external.queries", "search strings for the recruiter to run",
             **result["external"])
    emit("shortlist.final", f"{len(shortlist)} candidates await a recruiter decision",
         status=AWAITING, qualified=qualified, thin=result["thin"],
         candidates=[{k: e[k] for k in ("rank", "candidate_id", "score", "qualifies")}
                     for e in shortlist])
    emit("order.end", "job order finished", rounds=len(result["rounds"]), scored=len(entries),
         qualified=qualified, seconds=round(time.monotonic() - started, 3))
    return result

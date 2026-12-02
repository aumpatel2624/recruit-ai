"""The loop for one job order, and a run over the queue."""

import json
import os
import time
from dataclasses import asdict
from pathlib import Path

from ..ingest import rank
from ..ingest.trace import FileTrace
from ..search.engine import RRF_K, Filters, search
from . import evidence, quality
from .backends import Candidate
from .brief import brief_of

RESULTS, TRACE, RUN = "results.jsonl", "trace.jsonl", "run.json"
AWAITING = "awaiting_recruiter"
BLOCKED = "blocked_no_must_have"


class Pool:
    """The candidate database, read once per run."""

    def __init__(self, store, embedder):
        self.store, self.embedder = store, embedder
        self.records = {r["candidate_id"]: r for r in store.records()}
        self.chunks = {}
        for candidate, text, _ in zip(*store.chunks()):
            self.chunks.setdefault(candidate, []).append(text)

    def retrieve(self, plan, limit, emit, number):
        """Up to `limit` people, the plan's queries combined by reciprocal rank fusion."""
        filters = Filters(**plan.filters)
        fused, rows = {}, {}
        for query in plan.queries:
            found = search(self.store, query, filters, self.embedder, limit=limit)
            emit("retrieve.query", f"{len(found)} people for one query", round=number,
                 query=query, filters=plan.filters, mode="hybrid", results=len(found))
            for position, row in enumerate(found, 1):
                person = row["person_id"]
                fused[person] = fused.get(person, 0) + 1 / (RRF_K + position)
                rows.setdefault(person, row)
        return [rows[p] for p in sorted(fused, key=lambda p: (-fused[p], p))[:limit]]


def _order_key(entry):
    failed = sum(r == rank.FAIL for r in entry["checks"].values())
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
        "qualifies": quality.qualifies(assessment["score"], candidate.checks,
                                       assessment["unsupported"]),
        "checks": candidate.checks, "evidence": candidate.evidence,
        "reasons": assessment["reasons"], "gaps": assessment["gaps"],
        "unsupported": assessment["unsupported"], "scored_by": assessment["scored_by"],
        "found_in_round": candidate.found_in_round,
    }


def match_order(record, pool, matcher, emit, max_rounds=quality.MAX_ROUNDS,
                top=quality.SHORTLIST):
    """Run the rounds for one job order and return its result. `emit` takes trace events."""
    started = time.monotonic()
    brief = brief_of(record)
    wanted = quality.target(brief)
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
        rows = pool.retrieve(plan, quality.RETRIEVE, emit, number)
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
            found = evidence.find(profile, chunks, must)
            if len(found) < len(must):
                excluded.append({"candidate_id": cid,
                                 "missing": [s for s in must if s not in found]})
                continue
            passed.append(Candidate(cid, row["person_id"], row["other_records"], profile, chunks,
                                    found, quality.checks_of(profile, brief), number))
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
                  "failed_checks": {n: sum(e["checks"][n] == rank.FAIL for e in scored)
                                    for n in quality.CHECKS}}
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
            reason = quality.shortfall(funnel)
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


def _replace(path, text):
    partial = path.with_name(path.name + ".tmp")
    partial.write_bytes(text.encode("utf-8"))
    os.replace(partial, path)


def run(records, pool, matcher, out, max_rounds=quality.MAX_ROUNDS, top=quality.SHORTLIST,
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
               "rule": dict(quality.rule(), max_rounds=max_rounds), "shortlist": top}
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


def read_results(out):
    path = Path(out) / RESULTS
    return [json.loads(x) for x in path.read_text(encoding="utf-8").splitlines() if x]

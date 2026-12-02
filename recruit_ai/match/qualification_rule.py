"""The rule that decides whether a round's results are good enough. Described in docs/match.md."""

from ..ingest import order_fit_checks
from ..ingest.candidate_ranking import MAX_DOUBTS_FOR_PARTIAL
from ..ingest.order_fit_checks import FAIL, PASS

MAX_ROUNDS = 4
RETRIEVE = 50
SHORTLIST = 10
SCORE_THRESHOLD = 70
MIN_TARGET, MAX_TARGET, PER_POSITION = 5, 10, 2
MAX_DOUBTS = MAX_DOUBTS_FOR_PARTIAL
CHECKS = ("experience", "location", "notice", "budget")  # skills go through the evidence gate


def checks_of(profile, brief):
    return {name: order_fit_checks.CHECKS[name](profile, brief) for name in CHECKS}


def target(brief):
    """Qualified people wanted: two per position, at least 5 and at most 10."""
    return min(MAX_TARGET, max(MIN_TARGET, PER_POSITION * (brief.get("positions") or 1)))


def qualifies(score, checks, unsupported=()):
    """Score at or above the threshold, no failed check, at most two checks short of a
    pass, and no must-have the scorer found unsupported."""
    results = list(checks.values())
    return (score >= SCORE_THRESHOLD and FAIL not in results
            and sum(r != PASS for r in results) <= MAX_DOUBTS and not unsupported)


def rule():
    """The rule's numbers, recorded with every run."""
    return {"score_threshold": SCORE_THRESHOLD, "max_doubtful_checks": MAX_DOUBTS,
            "target": {"per_position": PER_POSITION, "minimum": MIN_TARGET,
                       "maximum": MAX_TARGET},
            "max_rounds": MAX_ROUNDS, "retrieve": RETRIEVE}


def shortfall(funnel):
    """Why a round was not enough, in one sentence."""
    parts = [f"{funnel['qualified']} of {funnel['target']} qualified after round {funnel['round']}",
             f"{funnel['retrieved']} retrieved, {funnel['new']} new",
             f"{funnel['without_evidence']} lacked evidence for a must-have",
             f"{funnel['scored']} scored, {funnel['newly_qualified']} newly qualified"]
    failed = ", ".join(f"{n} {name}" for name, n in funnel["failed_checks"].items() if n)
    if failed:
        parts.append(f"failed checks among the scored: {failed}")
    return "; ".join(parts)

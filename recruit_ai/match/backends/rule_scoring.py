"""The rule backend's candidate score, with reasons and gaps in words."""

from ...ingest.order_fit_checks import DEFAULT_NOTICE_LIMIT, NEAR, PASS, POINTS, UNKNOWN
from ..skill_evidence import LISTED, STATED, USED

STRENGTH = {USED: 1.0, STATED: 0.75, LISTED: 0.75}

# One doubtful check costs more than every good-to-have: 5 points against 4.
WEIGHT_MUST, WEIGHT_GOOD, WEIGHT_CHECK = 0.56, 0.04, 0.1


def _years(value):
    return f"{value:g}"


def explain(brief, candidate):
    """Reasons and gaps in words, from the evidence and the checks."""
    value, checks = candidate.profile.value, candidate.checks
    reasons = [f"{skill}: " + {
        USED: "used in a job", STATED: "stated in the summary",
        LISTED: "listed as a skill"}[found["how"]]
        for skill, found in candidate.evidence.items()]
    gaps = []
    low, high = brief.get("min_experience_years"), brief.get("max_experience_years")
    band = f"{'any' if low is None else low}-{'any' if high is None else high} years"
    limit = brief.get("effective_notice_limit_days")
    limit = DEFAULT_NOTICE_LIMIT if limit is None else limit
    years, notice = value("experience_years"), value("notice_period_days")
    pay, budget = value("expected_ctc_lpa"), brief.get("budget_max_lpa")
    text = {
        "experience": "experience not stated" if years is None else
                      f"{_years(years)} years of experience against {band}",
        "location": "remote role" if brief.get("work_mode") == "remote" else
                    "no city in the job order" if brief.get("city") is None else
                    "current city not stated" if value("current_city") is None
                    and checks["location"] == UNKNOWN else
                    f"lives in or prefers {brief['city']}" if checks["location"] == PASS else
                    f"would have to relocate to {brief['city']}"
                    if checks["location"] == NEAR else
                    f"not in {brief['city']} and not open to relocating",
        "notice": "notice period not stated" if notice is None else
                  f"notice {notice} days against a limit of {limit}",
        "budget": "expected pay not stated" if pay is None else
                  "no budget in the job order" if budget is None else
                  f"expects {pay:g} LPA against a budget of {budget:g}",
    }
    for name, result in checks.items():
        (reasons if result == PASS else gaps).append(text[name])
    held = set(value("skills") or [])
    good = brief.get("good_to_have") or []
    if held.intersection(good):
        reasons.append("good to have: " + ", ".join(s for s in good if s in held))
    if set(good) - held:
        gaps.append("good-to-have not listed: " + ", ".join(s for s in good if s not in held))
    return reasons, gaps


def assess(brief, candidate):
    held = set(candidate.profile.value("skills") or [])
    good = brief.get("good_to_have") or []
    must = [STRENGTH[e["how"]] for e in candidate.evidence.values()]
    score = WEIGHT_MUST * (sum(must) / len(must) if must else 0)
    score += WEIGHT_GOOD * (sum(s in held for s in good) / len(good) if good else 0)
    score += WEIGHT_CHECK * sum(POINTS[r] for r in candidate.checks.values())
    reasons, gaps = explain(brief, candidate)
    return {"score": round(100 * score), "reasons": reasons, "gaps": gaps, "unsupported": [],
            "scored_by": "rules"}

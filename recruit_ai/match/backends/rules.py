"""Fixed-rule matching. No model and no network."""

from ...ingest import rank
from ...parser.skills import wordings
from .. import evidence, external
from .base import Matcher, Plan, quiet

STRENGTH = {evidence.USED: 1.0, evidence.STATED: 0.75, evidence.LISTED: 0.75}
# One doubtful check costs more than every good-to-have: 5 points against 4.
WEIGHT_MUST, WEIGHT_GOOD, WEIGHT_CHECK = 0.56, 0.04, 0.1


def role_text(brief):
    parts = [brief.get("title") or "", ", ".join(brief.get("must_have") or [])]
    return " ".join(filter(None, parts))


def near_bounds(brief):
    """Filters that keep everyone who could still pass or nearly pass each check."""
    filters = {}
    low, high = brief.get("min_experience_years"), brief.get("max_experience_years")
    if low is not None:
        filters["min_experience"] = max(0, low - rank.EXPERIENCE_SLACK_YEARS)
    if high is not None:
        filters["max_experience"] = high + rank.EXPERIENCE_SLACK_YEARS
    limit = brief.get("effective_notice_limit_days")
    limit = rank.DEFAULT_NOTICE_LIMIT if limit is None else limit
    filters["max_notice_days"] = limit + rank.NOTICE_SLACK_DAYS
    if brief.get("budget_max_lpa") is not None:
        filters["max_expected_lpa"] = round(brief["budget_max_lpa"] * rank.BUDGET_SLACK, 2)
    if brief.get("city") and brief.get("work_mode") != "remote":
        filters.update(cities=[brief["city"]], relocation=True)
    return filters


def ladder(brief):
    """The fixed sequence of searches, one per round."""
    must, good = brief.get("must_have") or [], brief.get("good_to_have") or []
    base = near_bounds(brief)
    described = f"{role_text(brief)} {', '.join(good)}".strip()
    reworded = " ".join(w for s in must for w in wordings(s)[1:3]) or role_text(brief)
    experience = {k: v for k, v in base.items() if k.endswith("experience")}
    return [
        Plan([described, role_text(brief)], base,
             "role and skills, within the near bounds of every check"),
        Plan([role_text(brief)], dict(base, skills=list(must)),
             "only people who list every must-have, so none is crowded out of the results"),
        Plan([reworded, described], dict(base, include_unknown=True),
             "other wordings of the skills; keep resumes that leave a filtered field out"),
        Plan([described], dict(experience, skills=list(must)),
             "drop location, notice and pay to find stretch candidates; they will not qualify"),
    ]


def _years(value):
    return f"{value:g}"


def explain(brief, candidate):
    """Reasons and gaps in words, from the evidence and the checks."""
    value, checks = candidate.profile.value, candidate.checks
    reasons = [f"{skill}: " + {
        evidence.USED: "used in a job", evidence.STATED: "stated in the summary",
        evidence.LISTED: "listed as a skill"}[found["how"]]
        for skill, found in candidate.evidence.items()]
    gaps = []
    low, high = brief.get("min_experience_years"), brief.get("max_experience_years")
    band = f"{'any' if low is None else low}-{'any' if high is None else high} years"
    limit = brief.get("effective_notice_limit_days")
    limit = rank.DEFAULT_NOTICE_LIMIT if limit is None else limit
    years, notice = value("experience_years"), value("notice_period_days")
    pay, budget = value("expected_ctc_lpa"), brief.get("budget_max_lpa")
    text = {
        "experience": "experience not stated" if years is None else
                      f"{_years(years)} years of experience against {band}",
        "location": "remote role" if brief.get("work_mode") == "remote" else
                    "no city in the job order" if brief.get("city") is None else
                    "current city not stated" if value("current_city") is None
                    and checks["location"] == rank.UNKNOWN else
                    f"lives in or prefers {brief['city']}" if checks["location"] == rank.PASS else
                    f"would have to relocate to {brief['city']}"
                    if checks["location"] == rank.NEAR else
                    f"not in {brief['city']} and not open to relocating",
        "notice": "notice period not stated" if notice is None else
                  f"notice {notice} days against a limit of {limit}",
        "budget": "expected pay not stated" if pay is None else
                  "no budget in the job order" if budget is None else
                  f"expects {pay:g} LPA against a budget of {budget:g}",
    }
    for name, result in checks.items():
        (reasons if result == rank.PASS else gaps).append(text[name])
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
    score += WEIGHT_CHECK * sum(rank.POINTS[r] for r in candidate.checks.values())
    reasons, gaps = explain(brief, candidate)
    return {"score": round(100 * score), "reasons": reasons, "gaps": gaps, "unsupported": [],
            "scored_by": "rules"}


class RuleMatcher(Matcher):
    name = "rules"

    def plan(self, brief, rounds, emit=quiet):
        plans = ladder(brief)
        return plans[len(rounds)] if len(rounds) < len(plans) else None

    def score(self, brief, candidates, emit=quiet):
        return [assess(brief, c) for c in candidates]

    def external(self, brief, rounds, emit=quiet):
        return dict(external.build(brief), written_by="rules")

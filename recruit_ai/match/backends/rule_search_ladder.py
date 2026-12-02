"""The fixed sequence of searches of the rule backend."""

from ...ingest.order_fit_checks import (
    BUDGET_SLACK, DEFAULT_NOTICE_LIMIT, EXPERIENCE_SLACK_YEARS, NOTICE_SLACK_DAYS)
from ...vocabulary.skill_aliases import wordings
from .matcher_interface import Plan


def role_text(brief):
    parts = [brief.get("title") or "", ", ".join(brief.get("must_have") or [])]
    return " ".join(filter(None, parts))


def near_bounds(brief):
    """Filters that keep everyone who could still pass or nearly pass each check."""
    filters = {}
    low, high = brief.get("min_experience_years"), brief.get("max_experience_years")
    if low is not None:
        filters["min_experience"] = max(0, low - EXPERIENCE_SLACK_YEARS)
    if high is not None:
        filters["max_experience"] = high + EXPERIENCE_SLACK_YEARS
    limit = brief.get("effective_notice_limit_days")
    limit = DEFAULT_NOTICE_LIMIT if limit is None else limit
    filters["max_notice_days"] = limit + NOTICE_SLACK_DAYS
    if brief.get("budget_max_lpa") is not None:
        filters["max_expected_lpa"] = round(brief["budget_max_lpa"] * BUDGET_SLACK, 2)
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

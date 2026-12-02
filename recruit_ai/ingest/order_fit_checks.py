"""The pass, near, fail or unknown checks of a candidate against a job order.

The thresholds are the ones a recruiter at the fictional firm uses, as written in the
README labelling rule."""

PASS, NEAR, FAIL, UNKNOWN = "pass", "near", "fail", "unknown"
EXPERIENCE_SLACK_YEARS = 1.5
NOTICE_SLACK_DAYS = 30
BUDGET_SLACK = 1.15
DEFAULT_NOTICE_LIMIT = 90
POINTS = {PASS: 1.0, NEAR: 0.5, UNKNOWN: 0.4, FAIL: 0.0}


def _skills(profile, order):
    must, held = order.get("must_have") or [], set(profile.value("skills") or [])
    if not must or not held:
        return UNKNOWN
    have = sum(s in held for s in must)
    if have == len(must):
        return PASS
    return NEAR if len(must) - have == 1 and have >= 2 else FAIL


def _experience(profile, order):
    years = profile.value("experience_years")
    low, high = order.get("min_experience_years"), order.get("max_experience_years")
    if years is None:
        return UNKNOWN
    low, high = low or 0, 99 if high is None else high
    if low <= years <= high:
        return PASS
    return NEAR if low - EXPERIENCE_SLACK_YEARS <= years <= high + EXPERIENCE_SLACK_YEARS else FAIL


def _location(profile, order):
    city = order.get("city")
    if order.get("work_mode") == "remote":
        return PASS
    current = profile.value("current_city")
    if city is None:
        return UNKNOWN
    if city == current or city in (profile.value("preferred_cities") or []):
        return PASS
    if profile.value("open_to_relocate"):
        return NEAR
    return UNKNOWN if current is None else FAIL


def _notice(profile, order):
    days = profile.value("notice_period_days")
    limit = order.get("effective_notice_limit_days")
    limit = DEFAULT_NOTICE_LIMIT if limit is None else limit
    if days is None:
        return UNKNOWN
    if days <= limit:
        return PASS
    return NEAR if days <= limit + NOTICE_SLACK_DAYS else FAIL


def _budget(profile, order):
    expected, budget = profile.value("expected_ctc_lpa"), order.get("budget_max_lpa")
    if expected is None or budget is None:
        return UNKNOWN
    if expected <= budget:
        return PASS
    return NEAR if expected <= budget * BUDGET_SLACK else FAIL


CHECKS = {"skills": _skills, "experience": _experience, "location": _location,
          "notice": _notice, "budget": _budget}

"""Rank a candidate against parsed job orders.

Each criterion is pass, near, fail or unknown. The thresholds are the ones a
recruiter at the fictional firm uses, as written in the README labelling rule.
"""

import json
from pathlib import Path

PASS, NEAR, FAIL, UNKNOWN = "pass", "near", "fail", "unknown"
STRONG, PARTIAL, POOR = "strong", "partial", "poor"
VERDICT_ORDER = {STRONG: 0, PARTIAL: 1, POOR: 2}

EXPERIENCE_SLACK_YEARS = 1.5
NOTICE_SLACK_DAYS = 30
BUDGET_SLACK = 1.15
DEFAULT_NOTICE_LIMIT = 90
MAX_DOUBTS_FOR_PARTIAL = 2

POINTS = {PASS: 1.0, NEAR: 0.5, UNKNOWN: 0.4, FAIL: 0.0}
WEIGHTS = {"must_have": 0.5, "good_to_have": 0.1, "experience": 0.1, "location": 0.1,
           "notice": 0.1, "budget": 0.1}


def load_orders(path):
    """Orders written by the job-order parser: [(order_id, urgent, {field: value})]."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [(o["order_id"], o["urgent"], {n: f["value"] for n, f in o["fields"].items()})
            for o in map(json.loads, filter(None, lines))]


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


def assess(profile, order):
    """{"verdict", "score" in 0..1, "checks", "missing_skills"} for one pair."""
    checks = {name: check(profile, order) for name, check in CHECKS.items()}
    results = list(checks.values())
    if all(r == PASS for r in results):
        verdict = STRONG
    elif FAIL not in results and sum(r != PASS for r in results) <= MAX_DOUBTS_FOR_PARTIAL:
        verdict = PARTIAL
    else:
        verdict = POOR
    held = set(profile.value("skills") or [])
    coverage = {name: (sum(s in held for s in wanted) / len(wanted) if wanted else 0.0)
                for name in ("must_have", "good_to_have")
                for wanted in [order.get(name) or []]}
    score = sum(WEIGHTS[n] * v for n, v in coverage.items())
    score += sum(WEIGHTS[n] * POINTS[r] for n, r in checks.items() if n != "skills")
    return {"verdict": verdict, "score": round(score, 4), "checks": checks,
            "missing_skills": [s for s in order.get("must_have") or [] if s not in held]}


def order_text(order):
    """What a job order is about, for semantic similarity."""
    parts = [order.get("title") or "", "Must have: " + ", ".join(order.get("must_have") or [])]
    if order.get("good_to_have"):
        parts.append("Good to have: " + ", ".join(order["good_to_have"]))
    return ". ".join(parts)


def sort_key(match):
    return (VERDICT_ORDER[match["verdict"]], -match["score"], -match["similarity"])

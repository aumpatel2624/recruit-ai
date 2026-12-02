"""The fit-labelling rule. Pure functions of a hidden profile and a job order.

See the README for the rule in prose; keep the two in step.
"""

from .hiring_terms import notice_limit

PASS, NEAR, FAIL = "pass", "near", "fail"
STRONG, PARTIAL, POOR = "strong", "partial", "poor"
EXPERIENCE_SLACK_YEARS = 1.5
NOTICE_SLACK_DAYS = 30
BUDGET_SLACK = 1.15
MAX_NEAR_FOR_PARTIAL = 2


def check_skills(profile, job):
    missing = [s for s in job["must_have"] if s not in profile["skills"]]
    if not missing:
        return PASS
    held = len(job["must_have"]) - len(missing)
    return NEAR if len(missing) == 1 and held >= 2 else FAIL


def check_experience(profile, job):
    years = profile["total_experience_years"]
    low, high = job["min_experience_years"], job["max_experience_years"]
    if low <= years <= high:
        return PASS
    if low - EXPERIENCE_SLACK_YEARS <= years <= high + EXPERIENCE_SLACK_YEARS:
        return NEAR
    return FAIL


def check_location(profile, job):
    if (job["work_mode"] == "remote" or profile["current_city"] == job["city"]
            or job["city"] in profile["preferred_cities"]):
        return PASS
    return NEAR if profile["open_to_relocate"] else FAIL


def check_notice(profile, job):
    days, limit = profile["notice_period_days"], notice_limit(job)
    if days <= limit:
        return PASS
    return NEAR if days <= limit + NOTICE_SLACK_DAYS else FAIL


def check_budget(profile, job):
    expected, budget = profile["expected_ctc_lpa"], job["budget_max_lpa"]
    if expected <= budget:
        return PASS
    return NEAR if expected <= budget * BUDGET_SLACK else FAIL


CHECKS = {"skills": check_skills, "experience": check_experience, "location": check_location,
          "notice": check_notice, "budget": check_budget}


def label(profile, job):
    """Return (label, {criterion: pass|near|fail})."""
    checks = {name: check(profile, job) for name, check in CHECKS.items()}
    results = list(checks.values())
    if all(r == PASS for r in results):
        return STRONG, checks
    if FAIL not in results and results.count(NEAR) <= MAX_NEAR_FOR_PARTIAL:
        return PARTIAL, checks
    return POOR, checks


def ground_truth(profiles, jobs):
    for job in jobs:
        for profile in profiles:
            verdict, checks = label(profile, job)
            yield {"job_id": job["job_id"], "candidate_id": profile["candidate_id"],
                   "label": verdict, "checks": checks}

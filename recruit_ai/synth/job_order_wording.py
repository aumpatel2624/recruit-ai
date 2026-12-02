"""Wording shared by the rendered job-order documents."""

from .skill_vocabulary import SKILLS


def _wording(rng, skills):
    return [rng.choice(SKILLS[s]) for s in skills]


def experience_text(job):
    return f"{job['min_experience_years']} - {job['max_experience_years']} years"


def notice_text(rng, job):
    if job["immediate_joiner"]:
        return rng.choice(("Immediate joiners only", "Immediate joiner required"))
    if job["close_within_days"] is not None:
        return f"Need to close within {job['close_within_days']} days"
    if job["max_notice_days"] is not None:
        return f"Notice period: maximum {job['max_notice_days']} days"
    return "Notice period: up to 90 days acceptable"

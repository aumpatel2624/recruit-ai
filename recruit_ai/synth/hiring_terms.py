"""Typical pay and the notice limit of a job order."""

from .role_vocabulary import ROLES

# "Immediate joiner" means the candidate can start within this many days.
IMMEDIATE_MAX_DAYS = 15
NO_NOTICE_LIMIT = 90


def typical_pay(role, years):
    """Typical current pay in LPA for a role at a given experience."""
    return ROLES[role]["pay"] * (3.2 + 2.0 * years)


def notice_limit(job):
    """Longest notice period, in days, that still satisfies the job order."""
    limits = [NO_NOTICE_LIMIT]
    if job["immediate_joiner"]:
        limits.append(IMMEDIATE_MAX_DAYS)
    for key in ("max_notice_days", "close_within_days"):
        if job[key] is not None:
            limits.append(job[key])
    return min(limits)

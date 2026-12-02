"""The part of a job order that matching uses."""

BRIEF_FIELDS = ("title", "positions", "must_have", "good_to_have", "min_experience_years",
                "max_experience_years", "city", "work_mode", "budget_max_lpa",
                "effective_notice_limit_days", "immediate_joiner")


def brief_of(record):
    """What the role needs. The client's name and reference are left out, so they reach
    neither a model nor an external search string."""
    return {name: record["fields"][name]["value"] for name in BRIEF_FIELDS}

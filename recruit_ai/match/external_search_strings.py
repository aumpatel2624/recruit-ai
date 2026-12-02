"""Search strings a recruiter runs by hand on Naukri, LinkedIn and similar. Nothing here
contacts those sites."""

import re

from ..ingest.skill_detection import mentioned
from ..vocabulary.skill_aliases import wordings

WORDINGS = 3
MAX_LENGTH = 2000


def _quoted(term):
    return '"' + term.replace('"', "") + '"'


def any_of(skill):
    names = [w for w in wordings(skill) if "(" not in w][:WORDINGS] or [skill]
    return "(" + " OR ".join(map(_quoted, names)) + ")"


def build(brief):
    must = brief.get("must_have") or []
    title = brief.get("title") or ""
    plain = re.sub(r"^(?:senior|junior|lead|principal)\s+", "", title, flags=re.IGNORECASE)
    titles = " OR ".join(map(_quoted, dict.fromkeys(filter(None, (title, plain)))))
    clauses = [any_of(s) for s in must]
    remote = brief.get("work_mode") == "remote"
    city = None if remote else brief.get("city")
    return {
        "naukri": {
            "keywords": " AND ".join(clauses),
            "optional_keywords": list(brief.get("good_to_have") or []),
            "experience_min_years": brief.get("min_experience_years"),
            "experience_max_years": brief.get("max_experience_years"),
            "locations": [city] if city else [],
            "include_willing_to_relocate": city is not None,
            "max_notice_days": brief.get("effective_notice_limit_days"),
            "annual_ctc_max_lpa": brief.get("budget_max_lpa"),
        },
        "linkedin": {
            "boolean": " AND ".join(([f"({titles})"] if titles else []) + clauses),
            "location_filter": city,
        },
    }


def problems(boolean, brief):
    """Why a boolean string written by a model cannot be used; empty when it can."""
    if not boolean.strip() or len(boolean) > MAX_LENGTH:
        return ["empty or too long"]
    found = []
    if boolean.count('"') % 2:
        found.append("unbalanced quotes")
    depth = 0
    for char in re.sub(r'"[^"]*"', "", boolean):
        depth += (char == "(") - (char == ")")
        if depth < 0:
            break
    if depth:
        found.append("unbalanced brackets")
    named = set(mentioned(boolean))
    missing = [s for s in brief.get("must_have") or []
               if s not in named and s.casefold() not in boolean.casefold()]
    if missing:
        found.append(f"does not name {', '.join(missing)}")
    return found

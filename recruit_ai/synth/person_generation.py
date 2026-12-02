"""One invented candidate, optionally built to fit or narrowly miss a job order."""

import math

from .candidate_vocabulary import (
    CERTIFICATIONS, DEGREES, FIRST_NAMES, SURNAME_HEADS, SURNAME_TAILS, UNIVERSITIES)
from .city_and_notice_vocabulary import CITIES, CITY_WEIGHTS, NOTICE_DAYS, NOTICE_WEIGHTS
from .employment_history import _history
from .fit_labelling import BUDGET_SLACK, EXPERIENCE_SLACK_YEARS, NOTICE_SLACK_DAYS
from .hiring_terms import typical_pay
from .role_vocabulary import ROLES, SENIORITY, SENIOR_ONLY_ROLES
from .skill_vocabulary import SKILLS


def _half(value):
    return round(value * 2) / 2


def _seniority(years):
    for level, (_, high, _) in SENIORITY.items():
        if years < high:
            return level
    return "lead"


def _contact(rng, name, number):
    handle = name.lower().replace(".", "").replace(" ", rng.choice((".", "_", "")))
    email = f"{handle}{number}@{rng.choice(('example.com', 'example.org'))}"
    # Indian mobile numbers never start with 0, so this range cannot be real.
    digits = f"{number:05d}"
    phone = rng.choice((f"+91 00000 {digits}", f"+91-00000-{digits}", f"00000{digits}"))
    return email, phone


def _skills(rng, role, required=()):
    spec = ROLES[role]
    chosen = list(required)
    for tier, probability in (("signature", 0.95), ("core", 0.65), ("extra", 0.28)):
        chosen += [s for s in spec[tier] if s not in chosen and rng.random() < probability]
    if rng.random() < 0.15:
        other = rng.choice(list(SKILLS))
        if other not in chosen:
            chosen.append(other)
    return chosen


def _near_notice(job):
    limit = job["effective_notice_limit_days"]
    return [n for n in NOTICE_DAYS if limit < n <= limit + NOTICE_SLACK_DAYS]


def _pick_miss(rng, job):
    """A criterion on which a candidate can narrowly miss this job order."""
    options = ["experience", "budget"]
    if _near_notice(job):
        options.append("notice")
    if len(job["must_have"]) >= 3:
        options.append("skills")
    if job["work_mode"] != "remote":
        options.append("location")
    return rng.choice(options)


def _person(rng, role, job=None, odd=None, miss=None):
    """One candidate. With `job`, the candidate is built to satisfy that order,
    except narrowly on the `miss` criterion if one is given."""
    if job:
        low, high = job["min_experience_years"], job["max_experience_years"]
        years = rng.uniform(low, high)
        if miss == "experience":
            gap = rng.uniform(0.2, EXPERIENCE_SLACK_YEARS - 0.1)
            years = low - gap if low >= 3 and rng.random() < 0.5 else high + gap
    else:
        levels = ["mid", "senior", "lead"] if role in SENIOR_ONLY_ROLES else list(SENIORITY)
        low, high, _ = SENIORITY[rng.choices(levels, [SENIORITY[x][2] for x in levels])[0]]
        if role in SENIOR_ONLY_ROLES:
            low = max(low, 4.0)
        years = rng.uniform(low, high)
    years = round(years, 1)
    if odd in ("overlap", "long_gap"):
        years = max(years, 2.0)

    cities = list(CITIES)
    city = rng.choices(cities, CITY_WEIGHTS)[0]
    open_to_relocate = rng.random() < 0.2
    preferred = []
    if rng.random() < 0.35:
        preferred = rng.sample([c for c in cities if c != city], rng.choice((1, 2)))
    notice = rng.choices(NOTICE_DAYS, NOTICE_WEIGHTS)[0]
    current = _half(typical_pay(role, years) * rng.uniform(0.82, 1.18))
    expected = _half(current * rng.uniform(1.15, 1.45))

    if job:
        if job["work_mode"] != "remote":
            if rng.random() < 0.7:
                city = job["city"]
                preferred = [c for c in preferred if c != city]
            elif city != job["city"] and job["city"] not in preferred:
                preferred = [job["city"]] + preferred[:1]
        limit = job["effective_notice_limit_days"]
        notice = rng.choice([n for n in NOTICE_DAYS if n <= limit])
        ceiling = job["budget_max_lpa"]
        if expected > ceiling:
            expected = int(ceiling * rng.uniform(0.86, 0.99) * 2) / 2
            current = _half(expected / rng.uniform(1.15, 1.4))

    skills = _skills(rng, role, job["must_have"] if job else ())
    if miss == "skills":
        skills.remove(rng.choice(job["must_have"]))
    elif miss == "notice":
        notice = rng.choice(_near_notice(job))
    elif miss == "budget":
        expected = math.ceil(job["budget_max_lpa"] * rng.uniform(1.02, BUDGET_SLACK - 0.04) * 2) / 2
        current = _half(expected / rng.uniform(1.15, 1.4))
    elif miss == "location":
        city = rng.choice([c for c in cities if c != job["city"]])
        preferred = [c for c in preferred if c not in (city, job["city"])]
        open_to_relocate = True
    history, first_year = _history(rng, role, years, odd)
    certifications = [CERTIFICATIONS[s] for s in skills
                      if s in CERTIFICATIONS and rng.random() < 0.3]
    surname = rng.choice(SURNAME_HEADS) + rng.choice(SURNAME_TAILS)
    return {
        "name": f"{rng.choice(FIRST_NAMES)} {surname}",
        "role_family": role,
        "headline": history[0]["title"],
        "seniority": _seniority(years),
        "total_experience_years": years,
        "skills": skills,
        "education": {"degree": rng.choice(DEGREES), "institution": rng.choice(UNIVERSITIES),
                      "year": first_year - rng.choice((0, 0, 1))},
        "certifications": certifications,
        "current_city": city,
        "preferred_cities": preferred,
        "open_to_relocate": open_to_relocate,
        "notice_period_days": notice,
        "current_ctc_lpa": current,
        "expected_ctc_lpa": expected,
        "history": history,
        "messy": [],
        "duplicate_of": None,
        "resume_omits": [],
        "history_issue": None,
        "resume_stated_experience_years": years,
    }

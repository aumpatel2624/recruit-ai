"""Hidden candidate profiles: the ground truth every resume is rendered from."""

import copy
import math

from . import taxonomy as t
from .jobs import typical_pay
from .labels import BUDGET_SLACK, EXPERIENCE_SLACK_YEARS, NOTICE_SLACK_DAYS

CANDIDATE_COUNT = 600
PLANTED_PER_JOB = 5  # built to be strong fits
NEAR_MISSES_PER_JOB = 3  # built to miss exactly one criterion narrowly
# Messy cases: 75 of 600 records (12.5%).
MESSY_COUNTS = {"near_duplicate": 30, "missing_fields": 18, "scan_layout": 15, "odd_history": 12}

OMITTABLE = ["phone", "email", "notice_period", "current_ctc", "expected_ctc",
             "location", "education", "skills_section"]
ODD_HISTORY_KINDS = ["overlap", "long_gap", "conflicting_total"]
NOW_MONTH = t.AS_OF.year * 12 + t.AS_OF.month - 1


def _month(index):
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _half(value):
    return round(value * 2) / 2


def _seniority(years):
    for level, (_, high, _) in t.SENIORITY.items():
        if years < high:
            return level
    return "lead"


def _history(rng, role, years, odd=None):
    """Employment history, newest first, covering `years` of experience."""
    total = max(12, round(years * 12))
    count = rng.randint(1, max(1, min(5, int(years // 2.5) + 1)))
    if odd in ("overlap", "long_gap"):
        count = max(count, 2)
    cuts = sorted(rng.sample(range(6, total - 5), count - 1)) if count > 1 else []
    lengths = [b - a for a, b in zip([0] + cuts, cuts + [total])]

    history, end = [], NOW_MONTH
    employers = rng.sample(t.EMPLOYERS, count + 1)
    titles = t.ROLES[role]["titles"]
    for position, length in enumerate(lengths):
        start = end - length + 1
        title = rng.choice(titles)
        if position == count - 1 and count > 1:
            title = f"Associate {title.replace('Senior ', '')}"
        history.append({"company": employers[position], "title": title, "start": _month(start),
                        "end": None if position == 0 else _month(end)})
        end = start - 1
        if odd == "long_gap" and position == 0:
            end -= rng.randint(14, 26)
    first_start = end + 1
    if odd == "overlap":
        start_year, start_month = history[1]["start"].split("-")
        begin = int(start_year) * 12 + int(start_month) - 1 + 2
        history.insert(1, {"company": employers[count], "title": "Freelance Consultant",
                           "start": _month(begin), "end": _month(min(begin + 14, NOW_MONTH))})
    return history, first_start // 12


def _contact(rng, name, number):
    handle = name.lower().replace(".", "").replace(" ", rng.choice((".", "_", "")))
    email = f"{handle}{number}@{rng.choice(('example.com', 'example.org'))}"
    # Indian mobile numbers never start with 0, so this range cannot be real.
    digits = f"{number:05d}"
    phone = rng.choice((f"+91 00000 {digits}", f"+91-00000-{digits}", f"00000{digits}"))
    return email, phone


def _skills(rng, role, required=()):
    spec = t.ROLES[role]
    chosen = list(required)
    for tier, probability in (("signature", 0.95), ("core", 0.65), ("extra", 0.28)):
        chosen += [s for s in spec[tier] if s not in chosen and rng.random() < probability]
    if rng.random() < 0.15:
        other = rng.choice(list(t.SKILLS))
        if other not in chosen:
            chosen.append(other)
    return chosen


def _near_notice(job):
    limit = job["effective_notice_limit_days"]
    return [n for n in t.NOTICE_DAYS if limit < n <= limit + NOTICE_SLACK_DAYS]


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
        levels = ["mid", "senior", "lead"] if role in t.SENIOR_ONLY_ROLES else list(t.SENIORITY)
        low, high, _ = t.SENIORITY[rng.choices(levels, [t.SENIORITY[x][2] for x in levels])[0]]
        if role in t.SENIOR_ONLY_ROLES:
            low = max(low, 4.0)
        years = rng.uniform(low, high)
    years = round(years, 1)
    if odd in ("overlap", "long_gap"):
        years = max(years, 2.0)

    cities = list(t.CITIES)
    city = rng.choices(cities, t.CITY_WEIGHTS)[0]
    open_to_relocate = rng.random() < 0.2
    preferred = []
    if rng.random() < 0.35:
        preferred = rng.sample([c for c in cities if c != city], rng.choice((1, 2)))
    notice = rng.choices(t.NOTICE_DAYS, t.NOTICE_WEIGHTS)[0]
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
        notice = rng.choice([n for n in t.NOTICE_DAYS if n <= limit])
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
    certifications = [t.CERTIFICATIONS[s] for s in skills
                      if s in t.CERTIFICATIONS and rng.random() < 0.3]
    surname = rng.choice(t.SURNAME_HEADS) + rng.choice(t.SURNAME_TAILS)
    return {
        "name": f"{rng.choice(t.FIRST_NAMES)} {surname}",
        "role_family": role,
        "headline": history[0]["title"],
        "seniority": _seniority(years),
        "total_experience_years": years,
        "skills": skills,
        "education": {"degree": rng.choice(t.DEGREES), "institution": rng.choice(t.UNIVERSITIES),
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


def _near_duplicate(rng, original):
    """The same person registered again with slightly different details."""
    twin = copy.deepcopy(original)
    first, last = original["name"].split(" ", 1)
    twin["name"] = rng.choice((original["name"], f"{first[0]}. {last}",
                               f"{first} {rng.choice('ABDKMPRS')}. {last}", original["name"].upper()))
    twin["notice_period_days"] = rng.choice(
        [n for n in t.NOTICE_DAYS if n != original["notice_period_days"]])
    twin["expected_ctc_lpa"] = _half(original["expected_ctc_lpa"] * rng.uniform(1.04, 1.15)) + 0.5
    spare = [s for s in t.ROLES[twin["role_family"]]["extra"] if s not in twin["skills"]]
    if spare and rng.random() < 0.6:
        twin["skills"].append(rng.choice(spare))
    elif len(twin["skills"]) > 3:
        twin["skills"].pop()
    twin["certifications"] = [c for c in twin["certifications"]
                              if any(t.CERTIFICATIONS.get(s) == c for s in twin["skills"])]
    twin["messy"] = ["near_duplicate"]
    return twin


def build_profiles(rng, jobs):
    base_count = CANDIDATE_COUNT - MESSY_COUNTS["near_duplicate"]
    plan = [(job["role_family"], job, None) for job in jobs for _ in range(PLANTED_PER_JOB)]
    plan += [(job["role_family"], job, _pick_miss(rng, job))
             for job in jobs for _ in range(NEAR_MISSES_PER_JOB)]
    roles = list(t.ROLES)
    plan += [(roles[i % len(roles)], None, None) for i in range(base_count - len(plan))]
    rng.shuffle(plan)

    # Pick which records are messy before generating, since odd histories shape the profile.
    picks = rng.sample(range(base_count), sum(MESSY_COUNTS.values()))
    cursor, groups = 0, {}
    for tag, count in MESSY_COUNTS.items():
        groups[tag] = picks[cursor:cursor + count]
        cursor += count
    odd = {index: ODD_HISTORY_KINDS[i % len(ODD_HISTORY_KINDS)]
           for i, index in enumerate(groups["odd_history"])}

    people = []
    for index, (role, job, miss) in enumerate(plan):
        person = _person(rng, role, job, odd.get(index), miss)
        person["email"], person["phone"] = _contact(rng, person["name"], 10000 + index)
        person["_key"] = index
        people.append(person)

    for index, kind in odd.items():
        person = people[index]
        person["messy"], person["history_issue"] = ["odd_history"], kind
        if kind == "conflicting_total":
            person["resume_stated_experience_years"] = round(
                person["total_experience_years"] + rng.choice((1.5, 2.0, 3.0)), 1)
    for index in groups["missing_fields"]:
        people[index]["messy"] = ["missing_fields"]
        people[index]["resume_omits"] = rng.sample(OMITTABLE, rng.choice((1, 2, 2, 3)))
    for index in groups["scan_layout"]:
        people[index]["messy"] = ["scan_layout"]

    twins = []
    for offset, index in enumerate(groups["near_duplicate"]):
        twin = _near_duplicate(rng, people[index])
        if rng.random() < 0.6:
            twin["email"], twin["phone"] = _contact(rng, twin["name"], 50000 + offset)
        twin["_key"], twin["_twin_of"] = base_count + offset, index
        twins.append(twin)

    everyone = people + twins
    rng.shuffle(everyone)
    ids = {p["_key"]: f"CAND-{n:04d}" for n, p in enumerate(everyone, 1)}
    profiles = []
    for person in everyone:
        key, twin_of = person.pop("_key"), person.pop("_twin_of", None)
        record = {"candidate_id": ids[key],
                  "person_id": "P-" + ids[key if twin_of is None else twin_of][5:]}
        record.update(person)
        if twin_of is not None:
            record["duplicate_of"] = ids[twin_of]
        profiles.append(record)
    return profiles

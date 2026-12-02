"""The whole set of hidden candidate profiles, including the deliberately messy ones."""

import copy

from .candidate_vocabulary import CERTIFICATIONS
from .city_and_notice_vocabulary import NOTICE_DAYS
from .person_generation import _contact, _half, _person, _pick_miss
from .role_vocabulary import ROLES

CANDIDATE_COUNT = 600
PLANTED_PER_JOB = 5  # built to be strong fits
NEAR_MISSES_PER_JOB = 3  # built to miss exactly one criterion narrowly

# Messy cases: 75 of 600 records (12.5%).
MESSY_COUNTS = {"near_duplicate": 30, "missing_fields": 18, "scan_layout": 15, "odd_history": 12}

OMITTABLE = ["phone", "email", "notice_period", "current_ctc", "expected_ctc",
             "location", "education", "skills_section"]
ODD_HISTORY_KINDS = ["overlap", "long_gap", "conflicting_total"]


def _near_duplicate(rng, original):
    """The same person registered again with slightly different details."""
    twin = copy.deepcopy(original)
    first, last = original["name"].split(" ", 1)
    twin["name"] = rng.choice((original["name"], f"{first[0]}. {last}",
                               f"{first} {rng.choice('ABDKMPRS')}. {last}", original["name"].upper()))
    twin["notice_period_days"] = rng.choice(
        [n for n in NOTICE_DAYS if n != original["notice_period_days"]])
    twin["expected_ctc_lpa"] = _half(original["expected_ctc_lpa"] * rng.uniform(1.04, 1.15)) + 0.5
    spare = [s for s in ROLES[twin["role_family"]]["extra"] if s not in twin["skills"]]
    if spare and rng.random() < 0.6:
        twin["skills"].append(rng.choice(spare))
    elif len(twin["skills"]) > 3:
        twin["skills"].pop()
    twin["certifications"] = [c for c in twin["certifications"]
                              if any(CERTIFICATIONS.get(s) == c for s in twin["skills"])]
    twin["messy"] = ["near_duplicate"]
    return twin


def build_profiles(rng, jobs):
    base_count = CANDIDATE_COUNT - MESSY_COUNTS["near_duplicate"]
    plan = [(job["role_family"], job, None) for job in jobs for _ in range(PLANTED_PER_JOB)]
    plan += [(job["role_family"], job, _pick_miss(rng, job))
             for job in jobs for _ in range(NEAR_MISSES_PER_JOB)]
    roles = list(ROLES)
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

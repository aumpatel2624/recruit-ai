"""Per-field accuracy of resume extraction against the true profiles."""

YEARS_TOLERANCE = 0.15

# field -> (answer-key reader, the resume_omits entry that removes it)
FIELDS = {
    "name": (lambda t: t["name"].casefold(), None),
    "email": (lambda t: t["email"].lower(), "email"),
    "phone": (lambda t: t["phone"], "phone"),
    "headline": (lambda t: t["headline"].casefold(), None),
    "current_city": (lambda t: t["current_city"], "location"),
    "preferred_cities": (lambda t: sorted(t["preferred_cities"]), "location"),
    "open_to_relocate": (lambda t: t["open_to_relocate"], "location"),
    "skills": (lambda t: sorted(t["skills"]), None),
    "experience_years": (lambda t: t["total_experience_years"], None),
    "notice_period_days": (lambda t: t["notice_period_days"], "notice_period"),
    "current_ctc_lpa": (lambda t: t["current_ctc_lpa"], "current_ctc"),
    "expected_ctc_lpa": (lambda t: t["expected_ctc_lpa"], "expected_ctc"),
    "history": (lambda t: sorted((j["company"].casefold(), j["start"], j["end"] or "")
                                 for j in t["history"]), None),
    "education": (lambda t: (t["education"]["institution"].casefold(), t["education"]["year"]),
                  "education"),
}


def read_value(name, value):
    """A stored value in the form the answer key is compared in."""
    if name == "open_to_relocate":
        return bool(value)
    if name == "preferred_cities":
        return sorted(value or [])
    if value is None:
        return None
    if name in ("name", "headline"):
        return value.casefold()
    if name == "skills":
        return sorted(value)
    if name == "history":
        return sorted(((j["company"] or "").casefold(), j["start"], j["end"] or "") for j in value)
    if name == "education":
        return (str(value["institution"]).casefold(), value["year"])
    return value


def judge(name, record, expected):
    """(stated, got, right) of one field of one record. A field the resume leaves out is
    not stated; reporting a value for it is not right."""
    want, omit = FIELDS[name]
    got = read_value(name, record["profile"].value(name)) if record else None
    if omit in expected["resume_omits"]:
        return False, got, not got
    if name == "experience_years":
        right = got is not None and abs(got - want(expected)) <= YEARS_TOLERANCE
    else:
        right = record is not None and got == want(expected)
    return True, got, right


def extraction(records, truth):
    """Per field: correct out of the resumes that state it, over all and messy records.
    `invented` counts values reported for fields the resume leaves out."""
    report = {n: {"correct": 0, "total": 0, "messy_correct": 0, "messy_total": 0, "invented": 0}
              for n in FIELDS}
    for candidate_id, expected in truth.items():
        record = records.get(candidate_id)
        for name, score in report.items():
            stated, got, right = judge(name, record, expected)
            if not stated:
                score["invented"] += bool(got)
                continue
            for prefix in ("", "messy_") if expected["messy"] else ("",):
                score[prefix + "total"] += 1
                score[prefix + "correct"] += right
    return report

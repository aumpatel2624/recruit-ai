"""Result rows, one per person."""


def _row(record, **extra):
    value = record["profile"].value
    return {"candidate_id": record["candidate_id"], "person_id": record["person_id"],
            **{n: value(n) for n in ("name", "headline", "skills", "experience_years",
                                     "current_city", "notice_period_days", "expected_ctc_lpa")},
            **extra}


def _one_per_person(rows, records, limit):
    people = {}
    for record in records.values():
        people.setdefault(record["person_id"], []).append(record["candidate_id"])
    chosen, seen = [], set()
    for row in rows:
        if row["person_id"] not in seen:
            seen.add(row["person_id"])
            row["other_records"] = [c for c in people[row["person_id"]]
                                    if c != row["candidate_id"]]
            chosen.append(row)
    return chosen[:limit]

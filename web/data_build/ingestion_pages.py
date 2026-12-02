"""The ingestion view: totals, one row per resume, one page per resume, and duplicate groups."""

from collections import Counter

from .json_files import write_json

# These depend on the embedder, which differs here from the one of the committed runs.
EMBEDDER_STEPS = ("rank.match",)


def _value(profile, name):
    field = profile.get(name) or {}
    return field.get("value")


def _row(record, warnings):
    profile = record["profile"]
    return {
        "id": record["candidate_id"],
        "file": record["source_file"],
        "person": record["person_id"],
        "headline": _value(profile, "headline"),
        "city": _value(profile, "current_city"),
        "experience": _value(profile, "experience_years"),
        "skills": len(_value(profile, "skills") or []),
        "not_found": [n for n, f in profile.items() if f["status"] == "not_found"],
        "warnings": warnings,
    }


def _duplicate_groups(records):
    """People with more than one record, with why each later record was merged."""
    people = {}
    for record in records:
        people.setdefault(record["person_id"], []).append(record)
    return [{"person": person, "records": [
        {"id": r["candidate_id"], "file": r["source_file"], "profile": r["profile"],
         "matched": r["dedup"]} for r in group]}
        for person, group in sorted(people.items()) if len(group) > 1]


def write_ingestion_pages(out, replay):
    steps = {}
    for event in replay["trace"]:
        candidate = event["data"].get("candidate_id")
        if candidate and event["step"] not in EMBEDDER_STEPS:
            steps.setdefault(candidate, []).append(event)
    rows = []
    for record in replay["records"]:
        candidate = record["candidate_id"]
        rows.append(_row(record, record["warnings"]))
        write_json(out / "ingestion" / "resumes" / f"{candidate}.json", {
            "id": candidate,
            "file": record["source_file"],
            "person": record["person_id"],
            "profile": record["profile"],
            "warnings": record["warnings"],
            "text": replay["texts"][candidate],
            "steps": steps.get(candidate, []),
        })
    formats = Counter(r["source_file"].rsplit(".", 1)[-1] for r in replay["records"])
    reasons = Counter(reason for r in replay["records"] for match in r["dedup"]
                      for reason in match["reasons"])
    write_json(out / "ingestion" / "summary.json", {
        "extractor": "rules",
        "embedder": "hashing",
        "counts": replay["counts"],
        "people": replay["people"],
        "formats": dict(formats),
        "steps": dict(Counter(e["step"] for e in replay["trace"])),
        "duplicate_reasons": dict(reasons),
        "duplicates": _duplicate_groups(replay["records"]),
    })
    write_json(out / "ingestion" / "resumes.json", rows)

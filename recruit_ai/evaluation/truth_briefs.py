"""Join parsed job orders to the answer key, and turn a true order into a matcher input."""

from recruit_ai.match.brief import BRIEF_FIELDS


def truth_key(job):
    return job["source_file"], job["client_ref"]


def parsed_key(record):
    return f"job_orders/{record['source']['file']}", record["fields"]["client_ref"]["value"]


def record_from_truth(job, position):
    """The order as a perfect parser would hand it to matching."""
    file = job["source_file"].removeprefix("job_orders/")
    return {"order_id": f"{file}#{job['client_ref']}", "source": {"file": file},
            "position": position, "vms": job["source_format"].startswith("vms"),
            "urgent": bool(job["urgent"]),
            "fields": {name: {"value": job[name]}
                       for name in (*BRIEF_FIELDS, "client", "client_ref")}}

"""Render job orders as VMS exports, JSON and CSV."""

import csv
import datetime as dt
import io
import json

from .job_order_wording import _wording
from .reference_date import AS_OF


def _requisition(rng, job):
    opened = AS_OF - dt.timedelta(days=rng.randint(1, 25))
    return {
        "requisition_id": job["client_ref"], "job_title": job["title"],
        "openings": job["positions"], "opened_on": opened.isoformat(),
        "min_experience_years": job["min_experience_years"],
        "max_experience_years": job["max_experience_years"],
        "mandatory_skills": _wording(rng, job["must_have"]),
        "preferred_skills": _wording(rng, job["good_to_have"]),
        "work_location": job["city"], "work_mode": job["work_mode"],
        "max_budget_lpa": job["budget_max_lpa"],
        "immediate_joiner": job["immediate_joiner"],
        "close_within_days": job["close_within_days"],
        "max_notice_days": job["max_notice_days"],
        "urgent": job["urgent"],
        "vendor_tier": rng.choice(("Tier 1", "Tier 2")),
        "engagement_type": rng.choice(("Contract", "Contract-to-hire", "Permanent")),
    }


def render_vms_json(rng, jobs):
    export = {"system": "GridHire VMS (fictional)", "exported_on": AS_OF.isoformat(),
              "client": jobs[0]["client"], "requisitions": [_requisition(rng, j) for j in jobs]}
    return json.dumps(export, indent=2) + "\n"


def render_vms_csv(rng, jobs):
    rows = []
    for job in jobs:
        row = {"client": job["client"], **_requisition(rng, job)}
        for key, value in row.items():
            if isinstance(value, list):
                row[key] = "; ".join(value)
            elif isinstance(value, bool):
                row[key] = "Y" if value else "N"
        rows.append(row)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()

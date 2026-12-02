"""Job orders from vendor-management-system exports, JSON or CSV."""

import csv
import io
import json

from ..typed_field import Field
from .field_builders import city, date_field, skills, work_mode
from .order_assembly import build_order
from .value_conversions import budget_lpa, clean, flag, integer, iso_date


def _fields(row, origin, client):
    def field(key, convert=lambda v: clean(v) or None):
        return Field.of(convert(row.get(key)), origin, row.get(key))

    return {
        "client": client,
        "client_ref": field("requisition_id"),
        "title": field("job_title"),
        "positions": field("openings", integer),
        "must_have": skills(row.get("mandatory_skills"), origin),
        "good_to_have": skills(row.get("preferred_skills"), origin),
        "min_experience_years": field("min_experience_years", integer),
        "max_experience_years": field("max_experience_years", integer),
        "city": city(row.get("work_location"), origin),
        "work_mode": work_mode(row.get("work_mode"), origin),
        "budget_max_lpa": field("max_budget_lpa", budget_lpa),
        "immediate_joiner": field("immediate_joiner", flag),
        "close_within_days": field("close_within_days", integer),
        "max_notice_days": field("max_notice_days", integer),
        "stated_urgent": field("urgent", flag),
        "received_on": date_field(iso_date(row.get("opened_on")), origin),
    }


def parse(path, file, trace):
    text = path.read_text(encoding="utf-8-sig")
    orders = []
    if path.suffix.lower() == ".json":
        export = json.loads(text)
        source_format = "vms_json"
        rows = [(f"requisitions[{i}]", r) for i, r in enumerate(export["requisitions"])]
        clients = [Field.of(export.get("client"), "export header")] * len(rows)
    else:
        source_format = "vms_csv"
        reader = csv.DictReader(io.StringIO(text))
        if "requisition_id" not in (reader.fieldnames or []):
            raise ValueError("CSV has no requisition_id column")
        rows = [(f"line {reader.line_num}", r) for r in reader]
        clients = [Field.of(r.get("client"), locator) for locator, r in rows]
    trace.emit("vms.load", f"loaded {len(rows)} requisition(s)", source_file=file,
               layout=source_format, orders=len(rows))
    for (locator, row), client in zip(rows, clients):
        orders.append(build_order(file, source_format, locator,
                                  _fields(row, locator, client)))
    return orders

"""Excel hiring trackers (one row per order) and requisition forms (label/value)."""

import re

from openpyxl import load_workbook

from . import rules
from .records import Field

LABELS = {
    "req id": "ref", "role": "title", "openings": "positions", "experience": "experience",
    "must have skills": "must", "good to have": "good", "location": "city",
    "work mode": "mode", "budget (lpa)": "budget", "joining": "joining",
    "priority": "priority",
}


def _key(cell):
    return LABELS.get(rules.clean(cell).casefold())


def _tracker(rows):
    """(header row number, [(locator, values)]) or None when there is no header row."""
    for header, row in enumerate(rows):
        keys = [_key(c) for c in row]
        if "ref" in keys and "title" in keys:
            break
    else:
        return None
    records = []
    for number, row in enumerate(rows[header + 1:], header + 2):
        values = {k: v for k, v in zip(keys, row) if k and rules.clean(v)}
        if not values:
            break  # a blank row ends the table; totals follow it
        records.append((f"row {number}", values))
    return header, records


def _form(rows):
    records, current = [], None
    for number, row in enumerate(rows, 1):
        key = _key(row[0]) if row else None
        if key == "ref":
            current = {"first": number, "last": number, "values": {}}
            records.append(current)
        if key and current is not None and len(row) > 1 and rules.clean(row[1]):
            current["values"][key] = row[1]
            current["last"] = number
    return [(f"rows {r['first']}-{r['last']}", r["values"]) for r in records]


def _sheet_context(rows):
    """Client name and as-on date from the lines above the orders."""
    client, as_on = Field(), Field()
    for row in rows:
        first = rules.clean(row[0]) if row else ""
        if _key(first) == "ref":
            break
        if match := re.match(r"(.+?)\s+-\s+Hiring Tracker(?:\s+\(as on ([^)]+)\))?", first):
            client = Field.of(match.group(1), "sheet title")
            as_on = rules.date_field(rules.named_date(match.group(2), "%d-%b-%Y"),
                                     "tracker as-on date")
        elif first.casefold() == "client" and len(row) > 1:
            client = Field.of(rules.clean(row[1]), "client row")
    return client, as_on


def _fields(values, origin, client, as_on):
    def field(key, convert=lambda v: rules.clean(v) or None):
        return Field.of(convert(values.get(key)), origin, values.get(key))

    immediate, close, notice = rules.joining(values.get("joining"))
    wording = values.get("joining")
    return {
        "client": client,
        "client_ref": field("ref"),
        "title": field("title"),
        "positions": field("positions", rules.integer),
        "must_have": rules.skills(values.get("must"), origin),
        "good_to_have": rules.skills(values.get("good"), origin),
        "min_experience_years": field("experience", lambda v: rules.experience(v)[0]),
        "max_experience_years": field("experience", lambda v: rules.experience(v)[1]),
        "city": rules.city(values.get("city"), origin),
        "work_mode": rules.work_mode(values.get("mode"), origin),
        "budget_max_lpa": field("budget", rules.budget_lpa),
        "immediate_joiner": Field.of(immediate, origin, wording),
        "close_within_days": Field.of(close, origin, wording),
        "max_notice_days": Field.of(notice, origin, wording),
        "stated_urgent": field("priority", rules.priority),
        "received_on": as_on,
    }


def parse(path, file, trace):
    book = load_workbook(path, data_only=True)
    orders = []
    for sheet in book:
        rows = [list(r) for r in sheet.iter_rows(values_only=True)]
        table = _tracker(rows)
        if table:
            source_format, records = "excel_tracker", table[1]
            context = _sheet_context(rows[:table[0]])
        else:
            source_format, records = "excel_form", _form(rows)
            context = _sheet_context(rows)
        if not records:
            trace.emit("excel.sheet", f"no job orders on sheet {sheet.title!r}",
                       source_file=file, sheet=sheet.title)
            continue
        trace.emit("excel.sheet", f"sheet {sheet.title!r} is a {source_format.split('_')[1]} "
                   f"with {len(records)} order(s)", source_file=file, sheet=sheet.title,
                   layout=source_format, orders=len(records))
        for locator, values in records:
            origin = f"{sheet.title}, {locator}"
            orders.append(rules.build_order(file, source_format, origin,
                                            _fields(values, origin, *context)))
    return orders

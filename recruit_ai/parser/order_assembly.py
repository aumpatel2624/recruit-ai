"""Assemble a job order from read fields, adding derived fields and queue flags."""

import datetime as dt

from ..typed_field import Field
from .field_builders import date_field
from .job_order_record import FIELD_NAMES, JobOrder, SourceRef
from .joining_terms import IMMEDIATE_MAX_DAYS, NO_NOTICE_LIMIT
from .value_conversions import iso_date


def build_order(file, source_format, locator, fields):
    """Add the derived fields and queue flags to what a reader extracted."""
    fields = {name: fields.get(name, Field()) for name in FIELD_NAMES}
    immediate = fields["immediate_joiner"]
    close = fields["close_within_days"].value
    if immediate.value is not None:
        limits = [NO_NOTICE_LIMIT, close, fields["max_notice_days"].value,
                  IMMEDIATE_MAX_DAYS if immediate.value else None]
        fields["effective_notice_limit_days"] = Field.of(
            min(x for x in limits if x is not None), "derived")
    received = fields["received_on"].value
    if received and close is not None:
        deadline = iso_date(received) + dt.timedelta(days=close)
        fields["deadline"] = date_field(deadline, "derived: received_on + close_within_days")

    vms = source_format.startswith("vms")
    reasons = ["vms"] if vms else []
    if fields["stated_urgent"].value:
        reasons.append("stated_priority")
    ref = fields["client_ref"].value or locator
    return JobOrder(f"{file}#{ref}", SourceRef(file, source_format, locator),
                    vms, bool(reasons), reasons, fields)

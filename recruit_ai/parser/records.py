"""Typed job-order record."""

from dataclasses import asdict, dataclass

PARSED = "parsed"
NOT_FOUND = "not_found"

FIELD_NAMES = (
    "client", "client_ref", "title", "positions", "must_have", "good_to_have",
    "min_experience_years", "max_experience_years", "city", "work_mode",
    "budget_max_lpa", "immediate_joiner", "close_within_days", "max_notice_days",
    "effective_notice_limit_days", "stated_urgent", "received_on", "deadline",
)


@dataclass(frozen=True)
class Field:
    value: object = None
    status: str = NOT_FOUND
    origin: str | None = None  # where in the source the value was read
    raw: object = None         # source wording, before normalisation

    @classmethod
    def of(cls, value, origin, raw=None):
        """A parsed field, or "not found" when there is no value."""
        if value is None or value == "" or value == []:
            return cls()
        return cls(value, PARSED, origin, raw)


@dataclass(frozen=True)
class SourceRef:
    file: str     # path relative to the input directory
    format: str   # email, excel_tracker, excel_form, vms_json or vms_csv
    locator: str  # position inside the file


@dataclass
class JobOrder:
    order_id: str
    source: SourceRef
    vms: bool
    urgent: bool           # queue flag: from a VMS, or the source says urgent
    urgency_reasons: list  # "vms", "stated_priority"
    fields: dict           # name -> Field, one entry for every FIELD_NAMES

    def value(self, name):
        return self.fields[name].value

    def to_dict(self):
        return asdict(self)

"""Typed candidate profile. Fields have the same shape as job-order fields."""

from ..parser.records import NOT_FOUND, PARSED, Field

__all__ = ["CONTACT_FIELDS", "FIELD_NAMES", "NOT_FOUND", "PARSED", "Field", "Profile"]

CONTACT_FIELDS = ("name", "email", "phone")
FIELD_NAMES = (
    *CONTACT_FIELDS, "headline", "current_city", "preferred_cities", "open_to_relocate",
    "skills", "experience_years", "stated_experience_years", "history_experience_years",
    "notice_period_days", "current_ctc_lpa", "expected_ctc_lpa", "history", "education",
    "certifications",
)


class Profile:
    def __init__(self, fields=None, warnings=None, backend="rules"):
        self.backend = backend  # the extraction backend that produced the fields
        self.fields = {name: Field() for name in FIELD_NAMES}
        self.fields.update(fields or {})
        self.warnings = list(warnings or [])

    def set(self, name, value, origin, raw=None):
        # False and 0 are answers; None, "" and [] are not.
        self.fields[name] = Field.of(value, origin, raw)

    def value(self, name):
        return self.fields[name].value

    def not_found(self):
        return [n for n, f in self.fields.items() if f.status == NOT_FOUND]

    def to_dict(self, contact=True):
        return {n: vars(f).copy() for n, f in self.fields.items()
                if contact or n not in CONTACT_FIELDS}

    @classmethod
    def from_dict(cls, data):
        return cls({n: Field(**f) for n, f in data.items()})

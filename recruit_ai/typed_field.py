"""A value read from a source, with its status and where it was read."""

from dataclasses import dataclass

PARSED = "parsed"
NOT_FOUND = "not_found"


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

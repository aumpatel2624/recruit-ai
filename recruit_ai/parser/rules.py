"""Value rules shared by every source format, and record assembly."""

import datetime as dt
import re

from .records import FIELD_NAMES, Field, JobOrder, SourceRef
from .skills import canonical_city, canonical_skill

# Longest notice period any order accepts, and what "immediate joiner" allows.
NO_NOTICE_LIMIT = 90
IMMEDIATE_MAX_DAYS = 15
WORK_MODES = ("onsite", "hybrid", "remote")


def clean(value):
    return "" if value is None else str(value).strip()


def integer(value):
    """A whole number given as a number or as digits only."""
    if isinstance(value, bool):
        return None
    if isinstance(value, float):
        return int(value) if value.is_integer() else None
    text = clean(value)
    return int(text) if re.fullmatch(r"\d+", text) else None


def budget_lpa(value):
    """"up to 39 LPA", "39 LPA" or a bare number from a column that is in LPA."""
    if isinstance(value, (int, float)) and not isinstance(value, bool):
        return int(value) if float(value).is_integer() else float(value)
    match = re.fullmatch(r"(?:up\s*to\s+)?(\d+(?:\.\d+)?)(?:\s*LPA)?", clean(value), re.I)
    if not match:
        return None
    number = float(match.group(1))
    return int(number) if number.is_integer() else number


def experience(value):
    match = re.search(r"(\d+)\s*(?:-|–|to)\s*(\d+)\s*(?:years|yrs)", clean(value), re.I)
    return (int(match.group(1)), int(match.group(2))) if match else (None, None)


def flag(value):
    if isinstance(value, bool):
        return value
    return {"y": True, "yes": True, "true": True,
            "n": False, "no": False, "false": False}.get(clean(value).casefold())


def priority(value):
    """True for urgent, False for normal, None when the wording is neither."""
    text = clean(value).casefold()
    if text.startswith("urgent"):
        return True
    if text.startswith("normal"):
        return False
    return None


def joining(text):
    """(immediate_joiner, close_within_days, max_notice_days) from a joining sentence.

    All three are None when the sentence is not understood. "Up to 90 days
    acceptable" is the general ceiling, so it states no constraint of its own.
    """
    text = clean(text)
    if re.search(r"\bimmediate\b", text, re.I):
        return True, None, None
    match = re.search(r"\bclose within (\d+) days\b", text, re.I)
    if match:
        return False, int(match.group(1)), None
    match = re.search(r"\bmax(?:imum)?\b\D*?(\d+) days\b", text, re.I)
    if match:
        return False, None, int(match.group(1))
    match = re.search(r"\bup to (\d+) days\b", text, re.I)
    if match:
        days = int(match.group(1))
        return False, None, days if days < NO_NOTICE_LIMIT else None
    return None, None, None


def skills(wordings, origin):
    """A skill list field with canonical names; `raw` keeps the source wording."""
    if isinstance(wordings, str):
        wordings = re.split(r"[;,](?![^(]*\))", wordings)
    raw = [clean(w) for w in wordings or [] if clean(w)]
    return Field.of(list(dict.fromkeys(canonical_skill(w) for w in raw)), origin, raw)


def city(value, origin):
    text = clean(value)
    return Field.of(canonical_city(text), origin, text) if text else Field()


def work_mode(value, origin):
    text = clean(value).casefold()
    return Field.of(text if text in WORK_MODES else None, origin, clean(value))


def iso_date(value):
    try:
        return dt.date.fromisoformat(clean(value))
    except ValueError:
        return None


def named_date(value, pattern):
    try:
        return dt.datetime.strptime(clean(value), pattern).date()
    except ValueError:
        return None


def date_field(value, origin):
    return Field.of(value.isoformat() if value else None, origin)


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

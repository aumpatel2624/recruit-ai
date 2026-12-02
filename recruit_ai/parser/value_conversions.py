"""Convert one source value to a number, flag, priority or date."""

import datetime as dt
import re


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

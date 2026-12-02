"""Read joining constraints (immediate, close within, maximum notice) from a sentence."""

import re

from .value_conversions import clean

# Longest notice period any order accepts, and what "immediate joiner" allows.
NO_NOTICE_LIMIT = 90
IMMEDIATE_MAX_DAYS = 15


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

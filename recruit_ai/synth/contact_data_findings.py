"""Find text that looks like real contact data or a denylisted name."""

import re
from pathlib import Path

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
SAFE_DOMAIN = re.compile(r"(?:^|\.)example\.(?:com|org|net)$", re.IGNORECASE)
URL_HOST = re.compile(r"(?:https?://|www\.)([A-Za-z0-9.-]+)", re.IGNORECASE)
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}(?::\d{2})*)?")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d(?:[\d \-().]{6,}\d)(?!\w)")
FAKE_PHONE = re.compile(r"(?:91)?00000\d{5}")
MIN_PHONE_DIGITS = 10


def load_denylist(path):
    terms = [line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines()]
    terms = [x for x in terms if x and not x.startswith("#")]
    if not terms:
        raise ValueError(f"denylist is empty: {path}")
    return terms


def _term_pattern(term):
    """Whole-word match that tolerates any (or no) separator between words."""
    body = r"[\W_]*".join(re.escape(word) for word in term.split())
    return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])", re.IGNORECASE)


def findings(text, denylist=()):
    """Problems found in a piece of text, as short strings."""
    found = []
    for match in EMAIL.finditer(text):
        if not SAFE_DOMAIN.search(match.group(1)):
            found.append(f"email outside reserved domains: {match.group(0)}")
    for match in URL_HOST.finditer(text):
        if not SAFE_DOMAIN.search(match.group(1).rstrip(".")):
            found.append(f"URL outside reserved domains: {match.group(0)}")
    numbers = DATE.sub(" | ", EMAIL.sub(" | ", text))
    for match in PHONE.finditer(numbers):
        digits = re.sub(r"\D", "", match.group(0))
        if len(digits) >= MIN_PHONE_DIGITS and not FAKE_PHONE.fullmatch(digits):
            found.append(f"phone outside the fake range: {match.group(0)}")
    for number, term in enumerate(denylist, 1):
        if _term_pattern(term).search(text):
            # The term itself is not echoed, so logs stay shareable.
            found.append(f"denylisted term (denylist entry {number})")
    return found

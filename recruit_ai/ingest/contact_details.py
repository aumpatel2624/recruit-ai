"""Find contact details (email, phone, name) in resume text."""

import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d(?:[\d \-().]{6,}\d)(?!\w)")
YEAR_RANGE = re.compile(r"(?:19|20)\d\d\s*-\s*(?:19|20)\d\d")
NAME_TOKEN = re.compile(r"[^\W\d_]+(?:['.\-][^\W\d_]*)*\.?")
NOT_NAMES = {"resume", "curriculum", "vitae", "cv", "profile", "confidential"}


def find_phone(text):
    for match in PHONE.finditer(EMAIL.sub(" ", text)):
        value = match.group(0).strip()
        digits = re.sub(r"\D", "", value)
        if 10 <= len(digits) <= 15 and not YEAR_RANGE.search(value):
            return value
    return None


def find_name(sections):
    """The first header line, if it reads like a person's name."""
    if not sections.header:
        return None
    line = sections.header[0]
    tokens = line.split()
    if not 2 <= len(tokens) <= 5 or not all(NAME_TOKEN.fullmatch(t) for t in tokens):
        return None
    if any(t.lower().strip(".") in NOT_NAMES for t in tokens):
        return None
    return line.title() if line.isupper() else line

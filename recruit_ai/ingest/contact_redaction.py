"""Remove contact details before text reaches a model or the search index."""

import re

from .contact_details import EMAIL, PHONE, YEAR_RANGE

URL = re.compile(r"(?:https?://|www\.)\S+|(?:linkedin|github)\.com/\S+", re.IGNORECASE)
PIN_CODE = re.compile(r"(?<!\d)[1-9]\d{2}\s?\d{3}(?!\d)")

# Lines that carry contact or address details wherever they appear.
PRIVATE_LINE = re.compile(
    r"\W*(?:name|e-?mail|phone|mobile|address|permanent address|current address|location|"
    r"current location|preferred locations?|date of birth|dob|father'?s name|passport|pan)\b\s*[:-]",
    re.IGNORECASE)
PLACEHOLDER = "[removed]"


def _phones(line):
    def replace(match):
        value = match.group(0)
        short = len(re.sub(r"\D", "", value)) < 8
        return value if short or YEAR_RANGE.fullmatch(value.strip()) else PLACEHOLDER
    return PHONE.sub(replace, line)


def name_patterns(name):
    """The full name, then each part of it longer than a letter."""
    words = sorted({w for w in re.split(r"[\s.]+", name) if len(w) > 1}, key=len, reverse=True)
    patterns = [re.compile(r"\s+".join(map(re.escape, name.split())), re.IGNORECASE)]
    return patterns + [re.compile(rf"(?<![A-Za-z]){re.escape(w)}(?![A-Za-z])", re.IGNORECASE)
                       for w in words]


def clean(line, patterns=()):
    """One line with email addresses, URLs, phone numbers and the name replaced."""
    line = _phones(URL.sub(PLACEHOLDER, EMAIL.sub(PLACEHOLDER, line)))
    for pattern in patterns:
        line = pattern.sub(PLACEHOLDER, line)
    return line


def redact(sections, name):
    """Resume text without name, phone, email or address, or None if that cannot be
    guaranteed (no name or no section headings were recognised).

    The header and contact blocks are dropped whole. The rest is scrubbed.
    """
    if not name or not sections.parts:
        return None
    patterns = name_patterns(name)
    out = []
    for key, lines in sections.parts.items():
        if key == "contact":
            continue
        kept, skipping = [], False
        for line in lines:
            if PRIVATE_LINE.match(line):
                skipping = "address" in line.lower()  # an address may run over lines
                continue
            if skipping and not re.match(r"[^:]{2,30}:", line):
                continue
            skipping = False
            if PIN_CODE.search(line):
                continue
            kept.append(clean(line, patterns))
        if kept:
            out += [f"## {key}", *kept]
    return "\n".join(out) or None

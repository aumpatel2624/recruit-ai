"""Find contact details, and remove them before text reaches a model or the search index."""

import re

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@[A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+")
URL = re.compile(r"(?:https?://|www\.)\S+|(?:linkedin|github)\.com/\S+", re.IGNORECASE)
PHONE = re.compile(r"(?<![\w.])\+?\(?\d(?:[\d \-().]{6,}\d)(?!\w)")
YEAR_RANGE = re.compile(r"(?:19|20)\d\d\s*-\s*(?:19|20)\d\d")
PIN_CODE = re.compile(r"(?<!\d)[1-9]\d{2}\s?\d{3}(?!\d)")
# Lines that carry contact or address details wherever they appear.
PRIVATE_LINE = re.compile(
    r"\W*(?:name|e-?mail|phone|mobile|address|permanent address|current address|location|"
    r"current location|preferred locations?|date of birth|dob|father'?s name|passport|pan)\b\s*[:-]",
    re.IGNORECASE)
NAME_TOKEN = re.compile(r"[^\W\d_]+(?:['.\-][^\W\d_]*)*\.?")
NOT_NAMES = {"resume", "curriculum", "vitae", "cv", "profile", "confidential"}
PLACEHOLDER = "[removed]"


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

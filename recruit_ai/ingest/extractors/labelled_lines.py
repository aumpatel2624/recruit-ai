"""Read "Label: value" lines of a contact or personal-details block."""

import re

LABELS = {
    "email": r"e-?mail", "phone": r"phone|mobile", "location": r"(?:current )?location",
    "preferred": r"preferred locations?", "relocate": r"(?:open|willing) to relocat\w*",
    "address": r"address", "notice": r"notice period", "current": r"current ctc",
    "expected": r"expected ctc",
}

ITEM = re.compile("|".join(rf"(?P<{key}>{pattern})\b" for key, pattern in LABELS.items()),
                  re.IGNORECASE)


def labelled(lines):
    """{label: value}; a line without a label continues the one before it."""
    items = []
    for line in lines:
        match = ITEM.match(line)
        if match:
            value = line[match.end():].lstrip(" :-")
            items.append([match.lastgroup, value])
        elif items:
            items[-1][1] = f"{items[-1][1]} {line}".strip()
    found = {}
    for key, value in items:
        found.setdefault(key, value)
    return found

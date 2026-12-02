"""Text of a forwarded email chain: unwrap it, drop the noise, split it into roles."""

import re

FORWARD_MARKER = re.compile(r"^[ \t>]*-{3,}\s*(?:Forwarded|Original) [Mm]essage\s*-{3,}[ \t]*$", re.M)
HEADER_LINE = re.compile(r"^(From|Date|Sent|Subject|To|Cc):\s*(.*)$", re.I)
ROLE_LINE = re.compile(r"^\s*(\d+)[).]\s+(.+?)\s+\[Ref:?\s+([^\]]+?)\s*\]\s*$")
SIGN_OFF = re.compile(r"^(?:(?:warm |best |kind )?regards|thanks|thank you|sincerely)\s*,?\s*$", re.I)
DISCLAIMER = re.compile(r"^\s*(?:DISCLAIMER|CONFIDENTIALITY NOTICE)\b", re.I)


def unwrap(body):
    """(innermost headers, innermost text, forward depth)."""
    segments = FORWARD_MARKER.split(body)
    lines = segments[-1].strip("\n").splitlines()
    headers = {}
    if len(segments) > 1:
        while lines and (match := HEADER_LINE.match(lines[0])):
            headers[match.group(1).lower()] = match.group(2).strip()
            lines.pop(0)
    return headers, "\n".join(lines).strip("\n"), len(segments) - 1


def strip_noise(text):
    """(message, signature lines, number of disclaimer lines)."""
    lines = text.splitlines()
    end = next((i for i, line in enumerate(lines) if DISCLAIMER.match(line)), len(lines))
    disclaimer = len(lines) - end
    lines = lines[:end]
    sign = next((i for i in reversed(range(len(lines))) if SIGN_OFF.match(lines[i].strip())), None)
    if sign is None:
        return "\n".join(lines).rstrip(), [], disclaimer
    signature = [x.strip() for x in lines[sign + 1:] if x.strip()]
    return "\n".join(lines[:sign]).rstrip(), signature, disclaimer


def split_roles(message):
    """One dict per numbered role: its title, reference and indented detail lines."""
    roles, current = [], None
    for line in message.splitlines():
        if match := ROLE_LINE.match(line):
            current = {"number": match.group(1), "title": match.group(2),
                       "ref": match.group(3), "lines": []}
            roles.append(current)
        elif current is not None and line[:1] in (" ", "\t") and line.strip():
            current["lines"].append(line.strip())
        elif line.strip():
            current = None
    return roles

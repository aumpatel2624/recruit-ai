"""Split resume text into a header block and headed sections."""

import re
from dataclasses import dataclass

# heading, with everything but letters removed -> section key
HEADINGS = {
    "contact": "contact", "contactdetails": "contact", "contactinformation": "contact",
    "summary": "summary", "professionalsummary": "summary", "profile": "summary",
    "skills": "skills", "technicalskills": "skills", "keyskills": "skills",
    "corecompetencies": "skills",
    "experience": "experience", "workexperience": "experience",
    "employmenthistory": "experience", "professionalexperience": "experience",
    "education": "education", "certifications": "certifications",
    "personaldetails": "details", "personalinformation": "details",
}
RULE_LINE = re.compile(r"[=\-*_~]{3,}")


@dataclass
class Sections:
    header: list    # lines before the first heading: name and headline
    parts: dict     # section key -> list of lines

    def lines(self, *keys):
        return [line for key in keys for line in self.parts.get(key, [])]


def heading_key(line):
    """The section a line opens, or None. Reads "SKILLS", "[Skills]", "Skills:" and
    the spaced capitals of scanned copies ("S K I L L S")."""
    text = line.strip()
    bracketed = text.startswith("[") and text.endswith("]")
    text = text.strip("[]").rstrip(":").strip()
    key = HEADINGS.get(re.sub(r"[^a-z]", "", text.lower()))
    if key and (bracketed or text.isupper() or text.istitle()):
        return key
    return None


def split(text):
    header, parts, current = [], {}, None
    for raw in text.splitlines():
        line = raw.strip()
        if not line or RULE_LINE.fullmatch(line) or (line.startswith("~") and line.endswith("~")):
            continue
        key = heading_key(line)
        if key:
            current = parts.setdefault(key, [])
        elif current is None:
            header.append(line)
        else:
            current.append(line)
    return Sections(header, parts)

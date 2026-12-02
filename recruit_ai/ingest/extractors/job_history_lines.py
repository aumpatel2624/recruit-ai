"""Read dated jobs from the experience section."""

import re

MONTHS = {name: number for number, name in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE = r"(?:\d{1,2}/\d{4}|[A-Za-z]{3,9}\.?\s+\d{4})"
SPAN = re.compile(rf"\(\s*({DATE})\s*(?:-|–|to)\s*({DATE}|Present|Current)\s*\)", re.IGNORECASE)


def _month(value):
    value = value.strip()
    if value.lower() in ("present", "current"):
        return None
    if "/" in value:
        month, year = value.split("/")
        number = int(month)
    else:
        word, year = value.split()
        number = MONTHS.get(word[:3].lower(), 0)
    if not 1 <= number <= 12:
        raise ValueError(f"not a month: {value}")
    return f"{year}-{number:02d}"


def history(lines):
    """Jobs from "Title, Company (start - end)" lines, newest first as written."""
    text, jobs = "\n".join(lines), []
    for match in SPAN.finditer(text):
        above = text[:match.start()].rstrip().split("\n")
        header = [above.pop()]
        # A wrapped job line continues upwards until a bullet or the end of a sentence.
        while (above and not header[0].startswith("-") and "," not in header[0]
               and not above[-1].startswith("-") and not above[-1].endswith((".", ")"))):
            header.insert(0, above.pop())
        title, _, company = " ".join(header).rpartition(",")
        try:
            start, end = _month(match.group(1)), _month(match.group(2))
        except ValueError:
            continue
        jobs.append({"title": title.strip(" -") or None, "company": company.strip(" -") or None,
                     "start": start, "end": end})
    return jobs

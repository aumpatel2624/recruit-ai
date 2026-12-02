"""Rule-based extraction. No model and no network."""

import re

from ...parser.skills import canonical_city
from .. import AS_OF, experience, skills
from ..pii import EMAIL, find_name, find_phone
from ..records import Profile
from .base import Extractor

LABELS = {
    "email": r"e-?mail", "phone": r"phone|mobile", "location": r"(?:current )?location",
    "preferred": r"preferred locations?", "relocate": r"(?:open|willing) to relocat\w*",
    "address": r"address", "notice": r"notice period", "current": r"current ctc",
    "expected": r"expected ctc",
}
ITEM = re.compile("|".join(rf"(?P<{key}>{pattern})\b" for key, pattern in LABELS.items()),
                  re.IGNORECASE)
MONTHS = {name: number for number, name in enumerate(
    "jan feb mar apr may jun jul aug sep oct nov dec".split(), 1)}
DATE = r"(?:\d{1,2}/\d{4}|[A-Za-z]{3,9}\.?\s+\d{4})"
SPAN = re.compile(rf"\(\s*({DATE})\s*(?:-|–|to)\s*({DATE}|Present|Current)\s*\)", re.IGNORECASE)
YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years|yrs)\b", re.IGNORECASE)
PAY = re.compile(r"(\d+(?:\.\d+)?)\s*(?:LPA|Lacs?|Lakhs?)\b", re.IGNORECASE)
EDUCATION = re.compile(r"(?P<degree>[^,]+),\s*(?P<institution>[^,]+),\s*(?P<year>(?:19|20)\d\d)")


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


def _notice(value):
    if re.search(r"immediate", value, re.IGNORECASE):
        return 0
    match = re.search(r"(\d+)\s*(day|week|month)", value, re.IGNORECASE)
    if not match:
        return None
    return int(match.group(1)) * {"day": 1, "week": 7, "month": 30}[match.group(2).lower()]


def _pay(value):
    match = PAY.search(value)
    return float(match.group(1)) if match else None


def _cities(value):
    return [canonical_city(c.strip(" .")) for c in re.split(r"[,/|]", value) if c.strip(" .")]


def _certifications(lines):
    names = []
    for line in lines:
        # A lone word, or a line after a dangling dash or colon, is a wrapped line.
        if names and (len(line.split()) == 1 or names[-1].endswith((" -", ":"))):
            names[-1] += f" {line}"
        else:
            names.append(line)
    return names


class RuleExtractor(Extractor):
    name = "rules"

    def __init__(self, as_of=None):
        self.as_of = as_of or AS_OF

    def contact(self, document, profile):
        """Fields from the header and contact blocks. Never sent to a model."""
        sections = document.sections
        profile.set("name", find_name(sections), "header")
        contact = labelled(sections.lines("contact") or document.text.splitlines())
        email = EMAIL.search(document.text)
        profile.set("email", email.group(0).lower() if email else None, "contact")
        profile.set("phone", find_phone(contact.get("phone", "")) or find_phone(document.text),
                    "contact")
        if "location" in contact:
            places = _cities(contact["location"])
            profile.set("current_city", places[0] if places else None, "contact",
                        contact["location"])
        if "preferred" in contact:
            profile.set("preferred_cities", _cities(contact["preferred"]), "contact",
                        contact["preferred"])
        if "relocate" in contact:
            profile.set("open_to_relocate", True, "contact")

    def terms(self, document, profile):
        lines = document.sections.lines("contact", "details")
        found = labelled(lines or [x.strip() for x in document.text.splitlines()])
        for key, field, read in (("notice", "notice_period_days", _notice),
                                 ("current", "current_ctc_lpa", _pay),
                                 ("expected", "expected_ctc_lpa", _pay)):
            if key in found:
                profile.set(field, read(found[key]), "personal details", found[key])

    def extract(self, document, emit=lambda *args, **kwargs: None):
        profile, sections = Profile(), document.sections
        self.contact(document, profile)
        self.terms(document, profile)

        headline = " ".join(sections.header[1:]) or None
        if headline and headline.isupper():
            headline = headline.title()
        profile.set("headline", headline, "header")

        jobs = history(sections.lines("experience"))
        profile.set("history", jobs, "experience")

        if sections.lines("skills"):
            names, raw = skills.listed(sections.lines("skills"))
            profile.set("skills", names, "skills section", raw)
        else:
            prose = " ".join(sections.lines("summary", "experience"))
            titles = [headline, *(j["title"] for j in jobs)]
            for title in sorted(filter(None, titles), key=len, reverse=True):
                # A job title such as "Snowflake Developer" is not a skill claim.
                prose = re.sub(re.escape(title), " ", prose, flags=re.IGNORECASE)
            profile.set("skills", skills.mentioned(prose), "summary and experience")

        stated = YEARS.search(" ".join(sections.lines("summary")))
        if stated:
            profile.set("stated_experience_years", float(stated.group(1)), "summary",
                        stated.group(0))
        experience.settle(profile, self.as_of)

        education = EDUCATION.search(" ".join(sections.lines("education")))
        if education:
            entry = {k: v.strip() for k, v in education.groupdict().items()}
            entry["year"] = int(entry["year"])
            profile.set("education", entry, "education")
        profile.set("certifications", _certifications(sections.lines("certifications")),
                    "certifications")
        return profile

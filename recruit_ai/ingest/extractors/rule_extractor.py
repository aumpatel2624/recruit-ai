"""Rule-based resume extraction. No model and no network."""

import re

from ...vocabulary.city_aliases import canonical_city
from ..candidate_profile import Profile
from ..contact_details import EMAIL, find_name, find_phone
from ..experience_years import AS_OF, settle
from ..skill_detection import listed, mentioned
from .extractor_interface import Extractor
from .job_history_lines import history
from .labelled_lines import labelled

YEARS = re.compile(r"(\d{1,2}(?:\.\d)?)\s*\+?\s*(?:years|yrs)\b", re.IGNORECASE)
PAY = re.compile(r"(\d+(?:\.\d+)?)\s*(?:LPA|Lacs?|Lakhs?)\b", re.IGNORECASE)
EDUCATION = re.compile(r"(?P<degree>[^,]+),\s*(?P<institution>[^,]+),\s*(?P<year>(?:19|20)\d\d)")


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
            names, raw = listed(sections.lines("skills"))
            profile.set("skills", names, "skills section", raw)
        else:
            prose = " ".join(sections.lines("summary", "experience"))
            titles = [headline, *(j["title"] for j in jobs)]
            for title in sorted(filter(None, titles), key=len, reverse=True):
                # A job title such as "Snowflake Developer" is not a skill claim.
                prose = re.sub(re.escape(title), " ", prose, flags=re.IGNORECASE)
            profile.set("skills", mentioned(prose), "summary and experience")

        stated = YEARS.search(" ".join(sections.lines("summary")))
        if stated:
            profile.set("stated_experience_years", float(stated.group(1)), "summary",
                        stated.group(0))
        settle(profile, self.as_of)

        education = EDUCATION.search(" ".join(sections.lines("education")))
        if education:
            entry = {k: v.strip() for k, v in education.groupdict().items()}
            entry["year"] = int(entry["year"])
            profile.set("education", entry, "education")
        profile.set("certifications", _certifications(sections.lines("certifications")),
                    "certifications")
        return profile

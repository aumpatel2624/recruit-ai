"""What in a candidate's record supports each must-have skill.

A candidate is scored only when every must-have has evidence: the skill is in the
listed skills, or the summary or experience text of the redacted resume names it.
"""

import re

from ..ingest.skill_detection import mentioned
from ..vocabulary.skill_aliases import SKILL_ALIASES, canonical_skill

USED = "used"      # named in the experience section
STATED = "stated"  # named in the summary
LISTED = "listed"  # in the extracted skills only
PROSE = {"experience": USED, "summary": STATED}
QUOTE_CHARS = 160


def lines_by_section(chunks):
    """(section, line) for the resume chunks. The first chunk is the field summary."""
    section = None
    for chunk in chunks[1:]:
        for line in chunk.splitlines():
            if line.startswith("## "):
                section = line[3:]
            else:
                yield section, line


def _names(line, skill):
    if skill.casefold() in SKILL_ALIASES:
        return canonical_skill(skill) in mentioned(line)
    return re.search(rf"(?<!\w){re.escape(skill)}(?!\w)", line, re.IGNORECASE) is not None


def find(profile, chunks, wanted):
    """{skill: {"how", "quote"}} for the wanted skills that have evidence."""
    held = {s.casefold() for s in profile.value("skills") or []}
    history = profile.value("history") or []
    # A job title or employer name such as "Snowflake Developer" is not a skill claim.
    blank = sorted(filter(None, [profile.value("headline"),
                                 *(j.get(k) for j in history for k in ("title", "company"))]),
                   key=len, reverse=True)
    prose = []
    for section, line in lines_by_section(chunks):
        if section in PROSE:
            searched = line
            for phrase in blank:
                searched = re.sub(re.escape(phrase), " ", searched, flags=re.IGNORECASE)
            prose.append((PROSE[section], line, searched))
    prose.sort(key=lambda p: p[0] != USED)  # experience lines first
    found = {}
    for skill in wanted:
        for how, line, searched in prose:
            if _names(searched, skill):
                found[skill] = {"how": how, "quote": line.strip(" -")[:QUOTE_CHARS]}
                break
        else:
            if canonical_skill(skill).casefold() in held:
                found[skill] = {"how": LISTED, "quote": None}
    return found

"""What of a candidate is sent to the model, with contact details removed."""

from ...ingest.contact_redaction import clean, name_patterns
from ..skill_evidence import PROSE, lines_by_section

EXCERPT_CHARS = 1200


def describe(label, candidate):
    """One candidate as sent to the model."""
    value = candidate.profile.value
    name = value("name")
    patterns = name_patterns(name) if name else []

    def safe(text):
        return clean(text, patterns)

    prose = [line for section, line in lines_by_section(candidate.chunks)
             if section in PROSE]
    return {
        "id": label,
        # without a recognised name, free text cannot be checked for it, so none is sent
        "headline": safe(value("headline")) if name and value("headline") else None,
        "skills": [safe(s) for s in value("skills") or []],
        "experience_years": value("experience_years"),
        "notice_period_days": value("notice_period_days"),
        "expected_pay_lpa": value("expected_ctc_lpa"),
        "checks": candidate.checks,
        "evidence": {skill: {"how": found["how"],
                             "quote": safe(found["quote"]) if name and found["quote"] else None}
                     for skill, found in candidate.evidence.items()},
        "excerpt": safe("\n".join(prose))[:EXCERPT_CHARS] if name else "",
    }

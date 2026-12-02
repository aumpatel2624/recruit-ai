"""Build the skill, city, work-mode and date fields of a job order."""

import re

from ..typed_field import Field
from ..vocabulary.city_aliases import canonical_city
from ..vocabulary.skill_aliases import canonical_skill
from .value_conversions import clean

WORK_MODES = ("onsite", "hybrid", "remote")


def skills(wordings, origin):
    """A skill list field with canonical names; `raw` keeps the source wording."""
    if isinstance(wordings, str):
        wordings = re.split(r"[;,](?![^(]*\))", wordings)
    raw = [clean(w) for w in wordings or [] if clean(w)]
    return Field.of(list(dict.fromkeys(canonical_skill(w) for w in raw)), origin, raw)


def city(value, origin):
    text = clean(value)
    return Field.of(canonical_city(text), origin, text) if text else Field()


def work_mode(value, origin):
    text = clean(value).casefold()
    return Field.of(text if text in WORK_MODES else None, origin, clean(value))


def date_field(value, origin):
    return Field.of(value.isoformat() if value else None, origin)

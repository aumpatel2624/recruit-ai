"""Structured filters on candidate profiles."""

from dataclasses import dataclass, field

from ..vocabulary.city_aliases import canonical_city
from ..vocabulary.skill_aliases import canonical_skill


@dataclass
class Filters:
    """A profile with no value for a filtered field is left out unless include_unknown."""

    skills: list = field(default_factory=list)  # all required
    min_experience: float | None = None
    max_experience: float | None = None
    cities: list = field(default_factory=list)  # current or preferred, any of
    relocation: bool = False                    # also accept "open to relocation"
    max_notice_days: int | None = None
    max_expected_lpa: float | None = None
    include_unknown: bool = False

    def accepts(self, profile):
        value, unknown = profile.value, self.include_unknown
        if self.skills:
            held = {s.casefold() for s in value("skills") or []}
            if not held:
                return unknown
            if any(canonical_skill(s).casefold() not in held for s in self.skills):
                return False

        def within(name, low, high):
            if low is None and high is None:
                return True
            number = value(name)
            if number is None:
                return unknown
            return (low is None or number >= low) and (high is None or number <= high)

        if not (within("experience_years", self.min_experience, self.max_experience)
                and within("notice_period_days", None, self.max_notice_days)
                and within("expected_ctc_lpa", None, self.max_expected_lpa)):
            return False
        if self.cities:
            wanted = {canonical_city(c).casefold() for c in self.cities}
            places = [value("current_city"), *(value("preferred_cities") or [])]
            if any(p and p.casefold() in wanted for p in places):
                return True
            if self.relocation and value("open_to_relocate"):
                return True
            return unknown and value("current_city") is None
        return True

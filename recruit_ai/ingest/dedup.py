"""Decide whether a new record belongs to a person already in the index."""

import re
from dataclasses import dataclass
from difflib import SequenceMatcher

SIMILAR_NAME = 0.85
HISTORY_SHARE = 0.5   # of the shorter history, jobs with the same employer and start month
SKILL_OVERLAP = 0.6   # Jaccard, together with identical education


def text_key(text):
    """Letters and digits only, so layout differences do not matter."""
    return re.sub(r"[\W_]+", "", text.lower())


def _words(name):
    return re.findall(r"[^\W\d_]+", (name or "").lower())


def _similar(a, b):
    return SequenceMatcher(None, a, b).ratio() >= SIMILAR_NAME


def names_match(a, b):
    """Same family name, and first names that agree or abbreviate each other.
    Middle names and initials are ignored. A missing name matches nothing."""
    a, b = _words(a), _words(b)
    if len(a) < 2 or len(b) < 2 or not _similar(a[-1], b[-1]):
        return False
    first, other = a[0], b[0]
    if len(first) == 1 or len(other) == 1:
        return first[0] == other[0]
    return _similar(first, other)


@dataclass(frozen=True)
class Keys:
    """What de-duplication compares."""

    candidate_id: str
    text_hash: str
    name: str | None
    email: str | None
    phone: str | None
    jobs: frozenset          # (employer, start month)
    education: tuple | None  # (degree, institution, year)
    skills: frozenset

    @classmethod
    def of(cls, candidate_id, text_hash, profile):
        value = profile.value
        digits = re.sub(r"\D", "", value("phone") or "")
        jobs = frozenset((text_key(j["company"]), j["start"]) for j in value("history") or []
                         if j.get("company") and j.get("start"))
        school = value("education") or {}
        education = tuple(text_key(str(school.get(k) or "")) for k in
                          ("degree", "institution", "year"))
        return cls(candidate_id, text_hash, value("name"),
                   (value("email") or "").lower() or None, digits[-10:] or None, jobs,
                   education if all(education) else None, frozenset(value("skills") or []))


def compare(new, old):
    """Return (reasons the two are one person, notes on near misses)."""
    if new.text_hash == old.text_hash:
        return ["identical_text"], []
    same_name = names_match(new.name, old.name)
    contact = [kind for kind in ("email", "phone")
               if getattr(new, kind) and getattr(new, kind) == getattr(old, kind)]
    # A shared inbox or number with another name is left for a person to check.
    if contact and new.name and old.name and not same_name:
        return [], [f"shared {' and '.join(contact)}, different names"]
    if not same_name:
        return contact, []
    reasons = list(contact)
    if new.jobs and old.jobs:
        share = len(new.jobs & old.jobs) / min(len(new.jobs), len(old.jobs))
        if share >= HISTORY_SHARE:
            reasons.append("name_and_history")
    if new.education and new.education == old.education and new.skills and old.skills:
        if len(new.skills & old.skills) / len(new.skills | old.skills) >= SKILL_OVERLAP:
            reasons.append("name_education_skills")
    return reasons, [] if reasons else ["same name, nothing else agrees"]


class DedupIndex:
    """Records already seen, bucketed so a new one is compared with few of them."""

    def __init__(self):
        self.records = {}
        self.buckets = {}

    @staticmethod
    def _bucket_keys(keys):
        words = _words(keys.name)
        yield "text", keys.text_hash
        for kind, value in (("email", keys.email), ("phone", keys.phone)):
            if value:
                yield kind, value
        if words:
            yield "surname", words[-1][:3]  # tolerates a typo later in the family name
        for job in keys.jobs:
            yield "job", job

    def add(self, keys):
        self.remove(keys.candidate_id)
        self.records[keys.candidate_id] = keys
        for bucket in self._bucket_keys(keys):
            self.buckets.setdefault(bucket, set()).add(keys.candidate_id)

    def remove(self, candidate_id):
        keys = self.records.pop(candidate_id, None)
        if keys:
            for bucket in self._bucket_keys(keys):
                self.buckets[bucket].discard(candidate_id)

    def find(self, keys):
        """[(candidate_id, reasons)] and [(candidate_id, notes)] for earlier records."""
        nearby = set()
        for bucket in self._bucket_keys(keys):
            nearby |= self.buckets.get(bucket, set())
        nearby.discard(keys.candidate_id)
        matches, notes = [], []
        for candidate_id in sorted(nearby):
            reasons, remarks = compare(keys, self.records[candidate_id])
            if reasons:
                matches.append((candidate_id, reasons))
            elif remarks:
                notes.append((candidate_id, remarks))
        return matches, notes

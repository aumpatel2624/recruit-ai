"""The adapter both matching backends implement."""

from abc import ABC, abstractmethod
from dataclasses import dataclass, field


def quiet(*args, **kwargs):
    pass


@dataclass
class Plan:
    """One round's searches of the candidate database."""

    queries: list                 # free-text queries for hybrid search
    filters: dict = field(default_factory=dict)  # arguments of search.engine.Filters
    rationale: str = ""
    written_by: str = "rules"


@dataclass
class Candidate:
    """A retrieved person who has evidence for every must-have."""

    candidate_id: str
    person_id: str
    other_records: list
    profile: object               # ingest.records.Profile
    chunks: list                  # redacted text as indexed
    evidence: dict                # skill -> {"how", "quote"}
    checks: dict                  # experience, location, notice, budget
    found_in_round: int


class Matcher(ABC):
    """`emit(step, message, **data)` takes trace events."""

    name = ""
    model = None
    stats = None

    @abstractmethod
    def plan(self, brief, rounds, emit=quiet):
        """The next Plan, or None when there is nothing new to try. `rounds` holds one
        funnel per earlier round, each with the plan that produced it."""

    @abstractmethod
    def score(self, brief, candidates, emit=quiet):
        """One dict per candidate, in order: score (0-100), reasons, gaps, unsupported
        (must-haves whose evidence the scorer rejects) and scored_by."""

    @abstractmethod
    def external(self, brief, rounds, emit=quiet):
        """Search strings for Naukri and LinkedIn, with written_by."""

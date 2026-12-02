"""Fixed-rule matching backend. No model and no network."""

from ..external_search_strings import build
from .matcher_interface import Matcher, quiet
from .rule_scoring import assess
from .rule_search_ladder import ladder


class RuleMatcher(Matcher):
    name = "rules"

    def plan(self, brief, rounds, emit=quiet):
        plans = ladder(brief)
        return plans[len(rounds)] if len(rounds) < len(plans) else None

    def score(self, brief, candidates, emit=quiet):
        return [assess(brief, c) for c in candidates]

    def external(self, brief, rounds, emit=quiet):
        return dict(build(brief), written_by="rules")

"""One adapter, two backends.

rules   fixed rules, offline, the default
claude  Claude Opus through the Claude Agent SDK
"""

from ...llm import CredentialError
from .base import Candidate, Matcher, Plan
from .claude import ClaudeMatcher
from .rules import RuleMatcher

BACKENDS = ("rules", "claude")


def make_matcher(name, **options):
    if name == "rules":
        return RuleMatcher()
    if name == "claude":
        return ClaudeMatcher(**options)
    raise ValueError(f"unknown backend: {name}")


__all__ = ["BACKENDS", "Candidate", "ClaudeMatcher", "CredentialError", "Matcher", "Plan",
           "RuleMatcher", "make_matcher"]

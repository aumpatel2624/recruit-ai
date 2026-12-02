"""One adapter, two backends.

rules   fixed rules, offline, the default
claude  Claude Opus through the Claude Agent SDK"""

from .claude_matcher import ClaudeMatcher
from .rule_matcher import RuleMatcher

BACKENDS = ("rules", "claude")


def make_matcher(name, **options):
    if name == "rules":
        return RuleMatcher()
    if name == "claude":
        return ClaudeMatcher(**options)
    raise ValueError(f"unknown backend: {name}")

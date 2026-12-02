"""One adapter, two backends. `extract(document)` returns a Profile.

rules   fixed rules, offline, the default
claude  Claude Sonnet through the Claude Agent SDK, for the parts that are not contact details
"""

from .base import Document, Extractor
from .claude import ClaudeExtractor, CredentialError
from .rules import RuleExtractor

BACKENDS = ("rules", "claude")


def make_extractor(name, **options):
    if name == "rules":
        return RuleExtractor(as_of=options.get("as_of"))
    if name == "claude":
        return ClaudeExtractor(**options)
    raise ValueError(f"unknown extractor: {name}")


__all__ = ["BACKENDS", "ClaudeExtractor", "CredentialError", "Document", "Extractor",
           "RuleExtractor", "make_extractor"]

"""Rule-based job-order parser. No model calls and no network access."""

from .pipeline import parse_directory

__all__ = ["parse_directory"]

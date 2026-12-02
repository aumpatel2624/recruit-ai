"""Metrics over ranked lists and samples of numbers. Pure functions."""

import math
import random
from statistics import mean, median

RECALL_AT = 20
SHORTLIST_AT = 10


def first_rank(ranked, wanted):
    """1-based position of the first item of `ranked` that is wanted, or None."""
    return next((n for n, item in enumerate(ranked, 1) if item in wanted), None)


def hits(ranked, wanted, k):
    """How many different wanted items are among the first k."""
    return len(set(ranked[:k]) & wanted)


def average(values):
    values = list(values)
    return mean(values) if values else None


def middle(values):
    values = list(values)
    return median(values) if values else None


def reciprocal(rank):
    return 0.0 if rank is None else 1 / rank


def percentile(values, share):
    """Nearest-rank percentile."""
    ordered = sorted(values)
    return ordered[max(0, math.ceil(share * len(ordered)) - 1)] if ordered else None


def spread(seconds):
    """Summary of a list of durations."""
    seconds = list(seconds)
    return {"n": len(seconds), "mean": average(seconds), "p50": percentile(seconds, 0.5),
            "p95": percentile(seconds, 0.95), "max": max(seconds, default=None),
            "total": sum(seconds)}


def paired_difference(first, second, samples=10000, seed=0):
    """Mean of first - second over paired items, with a bootstrap 95% interval."""
    gaps = [a - b for a, b in zip(first, second, strict=True)]
    if not gaps:
        return None
    rng = random.Random(seed)
    means = sorted(sum(rng.choices(gaps, k=len(gaps))) / len(gaps) for _ in range(samples))
    return {"difference": sum(gaps) / len(gaps), "low": percentile(means, 0.025),
            "high": percentile(means, 0.975), "n": len(gaps),
            "better": sum(g > 0 for g in gaps), "worse": sum(g < 0 for g in gaps)}

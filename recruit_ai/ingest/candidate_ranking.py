"""Verdict and score of a candidate for a parsed job order, and their sort order."""

import json
from pathlib import Path

from .order_fit_checks import CHECKS, FAIL, PASS, POINTS

STRONG, PARTIAL, POOR = "strong", "partial", "poor"
VERDICT_ORDER = {STRONG: 0, PARTIAL: 1, POOR: 2}
MAX_DOUBTS_FOR_PARTIAL = 2

WEIGHTS = {"must_have": 0.5, "good_to_have": 0.1, "experience": 0.1, "location": 0.1,
           "notice": 0.1, "budget": 0.1}


def load_orders(path):
    """Orders written by the job-order parser: [(order_id, urgent, {field: value})]."""
    lines = Path(path).read_text(encoding="utf-8").splitlines()
    return [(o["order_id"], o["urgent"], {n: f["value"] for n, f in o["fields"].items()})
            for o in map(json.loads, filter(None, lines))]


def assess(profile, order):
    """{"verdict", "score" in 0..1, "checks", "missing_skills"} for one pair."""
    checks = {name: check(profile, order) for name, check in CHECKS.items()}
    results = list(checks.values())
    if all(r == PASS for r in results):
        verdict = STRONG
    elif FAIL not in results and sum(r != PASS for r in results) <= MAX_DOUBTS_FOR_PARTIAL:
        verdict = PARTIAL
    else:
        verdict = POOR
    held = set(profile.value("skills") or [])
    coverage = {name: (sum(s in held for s in wanted) / len(wanted) if wanted else 0.0)
                for name in ("must_have", "good_to_have")
                for wanted in [order.get(name) or []]}
    score = sum(WEIGHTS[n] * v for n, v in coverage.items())
    score += sum(WEIGHTS[n] * POINTS[r] for n, r in checks.items() if n != "skills")
    return {"verdict": verdict, "score": round(score, 4), "checks": checks,
            "missing_skills": [s for s in order.get("must_have") or [] if s not in held]}


def order_text(order):
    """What a job order is about, for semantic similarity."""
    parts = [order.get("title") or "", "Must have: " + ", ".join(order.get("must_have") or [])]
    if order.get("good_to_have"):
        parts.append("Good to have: " + ", ".join(order["good_to_have"]))
    return ". ".join(parts)


def sort_key(match):
    return (VERDICT_ORDER[match["verdict"]], -match["score"], -match["similarity"])

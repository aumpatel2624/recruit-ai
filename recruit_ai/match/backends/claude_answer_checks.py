"""Bounds and type checks on a model's answer."""

from ...claude_sdk.structured_request import ModelError
from ...vocabulary.city_aliases import canonical_city
from ...vocabulary.skill_aliases import canonical_skill
from .matcher_interface import Plan

MAX_QUERIES, QUERY_CHARS = 3, 300
ITEM_CHARS, MAX_ITEMS = 240, 8


def _items(value):
    return [v.strip()[:ITEM_CHARS] for v in value if isinstance(v, str) and v.strip()][:MAX_ITEMS]


def read_plan(data, brief, model):
    """A model's answer as a Plan; bounds and types are checked here."""
    queries = [q.strip()[:QUERY_CHARS] for q in data["queries"]
               if isinstance(q, str) and q.strip()][:MAX_QUERIES]
    if not queries:
        raise ModelError("the plan has no query")
    given, filters = data["filters"], {}
    must = {s.casefold(): s for s in brief.get("must_have") or []}
    wanted = [must.get(canonical_skill(s).casefold()) for s in _items(given.get("skills") or [])]
    if any(wanted):
        filters["skills"] = list(dict.fromkeys(filter(None, wanted)))
    for key, high in (("min_experience", 60), ("max_experience", 60),
                      ("max_notice_days", 365), ("max_expected_lpa", 1000)):
        number = given.get(key)
        if isinstance(number, (int, float)) and not isinstance(number, bool) and 0 <= number <= high:
            filters[key] = number
    cities = [canonical_city(c) for c in _items(given.get("cities") or [])]
    if cities:
        filters.update(cities=cities, relocation=given.get("relocation") is True)
    if given.get("include_unknown") is True:
        filters["include_unknown"] = True
    return Plan(queries, filters, str(data.get("rationale", ""))[:500], f"model:{model}")

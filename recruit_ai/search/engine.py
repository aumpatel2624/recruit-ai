"""Hybrid retrieval. Results are one per person."""

import re
from dataclasses import dataclass, field

from ..ingest import rank, skills
from ..parser.skills import canonical_city, canonical_skill

RRF_K = 60  # reciprocal rank fusion: score = sum of 1 / (K + rank)
SNIPPET_CHARS = 160
MODES = ("hybrid", "keyword", "semantic")
STOPWORDS = frozenset("a an and are as at be for from has have in is of on or the to who with "
                      "years experience".split())


@dataclass
class Filters:
    """A profile with no value for a filtered field is left out unless include_unknown."""

    skills: list = field(default_factory=list)  # all required
    min_experience: float | None = None
    max_experience: float | None = None
    cities: list = field(default_factory=list)  # current or preferred, any of
    relocation: bool = False                    # also accept "open to relocation"
    max_notice_days: int | None = None
    max_expected_lpa: float | None = None
    include_unknown: bool = False

    def accepts(self, profile):
        value, unknown = profile.value, self.include_unknown
        if self.skills:
            held = {s.casefold() for s in value("skills") or []}
            if not held:
                return unknown
            if any(canonical_skill(s).casefold() not in held for s in self.skills):
                return False

        def within(name, low, high):
            if low is None and high is None:
                return True
            number = value(name)
            if number is None:
                return unknown
            return (low is None or number >= low) and (high is None or number <= high)

        if not (within("experience_years", self.min_experience, self.max_experience)
                and within("notice_period_days", None, self.max_notice_days)
                and within("expected_ctc_lpa", None, self.max_expected_lpa)):
            return False
        if self.cities:
            wanted = {canonical_city(c).casefold() for c in self.cities}
            places = [value("current_city"), *(value("preferred_cities") or [])]
            if any(p and p.casefold() in wanted for p in places):
                return True
            if self.relocation and value("open_to_relocate"):
                return True
            return unknown and value("current_city") is None
        return True


def keyword_expression(query):
    """An FTS5 query: any word, plus the canonical names of skills the query mentions."""
    terms = [w for w in re.findall(r"[\w+#]+", query.lower()) if w not in STOPWORDS]
    terms += [name.lower() for name in skills.mentioned(query)]
    return " OR ".join(f'"{t}"' for t in dict.fromkeys(terms))


def _ranks(scores):
    ordered = sorted(scores, key=lambda c: (-scores[c], c))
    return {candidate: position for position, candidate in enumerate(ordered, 1)}


def _row(record, **extra):
    value = record["profile"].value
    return {"candidate_id": record["candidate_id"], "person_id": record["person_id"],
            **{n: value(n) for n in ("name", "headline", "skills", "experience_years",
                                     "current_city", "notice_period_days", "expected_ctc_lpa")},
            **extra}


def _one_per_person(rows, records, limit):
    people = {}
    for record in records.values():
        people.setdefault(record["person_id"], []).append(record["candidate_id"])
    chosen, seen = [], set()
    for row in rows:
        if row["person_id"] not in seen:
            seen.add(row["person_id"])
            row["other_records"] = [c for c in people[row["person_id"]]
                                    if c != row["candidate_id"]]
            chosen.append(row)
    return chosen[:limit]


def search(store, query="", filters=None, embedder=None, mode="hybrid", limit=10):
    """Best matching people. Without a query, everyone who passes the filters,
    most experienced first."""
    filters = filters or Filters()
    records = {r["candidate_id"]: r for r in store.records()}
    allowed = {c for c, r in records.items() if filters.accepts(r["profile"])}
    if not query.strip():
        rows = [_row(records[c], score=None, keyword_rank=None, semantic_rank=None, snippet="")
                for c in sorted(allowed, key=lambda c: (
                    -(records[c]["profile"].value("experience_years") or 0), c))]
        return _one_per_person(rows, records, limit)

    keyword, semantic, snippets = {}, {}, {}
    expression = keyword_expression(query)
    if mode != "semantic" and expression:
        keyword = {c: s for c, s in store.keyword_scores(expression).items() if c in allowed}
    if mode != "keyword" and allowed:
        ids, texts, vectors = store.chunks()
        for candidate, text, score in zip(ids, texts, vectors @ embedder.query(query)):
            if candidate in allowed and score > semantic.get(candidate, -2):
                semantic[candidate], snippets[candidate] = float(score), text
    keyword_rank, semantic_rank = _ranks(keyword), _ranks(semantic)
    fused = {c: sum(1 / (RRF_K + r[c]) for r in (keyword_rank, semantic_rank) if c in r)
             for c in {*keyword, *semantic}}
    rows = [_row(records[c], score=round(fused[c], 5), keyword_rank=keyword_rank.get(c),
                 semantic_rank=semantic_rank.get(c),
                 snippet=" ".join(snippets.get(c, "").split())[:SNIPPET_CHARS])
            for c in sorted(fused, key=lambda c: (-fused[c], c))]
    return _one_per_person(rows, records, limit)


def shortlist(store, order_id, limit=10):
    """People ranked for one job order, from the matches saved at ingestion."""
    records = {r["candidate_id"]: r for r in store.records()}
    matches = sorted(store.matches(order_id=order_id),
                     key=lambda m: (*rank.sort_key(m), m["candidate_id"]))
    rows = [_row(records[m["candidate_id"]],
                 **{k: m[k] for k in ("verdict", "score", "similarity", "checks",
                                      "missing_skills")}) for m in matches]
    return _one_per_person(rows, records, limit)

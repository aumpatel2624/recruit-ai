"""Pairwise precision and recall of de-duplication."""

from itertools import combinations

from ..ingest.duplicate_detection import Keys, names_match
from ..ingest.duplicate_index import DedupIndex


def _pairs(groups):
    return {pair for members in groups.values() for pair in combinations(sorted(members), 2)}


def _grouped(items):
    groups = {}
    for candidate_id, person in items:
        groups.setdefault(person, []).append(candidate_id)
    return groups


def _score(predicted, actual):
    hit = len(predicted & actual)
    precision = hit / len(predicted) if predicted else 0.0
    recall = hit / len(actual) if actual else 0.0
    return {"predicted": len(predicted), "correct": hit, "actual": len(actual),
            "precision": precision, "recall": recall,
            "f1": 2 * precision * recall / (precision + recall) if hit else 0.0}


def _cluster(links, ids):
    parent = {i: i for i in ids}

    def root(i):
        while parent[i] != i:
            parent[i] = i = parent[parent[i]]
        return i

    for a, b in links:
        parent[root(a)] = root(b)
    return _grouped((i, root(i)) for i in ids)


def duplicates(records, truth):
    """Pairwise precision and recall of the stored persons, and of each signal alone."""
    actual = _pairs(_grouped((c, t["person_id"]) for c, t in truth.items()))
    result = {"stored": _score(_pairs(_grouped(
        (c, r["person_id"]) for c, r in records.items())), actual)}
    index = DedupIndex()
    for c, r in records.items():
        index.add(Keys.of(c, r["text_hash"], r["profile"]))
    found = {tuple(sorted((c, other))): set(reasons)
             for c, keys in index.records.items() for other, reasons in index.find(keys)[0]}
    for label, allowed in (("contact only", {"email", "phone"}),
                           ("identical text only", {"identical_text"}),
                           ("fuzzy only", {"name_and_history", "name_education_skills"})):
        links = [pair for pair, reasons in found.items() if reasons & allowed]
        result[label] = _score(_pairs(_cluster(links, records)), actual)
    # the baseline that shows why a matching name is not enough
    links = [(a, b) for a, b in combinations(sorted(records), 2)
             if names_match(index.records[a].name, index.records[b].name)]
    result["compatible name only"] = _score(_pairs(_cluster(links, records)), actual)
    return result

"""Turn a free-text query into a full-text search expression."""

import re

from ..ingest.skill_detection import mentioned

STOPWORDS = frozenset("a an and are as at be for from has have in is of on or the to who with "
                      "years experience".split())


def keyword_expression(query):
    """An FTS5 query: any word, plus the canonical names of skills the query mentions."""
    terms = [w for w in re.findall(r"[\w+#]+", query.lower()) if w not in STOPWORDS]
    terms += [name.lower() for name in mentioned(query)]
    return " OR ".join(f'"{t}"' for t in dict.fromkeys(terms))

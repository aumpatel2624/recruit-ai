"""Find skills in resume text, using the aliases the job-order parser knows."""

import re

from ..vocabulary.skill_aliases import SKILL_ALIASES, canonical_skill

MAX_UNKNOWN_LENGTH = 40
MAX_WRAP = 3  # lines one skill name may be broken over


def _pattern(alias, original_case):
    body = r"\s+".join(re.escape(word) for word in alias.split())
    pattern = rf"(?<!\w){body}(?!\w)"
    # Short abbreviations ("ML", "RAG") must match in upper case, not inside prose.
    if len(original_case) <= 3:
        return re.compile(pattern.replace(re.escape(alias), re.escape(original_case.upper())))
    return re.compile(pattern, re.IGNORECASE)


_PATTERNS = [(_pattern(alias, alias), name)
             for alias, name in sorted(SKILL_ALIASES.items(), key=lambda p: -len(p[0]))]


def mentioned(text):
    """Canonical skills named in running text, in order of first mention."""
    found, remaining = {}, text
    for pattern, name in _PATTERNS:  # longest alias first, so "ML Ops" is not read as "ML"
        match = pattern.search(remaining)
        if match:
            found[name] = min(match.start(), found.get(name, match.start()))
            remaining = pattern.sub(lambda m: "\0" * len(m.group()), remaining)
    return sorted(found, key=found.get)


def _items(lines):
    """Split a skills section on commas, bars and line ends, but not inside brackets.
    Each item says whether it started on a new line."""
    items, current, depth, new_line = [], "", 0, False
    for char in "\n".join(lines) + "\n":
        depth += (char == "(") - (char == ")")
        if char in ",|;\n" and depth <= 0:
            if current.strip():
                items.append((current.strip(" -•\t"), new_line))
                new_line = False
            new_line = new_line or char == "\n"
            current = ""
        else:
            current += " " if char == "\n" else char
    if current.strip():
        items.append((current.strip(" -•\t"), new_line))
    return items


def listed(lines):
    """Return (canonical skills, wordings as written) from a skills section."""
    items, names, raw, start = _items(lines), [], [], 0
    while start < len(items):
        wording, size = items[start][0], 1
        for width in range(MAX_WRAP, 1, -1):  # rejoin a name broken over lines
            group = items[start:start + width]
            joined = " ".join(item for item, _ in group)
            if (len(group) == width and all(wrapped for _, wrapped in group[1:])
                    and joined.casefold() in SKILL_ALIASES
                    and any(item.casefold() not in SKILL_ALIASES for item, _ in group)):
                wording, size = joined, width
                break
        start += size
        if len(wording) > MAX_UNKNOWN_LENGTH and wording.casefold() not in SKILL_ALIASES:
            continue
        name = canonical_skill(wording)
        if name not in names:
            names.append(name)
            raw.append(wording)
    return names, raw

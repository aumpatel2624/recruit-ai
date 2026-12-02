"""Employment history of an invented candidate."""

from .candidate_vocabulary import EMPLOYERS
from .reference_date import AS_OF
from .role_vocabulary import ROLES

NOW_MONTH = AS_OF.year * 12 + AS_OF.month - 1


def _month(index):
    return f"{index // 12:04d}-{index % 12 + 1:02d}"


def _history(rng, role, years, odd=None):
    """Employment history, newest first, covering `years` of experience."""
    total = max(12, round(years * 12))
    count = rng.randint(1, max(1, min(5, int(years // 2.5) + 1)))
    if odd in ("overlap", "long_gap"):
        count = max(count, 2)
    cuts = sorted(rng.sample(range(6, total - 5), count - 1)) if count > 1 else []
    lengths = [b - a for a, b in zip([0] + cuts, cuts + [total])]

    history, end = [], NOW_MONTH
    employers = rng.sample(EMPLOYERS, count + 1)
    titles = ROLES[role]["titles"]
    for position, length in enumerate(lengths):
        start = end - length + 1
        title = rng.choice(titles)
        if position == count - 1 and count > 1:
            title = f"Associate {title.replace('Senior ', '')}"
        history.append({"company": employers[position], "title": title, "start": _month(start),
                        "end": None if position == 0 else _month(end)})
        end = start - 1
        if odd == "long_gap" and position == 0:
            end -= rng.randint(14, 26)
    first_start = end + 1
    if odd == "overlap":
        start_year, start_month = history[1]["start"].split("-")
        begin = int(start_year) * 12 + int(start_month) - 1 + 2
        history.insert(1, {"company": employers[count], "title": "Freelance Consultant",
                           "start": _month(begin), "end": _month(min(begin + 14, NOW_MONTH))})
    return history, first_start // 12

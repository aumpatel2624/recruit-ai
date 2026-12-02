"""Employment history arithmetic."""

# A stated total further than this from the dated history is not believed.
CONFLICT_YEARS = 1.0


def month_index(value):
    year, month = value.split("-")
    return int(year) * 12 + int(month) - 1


def history_years(history, as_of):
    """Years covered by the jobs; overlaps count once and gaps do not count."""
    now = as_of.year * 12 + as_of.month - 1
    spans = sorted((month_index(j["start"]), month_index(j["end"]) if j["end"] else now)
                   for j in history if j.get("start"))
    total, reached = 0, None
    for start, end in spans:
        if reached is not None:
            start = max(start, reached + 1)
        if end >= start:
            total += end - start + 1
            reached = end
    return round(total / 12, 1) if total else None


def settle(profile, as_of):
    """Choose experience_years from the stated total and the dated history."""
    stated = profile.value("stated_experience_years")
    dated = history_years(profile.value("history") or [], as_of)
    profile.set("history_experience_years", dated, "derived from history")
    if stated is None:
        profile.set("experience_years", dated, "derived from history")
    elif dated is not None and abs(stated - dated) > CONFLICT_YEARS:
        profile.set("experience_years", dated, "derived from history", stated)
        profile.warnings.append(f"stated experience {stated:g} years, history shows {dated:g}")
    else:
        profile.set("experience_years", stated, "summary")

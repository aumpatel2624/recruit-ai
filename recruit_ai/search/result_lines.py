"""Format one search result for the terminal."""


def _line(position, row):
    def shown(value, unit=""):
        return "?" if value is None else f"{value:g}{unit}"

    extra = f"  also {', '.join(row['other_records'])}" if row["other_records"] else ""
    first = (f"{position:>2}. {row['candidate_id']}  {row['name'] or '(no name)'}  "
             f"{row['headline'] or ''}{extra}")
    second = (f"    {shown(row['experience_years'], ' yrs')} | {row['current_city'] or '?'} | "
              f"notice {shown(row['notice_period_days'], 'd')} | "
              f"expects {shown(row['expected_ctc_lpa'], ' LPA')}")
    lines = [first, second, f"    {', '.join(row['skills'] or [])}"]
    if "verdict" in row:
        doubts = [f"{k} {v}" for k, v in row["checks"].items() if v != "pass"]
        missing = f"; missing {', '.join(row['missing_skills'])}" if row["missing_skills"] else ""
        lines.insert(1, f"    {row['verdict']} {row['score']:.2f}"
                        f"{' (' + ', '.join(doubts) + ')' if doubts else ''}{missing}")
    return "\n".join(lines)

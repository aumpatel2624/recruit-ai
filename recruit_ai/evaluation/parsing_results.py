"""Parser accuracy for a set of job orders, with every wrong value and a split by writing style."""

from recruit_ai.parser import parse_directory

from . import parser_accuracy


def _total(fields):
    correct = sum(f["stated_correct"] for f in fields.values())
    total = sum(f["stated_total"] for f in fields.values())
    return {"stated_correct": correct, "stated_total": total,
            "share": correct / total if total else None}


def _by_style(jobs, report):
    """Per style: orders found, and correct values among those the true orders state."""
    styles = {}
    for job in jobs:
        styles.setdefault(job["style"], []).append(job)
    result = {}
    for style, members in styles.items():
        refs = {j["client_ref"] for j in members}
        correct = total = 0
        for name, score in report["fields"].items():
            key = parser_accuracy.FIELDS.get(name, name)
            stated = {j["client_ref"] for j in members if j[key] is not None}
            total += len(stated)
            correct += len(stated - {f["client_ref"] for f in score["failures"]})
        missed = refs & set(report["missed"])
        result[style] = {"orders": len(refs), "found": len(refs) - len(missed),
                         "stated_correct": correct, "stated_total": total,
                         "share": correct / total if total else None}
    return result


def _problems(trace):
    """Files the parser could not read or found no order in, in its own words."""
    found = []
    for event in trace:
        if event["step"] == "source.error":
            said = f"{event['data']['error']}: {event['data']['detail']}"
        elif event["step"] == "source.empty":
            said = event["message"]
        else:
            continue
        found.append({"file": event["source_file"], "report": said})
    return found


def parsing_report(dataset, jobs):
    report = parser_accuracy.evaluate(dataset)
    parsed = parse_directory(dataset / "job_orders")
    result = {"orders": report["truth"], "parsed": report["parsed"], "found": report["matched"],
              "extra": report["extra"], "missed": report["missed"],
              "failed_files": parsed.failed, "problems": _problems(parsed.trace),
              "overall": _total(report["fields"]),
              "fields": report["fields"]}
    if all("style" in j for j in jobs):
        result["styles"] = _by_style(jobs, report)
    return result

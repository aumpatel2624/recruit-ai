"""Per-field accuracy of the job-order parser: python -m recruit_ai.evaluation.parser_accuracy"""

import argparse
from pathlib import Path

from ..parser.directory_parsing import parse_directory
from ..project_paths import SYNTHETIC_DATA
from ..synth.jsonl_files import read_jsonl

# parser field -> answer-key field
FIELDS = {name: name for name in (
    "client", "client_ref", "title", "positions", "must_have", "good_to_have",
    "min_experience_years", "max_experience_years", "city", "work_mode", "budget_max_lpa",
    "immediate_joiner", "close_within_days", "max_notice_days", "effective_notice_limit_days",
)} | {"stated_urgent": "urgent"}
SETS = ("must_have", "good_to_have")


def evaluate(dataset):
    """Compare a fresh parse of `dataset`/job_orders with `dataset`/job_profiles.jsonl.

    A missed order counts as wrong for every field. `missed` names them, and each
    field's `failures` holds the wanted and the read value. `stated` restricts a field to
    the orders whose true value is not null, so that "absent on both sides" does
    not inflate the score of optional fields.
    """
    dataset = Path(dataset)
    orders = parse_directory(dataset / "job_orders").orders
    parsed = {(f"job_orders/{o.source.file}", o.value("client_ref")): o for o in orders}
    truth = read_jsonl(dataset / "job_profiles.jsonl")
    keys = [(t["source_file"], t["client_ref"]) for t in truth]
    fields = {name: {"correct": 0, "total": 0, "stated_correct": 0, "stated_total": 0,
                     "wrong": [], "failures": []} for name in (*FIELDS, "source_format")}
    for key, expected in zip(keys, truth):
        order = parsed.get(key)
        for name, score in fields.items():
            want = expected[FIELDS.get(name, name)]
            right, got = False, None
            if order is not None:
                got = order.source.format if name == "source_format" else order.value(name)
                if name in SETS:
                    got, want_value = sorted(got or []), sorted(want)
                else:
                    want_value = want
                right = got == want_value
            score["total"] += 1
            score["correct"] += right
            if want is not None:
                score["stated_total"] += 1
                score["stated_correct"] += right
            if not right:
                score["wrong"].append(key[1])
                score["failures"].append({"client_ref": key[1], "want": want, "got": got})
    return {
        "truth": len(truth),
        "parsed": len(orders),
        "matched": sum(k in parsed for k in keys),
        "extra": len(orders) - sum(k in parsed for k in keys),
        "missed": [k[1] for k in keys if k not in parsed],
        "fields": fields,
    }


def table(report):
    def score(correct, total):
        return f"{correct}/{total} ({100 * correct / total:.1f}%)" if total else "-"

    lines = ["| Field | All orders | Orders where the truth has a value |", "|---|---|---|"]
    lines += [f"| `{name}` | {score(s['correct'], s['total'])} | "
              f"{score(s['stated_correct'], s['stated_total'])} |"
              for name, s in report["fields"].items()]
    return "\n".join(lines)


def main():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.evaluation.parser_accuracy",
                                     description=__doc__)
    parser.add_argument("dataset", nargs="?", type=Path, default=SYNTHETIC_DATA)
    report = evaluate(parser.parse_args().dataset)
    print(f"orders: {report['truth']} true, {report['parsed']} parsed, "
          f"{report['matched']} matched, {report['extra']} extra\n")
    print(table(report))
    for name, s in report["fields"].items():
        if s["wrong"]:
            print(f"\nwrong {name}: {', '.join(s['wrong'])}")


if __name__ == "__main__":
    main()

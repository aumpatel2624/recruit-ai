import ast
import csv
import json
import shutil
from email.message import EmailMessage
from pathlib import Path

import pytest
from openpyxl import Workbook

from recruit_ai.evaluation.parser_accuracy import evaluate
from recruit_ai.parser.__main__ import main
from recruit_ai.parser.directory_parsing import parse_directory
from recruit_ai.parser.email_chain_text import split_roles, strip_noise, unwrap
from recruit_ai.parser.job_order_record import FIELD_NAMES
from recruit_ai.parser.joining_terms import joining
from recruit_ai.parser.value_conversions import budget_lpa, priority
from recruit_ai.project_paths import SYNTHETIC_DATA
from recruit_ai.typed_field import NOT_FOUND, PARSED
from recruit_ai.vocabulary.skill_aliases import canonical_skill

ROOT = Path(__file__).resolve().parents[1]
JOB_ORDERS = SYNTHETIC_DATA / "job_orders"


@pytest.fixture(scope="module")
def result():
    return parse_directory(JOB_ORDERS)


def test_every_order_matches_the_answer_key():
    report = evaluate(SYNTHETIC_DATA)
    assert (report["truth"], report["parsed"], report["matched"], report["extra"]) == (42, 42, 42, 0)
    assert {n: s["wrong"] for n, s in report["fields"].items() if s["wrong"]} == {}


def test_parser_works_without_the_answer_key(tmp_path, result):
    shutil.copytree(JOB_ORDERS, tmp_path / "job_orders")
    assert parse_directory(tmp_path / "job_orders").orders == result.orders


def test_parser_imports_nothing_from_the_generator_or_the_evaluation():
    for path in (ROOT / "recruit_ai" / "parser").glob("*.py"):
        for node in ast.walk(ast.parse(path.read_text(encoding="utf-8"))):
            if isinstance(node, ast.ImportFrom):
                names = [node.module or "", *(a.name for a in node.names)]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            assert not any("synth" in n or "evaluation" in n for n in names), path.name


def test_records_are_complete_and_statuses_consistent(result):
    for order in result.orders:
        assert tuple(order.fields) == FIELD_NAMES
        for field in order.fields.values():
            assert field.status in (PARSED, NOT_FOUND)
            assert (field.status == PARSED) == (field.value is not None)
            assert (field.status == PARSED) == (field.origin is not None)


def test_queue_puts_vms_first(result):
    vms = [e["vms"] for e in result.queue]
    assert vms == sorted(vms, reverse=True) and any(vms) and not all(vms)
    assert all(o.urgent for o in result.orders if o.vms)
    assert [e["position"] for e in result.queue] == list(range(1, len(result.orders) + 1))
    by_id = {o.order_id: o for o in result.orders}
    for channel in (True, False):
        stated = [by_id[e["order_id"]].value("stated_urgent") for e in result.queue
                  if e["vms"] is channel]
        assert stated == sorted(stated, reverse=True)


def test_multi_role_email_gives_one_order_per_role_with_its_own_budget(result):
    orders = [o for o in result.orders if o.source.file == "email/EM-12.eml"]
    assert [(o.value("client_ref"), o.value("budget_max_lpa")) for o in orders] == [
        ("PIN-1930", 32), ("PIN-8599", 11), ("PIN-1384", 40)]
    remote = orders[2]
    assert remote.value("work_mode") == "remote"
    assert remote.fields["city"].origin == "attachment:JD_PIN-1384.docx"


def test_trace_follows_its_schema_and_drops_noise(result):
    assert [e["seq"] for e in result.trace] == list(range(1, len(result.trace) + 1))
    for event in result.trace:
        assert set(event) == {"v", "seq", "step", "level", "source_file", "order_id",
                              "message", "data"}
        assert event["level"] == "info"
    text = json.dumps(result.trace)
    assert "DISCLAIMER:" not in text and "Do not share the client name" not in text
    documented = (ROOT / "docs" / "parser.md").read_text(encoding="utf-8")
    assert all(f"`{e['step']}`" in documented for e in result.trace)


def test_committed_output_is_current(tmp_path):
    assert main(["--out", str(tmp_path)]) == 0
    for name in ("job_orders.jsonl", "queue.json", "trace.jsonl"):
        assert (tmp_path / name).read_bytes() == (ROOT / "data" / "parsed" / name).read_bytes()


def test_nested_forward_and_noise():
    body = ("note\n---------- Forwarded message ---------\nFrom: a\n\nsecond note\n"
            "---------- Forwarded message ---------\nSubject: Need - X - Y\n\n"
            "1) Tester [Ref AB-1]\n   Positions: 2\n\nRegards,\nSomeone\n\nDISCLAIMER: x\ny\n")
    headers, inner, depth = unwrap(body)
    assert (depth, headers) == (2, {"subject": "Need - X - Y"})
    message, signature, disclaimer = strip_noise(inner)
    assert (signature, disclaimer) == (["Someone"], 2)
    assert split_roles(message) == [
        {"number": "1", "title": "Tester", "ref": "AB-1", "lines": ["Positions: 2"]}]


@pytest.mark.parametrize("text,expected", [
    ("Immediate joiners only", (True, None, None)),
    ("Need to close within 30 days", (False, 30, None)),
    ("Notice period: maximum 45 days", (False, None, 45)),
    ("Notice period: up to 90 days acceptable", (False, None, None)),
    ("Notice period: up to 60 days acceptable", (False, None, 60)),
    ("to be discussed", (None, None, None)),
])
def test_joining_sentences(text, expected):
    assert joining(text) == expected


def test_unknown_values_are_not_guessed():
    assert canonical_skill("K8s") == "Kubernetes"
    assert canonical_skill("COBOL") == "COBOL"
    assert budget_lpa("negotiable") is None
    assert budget_lpa("up to 12.5 LPA") == 12.5
    assert priority("ASAP maybe") is None


def test_sparse_and_broken_sources(tmp_path):
    for folder in ("email", "excel", "vms"):
        (tmp_path / folder).mkdir()
    message = EmailMessage()
    message["Subject"] = "Requirement"
    message.set_content("1) Tester [Ref AB-1]\n   Positions: two\n")
    (tmp_path / "email" / "a.eml").write_bytes(message.as_bytes())
    book = Workbook()
    for row in (["Client", "Acme Test Co"], ["Req ID", "AB-2"], ["Role", "Tester"]):
        book.active.append(row)
    book.save(tmp_path / "excel" / "b.xlsx")
    with open(tmp_path / "vms" / "c.csv", "w", newline="") as handle:
        csv.writer(handle).writerows([["requisition_id", "job_title"], ["AB-3", "Tester"],
                                      ["AB-3", "Tester"]])
    (tmp_path / "vms" / "d.json").write_text("{not json")

    result = parse_directory(tmp_path)
    assert result.failed == ["vms/d.json"]
    assert [o.order_id for o in result.orders] == [
        "email/a.eml#AB-1", "excel/b.xlsx#AB-2", "vms/c.csv#AB-3", "vms/c.csv#AB-3~2"]
    email = result.orders[0]
    for name in ("positions", "budget_max_lpa", "must_have", "immediate_joiner",
                 "effective_notice_limit_days", "stated_urgent", "deadline"):
        assert email.fields[name].status == NOT_FOUND, name
    assert result.orders[1].value("client") == "Acme Test Co"
    assert [e["vms"] for e in result.queue] == [True, True, False, False]
    assert {"warning", "error"} <= {e["level"] for e in result.trace}
    assert main(["--input", str(tmp_path), "--out", str(tmp_path / "out")]) == 1


def test_empty_input_fails(tmp_path):
    assert main(["--input", str(tmp_path), "--out", str(tmp_path / "out")]) == 1

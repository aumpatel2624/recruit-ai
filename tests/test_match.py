import ast
import json
import shutil
from pathlib import Path

import pytest

from recruit_ai.claude_sdk.credentials import CREDENTIAL_ENV, CredentialError
from recruit_ai.evaluation.match_accuracy import evaluate
from recruit_ai.ingest.candidate_database import Store
from recruit_ai.ingest.candidate_profile import Profile
from recruit_ai.ingest.extractors.rule_extractor import RuleExtractor
from recruit_ai.ingest.ingestion_run import ingest
from recruit_ai.ingest.text_embedding import HashingEmbedder
from recruit_ai.match.__main__ import main
from recruit_ai.match.backends.claude_matcher import ClaudeMatcher
from recruit_ai.match.backends.rule_matcher import RuleMatcher
from recruit_ai.match.candidate_pool import Pool
from recruit_ai.match.external_search_strings import problems
from recruit_ai.match.matching_run import run
from recruit_ai.match.order_matching import BLOCKED
from recruit_ai.match.order_queue import load_queue, select
from recruit_ai.match.qualification_rule import (
    CHECKS, MAX_ROUNDS, RETRIEVE, SCORE_THRESHOLD, qualifies, target)
from recruit_ai.match.recruiter_decisions import FORWARDED, STALE, DecisionError, record, status
from recruit_ai.match.run_files import RUN, TRACE, read_results
from recruit_ai.match.shortlist_forwarding import forward
from recruit_ai.match.skill_evidence import USED, find
from recruit_ai.project_paths import PARSED_ORDERS, SYNTHETIC_DATA

ROOT = Path(__file__).resolve().parents[1]
EVENT_KEYS = {"v", "seq", "step", "level", "source_file", "order_id", "message", "data"}
PEOPLE = {
    "asha-velwani": ("Asha Velwani", 90001, "SQL | ETL | Snowflake", 3, "1 month", 12,
                     "Asha built ETL jobs in Snowflake with SQL. Reach me on 00000 90001."),
    "ravi-morodia": ("Ravi Morodia", 90002, "SQL | ETL | Snowflake", 3, "1 month", 40,
                     "Wrote SQL for ETL pipelines on Snowflake."),
    "meena-torvi": ("Meena Torvi", 90003, "SQL | Snowflake", 3, "1 month", 11,
                    "Tuned SQL on Snowflake."),
}


def resume(name, phone, skills, years, notice, pay, work):
    email = name.lower().replace(" ", ".") + "@example.com"
    return f"""{name}
Snowflake Developer

CONTACT
=======
Email: {email}
Phone: +91 00000 {phone}
Location: Bangalore

SUMMARY
=======
Snowflake Developer with {years} years of experience.

SKILLS
======
{skills}

EXPERIENCE
==========
Snowflake Developer, Quillora Systems (Dec 2023 - Present)
- {work}

PERSONAL DETAILS
================
Notice period: {notice}
Current CTC: INR 9 LPA
Expected CTC: {pay} LPA
"""


PRIVATE = ("asha", "velwani", "ravi", "morodia", "00000", "90001", "@example", "bangalore",
           "brightquay", "bri-7594")


@pytest.fixture(scope="module")
def small(tmp_path_factory):
    """Three people with file names that give their names away."""
    root = tmp_path_factory.mktemp("small")
    (root / "in").mkdir()
    for stem, fields in PEOPLE.items():
        (root / "in" / f"{stem}.txt").write_text(resume(*fields), encoding="utf-8")
    ingest([root / "in"], root / "index", RuleExtractor(), HashingEmbedder(), PARSED_ORDERS)
    store = Store(root / "index")
    yield Pool(store, HashingEmbedder())
    store.close()


@pytest.fixture(scope="module")
def order():
    """The first order of the queue: a VMS Snowflake role in Bengaluru."""
    return select(load_queue(PARSED_ORDERS), ["BRI-7594"])


@pytest.fixture(scope="module")
def full(tmp_path_factory):
    """The whole queue against all 600 resumes, rule backend."""
    root = tmp_path_factory.mktemp("full")
    shutil.copytree(SYNTHETIC_DATA / "resumes", root / "resumes")
    ingest([root / "resumes"], root / "index", RuleExtractor(), HashingEmbedder(), PARSED_ORDERS)
    store = Store(root / "index")
    run(load_queue(PARSED_ORDERS), Pool(store, HashingEmbedder()), RuleMatcher(), root / "run")
    store.close()
    return root


def events(out, name=TRACE):
    return [json.loads(x) for x in (out / name).read_text("utf-8").splitlines()]


def test_vms_orders_are_processed_first(full):
    results = read_results(full / "run")
    assert len(results) == 42
    flags = [r["vms"] for r in results]
    assert flags == sorted(flags, reverse=True) and sum(flags) == 10
    started = [e["order_id"] for e in events(full / "run") if e["step"] == "order.start"]
    assert started == [r["order_id"] for r in results]


def test_shortlists_follow_the_rule(full):
    for result in read_results(full / "run"):
        assert 1 <= len(result["rounds"]) <= MAX_ROUNDS
        assert result["thin"] == (result["qualified"] < result["target"])
        assert (result["external"] is not None) == result["thin"]
        assert result["status"] == "awaiting_recruiter"
        assert len({e["person_id"] for e in result["shortlist"]}) == len(result["shortlist"])
        for entry in result["shortlist"]:
            assert set(entry["evidence"]) == set(result["brief"]["must_have"])
            assert entry["reasons"]
            if entry["qualifies"]:
                assert entry["score"] >= SCORE_THRESHOLD
                assert "fail" not in entry["checks"].values()
        for earlier in result["rounds"][:-1]:
            assert earlier["retry_reason"] and earlier["qualified"] < result["target"]
        assert result["rounds"][-1]["retry_reason"] is None
        assert all(r["retrieved"] <= RETRIEVE for r in result["rounds"])


def test_accuracy_on_the_synthetic_set(full):
    report = evaluate(SYNTHETIC_DATA, full / "run")
    assert report["qualified_fit"] >= 0.97 * report["qualified"]
    assert report["strong_scored"] >= 0.9 * report["strong_people"]


def test_trace_replays_the_loop_and_holds_no_contact_details(full):
    trace = events(full / "run")
    assert [e["seq"] for e in trace] == list(range(1, len(trace) + 1))
    assert all(set(e) == EVENT_KEYS and e["v"] == 1 for e in trace)
    assert {"run.start", "order.start", "plan.write", "retrieve.query", "retrieve.done",
            "evidence.gate", "score.candidate", "score.done", "quality.judge", "loop.retry",
            "loop.stop", "external.queries", "shortlist.final", "order.end",
            "run.end"} <= {e["step"] for e in trace}
    for name in (TRACE, "results.jsonl"):
        assert "@example" not in (full / "run" / name).read_text("utf-8")
    summary = json.loads((full / "run" / RUN).read_text("utf-8"))
    assert summary["llm"]["calls"] == 0 and summary["orders"] == 42


def test_pipeline_never_reads_the_answer_key():
    package = ROOT / "recruit_ai"
    shared = ("claude_sdk", "tracing", "vocabulary")
    paths = [p for folder in ("match", *shared) for p in (package / folder).rglob("*.py")]
    paths += [package / name for name in ("call_timing.py", "typed_field.py", "project_paths.py")]
    for path in paths:
        source = path.read_text(encoding="utf-8")
        for word in ("profiles.jsonl", "ground_truth", "job_profiles"):
            assert word not in source, path
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, (ast.Import, ast.ImportFrom)):
                names = [getattr(node, "module", None) or "", *(a.name for a in node.names)]
                assert not any(p in ("synth", "evaluation")
                               for n in names for p in n.split(".")), path


def test_only_candidates_with_every_must_have_are_scored(small, order, tmp_path):
    [result], _ = run(order, small, RuleMatcher(), tmp_path)
    assert {e["candidate_id"] for e in result["shortlist"]} == {"asha-velwani", "ravi-morodia"}
    gate = next(e for e in events(tmp_path) if e["step"] == "evidence.gate")
    assert {"candidate_id": "meena-torvi", "missing": ["ETL"]} in gate["data"]["excluded"]
    first, second = result["shortlist"]
    assert first["candidate_id"] == "asha-velwani" and first["qualifies"]
    assert first["evidence"]["ETL"]["how"] == USED
    assert not second["qualifies"] and second["checks"]["budget"] == "fail"
    assert any("budget" in gap for gap in second["gaps"])
    # too few people: the loop retries, then hands the recruiter searches to run
    assert result["thin"] and len(result["rounds"]) == MAX_ROUNDS
    boolean = result["external"]["linkedin"]["boolean"]
    assert not problems(boolean, result["brief"])
    assert "Brightquay" not in json.dumps(result["external"])


def test_job_titles_are_not_evidence():
    profile = Profile()
    profile.set("headline", "Snowflake Developer", "test")
    chunks = ["summary", "## experience\nSnowflake Developer, Quillora Systems\n- Wrote SQL."]
    assert list(find(profile, chunks, ["Snowflake", "SQL"])) == ["SQL"]


def test_order_without_must_haves_is_not_scored(small, order, tmp_path):
    record = json.loads(json.dumps(order[0]))
    record["fields"]["must_have"]["value"] = None
    [result], _ = run([record], small, RuleMatcher(), tmp_path)
    assert result["status"] == BLOCKED and result["shortlist"] == []


def test_quality_rule():
    brief = {"positions": 1}
    assert target(brief) == 5 and target({"positions": 9}) == 10
    checks = dict.fromkeys(CHECKS, "pass")
    assert qualifies(70, checks) and not qualifies(69, checks)
    assert qualifies(90, checks | {"notice": "near", "budget": "unknown"})
    assert not qualifies(90, checks | {"notice": "near", "budget": "unknown",
                                       "location": "near"})
    assert not qualifies(99, checks | {"budget": "fail"})
    assert not qualifies(99, checks, ["SQL"])


def test_nothing_moves_forward_without_a_decision(small, order, tmp_path, capsys):
    [result], _ = run(order, small, RuleMatcher(), tmp_path)
    where = ["--order", "BRI-7594", "--out", str(tmp_path)]
    assert main(["forward", *where]) == 1 and "REFUSED" in capsys.readouterr().out
    assert not (tmp_path / FORWARDED).exists()
    with pytest.raises(DecisionError):
        record(tmp_path, "BRI-7594", "ravi-morodia", "reject", "R1")  # no reason
    with pytest.raises(DecisionError):
        record(tmp_path, "BRI-7594", "meena-torvi", "accept", "R1")  # not listed
    assert main(["decide", *where, "--candidate", "ravi-morodia", "--reject", "--by", "R1",
                 "--note", "over budget"]) == 0
    assert main(["forward", *where]) == 1
    assert main(["decide", *where, "--candidate", "asha-velwani", "--accept", "--by", "R1"]) == 0
    _, accepted = forward(tmp_path, "BRI-7594")
    assert [e["candidate_id"] for e in accepted] == ["asha-velwani"]
    capsys.readouterr()
    assert main(["show", *where]) == 0
    assert "[accept by R1]" in capsys.readouterr().out
    # a later decision replaces an earlier one
    record(tmp_path, "BRI-7594", "asha-velwani", "reject", "R2", "position closed")
    with pytest.raises(DecisionError):
        forward(tmp_path, "BRI-7594")
    # and a decision on an entry that has since changed does not count
    record(tmp_path, "BRI-7594", "asha-velwani", "accept", "R1")
    changed = json.loads(json.dumps(order[0]))
    changed["fields"]["budget_max_lpa"]["value"] += 1
    [again], _ = run([changed], small, RuleMatcher(), tmp_path)
    assert status(tmp_path, again)["asha-velwani"][0] == STALE
    with pytest.raises(DecisionError):
        forward(tmp_path, "BRI-7594")


class Model:
    """Stands in for the SDK request."""

    def __init__(self, unsupported=()):
        self.requests, self.unsupported = [], list(unsupported)

    def __call__(self, prompt, model, system, schema, effort):
        self.requests.append((prompt, model, system))
        payload = json.loads(prompt)
        if "queries" in schema["properties"]:
            data = {"queries": [f"snowflake etl {len(payload['earlier_rounds'])}"],
                    "filters": {"skills": ["sql", "Cooking"], "min_experience": None,
                                "max_experience": -4, "cities": [], "relocation": False,
                                "max_notice_days": None, "max_expected_lpa": None,
                                "include_unknown": False},
                    "rationale": "test"}
        elif "assessments" in schema["properties"]:
            data = {"assessments": [
                {"id": c["id"], "score": 88, "reasons": ["fits"], "gaps": [],
                 "unsupported": self.unsupported} for c in payload["candidates"]]}
        else:
            data = {"linkedin_boolean": '("Snowflake") AND "SQL" AND "ETL"',
                    "naukri_keywords": "Snowflake only", "rationale": "test"}
        usage = {"input_tokens": 100, "cache_read_input_tokens": 20, "output_tokens": 30}
        return data, usage, 0.01


def test_claude_backend_prompts_cache_and_checks(small, order, tmp_path):
    model = Model()
    matcher = ClaudeMatcher(cache_dir=tmp_path / "cache", ask=model)
    [result], summary = run(order, small, matcher, tmp_path / "run")
    assert {m for _, m, _ in model.requests} == {"claude-opus-5-5"}
    sent = " ".join(p + s for p, _, s in model.requests).casefold()
    assert not [word for word in PRIVATE if word in sent]
    for prompt, _, _ in model.requests:
        # the job's city is part of the role; where a candidate lives is not sent
        assert "bengaluru" not in json.dumps(json.loads(prompt).get("candidates", [])).casefold()
    plan = result["rounds"][0]
    assert plan["filters"] == {"skills": ["SQL"]}  # unknown skill and bad number dropped
    entries = {e["candidate_id"]: e for e in result["shortlist"]}
    assert entries["asha-velwani"]["qualifies"]
    assert not entries["ravi-morodia"]["qualifies"]  # a high score cannot undo a failed check
    # the Naukri string misses two must-haves, so the rule strings are used instead
    assert result["external"]["written_by"] == "rules"
    stats = summary["llm"]
    assert stats["fallbacks"] == 1 and stats["calls"] == len(model.requests)
    assert stats["input_tokens"] == 120 * stats["calls"]
    assert stats["cost_usd"] == pytest.approx(0.01 * stats["calls"])
    calls = [e["data"] for e in events(tmp_path / "run") if e["step"] == "llm.call"]
    assert len(calls) == stats["calls"] and all(not c["cached"] for c in calls)

    # the same content is answered from the cache; the unusable answer was not kept
    replay = Model()
    matcher = ClaudeMatcher(cache_dir=tmp_path / "cache", ask=replay)
    [again], summary = run(order, small, matcher, tmp_path / "run2")
    assert len(replay.requests) == 1 and summary["llm"]["cache_hits"] == stats["calls"] - 1
    assert again["shortlist"] == result["shortlist"]


def test_claude_can_veto_evidence(small, order, tmp_path):
    matcher = ClaudeMatcher(cache_dir=tmp_path / "cache", ask=Model(unsupported=["etl"]))
    [result], _ = run(order, small, matcher, tmp_path / "run")
    assert result["qualified"] == 0
    assert all(e["unsupported"] == ["ETL"] for e in result["shortlist"])


def test_claude_failure_falls_back_without_logging_the_credential(
        small, order, tmp_path, monkeypatch):
    secret = "not-a-real-credential-123"
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    calls = []

    def ask(*args):
        calls.append(args)
        raise RuntimeError(f"rejected {secret}")

    matcher = ClaudeMatcher(cache_dir=tmp_path / "cache", ask=ask)
    [result], summary = run(order, small, matcher, tmp_path / "run")
    assert len(calls) == 3  # stops after three failures in a row
    assert result["shortlist"] and {e["scored_by"] for e in result["shortlist"]} == {"rules"}
    assert summary["llm"]["fallbacks"] > 3
    for path in (tmp_path / "run").iterdir():
        assert secret.encode() not in path.read_bytes()


def test_claude_backend_needs_a_credential(monkeypatch, capsys, small, tmp_path):
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(CredentialError):
        ClaudeMatcher()
    index = small.store.db.execute("PRAGMA database_list").fetchone()[2]
    with pytest.raises(SystemExit):
        main(["run", "--backend", "claude", "--index", str(Path(index).parent),
              "--out", str(tmp_path / "run")])
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert not (tmp_path / "run").exists()

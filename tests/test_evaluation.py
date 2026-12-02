import json
import shutil
from pathlib import Path

import pytest

from recruit_ai.claude_sdk.credentials import CREDENTIAL_ENV, CredentialError
from recruit_ai.evaluation.__main__ import main
from recruit_ai.evaluation.claude_extraction_trial import MAX_RESUMES
from recruit_ai.evaluation.claude_matching_trial import (
    INCOMPLETE, MAX_ORDERS, MEASURED, claude_report)
from recruit_ai.evaluation.full_evaluation import HELDOUT, evaluate
from recruit_ai.evaluation.query_retrieval import score_query
from recruit_ai.evaluation.ranking_metrics import first_rank, paired_difference, percentile
from recruit_ai.evaluation.ranking_scores import aggregate, score_ranking
from recruit_ai.evaluation.report.readme_summary import END, START, insert
from recruit_ai.evaluation.report.report_document import render
from recruit_ai.evaluation.report.report_files import (
    README, REPORT_JSON, REPORT_MARKDOWN, saved_claude_section, write_report)
from recruit_ai.evaluation.true_fit_labels import OrderLabels, derived_labels
from recruit_ai.ingest.candidate_database import Store
from recruit_ai.ingest.extractors.rule_extractor import RuleExtractor
from recruit_ai.ingest.ingestion_run import ingest
from recruit_ai.ingest.text_embedding import HashingEmbedder
from recruit_ai.match.backends.claude_matching_prompts import PLAN_SYSTEM, SCORE_SYSTEM
from recruit_ai.match.candidate_pool import Pool
from recruit_ai.match.external_search_strings import build
from recruit_ai.match.order_queue import load_queue
from recruit_ai.parser.directory_parsing import parse_directory
from recruit_ai.parser.parsed_output_files import write_outputs
from recruit_ai.project_paths import SYNTHETIC_DATA
from recruit_ai.synth.hiring_terms import notice_limit
from recruit_ai.synth.jsonl_files import read_jsonl
from recruit_ai.synth.role_vocabulary import ROLES
from recruit_ai.synth.safety import scan
from recruit_ai.synth.skill_vocabulary import SKILLS

MODES = {"hybrid", "keyword", "semantic"}


def fake_ask(prompt, model, system, schema, effort):
    """Stands in for the model: answers each of the three requests in the shape asked for."""
    payload = json.loads(prompt)
    if system == PLAN_SYSTEM:
        data = {"queries": [payload["role"]["title"]], "rationale": "title only", "filters": {
            "skills": [], "min_experience": None, "max_experience": None, "cities": [],
            "relocation": False, "max_notice_days": None, "max_expected_lpa": None,
            "include_unknown": False}}
    elif system == SCORE_SYSTEM:
        data = {"assessments": [{"id": c["id"], "score": 80, "reasons": [], "gaps": [],
                                 "unsupported": []} for c in payload["candidates"]]}
    else:
        built = build(payload["role"])
        data = {"linkedin_boolean": built["linkedin"]["boolean"],
                "naukri_keywords": built["naukri"]["keywords"], "rationale": ""}
    return data, {"input_tokens": 100, "output_tokens": 10}, 0.01


def fake_extract(prompt, model):
    """Stands in for extraction: an answer that states nothing but one skill."""
    data = {"headline": None, "skills": ["SQL"], "stated_experience_years": None,
            "notice_period_days": None, "current_ctc_lpa": None, "expected_ctc_lpa": None,
            "history": [], "education": None, "certifications": []}
    return data, {"input_tokens": 50, "output_tokens": 5, "cost_usd": 0.001}


@pytest.fixture(scope="module")
def traces(tmp_path_factory):
    return tmp_path_factory.mktemp("claude_traces")


@pytest.fixture(scope="module")
def report(traces):
    """The whole evaluation once, with word-hashing embeddings and stand-in models."""
    return evaluate(embedder="hashing", claude=True, ask=fake_ask, extract_ask=fake_extract,
                    traces=traces)


# metrics

def test_rank_percentile_and_paired_difference():
    assert first_rank(["a", "b", "c"], {"c", "b"}) == 2
    assert first_rank(["a"], {"z"}) is None
    assert percentile([5, 1, 4, 2, 3], 0.5) == 3
    assert percentile([5, 1, 4, 2, 3], 0.95) == 5
    gap = paired_difference([1.0, 0.5, 1.0], [0.0, 0.5, 0.5])
    assert gap["difference"] == pytest.approx(0.5)
    assert (gap["better"], gap["worse"]) == (2, 0)
    assert gap["low"] <= gap["difference"] <= gap["high"]


def test_ranking_scores_count_people_for_recall_and_rows_for_precision():
    labels = OrderLabels({"a": "poor", "b": "strong", "c": "strong", "d": "partial",
                          "e": "strong"},
                         {"a": "P1", "b": "P2", "c": "P2", "d": "P3", "e": "P4"})
    scored = score_ranking(["a", "d", "b"], labels)
    assert (scored["strong_people"], scored["strong_found"]) == (2, 1)
    assert scored["recall_at_20"] == 0.5
    assert (scored["first_strong_rank"], scored["first_fit_rank"]) == (3, 2)
    assert (scored["shortlist_rows"], scored["shortlist_strong"], scored["shortlist_fit"]) == (3, 1, 2)


def test_an_order_without_a_shortlist_counts_against_recall_not_precision():
    labels = OrderLabels({"a": "strong"}, {"a": "P1"})
    nobody = OrderLabels({"a": "poor"}, {"a": "P1"})
    total = aggregate([score_ranking(["a"], labels), score_ranking([], labels),
                       score_ranking(["a"], nobody)])
    assert total["orders_with_a_strong_person"] == 2
    assert total["recall_at_20_mean"] == 0.5
    assert total["first_strong_missing"] == 1
    assert total["first_strong_mrr"] == 0.5
    assert total["precision_strong"] == 0.5
    assert total["orders_without_a_shortlist"] == 1
    assert total["shortlist_strong_possible"] == 2


def test_a_query_score():
    profiles = {c: {"person_id": c, "role_family": f} for c, f in
                (("a", "devops"), ("b", "qa_lead"), ("c", "devops"))}
    scored = score_query(["b", "a"], {"role_family": "devops"}, {"a", "c"}, profiles)
    assert scored["precision_at_10"] == 0.1
    assert scored["family_precision_at_10"] == 0.1
    assert scored["recall_at_20"] == scored["capped_recall_at_20"] == 0.5
    assert scored["first_relevant_rank"] == 2


def test_a_bound_the_order_does_not_state_excludes_nobody():
    job = {"job_id": "J", "must_have": ["SQL"], "min_experience_years": None,
           "max_experience_years": None, "budget_max_lpa": None, "city": "Pune",
           "work_mode": "remote", "immediate_joiner": False, "close_within_days": None,
           "max_notice_days": None}
    person = {"candidate_id": "C", "person_id": "P", "skills": ["SQL"],
              "total_experience_years": 30, "expected_ctc_lpa": 500, "notice_period_days": 0,
              "current_city": "Kochi", "preferred_cities": [], "open_to_relocate": False}
    assert derived_labels([job], [person])["J"].strong == {"P"}


# the held-out set

def test_heldout_truth_is_consistent():
    jobs = read_jsonl(HELDOUT / "job_profiles.jsonl")
    assert len({j["client_ref"] for j in jobs}) == len(jobs)
    assert {j["style"] for j in jobs} == {"reworded", "prose", "other_layout"}
    for job in jobs:
        assert (HELDOUT / job["source_file"]).is_file()
        assert set(job["must_have"] + job["good_to_have"]) <= set(SKILLS)
        assert job["role_family"] in ROLES
        assert job["effective_notice_limit_days"] == notice_limit(job)
    sources = {p.relative_to(HELDOUT).as_posix() for p in (HELDOUT / "job_orders").rglob("*")
               if p.is_file()}
    assert sources == {j["source_file"] for j in jobs}


def test_heldout_queries_ask_for_someone_who_exists():
    profiles = read_jsonl(SYNTHETIC_DATA / "profiles.jsonl")
    queries = read_jsonl(HELDOUT / "search_queries.jsonl")
    assert len({q["query_id"] for q in queries}) == len(queries)
    assert {q["kind"] for q in queries} == {"paraphrase", "vague"}
    for query in queries:
        wanted = set(query["relevant_skills"])
        assert wanted <= set(SKILLS)
        assert any(wanted <= set(p["skills"]) for p in profiles)


def test_heldout_files_pass_the_safety_check():
    count, problems = scan(HELDOUT)
    assert count and not problems


# the whole run

def test_every_section_is_measured(report):
    assert report["embedder"] == "hashing"
    jobs = report["data"]["synthetic_orders"]
    synthetic = report["matching"]["synthetic"]
    assert synthetic["summary"]["orders"] == jobs == len(synthetic["orders"])
    assert synthetic["summary"]["shortlist_rows"] == synthetic["funnel"]["shown"]
    assert synthetic["summary"]["shortlist_strong"] == synthetic["funnel"]["shown_strong"]
    assert set(synthetic["search_baselines"]) == MODES
    assert set(report["queries"]["summary"]) == {"all", "paraphrase", "vague"}
    assert report["parsing"]["synthetic"]["found"] == jobs
    assert report["ingestion"]["records"] == report["data"]["resumes"]
    assert report["timings"]["resumes_failed"] == 0
    assert all(o["seconds"] is not None for o in synthetic["orders"])


def test_unparsed_heldout_orders_count_as_failures(report):
    parsing = report["parsing"]["heldout"]
    end = report["matching"]["heldout_end_to_end"]
    true = report["matching"]["heldout_true_requirements"]
    assert end["summary"]["orders"] == true["summary"]["orders"] == parsing["orders"]
    assert end["loop"]["not_parsed"] == len(parsing["missed"])
    assert true["loop"]["not_parsed"] == 0
    for row in end["orders"]:
        assert (row["status"] == "not_parsed") == (row["client_ref"] in parsing["missed"])
        if row["status"] == "not_parsed":
            assert row["shortlist_rows"] == row["strong_found"] == 0
    assert sum(s["orders"] for s in parsing["styles"].values()) == parsing["orders"]
    assert (sum(s["stated_correct"] for s in parsing["styles"].values())
            == parsing["overall"]["stated_correct"])


def test_the_offline_backend_is_reported_as_free_and_labelled(report):
    usage = report["usage"]
    assert (usage["calls"], usage["input_tokens"], usage["output_tokens"],
            usage["cost_usd"]) == (0, 0, 0, 0.0)
    assert "offline rule backend" in usage["note"]


def test_claude_section_covers_three_orders_at_most(report):
    found = report["claude"]
    assert found["status"] == MEASURED
    assert len(found["orders"]) == MAX_ORDERS == 3
    assert found["usage"]["calls"] == sum(o["usage"]["calls"] for o in found["orders"]) > 0
    assert found["usage"]["input_tokens"] == 100 * found["usage"]["calls"]
    assert found["usage"]["cost_usd"] == pytest.approx(0.01 * found["usage"]["calls"])
    assert "## Claude backend: measured" in render(report)


def test_claude_extraction_is_compared_with_the_rules_on_the_same_resumes(report):
    found = report["claude"]["extraction"]
    assert found["status"] == MEASURED
    assert found["resumes"] == found["answered_by_model"] == MAX_RESUMES == 20
    assert found["usage"]["calls"] == found["call_seconds"]["n"] == MAX_RESUMES
    assert found["usage"]["cost_usd"] == pytest.approx(0.001 * MAX_RESUMES)
    skills = found["fields"]["skills"]
    assert skills["claude"]["correct"] < skills["rules"]["correct"]
    assert any(d["field"] == "skills" and not d["claude_right"] for d in found["disagreements"])


def test_claude_matching_is_compared_order_by_order_and_traced(report, traces):
    found = report["claude"]
    assert len(found["comparison"]) == MAX_ORDERS
    for order in found["comparison"]:
        assert order["claude"]["scored"] >= order["scored_by_both"] >= len(order["verdicts_differ"])
        assert order["top10_shared"] + len(order["top10_only_claude"]) == len(
            next(o for o in found["orders"] if o["client_ref"] == order["client_ref"])["shortlist"])
    for run in ("matching_claude", "matching_rules_same_orders", "extraction_claude",
                "extraction_rules_same_resumes"):
        assert (traces / run / "trace.jsonl").is_file()
    count, problems = scan(traces)
    assert count and not problems


def test_only_a_live_run_is_carried_into_an_offline_rerun(report, tmp_path):
    write_report(report, tmp_path / "live.json", tmp_path / "live.md")
    assert saved_claude_section(tmp_path / "live.json")["status"] == MEASURED
    offline = dict(report, claude={"status": "unverified", "command": "x", "reason": "y"})
    write_report(offline, tmp_path / "off.json", tmp_path / "off.md")
    assert saved_claude_section(tmp_path / "off.json") is None


def test_a_failing_model_is_not_reported_as_measured(tmp_path):
    jobs = read_jsonl(SYNTHETIC_DATA / "job_profiles.jsonl")
    write_outputs(parse_directory(SYNTHETIC_DATA / "job_orders"), tmp_path / "parsed")
    records = load_queue(tmp_path / "parsed" / "job_orders.jsonl")
    resumes = tmp_path / "resumes"
    resumes.mkdir()
    for path in sorted((SYNTHETIC_DATA / "resumes").iterdir())[:30]:
        shutil.copy(path, resumes / path.name)
    ingest([resumes], tmp_path / "index", RuleExtractor(), HashingEmbedder())
    profiles = read_jsonl(SYNTHETIC_DATA / "profiles.jsonl")

    def broken(*args):
        raise RuntimeError("no model here")

    store = Store(tmp_path / "index")
    try:
        found = claude_report(jobs, derived_labels(jobs, profiles), records,
                              Pool(store, HashingEmbedder()), tmp_path, broken)
    finally:
        store.close()
    assert found["status"] == INCOMPLETE
    assert found["usage"]["fallbacks"] > 0


def test_claude_without_a_credential_stops_before_any_work(monkeypatch, capsys):
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(CredentialError):
        evaluate(claude=True, progress=pytest.fail)
    with pytest.raises(SystemExit):
        main(["--claude"])
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err


def test_another_embedder_may_not_replace_the_committed_report(capsys):
    with pytest.raises(SystemExit):
        main(["--embedder", "hashing"])
    assert "--out" in capsys.readouterr().err


# the written report

def test_report_files(report, tmp_path):
    readme = tmp_path / "README.md"
    readme.write_text(f"before\n{START}\nSTALE-SUMMARY\n{END}\n"
                      "after\n", encoding="utf-8")
    write_report(report, tmp_path / "report.json", tmp_path / "evaluation.md", readme)
    stored = json.loads((tmp_path / "report.json").read_text(encoding="utf-8"))
    assert (tmp_path / "evaluation.md").read_text(encoding="utf-8") == render(stored)
    text = readme.read_text(encoding="utf-8")
    assert text.startswith("before\n") and text.endswith("\nafter\n") and "STALE-SUMMARY" not in text
    count, problems = scan(tmp_path)
    assert count == 3 and not problems


def test_a_readme_without_markers_is_refused(report):
    with pytest.raises(ValueError):
        insert("no markers", report)


def test_committed_markdown_and_readme_match_the_committed_json():
    stored = json.loads(REPORT_JSON.read_text(encoding="utf-8"))
    assert stored["embedder"] == "fastembed"
    assert REPORT_MARKDOWN.read_text(encoding="utf-8") == render(stored)
    readme = README.read_text(encoding="utf-8")
    assert insert(readme, stored) == readme


def test_pipeline_code_does_not_import_the_evaluation():
    root = Path(__file__).resolve().parents[1] / "recruit_ai"
    for package in ("parser", "ingest", "search", "match"):
        for path in (root / package).rglob("*.py"):
            assert "evaluation" not in path.read_text(encoding="utf-8"), path

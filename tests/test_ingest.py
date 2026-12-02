import ast
import json
import shutil
from pathlib import Path

import pytest
from docx import Document as Docx

from recruit_ai.claude_sdk.credentials import CREDENTIAL_ENV, CredentialError
from recruit_ai.evaluation.ingest_accuracy import evaluate
from recruit_ai.ingest.__main__ import main as ingest_main
from recruit_ai.ingest.candidate_database import Store
from recruit_ai.ingest.candidate_profile import Profile
from recruit_ai.ingest.candidate_ranking import VERDICT_ORDER, assess, sort_key
from recruit_ai.ingest.contact_redaction import redact
from recruit_ai.ingest.duplicate_detection import Keys, compare, names_match
from recruit_ai.ingest.experience_years import AS_OF
from recruit_ai.ingest.extractors.claude_extractor import ClaudeExtractor
from recruit_ai.ingest.extractors.extractor_interface import Document
from recruit_ai.ingest.extractors.rule_extractor import RuleExtractor
from recruit_ai.ingest.ingestion_run import ingest
from recruit_ai.ingest.resume_ingestor import Ingestor
from recruit_ai.ingest.resume_sections import heading_key
from recruit_ai.ingest.resume_text import NoText, extract_text
from recruit_ai.ingest.skill_detection import listed, mentioned
from recruit_ai.ingest.text_embedding import HashingEmbedder
from recruit_ai.project_paths import PARSED_ORDERS, SYNTHETIC_DATA
from recruit_ai.search.__main__ import main as search_main
from recruit_ai.search.hybrid_search import search
from recruit_ai.search.order_shortlist import shortlist
from recruit_ai.search.search_filters import Filters
from recruit_ai.synth.jsonl_files import read_jsonl

ROOT = Path(__file__).resolve().parents[1]
RESUMES = SYNTHETIC_DATA / "resumes"
EVENT_KEYS = {"v", "seq", "step", "level", "source_file", "order_id", "message", "data"}

RESUME = """Asha Velwani
Data Engineer

CONTACT
=======
Email: asha.velwani@example.com
Phone: +91 00000 90001
Location: Baroda
Preferred locations: Pune, Hyd
Open to relocation

SUMMARY
=======
Data Engineer with 5 years of experience. Main strengths: SQL and ETL.

SKILLS
======
SQL | Data Pipelines | PySpark | Apache Airflow

EXPERIENCE
==========
Data Engineer, Quillora Systems (Jan 2022 - Present)
- Asha owned the SQL workstream. Reach me on 00000 90001.
Associate Data Engineer, Nexvanta Labs (12/2019 - 12/2021)
- Led a migration effort covering ETL.

PERSONAL DETAILS
================
Address: Flat 4, Example Road
Near Example Park 390001
Notice period: 1 month
Current CTC: INR 14 LPA
Expected CTC: 18.5 Lacs per annum
"""
PRIVATE = ("asha", "velwani", "00000", "90001", "example", "390001", "flat 4", "baroda")


@pytest.fixture(scope="module")
def dataset(tmp_path_factory):
    """Resumes and job orders only: the pipeline has no answer key to read."""
    out = tmp_path_factory.mktemp("data")
    shutil.copytree(RESUMES, out / "resumes")
    return out


@pytest.fixture(scope="module")
def index(dataset, tmp_path_factory):
    out = tmp_path_factory.mktemp("index")
    counts, people = ingest(
        [dataset / "resumes"], out, RuleExtractor(), HashingEmbedder(), PARSED_ORDERS)
    assert counts["added"] == 600 and counts["failed"] == 0
    return out


@pytest.fixture(scope="module")
def store(index):
    store = Store(index)
    yield store
    store.close()


@pytest.fixture(scope="module")
def report(index):
    return evaluate(SYNTHETIC_DATA, PARSED_ORDERS, index)


def write(directory, name, text=RESUME):
    path = directory / name
    path.write_text(text, encoding="utf-8")
    return path


def events(index):
    return [json.loads(x) for x in (index / "trace.jsonl").read_text("utf-8").splitlines()]


def test_extraction_on_the_synthetic_set(report):
    for name, score in report["extraction"].items():
        assert score["correct"] >= 0.98 * score["total"], name
        assert score["invented"] == 0, name


def test_duplicates_and_ranking_on_the_synthetic_set(report):
    stored = report["duplicates"]["stored"]
    assert stored["actual"] == 30
    assert stored["precision"] >= 0.95 and stored["recall"] >= 0.9
    assert report["ranking"]["orders"] == 42
    assert report["ranking"]["agreement"] >= 0.99
    assert report["retrieval"]["hybrid"] > 5 * report["retrieval"]["chance"]


def test_pipeline_never_reads_the_answer_key():
    """No import of the generator or the evaluation, and no mention of the files."""
    folders = (ROOT / "recruit_ai" / "ingest", ROOT / "recruit_ai" / "search")
    for path in (p for folder in folders for p in folder.rglob("*.py")):
        source = path.read_text(encoding="utf-8")
        for word in ("profiles.jsonl", "ground_truth", "job_profiles"):
            assert word not in source, path
        for node in ast.walk(ast.parse(source)):
            if isinstance(node, ast.ImportFrom):
                names = [node.module or "", *(a.name for a in node.names)]
            elif isinstance(node, ast.Import):
                names = [a.name for a in node.names]
            else:
                continue
            assert not any(part in ("synth", "evaluation")
                           for n in names for part in n.split(".")), path


def test_no_contact_details_in_searchable_text(store):
    bodies = dict(store.db.execute("SELECT candidate_id, body FROM keywords").fetchall())
    for truth in read_jsonl(SYNTHETIC_DATA / "profiles.jsonl"):
        body = bodies[truth["candidate_id"]].casefold()
        assert truth["email"].casefold() not in body
        assert truth["phone"][-5:] not in body
        assert truth["name"].split()[-1].casefold() not in body


def test_trace_follows_the_schema_and_has_no_contact_details(index):
    trace = events(index)
    assert [e["seq"] for e in trace] == list(range(1, len(trace) + 1))
    assert all(set(e) == EVENT_KEYS and e["v"] == 1 for e in trace)
    steps = {e["step"] for e in trace}
    assert {"run.start", "source.open", "text.extract", "extract.profile", "pii.redact",
            "dedup.new", "dedup.match", "index.embed", "rank.match", "rank.done",
            "index.save", "run.end"} <= steps
    assert "@example" not in (index / "trace.jsonl").read_text("utf-8")


def test_sidebar_docx_reads_the_table(tmp_path):
    document = Docx()
    document.add_paragraph("Asha Velwani")
    left, right = document.add_table(rows=1, cols=2).rows[0].cells
    left.add_paragraph("SKILLS")
    left.add_paragraph("SQL")
    right.add_paragraph("EXPERIENCE")
    right.add_paragraph("Used SQL daily.", style="List Bullet")
    document.save(tmp_path / "a.docx")
    assert extract_text(tmp_path / "a.docx").splitlines() == [
        "Asha Velwani", "SKILLS", "SQL", "EXPERIENCE", "- Used SQL daily."]


def test_empty_and_unsupported_files(tmp_path):
    with pytest.raises(NoText):
        extract_text(write(tmp_path, "empty.txt", " \n"))
    with pytest.raises(ValueError):
        extract_text(write(tmp_path, "a.rtf"))


def test_headings_and_wrapped_skills():
    assert heading_key("S K I L L S") == heading_key("[Key Skills]") == "skills"
    assert heading_key("P E R S O N A L   D E T A I L S") == "details"
    assert heading_key("experience") is None
    names, _ = listed(["SFDC", "Sales Cloud", "Continuous Integration and", "Delivery, Golang"])
    assert names == ["Salesforce", "Sales Cloud", "CI/CD", "Golang"]
    assert mentioned("ML Operations and a rag doll") == ["MLOps"]


def test_rule_extraction_of_one_resume():
    profile = RuleExtractor(as_of=AS_OF).extract(Document.of("a.txt", RESUME))
    assert profile.value("name") == "Asha Velwani"
    assert profile.value("current_city") == "Vadodara"
    assert profile.value("preferred_cities") == ["Pune", "Hyderabad"]
    assert profile.value("open_to_relocate") is True
    assert profile.value("skills") == ["SQL", "ETL", "Spark", "Airflow"]
    assert profile.value("notice_period_days") == 30
    assert profile.value("expected_ctc_lpa") == 18.5
    # the stated 5 years disagrees with seven years of dated jobs
    assert profile.value("stated_experience_years") == 5
    assert profile.value("experience_years") == 7.0
    assert profile.warnings


def test_redaction_removes_contact_and_address():
    document = Document.of("a.txt", RESUME)
    text = redact(document.sections, "Asha Velwani").casefold()
    assert not [word for word in PRIVATE if word in text]
    assert "quillora systems" in text and "notice period" in text
    # fail closed
    assert redact(document.sections, None) is None
    assert redact(Document.of("b.txt", "Asha Velwani\nno headings").sections,
                  "Asha Velwani") is None


ANSWER = {"headline": "Data Engineer", "skills": ["PySpark", "SQL"], "stated_experience_years": 7,
          "notice_period_days": 30, "current_ctc_lpa": 14, "expected_ctc_lpa": -1,
          "history": [{"title": "Data Engineer", "company": "Quillora Systems",
                       "start": "2022-01", "end": None}], "education": None, "certifications": []}


def test_claude_backend_sends_no_contact_details_and_caches(tmp_path):
    prompts = []

    def ask(prompt, model):
        prompts.append((prompt, model))
        return ANSWER, {"input_tokens": 100, "cache_read_input_tokens": 20, "output_tokens": 30}

    extractor = ClaudeExtractor(cache_dir=tmp_path, ask=ask, as_of=AS_OF)
    document = Document.of("a.txt", RESUME)
    first, second = extractor.extract(document), extractor.extract(document)
    assert len(prompts) == 1 and prompts[0][1] == "claude-sonnet-5-5"
    assert not [word for word in PRIVATE if word in prompts[0][0].casefold()]
    assert first.to_dict() == second.to_dict()
    assert first.value("skills") == ["Spark", "SQL"]
    assert first.value("name") == "Asha Velwani" and first.value("current_city") == "Vadodara"
    assert first.value("expected_ctc_lpa") is None  # impossible value rejected
    assert extractor.stats["calls"] == 1 and extractor.stats["cache_hits"] == 1
    assert (extractor.stats["input_tokens"], extractor.stats["output_tokens"]) == (120, 30)


def test_claude_backend_needs_a_credential_in_the_environment(monkeypatch, capsys, tmp_path):
    for name in CREDENTIAL_ENV:
        monkeypatch.delenv(name, raising=False)
    with pytest.raises(CredentialError):
        ClaudeExtractor()
    with pytest.raises(SystemExit):
        ingest_main([str(RESUMES), "--extractor", "claude", "--index", str(tmp_path / "i")])
    assert "ANTHROPIC_API_KEY" in capsys.readouterr().err
    assert not (tmp_path / "i").exists()


def test_claude_failure_falls_back_without_logging_the_credential(monkeypatch, tmp_path):
    secret = "not-a-real-credential-123"
    monkeypatch.setenv("ANTHROPIC_API_KEY", secret)
    calls = []

    def ask(prompt, model):
        calls.append(prompt)
        raise RuntimeError(f"rejected {secret}")

    extractor = ClaudeExtractor(cache_dir=tmp_path / "cache", ask=ask)
    resumes = tmp_path / "in"
    resumes.mkdir()
    for number in range(5):
        write(resumes, f"R-{number}.txt", RESUME + f"\nrevision {number}\n")
    counts, _ = ingest([resumes], tmp_path / "index", extractor, HashingEmbedder())
    assert counts["added"] == 5
    assert len(calls) == 3 and extractor.stats["fallbacks"] == 5  # stops after three failures
    store = Store(tmp_path / "index")
    assert {r["extractor"] for r in store.records()} == {"rules"}
    store.close()
    retry = ClaudeExtractor(cache_dir=tmp_path / "cache", ask=lambda prompt, model: (ANSWER, {}))
    counts, _ = ingest([resumes], tmp_path / "index", retry, HashingEmbedder())
    assert counts["added"] == 5 and retry.stats["calls"] == 5  # fallbacks are tried again
    for path in (tmp_path / "index").iterdir():
        assert secret.encode() not in path.read_bytes()


def keys(candidate_id, text="a", name="Asha Velwani", email=None, jobs=(), school=None, skills=()):
    return Keys(candidate_id, text, name, email, None, frozenset(jobs), school,
                frozenset(skills))


def test_dedup_signals():
    job = ("quillora", "2022-01")
    base = keys("1", email="a@example.com", jobs=[job])
    assert compare(keys("2", text="a", name="Other Person"), base)[0] == ["identical_text"]
    assert compare(keys("2", "b", "A. Velwani", "a@example.com"), base)[0] == ["email"]
    assert compare(keys("2", "b", "ASHA K. VELWANI", jobs=[job]), base)[0] == [
        "name_and_history"]
    # a shared address under another name, and a namesake with another career, stay apart
    assert compare(keys("2", "b", "Ravi Morodia", "a@example.com"), base)[0] == []
    assert compare(keys("2", "b", jobs=[("other", "2020-01")]), base)[0] == []
    assert not names_match("Asha Velwani", "Usha Velwani")


def test_incremental_ingestion(tmp_path):
    index = tmp_path / "index"
    first = write(tmp_path, "R-1.txt")
    again = write(tmp_path, "R-2.txt", RESUME.replace("Asha Velwani", "A. Velwani")
                  .replace("asha.velwani", "a.v").replace("90001", "90002"))
    ingestor = Ingestor(index, RuleExtractor(), HashingEmbedder(), PARSED_ORDERS)
    assert ingestor.add(first)["person_id"] == "R-1"
    assert ingestor.add(first) is None  # unchanged
    assert ingestor.add(write(tmp_path, "bad.pdf", "not a pdf")) is None
    ingestor.close()
    reopened = Ingestor(index, RuleExtractor(), HashingEmbedder(), PARSED_ORDERS)
    record = reopened.add(again)
    assert record["person_id"] == "R-1"
    assert record["dedup"][0]["reasons"] == ["name_and_history"]
    assert record["matches"] == sorted(record["matches"], key=lambda m: (
        *sort_key(m), not m["urgent"], m["order_id"]))
    # a changed file replaces its record
    write(tmp_path, "R-1.txt", RESUME.replace("1 month", "15 days"))
    assert reopened.add(first)["profile"].value("notice_period_days") == 15
    assert reopened.counts["added"] == 2
    # a record that stops matching leaves the person it started
    other = RESUME.replace("Asha Velwani", "Ravi Morodia").replace("asha.velwani", "ravi")
    changed = write(tmp_path, "R-1.txt", other.replace("90001", "90003"))
    assert reopened.add(changed)["person_id"] == "R-1"
    assert reopened.store.record("R-2")["person_id"] == "R-2"
    reopened.add(write(tmp_path, "R-1.txt", RESUME))
    assert reopened.store.record("R-1")["person_id"] == "R-2"  # and joins it again
    reopened.close()
    store = Store(index)
    assert len(store.records()) == 2
    found = search(store, "airflow", embedder=HashingEmbedder())
    assert len(found) == 1 and len(found[0]["other_records"]) == 1
    store.close()
    trace = events(index)
    assert [e["seq"] for e in trace] == list(range(1, len(trace) + 1))
    assert any(e["step"] == "source.error" and e["source_file"] == "bad.pdf" for e in trace)
    with pytest.raises(ValueError):
        Ingestor(index, RuleExtractor(), type("Other", (), {"name": "fastembed"})())


def test_ranking_checks():
    profile = Profile()
    for name, value in (("skills", ["SQL", "ETL"]), ("experience_years", 6.0),
                        ("current_city", "Pune"), ("notice_period_days", 45),
                        ("expected_ctc_lpa", 20.0)):
        profile.set(name, value, "test")
    order = {"must_have": ["SQL", "ETL", "dbt"], "good_to_have": [], "min_experience_years": 4,
             "max_experience_years": 8, "city": "Pune", "work_mode": "hybrid",
             "budget_max_lpa": 22, "effective_notice_limit_days": 30}
    result = assess(profile, order)
    assert result["checks"] == {"skills": "near", "experience": "pass", "location": "pass",
                                "notice": "near", "budget": "pass"}
    assert result["verdict"] == "partial" and result["missing_skills"] == ["dbt"]
    assert assess(profile, order | {"budget_max_lpa": 10})["verdict"] == "poor"
    unknown = assess(Profile(), order)
    assert set(unknown["checks"].values()) == {"unknown"} and unknown["verdict"] == "poor"


def test_search_filters(store):
    filters = Filters(skills=["K8s"], min_experience=5, max_experience=9, cities=["Bangalore"],
                      max_notice_days=30, max_expected_lpa=30)
    rows = search(store, "devops engineer terraform", filters, HashingEmbedder(), limit=50)
    assert rows
    for row in rows:
        assert "Kubernetes" in row["skills"] and 5 <= row["experience_years"] <= 9
        assert row["notice_period_days"] <= 30 and row["expected_ctc_lpa"] <= 30
    assert len({r["person_id"] for r in rows}) == len(rows)
    assert search(store, "", Filters(skills=["no such skill"])) == []


def test_shortlist_puts_strong_matches_first(store):
    order_id = store.db.execute("SELECT order_id FROM matches LIMIT 1").fetchone()[0]
    rows = shortlist(store, order_id, 20)
    verdicts = [VERDICT_ORDER[r["verdict"]] for r in rows]
    assert rows and verdicts == sorted(verdicts)


def test_search_command(index, tmp_path, capsys):
    copy = tmp_path / "index"
    shutil.copytree(index, copy)
    assert search_main(["snowflake dbt", "--index", str(copy), "--limit", "3", "--json"]) == 0
    assert len(json.loads(capsys.readouterr().out)) == 3
    assert search_main(["--order", "QUE-6279", "--index", str(copy)]) == 0
    assert "strong" in capsys.readouterr().out
    assert events(copy)[-1]["step"] == "search.query"

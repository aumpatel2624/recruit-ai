import collections
import hashlib
import os
import subprocess
import sys
from pathlib import Path

import pytest

from recruit_ai.synth.city_and_notice_vocabulary import NOTICE_DAYS
from recruit_ai.synth.contact_data_findings import findings, load_denylist
from recruit_ai.synth.fit_labelling import label
from recruit_ai.synth.hiring_terms import notice_limit
from recruit_ai.synth.jsonl_files import read_jsonl
from recruit_ai.synth.readable_file_text import extract
from recruit_ai.synth.role_vocabulary import ROLES
from recruit_ai.synth.safety import DENYLIST_ENV, scan
from recruit_ai.synth.skill_vocabulary import SKILLS

ROOT = Path(__file__).resolve().parents[1]
COMMITTED = ROOT / "data" / "synthetic"


def build(out, seed, hash_seed):
    subprocess.run(
        [sys.executable, "-m", "recruit_ai.synth", "--seed", str(seed), "--out", str(out)],
        cwd=ROOT, env={**os.environ, "PYTHONHASHSEED": hash_seed}, check=True, capture_output=True)


def digest(directory):
    return {str(p.relative_to(directory)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in sorted(directory.rglob("*")) if p.is_file()}


@pytest.fixture(scope="session")
def out(tmp_path_factory):
    path = tmp_path_factory.mktemp("seed42")
    build(path, 42, "1")
    return path


@pytest.fixture(scope="session")
def profiles(out):
    return read_jsonl(out / "profiles.jsonl")


@pytest.fixture(scope="session")
def jobs(out):
    return read_jsonl(out / "job_profiles.jsonl")


@pytest.fixture(scope="session")
def truth(out):
    return read_jsonl(out / "ground_truth.jsonl")


@pytest.fixture(scope="session")
def resume_text(out, profiles):
    texts = {}
    for p in profiles:
        path = out / p["resume"]["file"]
        texts[p["candidate_id"]] = " ".join(extract(path.name, path.read_bytes()).split())
    return texts


def test_same_seed_gives_identical_output(out, tmp_path):
    build(tmp_path, 42, "2")
    assert digest(tmp_path) == digest(out)


def test_committed_dataset_matches_seed_42(out):
    assert digest(COMMITTED) == digest(out)


def test_other_seed_differs(out, tmp_path):
    build(tmp_path, 7, "1")
    assert digest(tmp_path)["profiles.jsonl"] != digest(out)["profiles.jsonl"]


def test_safety_check_passes(out):
    source = os.environ.get(DENYLIST_ENV)
    count, problems = scan(out, load_denylist(source) if source else ())
    assert count > 600
    assert problems == []


@pytest.mark.parametrize("text", [
    "write to someone@mail.invalid", "see https://www.somewhere.invalid/me",
    "call +91 12345 67890", "call 1234567890", "worked at Zzyzx   Holdings", "ZZYZX-holdings",
])
def test_safety_check_catches_problems(text):
    assert findings(text, ["Zzyzx Holdings"])


@pytest.mark.parametrize("text", [
    "a.b@example.com c@hr.example.org", "+91 00000 12345", "+91-00000-12345", "0000012345",
    "exported 2026-11-30 14:20:00, 2019 - 2023", "Zzyzxian",
])
def test_safety_check_accepts_safe_text(text):
    assert findings(text, ["Zzyzx"]) == []


@pytest.mark.parametrize("pattern, expected", [
    ("resumes/*.pdf", "Present"), ("resumes/*.docx", "Present"), ("resumes/*.txt", "Present"),
    ("job_orders/email/*.eml", "Mandatory skills"), ("job_orders/excel/*.xlsx", "Must Have Skills"),
])
def test_safety_check_reads_inside_every_file_type(out, pattern, expected):
    path = sorted(out.glob(pattern))[0]
    assert findings(extract(path.name, path.read_bytes()), [expected])


def test_safety_command_reports_skipped_name_check(out):
    env = {k: v for k, v in os.environ.items() if k != DENYLIST_ENV}
    run = subprocess.run([sys.executable, "-m", "recruit_ai.synth.safety", str(out)],
                         cwd=ROOT, env=env, capture_output=True, text=True)
    assert run.returncode == 0, run.stdout
    assert "SKIPPED" in run.stdout


def test_safety_command_fails_on_denylisted_term(tmp_path):
    (tmp_path / "data").mkdir()
    (tmp_path / "data" / "a.txt").write_text("ex Zzyzx employee")
    (tmp_path / "deny.txt").write_text("Zzyzx\n")
    run = subprocess.run(
        [sys.executable, "-m", "recruit_ai.synth.safety", str(tmp_path / "data")], cwd=ROOT,
        env={**os.environ, DENYLIST_ENV: str(tmp_path / "deny.txt")},
        capture_output=True, text=True)
    assert run.returncode == 1
    assert "denylisted term" in run.stdout


def test_dataset_size_and_mix(out, profiles, jobs):
    assert len(profiles) == 600
    assert len(jobs) == 42
    assert {p["role_family"] for p in profiles} == set(ROLES)
    assert {j["role_family"] for j in jobs} == set(ROLES)
    assert {p["resume"]["format"] for p in profiles} == {"pdf", "docx", "txt"}
    assert {p["notice_period_days"] for p in profiles} == set(NOTICE_DAYS)
    assert {Path(j["source_file"]).suffix for j in jobs} == {".eml", ".xlsx", ".json", ".csv"}
    assert 0 < sum(j["urgent"] for j in jobs) < len(jobs) / 2
    assert any(j["immediate_joiner"] for j in jobs)
    assert any(j["close_within_days"] for j in jobs)
    assert max(collections.Counter(
        j["source_file"] for j in jobs if j["source_format"] == "email").values()) > 1
    assert len(list((out / "resumes").iterdir())) == 600


def test_messy_and_duplicate_rate(profiles):
    tags = collections.Counter(tag for p in profiles for tag in p["messy"])
    assert 0.10 <= sum(1 for p in profiles if p["messy"]) / len(profiles) <= 0.15
    assert tags == {"near_duplicate": 30, "missing_fields": 18, "scan_layout": 15,
                    "odd_history": 12}
    by_id = {p["candidate_id"]: p for p in profiles}
    for twin in (p for p in profiles if p["duplicate_of"]):
        original = by_id[twin["duplicate_of"]]
        assert twin["person_id"] == original["person_id"]
        assert twin["notice_period_days"] != original["notice_period_days"]
        assert twin["history"] == original["history"]
    assert len({p["person_id"] for p in profiles}) == 570


def test_resumes_claim_what_the_profile_holds(profiles, resume_text):
    for p in profiles:
        text, omits = resume_text[p["candidate_id"]], p["resume_omits"]
        for skill in p["skills"]:
            assert any(alias in text for alias in SKILLS[skill]), (p["candidate_id"], skill)
        assert (p["email"] in text) == ("email" not in omits), p["candidate_id"]
        assert (p["phone"] in text) == ("phone" not in omits), p["candidate_id"]
        assert ("Notice period" in text) == ("notice_period" not in omits), p["candidate_id"]
        assert ("Expected CTC" in text) == ("expected_ctc" not in omits), p["candidate_id"]


def test_job_documents_state_their_requirements(out, jobs):
    for job in jobs:
        path = out / job["source_file"]
        text = extract(path.name, path.read_bytes())
        assert job["client_ref"] in text
        assert job["title"] in text
        assert str(job["budget_max_lpa"]) in text
        for skill in job["must_have"]:
            assert any(alias in text for alias in SKILLS[skill]), (job["job_id"], skill)
        assert job["effective_notice_limit_days"] == notice_limit(job)


def test_label_counts_are_sane(profiles, jobs, truth):
    assert len(truth) == len(profiles) * len(jobs)
    counts = collections.defaultdict(collections.Counter)
    for row in truth:
        counts[row["job_id"]][row["label"]] += 1
    for job in jobs:
        c = counts[job["job_id"]]
        assert 5 <= c["strong"] <= 40, (job["job_id"], c)
        assert c["partial"] >= 3, (job["job_id"], c)
        assert c["poor"] > len(profiles) / 2, (job["job_id"], c)


def test_ground_truth_follows_the_rule(profiles, jobs, truth):
    people = {p["candidate_id"]: p for p in profiles}
    orders = {j["job_id"]: j for j in jobs}
    for row in truth:
        assert label(people[row["candidate_id"]], orders[row["job_id"]]) == (
            row["label"], row["checks"])


JOB = {"must_have": ["A", "B", "C"], "min_experience_years": 4, "max_experience_years": 7,
       "city": "Pune", "work_mode": "onsite", "budget_max_lpa": 20, "immediate_joiner": False,
       "close_within_days": 30, "max_notice_days": None}
FIT = {"skills": ["A", "B", "C"], "total_experience_years": 5, "current_city": "Pune",
       "preferred_cities": [], "open_to_relocate": False, "notice_period_days": 30,
       "expected_ctc_lpa": 20}


@pytest.mark.parametrize("changes, expected", [
    ({}, "strong"),
    ({"skills": ["A", "B"]}, "partial"),
    ({"skills": ["A"]}, "poor"),
    ({"total_experience_years": 8.5}, "partial"),
    ({"total_experience_years": 8.6}, "poor"),
    ({"current_city": "Kochi"}, "poor"),
    ({"current_city": "Kochi", "preferred_cities": ["Pune"]}, "strong"),
    ({"current_city": "Kochi", "open_to_relocate": True}, "partial"),
    ({"notice_period_days": 60}, "partial"),
    ({"notice_period_days": 90}, "poor"),
    ({"expected_ctc_lpa": 23}, "partial"),
    ({"expected_ctc_lpa": 23.5}, "poor"),
    ({"expected_ctc_lpa": 22, "notice_period_days": 45, "skills": ["A", "B"]}, "poor"),
])
def test_labelling_rule(changes, expected):
    assert label({**FIT, **changes}, JOB)[0] == expected


def test_immediate_joiner_limit():
    job = {**JOB, "immediate_joiner": True}
    assert label({**FIT, "notice_period_days": 15}, job)[0] == "strong"
    assert label({**FIT, "notice_period_days": 30}, job)[0] == "partial"

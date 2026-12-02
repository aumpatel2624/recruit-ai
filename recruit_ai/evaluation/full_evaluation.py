"""One evaluation of the whole pipeline, returned as plain data."""

import datetime as dt
import os
import platform
import tempfile
from pathlib import Path

from ..claude_sdk.credentials import CREDENTIAL_ENV
from ..ingest.candidate_database import Store
from ..match.candidate_pool import Pool
from ..project_paths import SYNTHETIC_DATA
from ..synth.jsonl_files import read_jsonl
from . import ingest_accuracy, match_accuracy
from .claude_extraction_trial import extraction_report
from .claude_matching_trial import claude_report, require_credential, unverified
from .job_order_matching import ingestion_ranking, matching_report, search_baselines
from .offline_model_usage import offline_usage
from .parser_report_data import parsing_report
from .query_retrieval import evaluate_queries
from .ranking_metrics import SHORTLIST_AT
from .scratch_pipeline_build import build
from .true_fit_labels import derived_labels, saved_labels
from .truth_order_records import record_from_truth

HELDOUT = SYNTHETIC_DATA.parent / "heldout"
SCHEMA_VERSION = 1


def _environment():
    return {"python": platform.python_version(), "system": platform.system(),
            "machine": platform.machine(), "cpus": os.cpu_count()}


def evaluate(dataset=SYNTHETIC_DATA, heldout=HELDOUT, embedder="fastembed", claude=False,
             ask=None, progress=lambda message: None, extract_ask=None, traces=None,
             cache=None):
    """`claude` adds the Claude backend section, writing its runs under `traces` and keeping
    model answers under `cache` (both temporary if not given). `ask` and `extract_ask`
    replace the model calls of matching and extraction in tests."""
    dataset, heldout = Path(dataset), Path(heldout)
    traces, cache = traces and Path(traces), cache and Path(cache)
    if claude and None in (ask, extract_ask):
        require_credential()  # before minutes of work
    profiles = read_jsonl(dataset / "profiles.jsonl")
    jobs = read_jsonl(dataset / "job_profiles.jsonl")
    held_jobs = read_jsonl(heldout / "job_profiles.jsonl")
    labels = saved_labels(dataset, jobs, profiles)
    held_labels = derived_labels(held_jobs, profiles)

    with tempfile.TemporaryDirectory(prefix="recruit-ai-eval-") as directory:
        scratch = Path(directory)
        progress("parsing job orders and ingesting resumes")
        space = build(scratch, dataset, heldout, embedder)
        progress("parser and ingestion accuracy")
        parsing = {"synthetic": parsing_report(dataset, jobs),
                   "heldout": parsing_report(heldout, held_jobs)}
        ingestion = ingest_accuracy.evaluate(dataset, space.orders, space.index)
        store = Store(space.index)
        try:
            pool = Pool(store, space.embedder)
            progress("matching job orders")
            truth_records = [record_from_truth(j, n) for n, j in enumerate(held_jobs, 1)]
            matching = {
                "synthetic": matching_report(jobs, labels, space.records, pool,
                                             scratch / "synthetic_run"),
                "heldout_end_to_end": matching_report(
                    held_jobs, held_labels, space.heldout_records, pool, scratch / "end_to_end"),
                "heldout_true_requirements": matching_report(
                    held_jobs, held_labels, truth_records, pool, scratch / "true_requirements"),
            }
            matching["synthetic"]["funnel"] = match_accuracy.evaluate(
                dataset, scratch / "synthetic_run", top=SHORTLIST_AT)
            matching["synthetic"]["ingestion_ranking"] = ingestion_ranking(
                jobs, labels, space.records, pool)
            matching["synthetic"]["search_baselines"] = search_baselines(jobs, labels, pool)
            matching["heldout_true_requirements"]["search_baselines"] = search_baselines(
                held_jobs, held_labels, pool)
            progress("held-out search queries")
            queries = evaluate_queries(heldout, profiles, pool)
            if claude:
                progress("claude extraction")  # first: the cheaper model meets any error
                read = extraction_report(
                    dataset, profiles, space.embedder, space.orders, scratch, extract_ask,
                    traces, cache and cache / "claude")
                progress("claude matching")
                trial = claude_report(jobs, labels, space.records, pool, scratch, ask, traces,
                                      cache and cache / "match")
                trial["extraction"] = read
                trial["credential"] = None if ask else " and ".join(
                    name for name in CREDENTIAL_ENV if os.environ.get(name))
            else:
                trial = unverified()
        finally:
            store.close()

    return {"schema_version": SCHEMA_VERSION, "generated_on": dt.date.today().isoformat(),
            "environment": _environment(), "embedder": space.embedder.name,
            "data": {"resumes": len(profiles),
                     "people": len({p["person_id"] for p in profiles}),
                     "synthetic_orders": len(jobs), "heldout_orders": len(held_jobs),
                     "heldout_queries": len(queries["queries"])},
            "parsing": parsing, "ingestion": ingestion, "matching": matching,
            "queries": queries, "timings": space.timings, "usage": offline_usage(),
            "claude": trial}

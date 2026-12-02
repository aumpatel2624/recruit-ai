"""The Claude extraction backend on at most twenty resumes, with the rule backend on the same
files, both compared with the true profiles."""

import json

from ..ingest.candidate_database import Store
from ..ingest.experience_years import AS_OF
from ..ingest.extractors.claude_extractor import ClaudeExtractor
from ..ingest.extractors.rule_extractor import RuleExtractor
from ..ingest.ingestion_run import ingest
from ..ingest.resume_ingestor import TRACE_NAME
from ..ingest.resume_text import SUFFIXES
from .claude_matching_trial import INCOMPLETE, MEASURED
from .claude_model_calls import call_latency, events, failures, usage_by
from .extraction_accuracy import FIELDS, extraction, judge
from .rounded_numbers import rounded

MAX_RESUMES = 20
# the Claude backend takes these from the model; contact and location are read by the rules
MODEL_FIELDS = ("headline", "skills", "experience_years", "notice_period_days",
                "current_ctc_lpa", "expected_ctc_lpa", "history", "education")
CLAUDE_RUN, RULES_RUN = "extraction_claude", "extraction_rules_same_resumes"


def _save_trace(source, target):
    """The trace with its floats rounded, as committed output holds them."""
    target.write_bytes("".join(json.dumps(rounded(e), ensure_ascii=False) + "\n"
                               for e in events(source)).encode("utf-8"))


def _ingest(files, name, extractor, embedder, orders, scratch, traces):
    """Ingest into a fresh scratch database. Returns (records, trace events)."""
    index = scratch / name
    ingest(files, index, extractor, embedder, orders)
    out = (traces or scratch / "traces") / name
    out.mkdir(parents=True, exist_ok=True)
    _save_trace(index / TRACE_NAME, out / TRACE_NAME)
    store = Store(index)
    try:
        records = {r["candidate_id"]: r for r in store.records()}
    finally:
        store.close()
    return records, events(out / TRACE_NAME)


def _disagreements(truth, claude, rules):
    """Fields of a resume that the two read differently, or that both got wrong."""
    found = []
    for candidate_id, expected in truth.items():
        for name in MODEL_FIELDS:
            stated, by_claude, claude_right = judge(name, claude.get(candidate_id), expected)
            _, by_rules, rules_right = judge(name, rules.get(candidate_id), expected)
            if by_claude != by_rules or not (claude_right or rules_right):
                found.append({"candidate_id": candidate_id, "field": name,
                              "truth": FIELDS[name][0](expected) if stated else None,
                              "claude": by_claude, "rules": by_rules,
                              "claude_right": claude_right, "rules_right": rules_right})
    return found


def extraction_report(dataset, profiles, embedder, orders, scratch, ask=None, traces=None,
                      cache_dir=None):
    """The first MAX_RESUMES resume files by name. `ask` replaces the model call in tests."""
    files = sorted(p for p in (dataset / "resumes").iterdir()
                   if p.suffix.lower() in SUFFIXES)[:MAX_RESUMES]
    chosen = {p.stem for p in files}
    truth = {p["candidate_id"]: p for p in profiles if p["candidate_id"] in chosen}
    extractor = ClaudeExtractor(cache_dir=cache_dir or scratch / "claude_extraction_cache",
                                as_of=AS_OF, ask=ask)
    claude, trace = _ingest(files, CLAUDE_RUN, extractor, embedder, orders, scratch, traces)
    rules, _ = _ingest(files, RULES_RUN, RuleExtractor(as_of=AS_OF), embedder, orders, scratch,
                       traces)
    stats = dict(extractor.stats)
    answered = sum(r["extractor"] == extractor.name for r in claude.values())
    scores = {name: extraction(records, truth)
              for name, records in (("claude", claude), ("rules", rules))}
    return {"status": MEASURED if answered == len(files) else INCOMPLETE,
            "model": extractor.model, "resumes": len(files), "answered_by_model": answered,
            "candidates": sorted(chosen), "messy": sum(bool(t["messy"]) for t in truth.values()),
            "usage": stats, "call_seconds": call_latency(trace),
            "usage_by_resume": usage_by(trace, "candidate_id"),
            "failures": failures(trace),
            "fields": {name: {side: scores[side][name] for side in scores}
                       for name in MODEL_FIELDS},
            "disagreements": _disagreements(truth, claude, rules)}

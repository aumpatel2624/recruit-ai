"""The 20 resumes read by both extraction backends, from the committed Claude traces."""

from .json_files import read_json_lines, write_json
from .repository_paths import CLAUDE_TRACES


def _by_candidate(trace, step):
    return {e["data"]["candidate_id"]: e for e in trace if e["step"] == step}


def write_extraction_comparison(out):
    claude = read_json_lines(CLAUDE_TRACES / "extraction_claude" / "trace.jsonl")
    rules = read_json_lines(CLAUDE_TRACES / "extraction_rules_same_resumes" / "trace.jsonl")
    calls = _by_candidate(claude, "llm.call")
    claude_profiles = _by_candidate(claude, "extract.profile")
    rules_profiles = _by_candidate(rules, "extract.profile")
    end = next(e for e in reversed(claude) if e["step"] == "run.end")
    write_json(out / "ingestion" / "extraction_comparison.json", {
        "usage": end["data"]["llm"],
        "resumes": [{
            "id": candidate,
            "file": event["source_file"],
            "call": calls[candidate]["data"] if candidate in calls else None,
            "claude": event["data"]["profile"],
            "rules": rules_profiles[candidate]["data"]["profile"],
        } for candidate, event in sorted(claude_profiles.items())],
    })

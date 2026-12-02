"""The committed files the web data is built from, and where it is written.

The answer key (the JSONL files beside the synthetic inputs) is deliberately not listed.
"""

from recruit_ai.project_paths import DATA, ROOT, RESUMES, SYNTHETIC_DATA

JOB_ORDER_SOURCES = SYNTHETIC_DATA / "job_orders"
PARSED = DATA / "parsed"
RULES_RUN = DATA / "match" / "rules"
CLAUDE_TRACES = DATA / "evaluation" / "claude_traces"
EVALUATION_REPORT = DATA / "evaluation" / "report.json"
WEB_DATA = ROOT / "web" / "public" / "data"

__all__ = ["RESUMES", "JOB_ORDER_SOURCES", "PARSED", "RULES_RUN", "CLAUDE_TRACES",
           "EVALUATION_REPORT", "WEB_DATA"]

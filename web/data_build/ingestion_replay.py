"""Re-run the offline ingestion over the committed resumes, to get its steps and duplicates.

The full ingestion trace is not committed. This runs the unchanged pipeline with the rule
extractor and the hashing embedder, which needs no model file, no network and no credential.
Extraction and de-duplication do not depend on the embedder; similarity does, so it is
never shown.
"""

import tempfile
from pathlib import Path

from recruit_ai.ingest.candidate_database import Store
from recruit_ai.ingest.extractors.extractor_selection import make_extractor
from recruit_ai.ingest.ingestion_run import ingest
from recruit_ai.ingest.resume_text import extract_text
from recruit_ai.ingest.text_embedding import make_embedder

from .json_files import read_json_lines
from .repository_paths import PARSED, RESUMES


def replay_ingestion():
    """Returns {counts, people, trace, records, texts}."""
    with tempfile.TemporaryDirectory() as index:
        counts, people = ingest([RESUMES], index, make_extractor("rules"),
                                make_embedder("hashing"), PARSED / "job_orders.jsonl",
                                rebuild=True)
        store = Store(index)
        try:
            records = [dict(r, profile=r["profile"].to_dict(contact=True))
                       for r in store.records()]
        finally:
            store.close()
        trace = read_json_lines(Path(index) / "trace.jsonl")
    if counts["failed"]:
        raise RuntimeError(f"{counts['failed']} resumes failed to ingest")
    texts = {r["candidate_id"]: extract_text(RESUMES / r["source_file"]) for r in records}
    return {"counts": counts, "people": people, "trace": trace, "records": records,
            "texts": texts}

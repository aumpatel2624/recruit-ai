"""Ingest files or directories of resumes in one run, optionally rebuilding the index."""

from pathlib import Path

from .candidate_database import DB_NAME
from .resume_ingestor import TRACE_NAME, Ingestor


def reset(index):
    """Delete the database and trace, nothing else in the directory."""
    for name in (DB_NAME, TRACE_NAME):
        (Path(index) / name).unlink(missing_ok=True)


def ingest(paths, index, extractor, embedder, orders=None, rebuild=False, progress=None):
    """Ingest files or directories. Returns (counts, number of people)."""
    files = []
    for path in map(Path, paths):
        if path.is_dir():
            files += sorted(p for p in path.iterdir()
                            if p.is_file() and not p.name.startswith((".", "~$")))
        else:
            files.append(path)
    if rebuild:
        reset(index)
    ingestor = Ingestor(index, extractor, embedder, orders)
    try:
        ingestor.trace.emit("run.start", "ingestion run started", extractor=extractor.name,
                            embedder=embedder.name, files=len(files),
                            orders=len(ingestor.orders))
        for number, path in enumerate(files, 1):
            ingestor.add(path)
            if progress:
                progress(number, len(files))
        people = ingestor.store.db.execute(
            "SELECT COUNT(DISTINCT person_id) FROM records").fetchone()[0]
        ingestor.trace.emit("run.end", "ingestion run finished", people=people,
                            **ingestor.counts, llm=getattr(extractor, "stats", None))
    finally:
        ingestor.close()
    return ingestor.counts, people

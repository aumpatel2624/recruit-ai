"""Process each new resume: text, profile, de-duplication, index, ranking."""

import hashlib
import shutil
from pathlib import Path

from . import dedup, pii, rank
from .extractors import Document
from .store import DB_NAME, Store
from .text import SUFFIXES, extract_text
from .trace import FileTrace

TRACE_NAME = "trace.jsonl"
CHUNK_CHARS = 900
TOP_MATCHES = 3


class IndexMismatch(ValueError):
    """The database was built with another embedder."""


def reset(index):
    """Delete the database and trace, nothing else in the directory."""
    for name in (DB_NAME, TRACE_NAME):
        (Path(index) / name).unlink(missing_ok=True)


def chunks_of(profile, text):
    """A summary of the extracted fields, then the redacted resume in pieces."""
    value = profile.value
    summary = [value("headline") or "",
               f"Experience: {value('experience_years'):g} years"
               if value("experience_years") is not None else "",
               "Skills: " + ", ".join(value("skills") or [])]
    chunks, current = ["\n".join(filter(None, summary))], ""
    for line in (text or "").splitlines():
        if current and (line.startswith("## ") or len(current) + len(line) > CHUNK_CHARS):
            if len(current.splitlines()) > 1:
                chunks.append(current)
                current = ""
        current = f"{current}\n{line}" if current else line
    return chunks + ([current] if current else [])


class Ingestor:
    """Holds the database open so profiles can be added one at a time."""

    def __init__(self, index, extractor, embedder, orders=None):
        self.index = Path(index)
        self.extractor, self.embedder = extractor, embedder
        self.store = Store(self.index)
        built_with = self.store.meta("embedder")
        if built_with and built_with != embedder.name:
            self.store.close()
            raise IndexMismatch(f"index was built with the {built_with} embedder; rebuild it "
                                f"or use that one")
        self.store.set_meta("embedder", embedder.name)
        self.orders = rank.load_orders(orders) if orders and Path(orders).is_file() else []
        self.order_vectors = (embedder.documents([rank.order_text(o) for _, _, o in self.orders])
                              if self.orders else [])
        self.trace = FileTrace(self.index / TRACE_NAME)
        self.seen = dedup.DedupIndex()
        for record in self.store.records():
            self.seen.add(dedup.Keys.of(record["candidate_id"], record["text_hash"],
                                        record["profile"]))
        self.counts = dict.fromkeys(("added", "unchanged", "skipped", "failed", "duplicates"), 0)

    def close(self):
        self.trace.flush()
        self.store.db.commit()
        self.store.close()

    def add(self, path):
        """Ingest one resume. Returns its record, or None if nothing was added.
        A file that fails leaves the database as it was."""
        path = Path(path)
        file = path.name

        def emit(step, message, level="info", order_id=None, **data):
            self.trace.emit(step, message, source_file=file, order_id=order_id, level=level,
                            **data)

        try:
            if path.suffix.lower() not in SUFFIXES:
                self.counts["skipped"] += 1
                emit("source.skip", "unsupported file type", level="warning")
                return None
            with self.store.db:  # one transaction per resume
                record = self._add(path, emit)
        except Exception as error:  # one bad file must not stop the run
            self.counts["failed"] += 1
            emit("source.error", "file could not be ingested", level="error",
                 error=type(error).__name__, detail=str(error)[:200])
            return None
        finally:
            self.trace.flush()
        if record:
            self.seen.add(record.pop("keys"))
            self.counts["added"] += 1
        return record

    def _add(self, path, emit):
        candidate_id = path.stem
        file_hash = hashlib.sha256(path.read_bytes()).hexdigest()
        old = self.store.record(candidate_id)
        if old and old["source_file"] != path.name:
            raise ValueError(f"{candidate_id} already belongs to {old['source_file']}")
        if old and old["file_hash"] == file_hash and old["extractor"] == self.extractor.name:
            self.counts["unchanged"] += 1
            emit("source.unchanged", "already ingested", candidate_id=candidate_id)
            return None
        emit("source.open", f"reading {path.name}", channel="resume", candidate_id=candidate_id)

        text = extract_text(path)
        emit("text.extract", f"{len(text)} characters", characters=len(text),
             format=path.suffix.lower().lstrip("."))
        document = Document.of(path.name, text)

        def from_extractor(step, message, **data):
            emit(step, message, candidate_id=candidate_id, **data)

        profile = self.extractor.extract(document, from_extractor)
        emit("extract.profile", f"profile from the {profile.backend} backend",
             candidate_id=candidate_id, extractor=profile.backend,
             profile=profile.to_dict(contact=False), not_found=profile.not_found())
        for warning in profile.warnings:
            emit("extract.warning", warning, level="warning", candidate_id=candidate_id)

        redacted = pii.redact(document.sections, profile.value("name"))
        if redacted is None:
            emit("pii.withheld", "contact details could not be isolated; resume body not indexed",
                 level="warning", candidate_id=candidate_id)
        else:
            emit("pii.redact", "contact details removed", candidate_id=candidate_id,
                 characters=len(redacted), removed=redacted.count(pii.PLACEHOLDER))

        text_hash = hashlib.sha256(dedup.text_key(text).encode()).hexdigest()
        keys = dedup.Keys.of(candidate_id, text_hash, profile)
        person_id, found = self._deduplicate(keys, emit)

        chunks = chunks_of(profile, redacted)
        vectors = self.embedder.documents(chunks)
        emit("index.embed", f"{len(chunks)} chunks embedded", candidate_id=candidate_id,
             chunks=len(chunks), embedder=self.embedder.name)
        matches = self._rank(profile, vectors, candidate_id, emit)

        record = {"candidate_id": candidate_id, "source_file": path.name, "file_hash": file_hash,
                  "text_hash": text_hash, "person_id": person_id,
                  # a fallback is stored as "rules", so a later model run retries it
                  "extractor": profile.backend, "profile": profile,
                  "warnings": profile.warnings, "dedup": found}
        body = "\n".join([*chunks, " ".join(profile.value("skills") or [])])
        self.store.save(record, chunks, vectors, body, matches)
        emit("index.save", "saved to the candidate database", candidate_id=candidate_id,
             person_id=person_id)
        return dict(record, matches=matches, keys=keys)

    def _deduplicate(self, keys, emit):
        matches, notes = self.seen.find(keys)
        for other, remarks in notes:
            if any(r.startswith("shared") for r in remarks):
                emit("dedup.review", "possible duplicate left separate", level="warning",
                     candidate_id=keys.candidate_id, other=other, notes=remarks)
        people = {self.store.record(other)["person_id"] for other, _ in matches}
        if not people:
            self.store.release_person(keys.candidate_id)
            emit("dedup.new", "new person", candidate_id=keys.candidate_id)
            return keys.candidate_id, []
        person_id = self.store.merge_people(people)
        self.counts["duplicates"] += 1
        found = [{"candidate_id": other, "reasons": reasons} for other, reasons in matches]
        emit("dedup.match", f"same person as {', '.join(m for m, _ in matches)}",
             candidate_id=keys.candidate_id, person_id=person_id, matches=found,
             merged_people=sorted(people))
        return person_id, found

    def _rank(self, profile, vectors, candidate_id, emit):
        """Assess against every parsed order; keep the ones that are not poor."""
        if not self.orders:
            return []
        similarity = (self.order_vectors @ vectors.T).max(axis=1)
        matches = []
        for (order_id, urgent, order), close in zip(self.orders, similarity):
            result = rank.assess(profile, order)
            if result["verdict"] != rank.POOR:
                matches.append(dict(result, order_id=order_id, urgent=urgent,
                                    similarity=round(float(close), 4)))
        matches.sort(key=lambda m: (*rank.sort_key(m), not m["urgent"], m["order_id"]))
        for position, match in enumerate(matches[:TOP_MATCHES], 1):
            emit("rank.match", f"{match['verdict']} match", order_id=match["order_id"],
                 candidate_id=candidate_id, position=position,
                 **{k: match[k] for k in ("verdict", "score", "similarity", "checks",
                                          "missing_skills", "urgent")})
        emit("rank.done", f"{len(matches)} of {len(self.orders)} orders match",
             candidate_id=candidate_id, orders=len(self.orders),
             strong=sum(m["verdict"] == rank.STRONG for m in matches),
             partial=sum(m["verdict"] == rank.PARTIAL for m in matches))
        return matches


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

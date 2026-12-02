"""The candidate database: SQLite with a full-text index and chunk vectors."""

import json
import sqlite3
from pathlib import Path

import numpy as np

from .candidate_profile import Profile

DB_NAME = "candidates.db"

SCHEMA = """
CREATE TABLE IF NOT EXISTS meta (key TEXT PRIMARY KEY, value TEXT NOT NULL);
CREATE TABLE IF NOT EXISTS records (
    candidate_id TEXT PRIMARY KEY, source_file TEXT NOT NULL, file_hash TEXT NOT NULL,
    text_hash TEXT NOT NULL, person_id TEXT NOT NULL, extractor TEXT NOT NULL,
    profile TEXT NOT NULL, warnings TEXT NOT NULL, dedup TEXT NOT NULL);
CREATE INDEX IF NOT EXISTS records_person ON records (person_id);
CREATE TABLE IF NOT EXISTS chunks (
    candidate_id TEXT NOT NULL, n INTEGER NOT NULL, text TEXT NOT NULL, vector BLOB NOT NULL,
    PRIMARY KEY (candidate_id, n));
CREATE VIRTUAL TABLE IF NOT EXISTS keywords USING fts5 (
    candidate_id UNINDEXED, body, tokenize = "unicode61 tokenchars '+#'");
CREATE TABLE IF NOT EXISTS matches (
    candidate_id TEXT NOT NULL, order_id TEXT NOT NULL, verdict TEXT NOT NULL,
    score REAL NOT NULL, similarity REAL NOT NULL, checks TEXT NOT NULL,
    missing_skills TEXT NOT NULL, PRIMARY KEY (candidate_id, order_id));
CREATE INDEX IF NOT EXISTS matches_order ON matches (order_id);
"""


class Store:
    def __init__(self, directory):
        directory = Path(directory)
        directory.mkdir(parents=True, exist_ok=True)
        self.db = sqlite3.connect(directory / DB_NAME)
        self.db.row_factory = sqlite3.Row
        self.db.executescript(SCHEMA)

    def close(self):
        self.db.close()

    def meta(self, key, default=None):
        row = self.db.execute("SELECT value FROM meta WHERE key = ?", (key,)).fetchone()
        return row["value"] if row else default

    def set_meta(self, key, value):
        self.db.execute("INSERT OR REPLACE INTO meta VALUES (?, ?)", (key, value))

    def record(self, candidate_id):
        row = self.db.execute("SELECT * FROM records WHERE candidate_id = ?",
                              (candidate_id,)).fetchone()
        return self._record(row) if row else None

    def records(self):
        return [self._record(r) for r in
                self.db.execute("SELECT * FROM records ORDER BY candidate_id")]

    @staticmethod
    def _record(row):
        data = dict(row)
        data["profile"] = Profile.from_dict(json.loads(data["profile"]))
        data["warnings"] = json.loads(data["warnings"])
        data["dedup"] = json.loads(data["dedup"])
        return data

    def delete(self, candidate_id):
        for table in ("records", "chunks", "keywords", "matches"):
            self.db.execute(f"DELETE FROM {table} WHERE candidate_id = ?", (candidate_id,))

    def merge_people(self, person_ids):
        """Make the given persons one, under the smallest id. Returns it."""
        keep, *others = sorted(person_ids)
        for other in others:
            self.db.execute("UPDATE records SET person_id = ? WHERE person_id = ?", (keep, other))
        return keep

    def release_person(self, candidate_id):
        """Before a changed record starts a new person, rename the person that
        others still hold under its id."""
        others = [r[0] for r in self.db.execute(
            "SELECT candidate_id FROM records WHERE person_id = ? AND candidate_id != ? "
            "ORDER BY candidate_id", (candidate_id, candidate_id))]
        if others:
            self.db.execute("UPDATE records SET person_id = ? WHERE person_id = ? AND "
                            "candidate_id != ?", (others[0], candidate_id, candidate_id))

    def save(self, record, chunks, vectors, body, matches):
        self.delete(record["candidate_id"])
        row = dict(record, profile=json.dumps(record["profile"].to_dict()),
                   warnings=json.dumps(record["warnings"]), dedup=json.dumps(record["dedup"]))
        columns = ", ".join(row)
        marks = ", ".join(f":{c}" for c in row)
        self.db.execute(f"INSERT INTO records ({columns}) VALUES ({marks})", row)
        self.db.executemany(
            "INSERT INTO chunks VALUES (?, ?, ?, ?)",
            [(record["candidate_id"], n, text, np.asarray(vector, np.float32).tobytes())
             for n, (text, vector) in enumerate(zip(chunks, vectors))])
        self.db.execute("INSERT INTO keywords VALUES (?, ?)", (record["candidate_id"], body))
        self.db.executemany(
            "INSERT INTO matches VALUES (?, ?, ?, ?, ?, ?, ?)",
            [(record["candidate_id"], m["order_id"], m["verdict"], m["score"], m["similarity"],
              json.dumps(m["checks"]), json.dumps(m["missing_skills"])) for m in matches])

    def chunks(self):
        """(candidate ids, texts, vectors) of every chunk."""
        rows = self.db.execute("SELECT candidate_id, text, vector FROM chunks "
                               "ORDER BY candidate_id, n").fetchall()
        vectors = np.array([np.frombuffer(r["vector"], np.float32) for r in rows])
        return [r["candidate_id"] for r in rows], [r["text"] for r in rows], vectors

    def keyword_scores(self, expression):
        """{candidate_id: BM25 score}, higher is better."""
        rows = self.db.execute("SELECT candidate_id, -bm25(keywords) AS score FROM keywords "
                               "WHERE keywords MATCH ?", (expression,))
        return {r["candidate_id"]: r["score"] for r in rows}

    def matches(self, *, order_id=None, candidate_id=None):
        column, value = ("order_id", order_id) if order_id else ("candidate_id", candidate_id)
        rows = self.db.execute(
            f"SELECT m.*, r.person_id FROM matches m JOIN records r USING (candidate_id) "
            f"WHERE m.{column} = ?", (value,))
        return [dict(r, checks=json.loads(r["checks"]),
                     missing_skills=json.loads(r["missing_skills"])) for r in rows]

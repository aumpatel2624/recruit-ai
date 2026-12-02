"""Ingestion trace: the schema of docs/parser.md, appended to as files are processed."""

import json
from pathlib import Path

from ..parser.trace import Trace


class FileTrace(Trace):
    """Continues the numbering of an existing trace file, so a UI can replay it whole."""

    def __init__(self, path):
        super().__init__()
        self.path = Path(path)
        self.path.parent.mkdir(parents=True, exist_ok=True)
        self.offset = 0
        if self.path.is_file():
            with self.path.open(encoding="utf-8") as handle:
                self.offset = sum(1 for _ in handle)

    def emit(self, step, message, **kwargs):
        super().emit(step, message, **kwargs)
        self.events[-1]["seq"] += self.offset

    def flush(self):
        with self.path.open("a", encoding="utf-8") as handle:
            for event in self.events:
                handle.write(json.dumps(event, ensure_ascii=False) + "\n")
        self.offset += len(self.events)
        self.events = []

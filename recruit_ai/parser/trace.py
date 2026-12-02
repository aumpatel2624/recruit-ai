"""Trace events, one JSON object per line. The schema is described in docs/parser.md."""

import json

SCHEMA_VERSION = 1


class Trace:
    def __init__(self):
        self.events = []

    def emit(self, step, message, *, source_file=None, order_id=None, level="info", **data):
        self.events.append({
            "v": SCHEMA_VERSION, "seq": len(self.events) + 1, "step": step, "level": level,
            "source_file": source_file, "order_id": order_id, "message": message, "data": data,
        })

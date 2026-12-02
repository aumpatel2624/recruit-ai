"""Model answers cached on disk."""

import hashlib
import json
import os


class Cache:
    """Model answers stored under a hash of everything that shapes them."""

    def __init__(self, directory):
        self.directory = directory

    def path(self, *parts):
        key = json.dumps(parts, sort_keys=True)
        return self.directory / f"{hashlib.sha256(key.encode()).hexdigest()}.json"

    def read(self, path):
        return json.loads(path.read_text(encoding="utf-8")) if path.is_file() else None

    def write(self, path, entry):
        path.parent.mkdir(parents=True, exist_ok=True)
        partial = path.with_suffix(".tmp")
        partial.write_text(json.dumps(entry), encoding="utf-8")
        os.replace(partial, path)

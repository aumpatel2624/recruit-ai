"""Write dataset files and read and write JSON lines."""

import json


def write(path, data):
    path.parent.mkdir(parents=True, exist_ok=True)
    if isinstance(data, str):
        data = data.encode("utf-8")
    path.write_bytes(data)


def write_jsonl(path, records):
    write(path, "".join(json.dumps(r, separators=(",", ":")) + "\n" for r in records))


def read_jsonl(path):
    with open(path, encoding="utf-8") as handle:
        return [json.loads(line) for line in handle]

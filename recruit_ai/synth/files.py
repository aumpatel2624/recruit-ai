"""Deterministic file writing."""

import io
import json
import re
import zipfile
from pathlib import Path

from . import taxonomy as t

DEFAULT_OUT = Path(__file__).resolve().parents[2] / "data" / "synthetic"
ZIP_TIME = (t.AS_OF.year, t.AS_OF.month, t.AS_OF.day, 0, 0, 0)
W3C_TIME = f"{t.AS_OF.isoformat()}T00:00:00Z"


def normalise_zip(data):
    """Strip wall-clock timestamps from an Office (zip) document."""
    source = zipfile.ZipFile(io.BytesIO(data))
    target = io.BytesIO()
    with zipfile.ZipFile(target, "w") as out:
        for name in source.namelist():
            body = source.read(name)
            if name == "docProps/core.xml":
                body = re.sub(rb"(<dcterms:(?:created|modified)[^>]*>)[^<]*",
                              lambda m: m.group(1) + W3C_TIME.encode(), body)
            info = zipfile.ZipInfo(name, ZIP_TIME)
            info.compress_type = zipfile.ZIP_DEFLATED
            info.external_attr = 0o600 << 16
            out.writestr(info, body)
    return target.getvalue()


def office_bytes(document):
    """Serialise a python-docx Document or openpyxl Workbook reproducibly."""
    buffer = io.BytesIO()
    document.save(buffer)
    return normalise_zip(buffer.getvalue())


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

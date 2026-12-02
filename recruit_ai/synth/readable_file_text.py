"""All human-readable text of the files a dataset may hold."""

import io
import zipfile
from email import message_from_bytes, policy
from pathlib import Path
from xml.etree import ElementTree

from pypdf import PdfReader

TEXT_SUFFIXES = {".txt", ".json", ".jsonl", ".csv", ".md"}
PDF_DATE_KEYS = ("/CreationDate", "/ModDate")

# Word paragraphs, Excel shared and inline strings, Excel comments.
TEXT_CONTAINERS = ("p", "si", "is", "text")


def _office_text(data):
    parts = []
    with zipfile.ZipFile(io.BytesIO(data)) as archive:
        for name in archive.namelist():
            if not name.endswith((".xml", ".rels")):
                continue
            root = ElementTree.fromstring(archive.read(name))
            if name.endswith(".rels"):
                parts += [e.get("Target", "") for e in root if e.get("TargetMode") == "External"]
                continue
            for element in root.iter():
                # Every text node on its own, so nothing is missed ...
                if element.text and element.text.strip():
                    parts.append(element.text)
                # ... plus joined runs, so words split across runs are still found.
                if element.tag.rsplit("}", 1)[-1] in TEXT_CONTAINERS:
                    parts.append("".join(n.text or "" for n in element.iter()
                                         if n.tag.rsplit("}", 1)[-1] == "t"))
    return "\n".join(parts)


def _email_text(data):
    message = message_from_bytes(data, policy=policy.default)
    parts = []
    for part in message.walk():
        parts += [f"{k}: {v}" for k, v in part.items() if k.lower() != "content-type"]
        if part.is_multipart():
            continue
        if part.get_filename():
            parts.append(extract(part.get_filename(), part.get_payload(decode=True)))
        else:
            parts.append(part.get_content())
    return "\n".join(parts)


def _pdf_text(data):
    reader = PdfReader(io.BytesIO(data))
    parts = [page.extract_text() for page in reader.pages]
    parts += [str(v) for k, v in (reader.metadata or {}).items() if k not in PDF_DATE_KEYS]
    return "\n".join(parts)


def extract(name, data):
    """All human-readable text of a file. Unknown types are an error, not a pass."""
    suffix = Path(name).suffix.lower()
    if suffix in TEXT_SUFFIXES:
        return data.decode("utf-8")
    if suffix in (".docx", ".xlsx"):
        return _office_text(data)
    if suffix == ".pdf":
        return _pdf_text(data)
    if suffix == ".eml":
        return _email_text(data)
    raise ValueError(f"cannot scan file type: {name}")

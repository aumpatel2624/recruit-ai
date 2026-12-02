"""Fail if the generated output holds anything that looks like real contact data.

    python -m recruit_ai.synth.safety [directory]

Contact details must use reserved example domains and the fake 00000 phone
range. Names that must never appear are read from the file named by the
RECRUIT_AI_DENYLIST environment variable (one term per line). That file is kept
outside the repository; when the variable is unset the name check is skipped.
"""

import argparse
import io
import os
import re
import sys
import zipfile
from email import message_from_bytes, policy
from pathlib import Path
from xml.etree import ElementTree

from pypdf import PdfReader

from .files import DEFAULT_OUT

DENYLIST_ENV = "RECRUIT_AI_DENYLIST"
TEXT_SUFFIXES = {".txt", ".json", ".jsonl", ".csv", ".md"}

EMAIL = re.compile(r"[A-Za-z0-9._%+-]+@([A-Za-z0-9-]+(?:\.[A-Za-z0-9-]+)+)")
SAFE_DOMAIN = re.compile(r"(?:^|\.)example\.(?:com|org|net)$", re.IGNORECASE)
URL_HOST = re.compile(r"(?:https?://|www\.)([A-Za-z0-9.-]+)", re.IGNORECASE)
DATE = re.compile(r"\b\d{4}-\d{2}-\d{2}(?:[T ]\d{2}(?::\d{2})*)?")
PHONE = re.compile(r"(?<![\w.])\+?\(?\d(?:[\d \-().]{6,}\d)(?!\w)")
FAKE_PHONE = re.compile(r"(?:91)?00000\d{5}")
MIN_PHONE_DIGITS = 10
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


def load_denylist(path):
    terms = [line.strip() for line in Path(path).read_text(encoding="utf-8").splitlines()]
    terms = [x for x in terms if x and not x.startswith("#")]
    if not terms:
        raise ValueError(f"denylist is empty: {path}")
    return terms


def _term_pattern(term):
    """Whole-word match that tolerates any (or no) separator between words."""
    body = r"[\W_]*".join(re.escape(word) for word in term.split())
    return re.compile(rf"(?<![A-Za-z]){body}(?![A-Za-z])", re.IGNORECASE)


def findings(text, denylist=()):
    """Problems found in a piece of text, as short strings."""
    found = []
    for match in EMAIL.finditer(text):
        if not SAFE_DOMAIN.search(match.group(1)):
            found.append(f"email outside reserved domains: {match.group(0)}")
    for match in URL_HOST.finditer(text):
        if not SAFE_DOMAIN.search(match.group(1).rstrip(".")):
            found.append(f"URL outside reserved domains: {match.group(0)}")
    numbers = DATE.sub(" | ", EMAIL.sub(" | ", text))
    for match in PHONE.finditer(numbers):
        digits = re.sub(r"\D", "", match.group(0))
        if len(digits) >= MIN_PHONE_DIGITS and not FAKE_PHONE.fullmatch(digits):
            found.append(f"phone outside the fake range: {match.group(0)}")
    for number, term in enumerate(denylist, 1):
        if _term_pattern(term).search(text):
            # The term itself is not echoed, so logs stay shareable.
            found.append(f"denylisted term (denylist entry {number})")
    return found


def scan(directory, denylist=()):
    """Return (files scanned, [problem strings])."""
    paths = sorted(p for p in Path(directory).rglob("*") if p.is_file())
    problems = []
    for path in paths:
        text = f"{path.relative_to(directory)}\n{extract(path.name, path.read_bytes())}"
        problems += [f"{path}: {p}" for p in findings(text, denylist)]
    return len(paths), problems


def main():
    parser = argparse.ArgumentParser(prog="python -m recruit_ai.synth.safety", description=__doc__)
    parser.add_argument("directory", nargs="?", type=Path, default=DEFAULT_OUT)
    args = parser.parse_args()
    source = os.environ.get(DENYLIST_ENV)
    if source:
        denylist = load_denylist(source)
        print(f"name check: {len(denylist)} denylisted terms")
    else:
        denylist = []
        print(f"NOTICE: {DENYLIST_ENV} is not set; denylisted-name check SKIPPED")
    count, problems = scan(args.directory, denylist)
    for problem in problems:
        print(problem)
    if not count:
        print(f"FAIL: no files found under {args.directory}")
        return 1
    print(f"{'FAIL' if problems else 'OK'}: {count} files scanned, {len(problems)} problems")
    return 1 if problems else 0


if __name__ == "__main__":
    sys.exit(main())

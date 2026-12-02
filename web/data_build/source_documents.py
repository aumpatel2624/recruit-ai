"""A job-order source file as readable blocks, so the UI can show it beside the parsed record."""

import csv
import io
import json
from email import message_from_bytes, policy

from docx import Document
from openpyxl import load_workbook

SHOWN_HEADERS = ("From", "To", "Date", "Subject")


def _docx_lines(data):
    document = Document(io.BytesIO(data))
    lines = []
    for paragraph in document.paragraphs:
        text = paragraph.text.strip()
        if text:
            bullet = paragraph.style is not None and paragraph.style.name.startswith("List")
            lines.append(f"- {text}" if bullet else text)
    for table in document.tables:
        lines += [" | ".join(cell.text.strip() for cell in row.cells) for row in table.rows]
    return lines


def _email_blocks(data):
    message = message_from_bytes(data, policy=policy.default)
    headers = [f"{name}: {message[name]}" for name in SHOWN_HEADERS if message[name]]
    body = message.get_body(preferencelist=("plain",))
    blocks = [{"kind": "text", "title": "Email", "text": "\n".join(headers) + "\n\n"
               + (body.get_content().rstrip() if body else "")}]
    for part in message.iter_attachments():
        name = part.get_filename() or "attachment"
        if name.lower().endswith(".docx"):
            text = "\n".join(_docx_lines(part.get_payload(decode=True)))
        else:
            text = "(not shown: the parser reads Word attachments only)"
        blocks.append({"kind": "text", "title": f"Attachment {name}", "text": text})
    return blocks


def _cell(value):
    if value is None:
        return ""
    if hasattr(value, "isoformat"):
        return value.isoformat()[:10]
    return str(value)


def _trimmed(rows):
    """Drop empty rows and the empty columns at the right."""
    rows = [row for row in rows if any(row)]
    width = max((max(i for i, v in enumerate(row) if v) + 1 for row in rows), default=0)
    return [(row + [""] * width)[:width] for row in rows]


def _by_column(rows):
    """Turn a wide export on its side: one row per column name, one column per line."""
    numbered = [["column", *(f"line {n}" for n in range(2, len(rows) + 1))]]
    return numbered + [list(column) for column in zip(*rows)]


def _excel_blocks(path):
    workbook = load_workbook(path, data_only=True)
    return [{"kind": "table", "title": f"Sheet {sheet.title}",
             "rows": _trimmed([[_cell(v) for v in row]
                               for row in sheet.iter_rows(values_only=True)])}
            for sheet in workbook.worksheets]


def source_blocks(path):
    """[{kind: 'text', title, text} or {kind: 'table', title, rows}] of one source file."""
    suffix = path.suffix.lower()
    if suffix == ".eml":
        return _email_blocks(path.read_bytes())
    if suffix == ".xlsx":
        return _excel_blocks(path)
    text = path.read_text(encoding="utf-8-sig")
    if suffix == ".csv":
        return [{"kind": "table", "title": f"CSV export {path.name}, one column per line",
                 "rows": _by_column(_trimmed(list(csv.reader(io.StringIO(text)))))}]
    if suffix == ".json":
        return [{"kind": "text", "title": f"JSON export {path.name}",
                 "text": json.dumps(json.loads(text), indent=2, ensure_ascii=False)}]
    raise ValueError(f"unknown job-order source type: {path.name}")

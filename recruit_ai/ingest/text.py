"""Plain text from PDF, DOCX and TXT resumes."""

from pathlib import Path

from docx import Document
from docx.table import Table
from pypdf import PdfReader

SUFFIXES = (".pdf", ".docx", ".txt")


class NoText(ValueError):
    """The file holds no readable text, for example an image-only scan."""


def _blocks(container):
    """Paragraph texts in reading order, including the cells of layout tables."""
    for block in container.iter_inner_content():
        if isinstance(block, Table):
            seen = []
            for row in block.rows:
                for cell in row.cells:
                    if cell._tc not in seen:  # merged cells are reported repeatedly
                        seen.append(cell._tc)
                        yield from _blocks(cell)
        elif block.text.strip():
            bullet = block.style is not None and block.style.name.startswith("List")
            yield f"- {block.text}" if bullet else block.text


def _docx(path):
    document = Document(str(path))
    headers = [p.text for s in document.sections if not s.header.is_linked_to_previous
               for p in s.header.paragraphs if p.text.strip()]
    return "\n".join([*_blocks(document), *headers])


def _pdf(path):
    return "\n".join(page.extract_text() for page in PdfReader(str(path)).pages)


def _txt(path):
    return Path(path).read_bytes().decode("utf-8-sig", errors="replace")


def extract_text(path):
    suffix = Path(path).suffix.lower()
    readers = {".pdf": _pdf, ".docx": _docx, ".txt": _txt}
    if suffix not in readers:
        raise ValueError(f"unsupported file type: {suffix}")
    text = readers[suffix](path).replace("\x00", "")
    if not text.strip():
        raise NoText("no text layer found")
    return text

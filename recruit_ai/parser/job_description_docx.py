"""Read a job-description Word document."""

import io

from docx import Document


def read_jd(data):
    """Labelled values and bullet sections of a job-description document."""
    values, sections, section = {}, {}, None
    for paragraph in Document(io.BytesIO(data)).paragraphs:
        text, style = paragraph.text.strip(), paragraph.style.name
        if not text:
            continue
        if style.startswith("Heading"):
            section = text.casefold()
            if text.casefold().startswith("job description") and "-" in text:
                values["title"] = text.split("-", 1)[1].strip()
        elif style.startswith("List"):
            sections.setdefault(section, []).append(text)
        elif ":" in text:
            label, value = text.split(":", 1)
            values[label.strip().casefold()] = value.strip()
    return values, sections

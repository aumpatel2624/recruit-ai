"""Render a resume as a Word document."""

from docx import Document
from docx.shared import Pt

from .reproducible_office_bytes import office_bytes
from .resume_layouts import SIDEBAR_SECTIONS


def to_docx(rng, header, sections, layout):
    document = Document()
    normal = document.styles["Normal"].font
    normal.name = rng.choice(("Calibri", "Arial", "Georgia"))
    normal.size = Pt(9 if layout == "compact" else 10.5)
    document.core_properties.author = "synthetic generator"
    document.add_heading(header[0], level=0)
    document.add_paragraph(header[1])

    def emit(container, chosen):
        for _, heading, body in chosen:
            title = container.add_paragraph()
            title.add_run(heading.upper()).bold = True
            for line in body:
                if line.startswith("- "):
                    container.add_paragraph(line[2:], style="List Bullet")
                else:
                    container.add_paragraph(line)

    if layout == "sidebar":
        left, right = document.add_table(rows=1, cols=2).rows[0].cells
        emit(left, [s for s in sections if s[0] in SIDEBAR_SECTIONS])
        emit(right, [s for s in sections if s[0] not in SIDEBAR_SECTIONS])
    else:
        emit(document, sections)
    return office_bytes(document)

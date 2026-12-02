"""Render a resume as a PDF."""

import io

from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from .ocr_noise import _ocr_noise
from .resume_layouts import SIDEBAR_SECTIONS


class _Column:
    """A top-to-bottom text flow within a horizontal slice of the page."""

    def __init__(self, pages, x, width):
        self.pages, self.x, self.width = pages, x, width
        self.page, self.y = 0, A4[1] - 110

    def add(self, text, font, size, indent=0, jitter=0.0):
        for part in simpleSplit(text, font, size, self.width - indent):
            if self.y < 45:
                self.page, self.y = self.page + 1, A4[1] - 50
            while len(self.pages) <= self.page:
                self.pages.append([])
            self.pages[self.page].append((self.x + indent + jitter, self.y, part, font, size))
            self.y -= size * 1.35


def to_pdf(rng, header, sections, layout):
    scan = layout == "scan"
    if scan:
        regular, bold = "Courier", "Courier-Bold"
    else:
        regular, bold = rng.choice((("Helvetica", "Helvetica-Bold"), ("Times-Roman", "Times-Bold")))
    size = 8.5 if layout == "compact" else 9.5
    pages = [[]]
    full = A4[0] - 80
    if layout == "sidebar":
        columns = {True: _Column(pages, 30, 160), False: _Column(pages, 210, A4[0] - 240)}
    else:
        single = _Column(pages, 40, full - (20 if scan else 0))
        columns = {True: single, False: single}

    # Columns are drawn one after the other so extracted text stays readable.
    groups = ([True, False] if layout == "sidebar" else [None])
    for group in groups:
        for key, heading, body in sections:
            if group is not None and (key in SIDEBAR_SECTIONS) != group:
                continue
            column = columns[key in SIDEBAR_SECTIONS]
            column.y -= 6
            column.add(heading.upper(), bold, size + 1.5)
            for line in body:
                if scan:
                    column.add(_ocr_noise(rng, line), regular, size, jitter=rng.uniform(-3, 6))
                else:
                    column.add(line, regular, size, indent=8 if line.startswith("- ") else 0)

    buffer = io.BytesIO()
    pdf = canvas.Canvas(buffer, pagesize=A4, invariant=1)
    pdf.setTitle("Resume")
    for number, page in enumerate(pages):
        if scan:
            pdf.setFillGray(0.94)
            pdf.rect(0, 0, A4[0], A4[1], stroke=0, fill=1)
            pdf.setFillGray(0.55)
            for _ in range(350):
                pdf.circle(rng.uniform(0, A4[0]), rng.uniform(0, A4[1]),
                           rng.uniform(0.2, 0.9), stroke=0, fill=1)
            pdf.translate(A4[0] / 2, A4[1] / 2)
            pdf.rotate(rng.uniform(-1.3, 1.3))
            pdf.translate(-A4[0] / 2, -A4[1] / 2)
            pdf.setFillGray(0.15)
        if number == 0:
            pdf.setFont(bold, 18)
            pdf.drawString(40, A4[1] - 60, header[0])
            pdf.setFont(regular, 11)
            pdf.drawString(40, A4[1] - 80, header[1])
        for x, y, text, font, font_size in page:
            pdf.setFont(font, font_size)
            pdf.drawString(x, y, text)
        pdf.showPage()
    pdf.save()
    return buffer.getvalue()

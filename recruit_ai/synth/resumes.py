"""Render a hidden profile into a resume (PDF, DOCX or plain text)."""

import io
import textwrap

from docx import Document
from docx.shared import Pt
from reportlab.lib.pagesizes import A4
from reportlab.lib.utils import simpleSplit
from reportlab.pdfgen import canvas

from . import taxonomy as t
from .files import office_bytes

LAYOUTS = ("classic", "skills_first", "compact", "sidebar")
SIDEBAR_SECTIONS = ("Contact", "Skills", "Education", "Certifications", "Personal Details")

# Templates must not name any skill: a resume may only claim what its profile holds.
SINGLE = [
    "Delivered client work using {a} across several release cycles.",
    "Owned the {a} workstream for a {domain} customer.",
    "Improved turnaround time by about {pct}% through better use of {a}.",
    "Trained colleagues on {a} and documented the standard approach.",
    "Handled day-to-day responsibilities involving {a}.",
]
PAIR = [
    "Combined {a} and {b} to simplify a {domain} workflow.",
    "Worked hands-on with {a} and {b} in a team of {size}.",
    "Led a migration effort covering {a} as well as {b}.",
]
GENERIC = [
    "Mentored new joiners and reviewed their work.",
    "Prepared weekly status updates for project leadership.",
    "Coordinated with onshore and offshore teams on priorities.",
    "Received an internal recognition award for consistent delivery.",
]
DOMAINS = ["banking", "retail", "healthcare", "logistics", "insurance", "life sciences", "telecom"]
HEADINGS = {
    "Summary": ["Summary", "Professional Summary", "Profile"],
    "Skills": ["Skills", "Technical Skills", "Key Skills", "Core Competencies"],
    "Experience": ["Experience", "Work Experience", "Employment History"],
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()
PROTECTED_WORDS = {w.lower() for names in t.SKILLS.values() for n in names for w in n.split()}


def _date(value, style):
    if value is None:
        return "Present"
    year, month = value.split("-")
    if style == "numeric":
        return f"{month}/{year}"
    return f"{MONTHS[int(month) - 1]} {year}"


def _pay(rng, value):
    amount = f"{value:g}"
    return rng.choice((f"{amount} LPA", f"INR {amount} LPA", f"{amount} Lacs per annum"))


def _notice(rng, days):
    if days == 0:
        return rng.choice(("Immediate", "Immediate joiner", "Available immediately"))
    options = [f"{days} days", f"{days} Days"]
    if days % 30 == 0:
        options.append(f"{days // 30} month" + ("s" if days > 30 else ""))
    return rng.choice(options)


def _bullets(rng, profile):
    """Bullets per job; together they mention every skill in the profile."""
    queue = list(profile["skills"])
    rng.shuffle(queue)
    jobs = len(profile["history"])
    per_job = [[] for _ in range(jobs)]
    slot = 0
    while queue:
        word = lambda: rng.choice(t.SKILLS[queue.pop()])
        context = {"domain": rng.choice(DOMAINS), "pct": rng.choice((15, 20, 25, 30, 40)),
                   "size": rng.randint(4, 12)}
        if len(queue) > 1 and rng.random() < 0.6:
            context["a"], context["b"] = word(), word()
            per_job[slot % jobs].append(rng.choice(PAIR).format(**context))
        else:
            context["a"] = word()
            per_job[slot % jobs].append(rng.choice(SINGLE).format(**context))
        slot += 1
    for bullets in per_job:
        if len(bullets) < 2:
            bullets.extend(rng.sample(GENERIC, 2 - len(bullets)))
    return per_job


def content(rng, profile, layout):
    """Resume text as a header and a list of (heading, [lines])."""
    omits = profile["resume_omits"]
    city = profile["current_city"]
    contact = []
    if "email" not in omits:
        contact.append(f"Email: {profile['email']}")
    if "phone" not in omits:
        contact.append(f"Phone: {profile['phone']}")
    if "location" not in omits:
        contact.append(f"Location: {rng.choice(t.CITIES[city])}")
        if profile["preferred_cities"]:
            contact.append("Preferred locations: " + ", ".join(
                rng.choice(t.CITIES[c]) for c in profile["preferred_cities"]))
        if profile["open_to_relocate"]:
            contact.append(rng.choice(("Open to relocation", "Willing to relocate")))

    wording = [rng.choice(t.SKILLS[s]) for s in profile["skills"]]
    years = f"{profile['resume_stated_experience_years']:g}"
    summary = rng.choice((
        "{title} with {years} years of experience. Main strengths: {a} and {b}.",
        "{years}+ years in IT, currently working as {title}. Comfortable with {a} and {b}.",
        "Results-focused {title} ({years} yrs). Hands-on in {a}, {b}.",
    )).format(title=profile["headline"], years=years, a=wording[0], b=wording[1 % len(wording)])

    skill_lines = []
    if "skills_section" not in omits:
        if layout == "sidebar":
            skill_lines = wording
        elif rng.random() < 0.5:
            skill_lines = [", ".join(wording)]
        else:
            skill_lines = [" | ".join(wording[i:i + 4]) for i in range(0, len(wording), 4)]

    style = rng.choice(("short", "numeric"))
    experience = []
    for job, bullets in zip(profile["history"], _bullets(rng, profile)):
        span = f"{_date(job['start'], style)} - {_date(job['end'], style)}"
        experience.append(f"{job['title']}, {job['company']} ({span})")
        experience += [f"- {b}" for b in bullets]

    education = []
    if "education" not in omits:
        e = profile["education"]
        education = [f"{e['degree']}, {e['institution']}, {e['year']}"]

    details = []
    if "notice_period" not in omits:
        details.append(f"Notice period: {_notice(rng, profile['notice_period_days'])}")
    if "current_ctc" not in omits:
        details.append(f"Current CTC: {_pay(rng, profile['current_ctc_lpa'])}")
    if "expected_ctc" not in omits:
        details.append(f"Expected CTC: {_pay(rng, profile['expected_ctc_lpa'])}")

    named = {"Contact": contact, "Summary": [summary], "Skills": skill_lines,
             "Experience": experience, "Education": education,
             "Certifications": profile["certifications"], "Personal Details": details}
    order = ["Contact", "Summary", "Skills", "Experience", "Education", "Certifications",
             "Personal Details"]
    if layout == "skills_first":
        order = ["Contact", "Skills", "Personal Details", "Summary", "Experience",
                 "Certifications", "Education"]
    elif layout == "compact":
        order = ["Contact", "Personal Details", "Summary", "Experience", "Skills", "Education",
                 "Certifications"]
    sections = []
    for key in order:
        if named[key]:
            heading = rng.choice(HEADINGS[key]) if key in HEADINGS else key
            sections.append((key, heading, named[key]))
    return [profile["name"], profile["headline"]], sections


def _ocr_noise(rng, line):
    """Mimic OCR errors on ordinary prose; contact details and skills stay readable."""
    words = line.split(" ")
    for i, word in enumerate(words):
        if (word.isalpha() and word.islower() and len(word) > 4
                and word not in PROTECTED_WORDS and rng.random() < 0.12):
            old, new = rng.choice((("m", "rn"), ("l", "1"), ("o", "0"), ("e", "c")))
            words[i] = word.replace(old, new, 1)
    return " ".join(words)


def to_text(rng, header, sections, layout):
    if layout == "scan":
        lines = ["~ scanned copy ~", ""] + [h.upper() for h in header]
        for _, heading, body in sections:
            lines += ["", " ".join(heading.upper())]
            for line in body:
                for part in textwrap.wrap(line, 62, break_on_hyphens=False, break_long_words=False):
                    lines.append(" " * rng.randint(0, 5) + _ocr_noise(rng, part))
        return "\n".join(lines) + "\n"
    rule = rng.choice(("=", "-", "*"))
    lines = list(header)
    for _, heading, body in sections:
        lines.append("")
        if layout == "compact":
            lines.append(f"[{heading}]")
        else:
            lines += [heading.upper(), rule * len(heading)]
        lines += body
    return "\n".join(lines) + "\n"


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


def plan_format(rng, profile):
    """Choose file format and layout."""
    if "scan_layout" in profile["messy"]:
        return rng.choice(("pdf", "pdf", "pdf", "txt")), "scan"
    file_format = rng.choices(("pdf", "docx", "txt"), (45, 37, 18))[0]
    layouts = LAYOUTS[:3] if file_format == "txt" else LAYOUTS
    return file_format, rng.choice(layouts)


def render(rng, profile, file_format, layout):
    header, sections = content(rng, profile, layout)
    renderer = {"txt": to_text, "docx": to_docx, "pdf": to_pdf}[file_format]
    return renderer(rng, header, sections, layout)

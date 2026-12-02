"""Choose a resume's format and layout, and render it."""

from .docx_resume_rendering import to_docx
from .pdf_resume_rendering import to_pdf
from .resume_content import content
from .resume_layouts import LAYOUTS
from .text_resume_rendering import to_text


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

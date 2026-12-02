"""Write the report as JSON, as Markdown and into the README."""

import json
from pathlib import Path

from ...project_paths import ROOT
from ..rounded_numbers import rounded
from .readme_summary import insert
from .report_document import render

REPORT_JSON = ROOT / "data" / "evaluation" / "report.json"
REPORT_MARKDOWN = ROOT / "docs" / "evaluation.md"
README = ROOT / "README.md"


def _write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def saved_claude_section(path=REPORT_JSON):
    """The Claude section of the committed report if it holds a live run, else None."""
    path = Path(path)
    if not path.is_file():
        return None
    found = json.loads(path.read_text(encoding="utf-8"))["claude"]
    return found if "measured_on" in found else None


def write_report(report, json_path=REPORT_JSON, markdown_path=REPORT_MARKDOWN, readme=None):
    """Returns the paths written."""
    # round-trip first, so the Markdown is built from exactly what the JSON holds
    text = json.dumps(rounded(report), indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    stored = json.loads(text)
    files = {json_path: text, markdown_path: render(stored)}
    if readme:
        files[readme] = insert(Path(readme).read_text(encoding="utf-8"), stored)
    for path, content in files.items():
        _write(path, content)
    return list(files)

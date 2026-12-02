"""Write the report as JSON, as Markdown and into the README."""

import json
from pathlib import Path

from . import readme_summary
from .report_document import render

ROOT = Path(__file__).resolve().parents[2]
REPORT_JSON = ROOT / "data" / "evaluation" / "report.json"
REPORT_MARKDOWN = ROOT / "docs" / "evaluation.md"
README = ROOT / "README.md"
DECIMALS = 6  # also keeps long fractions from looking like phone numbers to the safety check


def _rounded(value):
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {k: _rounded(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [_rounded(v) for v in value]
    return value


def _write(path, text):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(text.encode("utf-8"))


def write_report(report, json_path=REPORT_JSON, markdown_path=REPORT_MARKDOWN, readme=None):
    """Returns the paths written."""
    # round-trip first, so the Markdown is built from exactly what the JSON holds
    text = json.dumps(_rounded(report), indent=1, ensure_ascii=False, allow_nan=False) + "\n"
    stored = json.loads(text)
    files = {json_path: text, markdown_path: render(stored)}
    if readme:
        files[readme] = readme_summary.insert(Path(readme).read_text(encoding="utf-8"), stored)
    for path, content in files.items():
        _write(path, content)
    return list(files)

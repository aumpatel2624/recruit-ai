"""Formatting of single values and tables for Markdown."""


def percent(value):
    return "-" if value is None else f"{value:.1%}"


def share(part, whole):
    return f"{part}/{whole} ({part / whole:.1%})" if whole else "-"


def decimal(value, places=3):
    return "-" if value is None else f"{value:.{places}f}"


def whole(value):
    """A rank or median: no trailing .0."""
    return "-" if value is None else f"{value:g}"


def milliseconds(seconds):
    return "-" if seconds is None else f"{1000 * seconds:.0f} ms"


def text(value):
    """A value read or wanted, safe inside a table cell."""
    if value is None:
        return "nothing"
    if isinstance(value, list):
        value = ", ".join(map(str, value)) or "empty list"
    return str(value).replace("|", "\\|").replace("\n", " ")


def table(header, rows):
    lines = [header, ["---"] * len(header), *rows]
    return "\n".join("| " + " | ".join(map(str, line)) + " |" for line in lines)

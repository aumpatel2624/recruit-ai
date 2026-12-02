"""Report section: job-order parser accuracy, synthetic and held-out."""

from .headline_markdown import parser_line
from .markdown_cells import share, table, text


def _fields(parsing):
    synthetic, heldout = parsing["synthetic"]["fields"], parsing["heldout"]["fields"]
    return table(
        ["Field", "Synthetic: all orders", "Synthetic: stated", "Held-out: all orders",
         "Held-out: stated"],
        [[f"`{name}`", *(cell for s in (synthetic[name], heldout[name]) for cell in (
            share(s["correct"], s["total"]), share(s["stated_correct"], s["stated_total"])))]
         for name in synthetic])


def _failures(heldout):
    """Wrong values of the held-out orders the parser did find."""
    missed = set(heldout["missed"])
    return table(
        ["Order", "Field", "Truth", "Read"],
        [[f["client_ref"], f"`{name}`", text(f["want"]), text(f["got"])]
         for name, score in heldout["fields"].items() for f in score["failures"]
         if f["client_ref"] not in missed])


def section(report):
    parsing = report["parsing"]
    heldout = parsing["heldout"]
    styles = table(
        ["Held-out style", "Orders found", "Stated values correct"],
        [[style, f"{s['found']} of {s['orders']}", share(s["stated_correct"], s["stated_total"])]
         for style, s in heldout["styles"].items()])
    return "\n\n".join([
        "## Job-order parser",
        f"Totals, {parser_line(report)}. Extra orders reported: synthetic "
        f"{parsing['synthetic']['extra']}, held-out {heldout['extra']}.",
        "An order is matched on source file and client reference; a missed order is wrong in "
        "every field. \"Stated\" counts only orders whose source gives a value, so a field absent "
        "on both sides cannot raise it.",
        _fields(parsing), "### Held-out by writing style", styles,
        "### Held-out orders not found",
        ", ".join(heldout["missed"]) or "None.",
        "Files the parser could not read, or found nothing in:",
        table(["File", "Parser reported"],
              [[f"`{p['file']}`", text(p["report"])] for p in heldout["problems"]]),
        "### Wrong values in the held-out orders that were found", _failures(heldout),
    ])

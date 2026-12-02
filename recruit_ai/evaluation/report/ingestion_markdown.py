"""Report section: resume ingestion accuracy."""

from .markdown_cells import decimal, share, table


def section(report):
    found = report["ingestion"]
    extraction = table(
        ["Field", "Resumes that state it", "Messy records among them", "Invented when omitted"],
        [[f"`{name}`", share(s["correct"], s["total"]),
          share(s["messy_correct"], s["messy_total"]), s["invented"]]
         for name, s in found["extraction"].items()])
    duplicates = table(
        ["De-duplication signal", "Pairs found", "Correct", "True pairs", "Precision", "Recall",
         "F1"],
        [[name, s["predicted"], s["correct"], s["actual"],
          decimal(s["precision"] if s["predicted"] else None), decimal(s["recall"]),
          decimal(s["f1"])] for name, s in found["duplicates"].items()])
    r = found["ranking"]
    return "\n\n".join([
        "## Resume ingestion",
        f"{found['records']} of {found['resumes']} resumes, extractor "
        f"{', '.join(found['extractors'])}, embedder `{found['embedder']}`. **There is no held-out "
        "resume set.** These resumes come from the generator whose layouts the extraction rules "
        "were written against, so the figures show coverage of those layouts only.",
        extraction, duplicates,
        f"Saved verdicts over {r['orders']} orders and {r['pairs']} pairs: agreement "
        f"{decimal(r['agreement'])}, strong precision {decimal(r['strong_precision'])}, strong "
        f"recall {decimal(r['strong_recall'])}.",
    ])

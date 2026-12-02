"""Report section: keyword, hybrid and embedding search."""

from recruit_ai.search.engine import MODES

from .headline_markdown import MODE_NAMES, query_table
from .markdown_cells import decimal, table


def _differences(summary):
    rows = []
    for kind, group in summary.items():
        for name, d in group["differences"].items():
            first, second = name.split(" - ")
            rows.append([kind, f"{MODE_NAMES[first]} minus {MODE_NAMES[second]}",
                         f"{d['difference']:+.3f}", f"{d['low']:+.3f} to {d['high']:+.3f}",
                         f"{d['better']} / {d['worse']} of {d['n']}",
                         "no" if d["low"] <= 0 <= d["high"] else "yes"])
    return table(["Queries", "Precision@10 difference", "Mean", "95% bootstrap interval",
                  "Queries better / worse", "Interval excludes zero"], rows)


def _per_query(queries):
    return table(
        ["Id", "Kind", "Query", "Relevant means true skills include", "Relevant people",
         *(f"P@10 {MODE_NAMES[m]}" for m in MODES), "Known skill alias in query"],
        [[q["query_id"], q["kind"], q["query"], ", ".join(q["relevant_skills"]),
          q["relevant_people"],
          *(decimal(q["modes"][m]["precision_at_10"], 1) for m in MODES),
          ", ".join(q["skill_aliases_named"]) or "-"] for q in queries])


def section(report):
    queries = report["queries"]
    summary = queries["summary"]
    exact = report["ingestion"]["retrieval"]
    naming = sum(bool(q["skill_aliases_named"]) for q in queries["queries"])
    failed = [q for q in queries["queries"] if not q["modes"]["hybrid"]["precision_at_10"]]
    kinds = [k for k in summary if k != "all"]
    parts = [
        "## Search: keyword, hybrid and embeddings",
        f"{summary['all']['queries']} hand-written queries, no filters, "
        f"embedder `{report['embedder']}`. A result is relevant when the person's **true** skills "
        "include every skill listed for the query. That is strict for vague queries, so the share "
        "of the top 10 from the intended role family is shown too. Capped recall divides by the "
        "relevant people that 20 places could hold. "
        f"{naming} of the queries still name a skill alias the parser knows.",
        f"### All held-out queries (random record: {decimal(summary['all']['chance'])})",
        query_table(report, "all"),
    ]
    for kind in kinds:
        parts += [f"### {kind.capitalize()} queries (random record: "
                  f"{decimal(summary[kind]['chance'])})", query_table(report, kind)]
    parts += [
        "### For comparison: queries made of skill names",
        "Each synthetic order's title and skills as the query; precision@10, relevant when the "
        "true skills cover the must-haves.",
        table(["Mode", "Precision@10"],
              [[MODE_NAMES[m], decimal(exact[m])] for m in MODES]
              + [["random record", decimal(exact["chance"])]]),
        "### Are the differences real?",
        _differences(summary),
        "Intervals come from resampling these queries, with no correction for making several "
        "comparisons. They say nothing about queries unlike them.",
        "### Every query", _per_query(queries["queries"]),
        "### Queries the default search failed",
        "\n".join(f"- {q['query_id']} \"{q['query']}\": none of the hybrid top 10 has "
                  f"{', '.join(q['relevant_skills'])}." for q in failed)
        or "None: every query had at least one relevant person in the hybrid top 10.",
    ]
    return "\n\n".join(parts)

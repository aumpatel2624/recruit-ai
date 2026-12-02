"""The evaluation summary inside the README, between two markers."""

from .headline_markdown import (claude_line, matching_table, paraphrase_line, parser_line,
                                query_table)

START, END = "<!-- evaluation:start -->", "<!-- evaluation:end -->"


def summary(report):
    data = report["data"]
    typed = report["matching"]["heldout_true_requirements"]["summary"]
    return "\n\n".join([
        f"Run of {report['generated_on']}, offline rule backend, {data['resumes']} synthetic "
        f"resumes. The held-out set ({data['heldout_orders']} job orders, "
        f"{data['heldout_queries']} search queries) was written by hand and never tuned against; "
        "its author had read parts of the code, and all of it is synthetic.",
        matching_table(report),
        "Read the recall figures narrowly: the matching checks use the thresholds of the rule that "
        "labels who is strong, so they do not test hiring judgement, and the typed-requirements "
        f"row rests on only {typed['strong_people']} strong people.",
        f"Parser, {parser_line(report)}.",
        f"Search on the held-out queries, `{report['embedder']}` embeddings:",
        query_table(report, "all"),
        paraphrase_line(report),
        "Offline backend: 0 model calls, 0 tokens, $0.00, because no language model is called. "
        f"{claude_line(report)}",
        "Full report, failures included: [docs/evaluation.md](docs/evaluation.md). The same "
        "numbers as JSON: `data/evaluation/report.json`.",
    ])


def insert(readme, report):
    """`readme` with the text between the markers replaced."""
    before, found, rest = readme.partition(START)
    _, closed, after = rest.partition(END)
    if not (found and closed):
        raise ValueError(f"the README needs the markers {START} and {END}")
    return f"{before}{START}\n{summary(report)}\n{END}{after}"

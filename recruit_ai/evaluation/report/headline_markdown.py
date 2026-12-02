"""The headline numbers, shared by the report and the README."""

from .markdown_cells import decimal, milliseconds, percent, share, table, whole

SETS = (("synthetic", "synthetic orders (same author as the rules)"),
        ("heldout_end_to_end", "held-out orders, parsed by the pipeline"),
        ("heldout_true_requirements", "held-out orders, requirements typed in by hand"))

MODE_NAMES = {"keyword": "keywords only", "hybrid": "hybrid (default)",
              "semantic": "embeddings only"}


def matching_table(report):
    rows = []
    for key, name in SETS:
        found = report["matching"][key]
        s, loop = found["summary"], found["loop"]
        rows.append([
            name, s["orders"], percent(s["recall_at_20_mean"]),
            f"{whole(s['first_strong_median_rank'])} / {decimal(s['first_strong_mrr'], 2)}",
            f"{s['first_strong_missing']} of {s['orders_with_a_strong_person']}",
            share(s["shortlist_strong"], s["shortlist_rows"]),
            share(s["shortlist_strong"], s["shortlist_strong_possible"]),
            share(s["shortlist_fit"], s["shortlist_rows"]),
            f"{loop['retries']} on {loop['orders_retried']} of {loop['ran']}",
            milliseconds(loop["seconds"]["p50"])])
    return table(["Job orders", "n", "Recall@20", "First strong: median rank where found / MRR",
                  "No strong in top 20", "Top-10 rows strong",
                  "Strong in top 10, of those that could fit", "Top-10 rows strong or partial",
                  "Loop retries", "Matching time (p50)"], rows)


def query_table(report, kind):
    group = report["queries"]["summary"][kind]
    rows = [[MODE_NAMES[mode], decimal(s["precision_at_10"]), decimal(s["family_precision_at_10"]),
             decimal(s["recall_at_20"]), decimal(s["capped_recall_at_20"]),
             decimal(s["reciprocal_rank"]), f"{s['nothing_relevant_in_top_10']} of {group['queries']}"]
            for mode, s in group["modes"].items()]
    return table(["Mode", "Precision@10", "Same role family@10", "Recall@20", "Capped recall@20",
                  "MRR", "Nothing relevant in top 10"], rows)


def parser_line(report):
    parts = []
    for key, name in (("synthetic", "synthetic"), ("heldout", "held-out")):
        found = report["parsing"][key]
        total = found["overall"]
        parts.append(f"{name}: {found['found']} of {found['orders']} orders found, "
                     f"{share(total['stated_correct'], total['stated_total'])} of stated values "
                     "read correctly")
    return "; ".join(parts)


def paraphrase_line(report):
    group = report["queries"]["summary"]["paraphrase"]
    scores = ", ".join(f"{MODE_NAMES[m]} {decimal(s['precision_at_10'])}"
                       for m, s in group["modes"].items())
    d = group["differences"]["hybrid - semantic"]
    return (f"Precision@10 on the {group['queries']} paraphrased queries: {scores}. Hybrid minus "
            f"embeddings only is {d['difference']:+.3f} (95% bootstrap interval {d['low']:+.3f} "
            f"to {d['high']:+.3f}).")


def claude_line(report):
    claude = report["claude"]
    if claude["status"] == "unverified":
        return "Claude backend: **unverified**, no job order was sent to a model."
    usage = claude["usage"]
    read = claude["extraction"]
    spent = read["usage"]
    return (f"Claude backend, live run of {claude['measured_on']}: matching "
            f"({claude['status']}) {len(claude['orders'])} orders, {usage['calls']} calls, "
            f"{usage['input_tokens']} input and {usage['output_tokens']} output tokens, "
            f"${usage['cost_usd']:.4f}; extraction ({read['status']}) {read['resumes']} resumes, "
            f"{spent['calls']} calls, {spent['input_tokens']} input and "
            f"{spent['output_tokens']} output tokens, ${spent['cost_usd']:.4f}. Costs are the "
            "SDK's estimate, not a bill.")

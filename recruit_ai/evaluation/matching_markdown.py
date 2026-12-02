"""Report section: job-order matching."""

from .headline_markdown import MODE_NAMES
from .markdown_cells import decimal, milliseconds, percent, share, table, whole


def _ranking_rows(name, s):
    return [name, percent(s["recall_at_20_mean"]), share(s["strong_found"], s["strong_people"]),
            f"{whole(s['first_strong_median_rank'])} / {decimal(s['first_strong_mrr'], 2)}",
            share(s["shortlist_strong"], s["shortlist_rows"]),
            share(s["shortlist_fit"], s["shortlist_rows"])]


def _comparison(found):
    rows = [_ranking_rows("matching loop", found["summary"])]
    if "ingestion_ranking" in found:
        rows.append(_ranking_rows("ranking saved at ingestion", found["ingestion_ranking"]))
    rows += [_ranking_rows(f"one search of title and skills, {MODE_NAMES[mode]}", s)
             for mode, s in found["search_baselines"].items()]
    return table(["Ranking", "Recall@20 (mean)", "Recall@20 (pooled)", "First strong: median / MRR",
                  "Top-10 rows strong", "Top-10 rows strong or partial"], rows)


def _order_rows(orders):
    return table(
        ["Order", "Style", "Status", "Strong people", "In top 20", "First strong rank",
         "Top 10: strong, fit, shown", "Rounds"],
        [[o["client_ref"], o["style"] or "-", o["status"].replace("_", " "), o["strong_people"],
          o["strong_found"] if o["strong_people"] else "-",
          o["first_strong_rank"] or ("none" if o["strong_people"] else "-"),
          f"{o['shortlist_strong']}, {o['shortlist_fit']}, {o['shortlist_rows']}", o["rounds"]]
         for o in orders])


def _loop_line(name, loop):
    seconds = loop["seconds"]
    return (f"- {name}: orders run {loop['ran']}, rounds {loop['rounds']}, retries "
            f"{loop['retries']} (orders retried {loop['orders_retried']}, cap "
            f"{loop['round_cap']} rounds), ended thin {loop['thin']}, not parsed "
            f"{loop['not_parsed']}, blocked for lack of a must-have skill {loop['blocked']}; "
            f"time per order p50 "
            f"{milliseconds(seconds['p50'])}, p95 {milliseconds(seconds['p95'])}, max "
            f"{milliseconds(seconds['max'])}.")


def section(report):
    matching = report["matching"]
    synthetic = matching["synthetic"]
    end, true = matching["heldout_end_to_end"], matching["heldout_true_requirements"]
    funnel = synthetic["funnel"]
    summary = true["summary"]
    return "\n\n".join([
        "## Job-order matching",
        "A **strong** person passes every criterion of the README's labelling rule on their true "
        "profile; **partial** misses narrowly. Recall@20 is the share of an order's strong people "
        "among the first 20 results, averaged over orders that have at least one (pooled: over "
        "all strong people). The loop shows 10 people; it was run with the list kept to 20, which "
        "changes no search or score. Precision counts the rows shown in the first 10.",
        "### Synthetic orders", _comparison(synthetic),
        f"Of all truly strong people, {share(funnel['strong_scored'], funnel['strong_people'])} "
        f"were scored by the loop at all; of all strong or partial people, "
        f"{share(funnel['fit_scored'], funnel['fit_people'])}.",
        "### Held-out orders",
        f"{summary['orders_with_a_strong_person']} of {summary['orders']} held-out orders have a "
        "truly strong person in the pool. The generator planted none for them, so recall and "
        f"first rank rest on {summary['strong_people']} strong people in all.",
        "**Parsed by the pipeline.** An order the parser does not find scores zero.",
        _order_rows(end["orders"]),
        "**Requirements typed in by hand** (parsing taken out of the measurement):",
        _comparison(true), _order_rows(true["orders"]),
        "### Retries and thin orders",
        "\n".join(_loop_line(name, matching[key]["loop"]) for key, name in (
            ("synthetic", "synthetic"), ("heldout_end_to_end", "held-out, parsed"),
            ("heldout_true_requirements", "held-out, typed requirements"))),
    ])

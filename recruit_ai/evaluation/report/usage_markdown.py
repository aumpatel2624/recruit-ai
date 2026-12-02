"""Report sections: latency, model calls and cost, and the Claude backend."""

from .markdown_cells import milliseconds, percent, share, table


def latency_and_cost(report):
    timings, usage = report["timings"], report["usage"]
    environment = report["environment"]
    parsed = timings["parsed_synthetic_orders"]
    rows = []
    for key, name in (("synthetic", "synthetic"), ("heldout_end_to_end", "held-out, parsed"),
                      ("heldout_true_requirements", "held-out, typed requirements")):
        s = report["matching"][key]["loop"]["seconds"]
        rows.append([name, s["n"], *(milliseconds(s[k]) for k in ("mean", "p50", "p95", "max"))])
    return "\n\n".join([
        "## Latency, model calls and cost",
        f"Measured once on {environment['system']} {environment['machine']}, "
        f"{environment['cpus']} CPUs, Python {environment['python']}. Times vary between machines "
        "and runs.",
        table(["Matching time per job order", "Orders", "Mean", "p50", "p95", "Max"], rows),
        f"- Parsing: {milliseconds(timings['parse_synthetic_seconds'] / parsed)} per order "
        f"({parsed} synthetic orders in {timings['parse_synthetic_seconds']:.2f} s).\n"
        f"- One-off, shared by all orders: ingesting {timings['resumes_added']} resumes took "
        f"{timings['ingest_seconds']:.1f} s "
        f"({milliseconds(timings['ingest_seconds'] / max(1, timings['resumes_added']))} each), "
        f"loading the embedder {timings['embedder_load_seconds']:.1f} s; "
        f"{timings['resumes_failed']} resumes failed.\n"
        "- Matching time starts with the database already read into memory. It excludes the "
        "recruiter's own time.",
        table(["Backend", "Model calls", "Input tokens", "Output tokens", "Cost",
               "Cost per job order"],
              [[f"{usage['backend']} (offline)", usage["calls"], usage["input_tokens"],
                usage["output_tokens"], f"${usage['cost_usd']:.2f}",
                f"${usage['cost_per_order_usd']:.2f}"]]),
        f"These are {usage['note']}",
    ])


def claude(report):
    found = report["claude"]
    command = f"```sh\n{found['command']}\n```"
    if found["status"] == "unverified":
        return "\n\n".join([
            "## Claude backend: unverified",
            f"Nothing is known about its matching quality, cost or speed: {found['reason']}",
            "This command reruns the evaluation, sends at most 3 job orders to the model and "
            "fills this section:", command,
        ])
    usage = found["usage"]
    both = (("claude", found["summary"], found["loop"]),
            ("rules, same orders", found["rules_on_the_same_orders"]["summary"],
             found["rules_on_the_same_orders"]["loop"]))
    parts = [
        f"## Claude backend: {found['status']}",
        f"Model `{found['model']}`, {len(found['orders'])} job orders: too few to compare quality.",
        table(["Backend", "Recall@20", "Top-10 rows strong", "Top-10 rows strong or partial",
               "Retries", "Time per order (p50)"],
              [[name, percent(s["recall_at_20_mean"]),
                share(s["shortlist_strong"], s["shortlist_rows"]),
                share(s["shortlist_fit"], s["shortlist_rows"]), loop["retries"],
                milliseconds(loop["seconds"]["p50"])] for name, s, loop in both]),
        table(["Order", "Calls", "Input tokens", "Output tokens", "Cost (SDK estimate)", "Time"],
              [[o["client_ref"], u["calls"], u["input_tokens"], u["output_tokens"],
                f"${u['cost_usd']:.4f}", milliseconds(o["seconds"])]
               for o in found["orders"] for u in [o["usage"]]]),
        f"In total {usage['calls']} calls, {usage['failures']} failed, {usage['fallbacks']} "
        f"steps fell back to the rules, ${usage['cost_usd']:.4f} "
        f"(${found['cost_per_order_usd']:.4f} per order).",
    ]
    if found["status"] == "incomplete":
        parts.append("**Part of these results came from the rule fallback; do not read them as "
                     "the model's.**")
    return "\n\n".join([*parts, command])

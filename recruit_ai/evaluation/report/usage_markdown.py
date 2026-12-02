"""Report section: latency, model calls and cost of the offline pipeline."""

from .markdown_cells import milliseconds, table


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

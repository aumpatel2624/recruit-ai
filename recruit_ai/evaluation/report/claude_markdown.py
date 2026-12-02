"""Report section: the Claude backends, side by side with the offline rules."""

from .markdown_cells import decimal, milliseconds, percent, share, table, text, whole

SHOWN = 15  # disagreement rows listed here; the JSON holds all


def _latency(spread):
    if not spread["n"]:
        return "no request answered"
    return (f"{spread['n']} answered requests, p50 {milliseconds(spread['p50'])}, "
            f"p95 {milliseconds(spread['p95'])}, max {milliseconds(spread['max'])}")


def _usage_line(found):
    usage = found["usage"]
    cached = (f" {usage['cache_hits']} answers came from the cache and add no tokens, cost "
              "or time." if usage["cache_hits"] else "")
    return (f"{usage['calls']} calls, {usage['failures']} failed, {usage['fallbacks']} fell back "
            f"to the rules, {usage['input_tokens']} input tokens (cache writes and reads "
            f"included), {usage['output_tokens']} output tokens, ${usage['cost_usd']:.4f}. "
            f"Request latency: {_latency(found['call_seconds'])}.{cached}")


def _failures(found):
    if not found["failures"]:
        return "Failures: none."
    return "Failures:\n\n" + table(
        ["Order or resume", "Task", "Reason"],
        [[f["order_id"] or f["candidate_id"], f["task"] or "extract", text(f["reason"])]
         for f in found["failures"]])


def _more(rows):
    left = len(rows) - SHOWN
    return f"\n\n{left} more in `data/evaluation/report.json`." if left > 0 else ""


def _value(name, value, truth):
    """One extracted value; long lists are shown as their difference from the answer key."""
    if value is None:
        return "nothing"
    if name in ("skills", "history") and truth is not None:
        read = [" ".join(map(str, v)) if isinstance(v, (list, tuple)) else v for v in value]
        want = [" ".join(map(str, v)) if isinstance(v, (list, tuple)) else v for v in truth]
        missing, extra = [v for v in want if v not in read], [v for v in read if v not in want]
        parts = [f"{kind} {text(found)}" for kind, found in
                 (("missing", missing), ("extra", extra)) if found]
        return "; ".join(parts) or "as the key"
    return text(value)


def _extraction(found):
    rows = [[f"`{name}`", s["claude"]["total"],
             share(s["claude"]["correct"], s["claude"]["total"]),
             share(s["rules"]["correct"], s["rules"]["total"]),
             f"{s['claude']['invented']} / {s['rules']['invented']}"]
            for name, s in found["fields"].items()]
    differ = found["disagreements"]
    parts = [
        f"### Resume extraction: {found['status']}",
        f"Model `{found['model']}`, the first {found['resumes']} resume files by name "
        f"({found['messy']} of them deliberately messy); {found['answered_by_model']} were read "
        "by the model. Name, email, phone, cities and relocation are read locally by both "
        "backends and are not compared. The header block, which holds the name and the "
        "headline line, is not sent, so the model can only take a headline from the body.",
        table(["Field", "Resumes that state it", "Claude correct", "Rules correct",
               "Invented when omitted: Claude / rules"], rows),
        _usage_line(found),
    ]
    if differ:
        parts.append(f"{len(differ)} fields were read differently, or wrongly by both:")
        parts.append(table(
            ["Resume", "Field", "Answer key", "Rules", "Claude", "Right"],
            [[d["candidate_id"], f"`{d['field']}`",
              "not stated" if d["truth"] is None else text(d["truth"]),
              _value(d["field"], d["rules"], d["truth"]),
              _value(d["field"], d["claude"], d["truth"]),
              " and ".join(n for n in ("rules", "claude") if d[f"{n}_right"]) or "neither"]
             for d in differ[:SHOWN]]) + _more(differ))
    else:
        parts.append("The two backends read every compared field the same way and correctly.")
    return [*parts, _failures(found)]


def _qualified(side):
    truth = side["qualified_by_truth"]
    return f"{truth['strong']} / {truth['partial']} / {truth['poor']}"


def _totals(compared, side):
    return {name: sum(o[side][name] for o in compared)
            for name in ("scored", "shortlist_rows", "shortlist_strong")}


def _list_lengths(compared):
    """Precision counts shown rows, so lists of different length need saying so."""
    model, offline = (_totals(compared, side) for side in ("claude", "rules"))
    return (f"Read the share of strong rows with the list lengths. Claude scored "
            f"{model['scored']} people and showed {model['shortlist_rows']} top-10 rows, "
            f"{model['shortlist_strong']} of them strong; the rules scored {offline['scored']} "
            f"and showed {offline['shortlist_rows']}, {offline['shortlist_strong']} strong.")


def _not_exercised(found):
    missing = []
    if not found["loop"]["retries"]:
        missing.append("no order needed a second round, so Claude never rewrote a search")
    if not found["loop"]["thin"]:
        missing.append("no order ended thin, so Claude never wrote external search strings")
    return [f"**Not exercised live:** {'; '.join(missing)}."] if missing else []


def _matching(found):
    both = (("claude", found["summary"], found["loop"]),
            ("rules, same orders", found["rules_on_the_same_orders"]["summary"],
             found["rules_on_the_same_orders"]["loop"]))
    compared = found["comparison"]
    differ = [dict(d, client_ref=o["client_ref"]) for o in compared for d in o["verdicts_differ"]]
    vetoes = [dict(v, client_ref=o["client_ref"]) for o in compared for v in o["vetoes"]]
    parts = [
        f"### Job-order matching: {found['status']}",
        f"Model `{found['model']}`, the first {len(found['orders'])} job orders of the queue: "
        "too few to compare quality.",
        table(["Backend", "Recall@20", "Top-10 rows strong", "Top-10 rows strong or partial",
               "Retries", "Time per order (p50)"],
              [[name, percent(s["recall_at_20_mean"]),
                share(s["shortlist_strong"], s["shortlist_rows"]),
                share(s["shortlist_fit"], s["shortlist_rows"]), loop["retries"],
                milliseconds(loop["seconds"]["p50"])] for name, s, loop in both]),
        _list_lengths(compared),
        *_not_exercised(found),
        table(["Order", "Backend", "Rounds", "Scored", "Qualified / target",
               "Qualified: truly strong / partial / poor", "Recall@20 (strong people)",
               "First strong rank", "Top 10: strong, fit, shown"],
              [[o["client_ref"], name, s["rounds"], s["scored"],
                f"{s['qualified']} / {s['target']}", _qualified(s),
                f"{decimal(s['recall_at_20'], 2)} ({s['strong_people']})",
                whole(s["first_strong_rank"]),
                f"{s['shortlist_strong']}, {s['shortlist_fit']}, {s['shortlist_rows']}"]
               for o in compared for name in ("claude", "rules") for s in [o[name]]]),
        table(["Order", "Calls", "Input tokens", "Output tokens", "Cost (SDK estimate)", "Time"],
              [[o["client_ref"], u["calls"], u["input_tokens"], u["output_tokens"],
                f"${u['cost_usd']:.4f}", milliseconds(o["seconds"])]
               for o in found["orders"] for u in [o["usage"]]]),
        _usage_line(found) + f" ${found['cost_per_order_usd']:.4f} per order.",
        "#### Disagreements",
        table(["Order", "Top 10 shared", "Scored by both", "Qualify verdict differs",
               "Must-have evidence rejected by Claude"],
              [[o["client_ref"], f"{o['top10_shared']} of {o['claude']['shortlist_rows']}",
                o["scored_by_both"], len(o["verdicts_differ"]), len(o["vetoes"])]
               for o in compared]),
    ]
    if differ:
        parts.append(table(
            ["Order", "Candidate", "Truly", "Rules score, qualifies",
             "Claude score, qualifies", "Claude's first gap"],
            [[d["client_ref"], d["candidate_id"], d["truth"],
              f"{d['rules_score']}, {'yes' if d['rules_qualifies'] else 'no'}",
              f"{d['claude_score']}, {'yes' if d['claude_qualifies'] else 'no'}",
              text(d["claude_gaps"][0] if d["claude_gaps"] else None)]
             for d in differ[:SHOWN]]) + _more(differ))
    if vetoes:
        parts.append(table(
            ["Order", "Candidate", "Truly", "Skills Claude found unsupported"],
            [[v["client_ref"], v["candidate_id"], v["truth"], text(v["unsupported"])]
             for v in vetoes[:SHOWN]]) + _more(vetoes))
    return [*parts, _failures(found)]


def section(report):
    found = report["claude"]
    command = f"```sh\n{found['command']}\n```"
    if found["status"] == "unverified":
        return "\n\n".join([
            "## Claude backend: unverified",
            f"Nothing is known about its matching quality, cost or speed: {found['reason']}",
            "This command reruns the evaluation, sends at most 20 resumes and 3 job orders to "
            "the model and fills this section:", command,
        ])
    credential = found.get("credential")
    parts = [
        f"## Claude backend: {found['status']}",
        f"Live run of {found['measured_on']} through the Claude Agent SDK"
        + (f", credential from `{credential}`" if credential else "") + ".",
        "**Cost basis:** the Agent SDK's own estimate (`total_cost_usd`). With a subscription "
        "OAuth token it is not an amount that was billed; the run draws on the subscription.",
        *_extraction(found["extraction"]),
        *_matching(found),
        "Replayable traces of both backends: `data/evaluation/claude_traces/`.",
    ]
    if "incomplete" in (found["status"], found["extraction"]["status"]):
        parts.append("**Part of these results came from the rule fallback; do not read them as "
                     "the model's.**")
    return "\n\n".join([*parts, command])

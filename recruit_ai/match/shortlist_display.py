"""Print one order's shortlist, decisions and external searches."""

from .recruiter_decisions import order, status


def _show(out, name):
    result = order(out, name)
    states = status(out, result)
    brief = result["brief"]
    print(f"{result['order_id']}  {result['client']}  {brief['title']}"
          f"{'  [VMS]' if result['vms'] else ''}")
    print(f"must have: {', '.join(brief['must_have'] or [])}")
    print(f"{result['qualified']}/{result['target']} qualified, {result['scored']} scored in "
          f"{len(result['rounds'])} rounds ({result['stop_reason']})")
    for entry in result["shortlist"]:
        state, event = states[entry["candidate_id"]]
        who = f" by {event['data']['by']}" if event else ""
        print(f"{entry['rank']:>2}. {entry['candidate_id']}  score {entry['score']}  "
              f"{'qualified' if entry['qualifies'] else 'stretch'}  [{state}{who}]  "
              f"{entry['headline'] or ''}")
        print(f"    reasons: {'; '.join(entry['reasons'])}")
        if entry["gaps"]:
            print(f"    gaps: {'; '.join(entry['gaps'])}")
    if result["external"]:
        searches = result["external"]
        print("internal match is thin; searches to run by hand:")
        print(f"  LinkedIn: {searches['linkedin']['boolean']}")
        if searches["linkedin"]["location_filter"]:
            print(f"    location filter: {searches['linkedin']['location_filter']}")
        print("  Naukri: " + "; ".join(f"{k}={v}" for k, v in searches["naukri"].items()
                                       if v not in (None, [], False)))

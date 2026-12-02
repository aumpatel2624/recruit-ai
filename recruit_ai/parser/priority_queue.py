"""Priority order: VMS first, then stated urgency, deadline, age and reference."""

LAST = "9999-99-99"  # sorts after every ISO date


def sort_key(order):
    return (not order.vms, not order.value("stated_urgent"),
            order.value("deadline") or LAST,
            not order.value("immediate_joiner"),
            order.value("received_on") or LAST,
            order.order_id)


def build_queue(orders):
    return [{
        "position": position, "order_id": o.order_id, "vms": o.vms, "urgent": o.urgent,
        "urgency_reasons": o.urgency_reasons, "deadline": o.value("deadline"),
        "immediate_joiner": o.value("immediate_joiner"),
        "received_on": o.value("received_on"), "client": o.value("client"),
        "title": o.value("title"),
    } for position, o in enumerate(sorted(orders, key=sort_key), 1)]

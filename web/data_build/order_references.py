"""The short reference of a job order, used in URLs and file names."""

import re


def order_reference(order_id):
    """'email/EM-01.eml#QUE-6279' becomes 'QUE-6279'."""
    reference = order_id.rsplit("#", 1)[-1]
    if not re.fullmatch(r"[A-Za-z0-9_~-]+", reference):
        raise ValueError(f"reference is not safe in a URL: {order_id}")
    return reference


def unique_references(order_ids):
    """{order_id: reference}; two orders may not share one."""
    references = {order_id: order_reference(order_id) for order_id in order_ids}
    if len(set(references.values())) != len(references):
        raise ValueError("two job orders share a reference")
    return references

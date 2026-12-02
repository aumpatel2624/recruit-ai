"""Measure how long a call takes."""

import time


def timed(call):
    """(result, seconds) of a call."""
    started = time.monotonic()
    result = call()
    return result, time.monotonic() - started

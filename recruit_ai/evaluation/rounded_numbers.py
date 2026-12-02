"""Floats of committed evaluation output, cut to a fixed number of decimals."""

DECIMALS = 6  # also keeps long fractions from looking like phone numbers to the safety check


def rounded(value):
    if isinstance(value, float):
        return round(value, DECIMALS)
    if isinstance(value, dict):
        return {k: rounded(v) for k, v in value.items()}
    if isinstance(value, (list, tuple)):
        return [rounded(v) for v in value]
    return value

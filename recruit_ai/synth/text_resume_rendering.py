"""Render a resume as plain text."""

import textwrap

from .ocr_noise import _ocr_noise


def to_text(rng, header, sections, layout):
    if layout == "scan":
        lines = ["~ scanned copy ~", ""] + [h.upper() for h in header]
        for _, heading, body in sections:
            lines += ["", " ".join(heading.upper())]
            for line in body:
                for part in textwrap.wrap(line, 62, break_on_hyphens=False, break_long_words=False):
                    lines.append(" " * rng.randint(0, 5) + _ocr_noise(rng, part))
        return "\n".join(lines) + "\n"
    rule = rng.choice(("=", "-", "*"))
    lines = list(header)
    for _, heading, body in sections:
        lines.append("")
        if layout == "compact":
            lines.append(f"[{heading}]")
        else:
            lines += [heading.upper(), rule * len(heading)]
        lines += body
    return "\n".join(lines) + "\n"

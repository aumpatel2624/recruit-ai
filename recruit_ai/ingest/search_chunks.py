"""Cut a profile and its redacted resume into the chunks that are indexed."""

CHUNK_CHARS = 900


def chunks_of(profile, text):
    """A summary of the extracted fields, then the redacted resume in pieces."""
    value = profile.value
    summary = [value("headline") or "",
               f"Experience: {value('experience_years'):g} years"
               if value("experience_years") is not None else "",
               "Skills: " + ", ".join(value("skills") or [])]
    chunks, current = ["\n".join(filter(None, summary))], ""
    for line in (text or "").splitlines():
        if current and (line.startswith("## ") or len(current) + len(line) > CHUNK_CHARS):
            if len(current.splitlines()) > 1:
                chunks.append(current)
                current = ""
        current = f"{current}\n{line}" if current else line
    return chunks + ([current] if current else [])

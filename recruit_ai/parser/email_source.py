"""Forwarded email chains with one Word job description per role."""

import io
import re
from email import message_from_bytes, policy

from docx import Document

from . import rules
from .records import Field

FORWARD_MARKER = re.compile(r"^[ \t>]*-{3,}\s*(?:Forwarded|Original) [Mm]essage\s*-{3,}[ \t]*$", re.M)
HEADER_LINE = re.compile(r"^(From|Date|Sent|Subject|To|Cc):\s*(.*)$", re.I)
ROLE_LINE = re.compile(r"^\s*(\d+)[).]\s+(.+?)\s+\[Ref:?\s+([^\]]+?)\s*\]\s*$")
SIGN_OFF = re.compile(r"^(?:(?:warm |best |kind )?regards|thanks|thank you|sincerely)\s*,?\s*$", re.I)
DISCLAIMER = re.compile(r"^\s*(?:DISCLAIMER|CONFIDENTIALITY NOTICE)\b", re.I)


def unwrap(body):
    """(innermost headers, innermost text, forward depth)."""
    segments = FORWARD_MARKER.split(body)
    lines = segments[-1].strip("\n").splitlines()
    headers = {}
    if len(segments) > 1:
        while lines and (match := HEADER_LINE.match(lines[0])):
            headers[match.group(1).lower()] = match.group(2).strip()
            lines.pop(0)
    return headers, "\n".join(lines).strip("\n"), len(segments) - 1


def strip_noise(text):
    """(message, signature lines, number of disclaimer lines)."""
    lines = text.splitlines()
    end = next((i for i, line in enumerate(lines) if DISCLAIMER.match(line)), len(lines))
    disclaimer = len(lines) - end
    lines = lines[:end]
    sign = next((i for i in reversed(range(len(lines))) if SIGN_OFF.match(lines[i].strip())), None)
    if sign is None:
        return "\n".join(lines).rstrip(), [], disclaimer
    signature = [x.strip() for x in lines[sign + 1:] if x.strip()]
    return "\n".join(lines[:sign]).rstrip(), signature, disclaimer


def split_roles(message):
    """One dict per numbered role: its title, reference and indented detail lines."""
    roles, current = [], None
    for line in message.splitlines():
        if match := ROLE_LINE.match(line):
            current = {"number": match.group(1), "title": match.group(2),
                       "ref": match.group(3), "lines": []}
            roles.append(current)
        elif current is not None and line[:1] in (" ", "\t") and line.strip():
            current["lines"].append(line.strip())
        elif line.strip():
            current = None
    return roles


def read_jd(data):
    """Labelled values and bullet sections of a job-description document."""
    values, sections, section = {}, {}, None
    for paragraph in Document(io.BytesIO(data)).paragraphs:
        text, style = paragraph.text.strip(), paragraph.style.name
        if not text:
            continue
        if style.startswith("Heading"):
            section = text.casefold()
            if text.casefold().startswith("job description") and "-" in text:
                values["title"] = text.split("-", 1)[1].strip()
        elif style.startswith("List"):
            sections.setdefault(section, []).append(text)
        elif ":" in text:
            label, value = text.split(":", 1)
            values[label.strip().casefold()] = value.strip()
    return values, sections


def _role_values(lines):
    values = {}
    for line in lines:
        label, colon, value = line.partition(":")
        key = label.strip().casefold()
        if colon and key in ("positions", "experience", "location", "budget", "priority"):
            values[key] = value.strip()
        elif rules.joining(line)[0] is not None:
            values["joining"] = line
    return values


def _client(signature, subject, jds):
    for line in signature:
        match = re.match(r"(?:Hiring Manager|Talent Acquisition|Delivery Manager)\s*,\s*(.+)", line)
        if match:
            return Field.of(match.group(1).strip(), "client signature")
    for name, values, _ in jds:
        if values.get("client"):
            return Field.of(values["client"], f"attachment:{name}")
    parts = subject.split(" - ")
    return Field.of(parts[-1].strip() if len(parts) >= 3 else None, "client subject")


def _fields(role, client, received, jd):
    body = _role_values(role["lines"])
    name, values, sections = jd if jd else (None, {}, {})
    attached = f"attachment:{name}"

    def pick(key, jd_key, convert):
        """The email body wins; the attachment fills what the body leaves out."""
        value = convert(body.get(key))
        if value is not None:
            return Field.of(value, "email body", body[key])
        value = convert(values.get(jd_key)) if jd_key else None
        return Field.of(value, attached, values.get(jd_key)) if value is not None else Field()

    location = re.fullmatch(r"(.*?)\s*(?:\((\w+)\))?", body.get("location", ""))
    place, mode = location.group(1), location.group(2)
    if place.casefold() == "remote":
        place, mode = "", "remote"
    low = pick("experience", "experience", lambda v: rules.experience(v)[0])
    high = pick("experience", "experience", lambda v: rules.experience(v)[1])
    immediate, close, notice = rules.joining(body.get("joining"))
    wording = body.get("joining")
    return {
        "client": client,
        "client_ref": Field.of(role["ref"], "email body"),
        "title": Field.of(role["title"], "email body"),
        "positions": pick("positions", "open positions", rules.integer),
        "must_have": rules.skills(sections.get("mandatory skills"), attached),
        "good_to_have": rules.skills(sections.get("good to have"), attached),
        "min_experience_years": low,
        "max_experience_years": high,
        "city": (rules.city(place, "email body") if place
                 else rules.city(values.get("location"), attached)),
        "work_mode": (rules.work_mode(mode, "email body") if mode
                      else rules.work_mode(values.get("work mode"), attached)),
        "budget_max_lpa": pick("budget", None, rules.budget_lpa),
        "immediate_joiner": Field.of(immediate, "email body", wording),
        "close_within_days": Field.of(close, "email body", wording),
        "max_notice_days": Field.of(notice, "email body", wording),
        "stated_urgent": pick("priority", None, rules.priority),
        "received_on": received,
    }


def parse(path, file, trace):
    message = message_from_bytes(path.read_bytes(), policy=policy.default)
    part = message.get_body(("plain",))
    if part is None:
        raise ValueError("email has no plain-text body")
    headers, inner, depth = unwrap(part.get_content().replace("\r\n", "\n"))
    trace.emit("email.unwrap", f"unwrapped {depth} forward level(s)", source_file=file,
               depth=depth, subject=headers.get("subject") or str(message["Subject"]))

    text, signature, disclaimer = strip_noise(inner)
    trace.emit("email.denoise", "removed signature and disclaimer", source_file=file,
               signature_lines=len(signature), disclaimer_lines=disclaimer)

    jds = []
    for attachment in message.iter_attachments():
        name = attachment.get_filename() or "unnamed"
        if not name.lower().endswith(".docx"):
            trace.emit("email.attachment", f"ignored non-DOCX attachment {name}",
                       source_file=file, level="warning", attachment=name)
            continue
        try:
            values, sections = read_jd(attachment.get_payload(decode=True))
        except Exception as error:  # a damaged attachment must not lose the email
            trace.emit("email.attachment", f"cannot read {name}", source_file=file,
                       level="warning", attachment=name, error=type(error).__name__)
            continue
        jds.append((name, values, sections))
        trace.emit("email.attachment", f"read {name}", source_file=file, attachment=name,
                   reference=values.get("reference"))

    roles = split_roles(text)
    trace.emit("email.split", f"found {len(roles)} role(s)", source_file=file,
               level="info" if roles else "warning", references=[r["ref"] for r in roles])

    subject = headers.get("subject") or str(message["Subject"] or "")
    client = _client(signature, subject, jds)
    sent = headers.get("date") or headers.get("sent")
    received = rules.date_field(rules.named_date(sent, "%a, %d %b %Y at %H:%M"),
                                "forwarded Date header")
    if received.value is None and message["Date"] is not None and message["Date"].datetime:
        received = rules.date_field(message["Date"].datetime.date(), "Date header")

    orders, used = [], set()
    for role in roles:
        jd = next((j for j in jds if j[1].get("reference") == role["ref"]), None)
        order = rules.build_order(file, "email", f"role {role['number']}",
                                  _fields(role, client, received, jd))
        if jd is None:
            trace.emit("email.match", f"no job description for {role['ref']}",
                       source_file=file, order_id=order.order_id, level="warning")
        else:
            used.add(jd[0])
            trace.emit("email.match", f"matched {jd[0]}", source_file=file,
                       order_id=order.order_id, attachment=jd[0])
        orders.append(order)
    for name, _, _ in jds:
        if name not in used:
            trace.emit("email.match", f"{name} matches no role in the email",
                       source_file=file, level="warning", attachment=name)
    return orders

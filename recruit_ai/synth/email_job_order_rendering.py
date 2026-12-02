"""Render job orders as forwarded emails with Word job descriptions."""

import datetime as dt
from email.message import EmailMessage

from docx import Document

from .candidate_vocabulary import FIRST_NAMES, SURNAME_HEADS, SURNAME_TAILS
from .firm_vocabulary import FORWARDERS, RECRUITERS, STAFFING_DOMAIN, STAFFING_FIRM
from .job_order_wording import _wording, experience_text, notice_text
from .reference_date import AS_OF
from .reproducible_office_bytes import office_bytes

RESPONSIBILITIES = [
    "Own deliverables from requirement to release.",
    "Work closely with the client's business and technology teams.",
    "Document decisions and hand over knowledge to the wider team.",
    "Participate in planning, review and retrospective meetings.",
    "Raise risks early and propose practical fixes.",
]

DISCLAIMER = (
    "DISCLAIMER: This e-mail and any attachments are confidential and intended solely for the\n"
    "addressee. If you received it in error, please delete it and notify the sender. All parties\n"
    "and details in this message are fictional and generated for a software demonstration."
)

INTERNAL_LINES = [
    "Please do not disclose the client budget to candidates.",
    "Check our existing database before going to the job boards.",
    "Do not share the client name until the first screening call is done.",
    "Send me the first set of profiles in the usual tracker format.",
    "Avoid profiles we already submitted to this client last quarter.",
]


def _jd_docx(rng, job):
    document = Document()
    document.core_properties.author = "synthetic generator"
    document.add_heading(f"Job Description - {job['title']}", level=1)
    for label, value in (
        ("Client", job["client"]), ("Reference", job["client_ref"]),
        ("Experience", experience_text(job)), ("Location", job["city"]),
        ("Work mode", job["work_mode"].title()), ("Open positions", job["positions"]),
    ):
        document.add_paragraph(f"{label}: {value}")
    for heading, items in (
        ("Mandatory skills", _wording(rng, job["must_have"])),
        ("Good to have", _wording(rng, job["good_to_have"])),
        ("Responsibilities", rng.sample(RESPONSIBILITIES, 3)),
    ):
        document.add_heading(heading, level=2)
        for item in items:
            document.add_paragraph(item, style="List Bullet")
    return office_bytes(document)


def render_email(rng, jobs, number):
    """Client writes to the account manager, who forwards to a recruiter."""
    client, slug = jobs[0]["client"], jobs[0]["client_slug"]
    manager = f"{rng.choice(FIRST_NAMES)} {rng.choice(SURNAME_HEADS)}{rng.choice(SURNAME_TAILS)}"
    manager_email = f"{manager.lower().replace(' ', '.')}@{slug}.example.com"
    forwarder, recruiter = rng.choice(FORWARDERS), rng.choice(RECRUITERS)
    address = lambda n: f"{n.lower().replace(' ', '.')}@{STAFFING_DOMAIN}"
    urgent = any(j["urgent"] for j in jobs)
    day = AS_OF - dt.timedelta(days=rng.randint(1, 20))
    sent = dt.datetime(day.year, day.month, day.day, rng.randint(9, 17), rng.randint(0, 59),
                       tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    topic = jobs[0]["title"] if len(jobs) == 1 else f"{len(jobs)} open roles"
    subject = f"{'URGENT: ' if urgent else ''}Requirement - {topic} - {client}"

    lines = [f"Hi {recruiter.split()[0]},", "",
             rng.choice(("Please see the requirement below.", "New one from the client, details below.",
                         "Forwarding the mail below, JD attached."))]
    lines += rng.sample(INTERNAL_LINES, 2)
    lines += ["", "Thanks,", forwarder, f"Account Manager | {STAFFING_FIRM}", "",
              "---------- Forwarded message ---------",
              f"From: {manager} <{manager_email}>",
              f"Date: {(sent - dt.timedelta(hours=3)).strftime('%a, %d %b %Y at %H:%M')}",
              f"Subject: {subject}",
              f"To: {forwarder} <{address(forwarder)}>", "",
              f"Hello {forwarder.split()[0]},", "",
              "We have the following opening(s). Detailed JD is attached for each role.", ""]
    for index, job in enumerate(jobs, 1):
        place = "Remote" if job["work_mode"] == "remote" else f"{job['city']} ({job['work_mode']})"
        priority = "URGENT - top priority" if job["urgent"] else "Normal priority"
        lines += [f"{index}) {job['title']} [Ref {job['client_ref']}]",
                  f"   Positions: {job['positions']}",
                  f"   Experience: {experience_text(job)}",
                  f"   Location: {place}",
                  f"   Budget: up to {job['budget_max_lpa']} LPA",
                  f"   {notice_text(rng, job)}",
                  f"   Priority: {priority}", ""]
    lines += ["Kindly share suitable profiles.", "", "Regards,", manager,
              f"Hiring Manager, {client}", f"Phone: +91 00000 {90000 + number:05d}", "", DISCLAIMER]

    message = EmailMessage()
    message["From"] = f"{forwarder} <{address(forwarder)}>"
    message["To"] = f"{recruiter} <{address(recruiter)}>"
    message["Date"] = sent
    message["Message-ID"] = f"<req-{number:02d}@mail.{STAFFING_DOMAIN}>"
    message["Subject"] = f"Fwd: {subject}"
    message.set_content("\n".join(lines) + "\n")
    for job in jobs:
        message.add_attachment(
            _jd_docx(rng, job), maintype="application",
            subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"JD_{job['client_ref']}.docx")
    message.set_boundary(f"=_synthetic_{number:02d}")
    return message.as_bytes()

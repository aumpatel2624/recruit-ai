"""Render job orders as forwarded emails, Excel sheets and VMS exports."""

import csv
import datetime as dt
import io
import json
from email.message import EmailMessage

from docx import Document
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from . import taxonomy as t
from .files import office_bytes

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


def _wording(rng, skills):
    return [rng.choice(t.SKILLS[s]) for s in skills]


def experience_text(job):
    return f"{job['min_experience_years']} - {job['max_experience_years']} years"


def notice_text(rng, job):
    if job["immediate_joiner"]:
        return rng.choice(("Immediate joiners only", "Immediate joiner required"))
    if job["close_within_days"] is not None:
        return f"Need to close within {job['close_within_days']} days"
    if job["max_notice_days"] is not None:
        return f"Notice period: maximum {job['max_notice_days']} days"
    return "Notice period: up to 90 days acceptable"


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
    manager = f"{rng.choice(t.FIRST_NAMES)} {rng.choice(t.SURNAME_HEADS)}{rng.choice(t.SURNAME_TAILS)}"
    manager_email = f"{manager.lower().replace(' ', '.')}@{slug}.example.com"
    forwarder, recruiter = rng.choice(t.FORWARDERS), rng.choice(t.RECRUITERS)
    address = lambda n: f"{n.lower().replace(' ', '.')}@{t.STAFFING_DOMAIN}"
    urgent = any(j["urgent"] for j in jobs)
    day = t.AS_OF - dt.timedelta(days=rng.randint(1, 20))
    sent = dt.datetime(day.year, day.month, day.day, rng.randint(9, 17), rng.randint(0, 59),
                       tzinfo=dt.timezone(dt.timedelta(hours=5, minutes=30)))
    topic = jobs[0]["title"] if len(jobs) == 1 else f"{len(jobs)} open roles"
    subject = f"{'URGENT: ' if urgent else ''}Requirement - {topic} - {client}"

    lines = [f"Hi {recruiter.split()[0]},", "",
             rng.choice(("Please see the requirement below.", "New one from the client, details below.",
                         "Forwarding the mail below, JD attached."))]
    lines += rng.sample(INTERNAL_LINES, 2)
    lines += ["", "Thanks,", forwarder, f"Account Manager | {t.STAFFING_FIRM}", "",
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
    message["Message-ID"] = f"<req-{number:02d}@mail.{t.STAFFING_DOMAIN}>"
    message["Subject"] = f"Fwd: {subject}"
    message.set_content("\n".join(lines) + "\n")
    for job in jobs:
        message.add_attachment(
            _jd_docx(rng, job), maintype="application",
            subtype="vnd.openxmlformats-officedocument.wordprocessingml.document",
            filename=f"JD_{job['client_ref']}.docx")
    message.set_boundary(f"=_synthetic_{number:02d}")
    return message.as_bytes()


def _row(rng, job):
    return {
        "Req ID": job["client_ref"], "Role": job["title"], "Openings": job["positions"],
        "Experience": experience_text(job),
        "Must Have Skills": ", ".join(_wording(rng, job["must_have"])),
        "Good To Have": ", ".join(_wording(rng, job["good_to_have"])),
        "Location": job["city"], "Work Mode": job["work_mode"].title(),
        "Budget (LPA)": job["budget_max_lpa"], "Joining": notice_text(rng, job),
        "Priority": "Urgent" if job["urgent"] else "Normal",
    }


def _workbook():
    book = Workbook()
    book.properties.creator = "synthetic generator"
    return book


def render_excel_tracker(rng, jobs):
    book = _workbook()
    sheet = book.active
    sheet.title = "Open Reqs"
    rows = [_row(rng, j) for j in jobs]
    for row in rows:
        row.update({"Status": rng.choice(("Open", "Open", "In Progress")),
                    "Recruiter": rng.choice(t.RECRUITERS)})
    headers = list(rows[0])
    sheet.append([f"{jobs[0]['client']} - Hiring Tracker (as on {t.AS_OF.strftime('%d-%b-%Y')})"])
    sheet.merge_cells(start_row=1, start_column=1, end_row=1, end_column=len(headers))
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.append([])
    sheet.append(headers)
    for cell in sheet[3]:
        cell.font = Font(bold=True)
    for row in rows:
        sheet.append([row[h] for h in headers])
    sheet.append([])
    sheet.append(["Total openings", None, sum(j["positions"] for j in jobs)])
    for letter, width in zip("ABCDEFGHIJKLM", (14, 28, 10, 14, 48, 36, 13, 11, 13, 34, 10, 12, 18)):
        sheet.column_dimensions[letter].width = width
    notes = book.create_sheet("Notes")
    notes.append(["Update status every Friday."])
    notes.append(["Budgets are all-inclusive annual figures."])
    return office_bytes(book)


def render_excel_form(rng, jobs):
    book = _workbook()
    sheet = book.active
    sheet.title = "Requirement Form"
    sheet.append(["Manpower Requisition Form"])
    sheet["A1"].font = Font(bold=True, size=14)
    sheet.append(["Client", jobs[0]["client"]])
    for job in jobs:
        sheet.append([])
        for key, value in _row(rng, job).items():
            sheet.append([key, value])
            sheet.cell(sheet.max_row, 2).alignment = Alignment(wrap_text=True, horizontal="left")
    sheet.append([])
    sheet.append(["Approved by", "Delivery Head"])
    sheet.column_dimensions["A"].width = 22
    sheet.column_dimensions["B"].width = 60
    return office_bytes(book)


def _requisition(rng, job):
    opened = t.AS_OF - dt.timedelta(days=rng.randint(1, 25))
    return {
        "requisition_id": job["client_ref"], "job_title": job["title"],
        "openings": job["positions"], "opened_on": opened.isoformat(),
        "min_experience_years": job["min_experience_years"],
        "max_experience_years": job["max_experience_years"],
        "mandatory_skills": _wording(rng, job["must_have"]),
        "preferred_skills": _wording(rng, job["good_to_have"]),
        "work_location": job["city"], "work_mode": job["work_mode"],
        "max_budget_lpa": job["budget_max_lpa"],
        "immediate_joiner": job["immediate_joiner"],
        "close_within_days": job["close_within_days"],
        "max_notice_days": job["max_notice_days"],
        "urgent": job["urgent"],
        "vendor_tier": rng.choice(("Tier 1", "Tier 2")),
        "engagement_type": rng.choice(("Contract", "Contract-to-hire", "Permanent")),
    }


def render_vms_json(rng, jobs):
    export = {"system": "GridHire VMS (fictional)", "exported_on": t.AS_OF.isoformat(),
              "client": jobs[0]["client"], "requisitions": [_requisition(rng, j) for j in jobs]}
    return json.dumps(export, indent=2) + "\n"


def render_vms_csv(rng, jobs):
    rows = []
    for job in jobs:
        row = {"client": job["client"], **_requisition(rng, job)}
        for key, value in row.items():
            if isinstance(value, list):
                row[key] = "; ".join(value)
            elif isinstance(value, bool):
                row[key] = "Y" if value else "N"
        rows.append(row)
    buffer = io.StringIO()
    writer = csv.DictWriter(buffer, fieldnames=list(rows[0]), lineterminator="\n")
    writer.writeheader()
    writer.writerows(rows)
    return buffer.getvalue()


def render(rng, jobs, number):
    """Render one source file holding the given job orders."""
    source_format = jobs[0]["source_format"]
    if source_format == "email":
        return render_email(rng, jobs, number)
    return {"excel_tracker": render_excel_tracker, "excel_form": render_excel_form,
            "vms_json": render_vms_json, "vms_csv": render_vms_csv}[source_format](rng, jobs)

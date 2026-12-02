"""Render job orders as Excel trackers and requisition forms."""

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font

from .firm_vocabulary import RECRUITERS
from .job_order_wording import _wording, experience_text, notice_text
from .reference_date import AS_OF
from .reproducible_office_bytes import office_bytes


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
                    "Recruiter": rng.choice(RECRUITERS)})
    headers = list(rows[0])
    sheet.append([f"{jobs[0]['client']} - Hiring Tracker (as on {AS_OF.strftime('%d-%b-%Y')})"])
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

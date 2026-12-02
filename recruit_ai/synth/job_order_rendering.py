"""Render one job-order source file in its format."""

from .email_job_order_rendering import render_email
from .excel_job_order_rendering import render_excel_form, render_excel_tracker
from .vms_job_order_rendering import render_vms_csv, render_vms_json


def render(rng, jobs, number):
    """Render one source file holding the given job orders."""
    source_format = jobs[0]["source_format"]
    if source_format == "email":
        return render_email(rng, jobs, number)
    return {"excel_tracker": render_excel_tracker, "excel_form": render_excel_form,
            "vms_json": render_vms_json, "vms_csv": render_vms_csv}[source_format](rng, jobs)

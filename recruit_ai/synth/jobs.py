"""Structured job orders (the truth behind every rendered job-order document)."""

from . import taxonomy as t

# (format, number of roles in each source file); 42 job orders in total.
FILE_PLAN = (
    [("email", n) for n in (1, 1, 1, 1, 1, 1, 2, 2, 2, 2, 3, 3)]
    + [("excel_tracker", 4), ("excel_tracker", 4), ("excel_tracker", 2),
       ("excel_form", 1), ("excel_form", 1)]
    + [("vms_json", 3), ("vms_json", 2), ("vms_csv", 3), ("vms_csv", 2)]
)
JOB_COUNT = sum(n for _, n in FILE_PLAN)

# seniority -> experience bands a client might ask for
BANDS = {
    "junior": [(1, 3), (2, 4)],
    "mid": [(3, 6), (4, 7), (3, 7)],
    "senior": [(6, 9), (5, 10), (7, 11)],
    "lead": [(9, 14), (10, 15)],
}

# "Immediate joiner" means the candidate can start within this many days.
IMMEDIATE_MAX_DAYS = 15
NO_NOTICE_LIMIT = 90


def typical_pay(role, years):
    """Typical current pay in LPA for a role at a given experience."""
    return t.ROLES[role]["pay"] * (3.2 + 2.0 * years)


def notice_limit(job):
    """Longest notice period, in days, that still satisfies the job order."""
    limits = [NO_NOTICE_LIMIT]
    if job["immediate_joiner"]:
        limits.append(IMMEDIATE_MAX_DAYS)
    for key in ("max_notice_days", "close_within_days"):
        if job[key] is not None:
            limits.append(job[key])
    return min(limits)


def _assign_roles(rng):
    """One role per job order, never repeated within a source file."""
    roles = list(t.ROLES) * (JOB_COUNT // len(t.ROLES))
    roles += rng.sample(list(t.ROLES), JOB_COUNT - len(roles))
    while True:
        rng.shuffle(roles)
        position, ok = 0, True
        for _, size in FILE_PLAN:
            group = roles[position:position + size]
            ok = ok and len(set(group)) == len(group)
            position += size
        if ok:
            return roles


def build_jobs(rng):
    roles = _assign_roles(rng)
    constraints = (["none"] * 18 + ["immediate"] * 9 + ["close"] * 9 + ["max_notice"] * 6)
    urgent = [True] * 15 + [False] * (JOB_COUNT - 15)
    rng.shuffle(constraints)
    rng.shuffle(urgent)

    jobs, index = [], 0
    extensions = {"email": ("email", "EM", "eml"), "excel_tracker": ("excel", "XL", "xlsx"),
                  "excel_form": ("excel", "XL", "xlsx"), "vms_json": ("vms", "VM", "json"),
                  "vms_csv": ("vms", "VM", "csv")}
    serial = {}
    refs = rng.sample(range(1000, 9999), JOB_COUNT)
    for source_format, size in FILE_PLAN:
        folder, prefix, extension = extensions[source_format]
        serial[prefix] = serial.get(prefix, 0) + 1
        source_file = f"job_orders/{folder}/{prefix}-{serial[prefix]:02d}.{extension}"
        client, slug = rng.choice(t.CLIENTS)
        for _ in range(size):
            role = roles[index]
            spec = t.ROLES[role]
            levels = ["mid", "senior", "lead"] if role in t.SENIOR_ONLY_ROLES else list(t.SENIORITY)
            level = rng.choices(levels, [t.SENIORITY[x][2] for x in levels])[0]
            min_exp, max_exp = rng.choice(BANDS[level])
            if role in t.SENIOR_ONLY_ROLES:
                min_exp, max_exp = max(min_exp, 4), max(max_exp, 7)

            must = list(spec["signature"]) + rng.sample(spec["core"], rng.choice((1, 1, 2)))
            rest = [s for s in spec["core"] + spec["extra"] if s not in must]
            good = rng.sample(rest, rng.choice((2, 3)))
            constraint = constraints[index]
            budget = typical_pay(role, (min_exp + max_exp) / 2) * rng.uniform(1.22, 1.45)

            jobs.append({
                "job_id": f"JO-{index + 1:03d}",
                "client": client,
                "client_slug": slug,
                "client_ref": f"{slug[:3].upper()}-{refs[index]}",
                "source_file": source_file,
                "source_format": source_format,
                "role_family": role,
                "title": rng.choice(spec["titles"]),
                "positions": rng.choice((1, 1, 1, 2, 2, 3, 5)),
                "must_have": must,
                "good_to_have": good,
                "min_experience_years": min_exp,
                "max_experience_years": max_exp,
                "city": rng.choices(list(t.CITIES)[:8], t.CITY_WEIGHTS[:8])[0],
                "work_mode": rng.choices(("onsite", "hybrid", "remote"), (35, 45, 20))[0],
                "budget_max_lpa": int(round(budget)),
                "immediate_joiner": constraint == "immediate",
                "close_within_days": rng.choice((15, 30, 45)) if constraint == "close" else None,
                "max_notice_days": rng.choice((30, 45, 60)) if constraint == "max_notice" else None,
                "urgent": urgent[index],
            })
            jobs[-1]["effective_notice_limit_days"] = notice_limit(jobs[-1])
            index += 1
    return jobs

"""The wording of a resume: its header and sections."""

from .city_and_notice_vocabulary import CITIES
from .skill_vocabulary import SKILLS

# Templates must not name any skill: a resume may only claim what its profile holds.
SINGLE = [
    "Delivered client work using {a} across several release cycles.",
    "Owned the {a} workstream for a {domain} customer.",
    "Improved turnaround time by about {pct}% through better use of {a}.",
    "Trained colleagues on {a} and documented the standard approach.",
    "Handled day-to-day responsibilities involving {a}.",
]

PAIR = [
    "Combined {a} and {b} to simplify a {domain} workflow.",
    "Worked hands-on with {a} and {b} in a team of {size}.",
    "Led a migration effort covering {a} as well as {b}.",
]

GENERIC = [
    "Mentored new joiners and reviewed their work.",
    "Prepared weekly status updates for project leadership.",
    "Coordinated with onshore and offshore teams on priorities.",
    "Received an internal recognition award for consistent delivery.",
]
DOMAINS = ["banking", "retail", "healthcare", "logistics", "insurance", "life sciences", "telecom"]

HEADINGS = {
    "Summary": ["Summary", "Professional Summary", "Profile"],
    "Skills": ["Skills", "Technical Skills", "Key Skills", "Core Competencies"],
    "Experience": ["Experience", "Work Experience", "Employment History"],
}
MONTHS = "Jan Feb Mar Apr May Jun Jul Aug Sep Oct Nov Dec".split()


def _date(value, style):
    if value is None:
        return "Present"
    year, month = value.split("-")
    if style == "numeric":
        return f"{month}/{year}"
    return f"{MONTHS[int(month) - 1]} {year}"


def _pay(rng, value):
    amount = f"{value:g}"
    return rng.choice((f"{amount} LPA", f"INR {amount} LPA", f"{amount} Lacs per annum"))


def _notice(rng, days):
    if days == 0:
        return rng.choice(("Immediate", "Immediate joiner", "Available immediately"))
    options = [f"{days} days", f"{days} Days"]
    if days % 30 == 0:
        options.append(f"{days // 30} month" + ("s" if days > 30 else ""))
    return rng.choice(options)


def _bullets(rng, profile):
    """Bullets per job; together they mention every skill in the profile."""
    queue = list(profile["skills"])
    rng.shuffle(queue)
    jobs = len(profile["history"])
    per_job = [[] for _ in range(jobs)]
    slot = 0
    while queue:
        word = lambda: rng.choice(SKILLS[queue.pop()])
        context = {"domain": rng.choice(DOMAINS), "pct": rng.choice((15, 20, 25, 30, 40)),
                   "size": rng.randint(4, 12)}
        if len(queue) > 1 and rng.random() < 0.6:
            context["a"], context["b"] = word(), word()
            per_job[slot % jobs].append(rng.choice(PAIR).format(**context))
        else:
            context["a"] = word()
            per_job[slot % jobs].append(rng.choice(SINGLE).format(**context))
        slot += 1
    for bullets in per_job:
        if len(bullets) < 2:
            bullets.extend(rng.sample(GENERIC, 2 - len(bullets)))
    return per_job


def content(rng, profile, layout):
    """Resume text as a header and a list of (heading, [lines])."""
    omits = profile["resume_omits"]
    city = profile["current_city"]
    contact = []
    if "email" not in omits:
        contact.append(f"Email: {profile['email']}")
    if "phone" not in omits:
        contact.append(f"Phone: {profile['phone']}")
    if "location" not in omits:
        contact.append(f"Location: {rng.choice(CITIES[city])}")
        if profile["preferred_cities"]:
            contact.append("Preferred locations: " + ", ".join(
                rng.choice(CITIES[c]) for c in profile["preferred_cities"]))
        if profile["open_to_relocate"]:
            contact.append(rng.choice(("Open to relocation", "Willing to relocate")))

    wording = [rng.choice(SKILLS[s]) for s in profile["skills"]]
    years = f"{profile['resume_stated_experience_years']:g}"
    summary = rng.choice((
        "{title} with {years} years of experience. Main strengths: {a} and {b}.",
        "{years}+ years in IT, currently working as {title}. Comfortable with {a} and {b}.",
        "Results-focused {title} ({years} yrs). Hands-on in {a}, {b}.",
    )).format(title=profile["headline"], years=years, a=wording[0], b=wording[1 % len(wording)])

    skill_lines = []
    if "skills_section" not in omits:
        if layout == "sidebar":
            skill_lines = wording
        elif rng.random() < 0.5:
            skill_lines = [", ".join(wording)]
        else:
            skill_lines = [" | ".join(wording[i:i + 4]) for i in range(0, len(wording), 4)]

    style = rng.choice(("short", "numeric"))
    experience = []
    for job, bullets in zip(profile["history"], _bullets(rng, profile)):
        span = f"{_date(job['start'], style)} - {_date(job['end'], style)}"
        experience.append(f"{job['title']}, {job['company']} ({span})")
        experience += [f"- {b}" for b in bullets]

    education = []
    if "education" not in omits:
        e = profile["education"]
        education = [f"{e['degree']}, {e['institution']}, {e['year']}"]

    details = []
    if "notice_period" not in omits:
        details.append(f"Notice period: {_notice(rng, profile['notice_period_days'])}")
    if "current_ctc" not in omits:
        details.append(f"Current CTC: {_pay(rng, profile['current_ctc_lpa'])}")
    if "expected_ctc" not in omits:
        details.append(f"Expected CTC: {_pay(rng, profile['expected_ctc_lpa'])}")

    named = {"Contact": contact, "Summary": [summary], "Skills": skill_lines,
             "Experience": experience, "Education": education,
             "Certifications": profile["certifications"], "Personal Details": details}
    order = ["Contact", "Summary", "Skills", "Experience", "Education", "Certifications",
             "Personal Details"]
    if layout == "skills_first":
        order = ["Contact", "Skills", "Personal Details", "Summary", "Experience",
                 "Certifications", "Education"]
    elif layout == "compact":
        order = ["Contact", "Personal Details", "Summary", "Experience", "Skills", "Education",
                 "Certifications"]
    sections = []
    for key in order:
        if named[key]:
            heading = rng.choice(HEADINGS[key]) if key in HEADINGS else key
            sections.append((key, heading, named[key]))
    return [profile["name"], profile["headline"]], sections

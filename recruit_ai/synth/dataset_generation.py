"""Build the whole dataset from a seed."""

import random
import shutil

from . import job_order_rendering, resume_rendering
from .candidate_profile_set import build_profiles
from .fit_labelling import ground_truth
from .job_order_generation import build_jobs
from .jsonl_files import write, write_jsonl
from .resume_rendering import plan_format

# Only these entries of the output directory belong to the generator.
OWNED_DIRS = ("resumes", "job_orders")


def _stream(seed, name):
    """An independent random stream, so one stage cannot shift another."""
    return random.Random(f"{seed}:{name}")


def generate(seed, out):
    """Write the dataset under `out` and return (profiles, jobs)."""
    for name in OWNED_DIRS:
        shutil.rmtree(out / name, ignore_errors=True)

    jobs = build_jobs(_stream(seed, "jobs"))
    profiles = build_profiles(_stream(seed, "profiles"), jobs)

    for profile in profiles:
        rng = _stream(seed, f"resume:{profile['candidate_id']}")
        file_format, layout = plan_format(rng, profile)
        relative = f"resumes/{profile['candidate_id']}.{file_format}"
        write(out / relative, resume_rendering.render(rng, profile, file_format, layout))
        profile["resume"] = {"file": relative, "format": file_format, "layout": layout}

    sources = {}
    for job in jobs:
        sources.setdefault(job["source_file"], []).append(job)
    for number, (source_file, group) in enumerate(sources.items(), 1):
        rng = _stream(seed, f"joborder:{source_file}")
        write(out / source_file, job_order_rendering.render(rng, group, number))

    write_jsonl(out / "profiles.jsonl", profiles)
    write_jsonl(out / "job_profiles.jsonl",
                [{k: v for k, v in j.items() if k != "client_slug"} for j in jobs])
    write_jsonl(out / "ground_truth.jsonl", ground_truth(profiles, jobs))
    return profiles, jobs

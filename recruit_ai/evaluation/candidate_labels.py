"""Who truly fits a job order, from the answer key.

The synthetic set has saved pair labels. A held-out order is labelled here with
the same rule, applied to the true candidate profiles.
"""

import math
from dataclasses import dataclass

from recruit_ai.synth.labels import POOR, STRONG, label
from recruit_ai.synth.files import read_jsonl


@dataclass
class OrderLabels:
    by_candidate: dict  # candidate_id -> strong, partial or poor
    person: dict        # candidate_id -> true person_id

    def people(self, wanted):
        """People with at least one record whose label passes `wanted`."""
        return {self.person[c] for c, found in self.by_candidate.items() if wanted(found)}

    @property
    def strong(self):
        return self.people(lambda found: found == STRONG)

    @property
    def fit(self):
        return self.people(lambda found: found != POOR)


def true_people(profiles):
    return {p["candidate_id"]: p["person_id"] for p in profiles}


def saved_labels(dataset, jobs, profiles):
    """{job_id: OrderLabels} from ground_truth.jsonl."""
    by_job = {j["job_id"]: {} for j in jobs}
    for row in read_jsonl(dataset / "ground_truth.jsonl"):
        by_job[row["job_id"]][row["candidate_id"]] = row["label"]
    person = true_people(profiles)
    return {job: OrderLabels(found, person) for job, found in by_job.items()}


def _bounded(job):
    """A bound the order does not state excludes nobody."""
    defaults = {"min_experience_years": 0, "max_experience_years": math.inf,
                "budget_max_lpa": math.inf}
    return dict(job, **{k: v for k, v in defaults.items() if job[k] is None})


def derived_labels(jobs, profiles):
    """{job_id: OrderLabels} for orders that have no saved labels."""
    person = true_people(profiles)
    return {job["job_id"]: OrderLabels(
        {p["candidate_id"]: label(p, _bounded(job))[0] for p in profiles}, person)
        for job in jobs}

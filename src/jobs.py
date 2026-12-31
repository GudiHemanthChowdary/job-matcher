"""Load the job listings from the CSV file."""

import csv
import re
from pathlib import Path

from .skills import canonical_skill, find_skills

FIELDS = [
    "id", "title", "company", "location", "kind", "pay",
    "duration", "experience", "apply_by", "skills", "description", "url",
]


def load_jobs(path):
    """Read jobs.csv into a list of dictionaries, one per listing."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No jobs file found at {path}")
    with open(path, newline="", encoding="utf-8") as handle:
        rows = list(csv.DictReader(handle))
    jobs = []
    for row in rows:
        job = {field: (row.get(field) or "").strip() for field in FIELDS}
        job["required_skills"] = required_skills(job)
        jobs.append(job)
    return jobs


def required_skills(job):
    """The skills a listing asks for.

    The CSV has a skills column with the listing's own skill list, separated by
    semicolons. If a listing has no such column we fall back to reading the
    description text, which is what a scraper-only dataset would need.
    """
    if job["skills"]:
        names = [part.strip() for part in job["skills"].split(";") if part.strip()]
        return [canonical_skill(name) for name in names]
    return find_skills(job["description"])


def job_text(job):
    """All the words of a listing, as one document for TF-IDF."""
    parts = [job["title"], job["company"], " ".join(job["required_skills"]), job["description"]]
    return "\n".join(part for part in parts if part)


def required_years(job):
    """The minimum years a listing asks for. "0-1" means 0, "fresher" means 0."""
    if job["experience"]:
        numbers = [float(n) for n in re.findall(r"\d+(?:\.\d+)?", job["experience"])]
        return min(numbers) if numbers else 0.0
    if re.search(r"fresher|no experience", job["description"], re.I):
        return 0.0
    return 0.0

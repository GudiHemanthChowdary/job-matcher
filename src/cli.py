"""The command line program: python -m src.cli --resume <pdf> --jobs <csv>."""

import argparse
import csv

from .explain import explain
from .jobs import load_jobs
from .resume import parse_resume
from .scorer import DEFAULT_SKILL_WEIGHT, score_jobs


def bar(score):
    """A 20-character progress bar for a 0-100 score."""
    filled = int(round(score / 5))
    return "[" + "#" * filled + "." * (20 - filled) + "]"


def print_report(resume, results, top, skill_weight):
    print(f"Resume: {resume['name']}")
    print(f"Skills found: {', '.join(resume['skills']) or 'none'}")
    years = "0 (fresher)" if resume["years"] == 0 else f"{resume['years']:.1f}"
    print(f"Years of experience: {years}")
    print()
    print(
        f"{len(results)} listings scored. "
        f"Weights: {skill_weight:.0%} skills, {1 - skill_weight:.0%} text."
    )
    print()

    for rank, result in enumerate(results, start=1):
        job = result["job"]
        print(f"{rank:>2}. {result['score']:5.1f} {bar(result['score'])}  {job['title']}")
        print(f"      {job['company']} | {job['location']} | {job['pay']}")
        if rank > top:
            continue
        print()
        for line in explain(result, len(results)):
            print(f"      {line}")
        closing = f"apply by {job['apply_by']}" if job["apply_by"] not in ("", "-") else "no apply-by date listed"
        print(f"      {closing}  {job['url']}")
        print()


def export_csv(path, results):
    with open(path, "w", newline="", encoding="utf-8") as handle:
        writer = csv.writer(handle)
        writer.writerow(["rank", "score", "title", "company", "location", "matched", "missing", "cosine"])
        for rank, result in enumerate(results, start=1):
            writer.writerow([
                rank,
                f"{result['score']:.1f}",
                result["job"]["title"],
                result["job"]["company"],
                result["job"]["location"],
                "; ".join(result["matched"]),
                "; ".join(result["missing"]),
                f"{result['cosine']:.3f}",
            ])


def main(argv=None):
    parser = argparse.ArgumentParser(description="Score job listings against a resume PDF.")
    parser.add_argument("--resume", required=True, help="path to the resume PDF")
    parser.add_argument("--jobs", default="data/jobs.csv", help="path to the jobs CSV")
    parser.add_argument("--top", type=int, default=5, help="how many listings to explain in full")
    parser.add_argument(
        "--skill-weight",
        type=float,
        default=DEFAULT_SKILL_WEIGHT,
        help="0 to 1: how much of the score comes from skill overlap (the rest is text similarity)",
    )
    parser.add_argument("--export", help="also write the full ranked table to this CSV file")
    args = parser.parse_args(argv)

    resume = parse_resume(args.resume)
    jobs = load_jobs(args.jobs)
    results = score_jobs(resume, jobs, skill_weight=args.skill_weight)

    print_report(resume, results, args.top, args.skill_weight)

    if args.export:
        export_csv(args.export, results)
        print(f"Full table written to {args.export}")


if __name__ == "__main__":
    main()

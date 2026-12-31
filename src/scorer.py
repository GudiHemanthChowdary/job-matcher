"""Score each listing against the resume, and keep the reasons for the score."""

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from .jobs import job_text, required_years
from .skills import find_skills

DEFAULT_SKILL_WEIGHT = 0.5

# A listing that names only one or two skills should not get full skill credit:
# matching two skills out of two is thin evidence. So coverage is measured
# against at least this many skills.
MIN_REQUIRED_FOR_FULL_CREDIT = 3

# Cosine similarity between a one-page resume and a 40-word job ad is small
# (0.02 to 0.08 in this dataset). Dividing by this ceiling turns it into a
# 0-1 score, and caps it at 1 so one listing cannot run away with the score.
TEXT_CEILING = 0.15


def score_jobs(resume, jobs, skill_weight=DEFAULT_SKILL_WEIGHT):
    """Return one result dictionary per listing, best score first.

    Two scores are blended:

    * skill overlap: how many of the skills the listing asks for are on the
      resume. Easy to explain, but it ignores everything that is not a skill.
    * text similarity: TF-IDF cosine similarity between the resume and the
      listing. It picks up wording the skill list does not know about.
    """
    if not jobs:
        return []
    if not 0.0 <= skill_weight <= 1.0:
        raise ValueError("skill_weight must be between 0 and 1")

    documents = [resume["text"]] + [job_text(job) for job in jobs]
    vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
    matrix = vectorizer.fit_transform(documents)
    cosine = cosine_similarity(matrix[0], matrix[1:]).ravel()

    best = float(cosine.max()) if cosine.size and cosine.max() > 0 else 0.0
    resume_skills = set(resume["skills"])

    results = []
    for job, similarity in zip(jobs, cosine):
        required = job["required_skills"] or find_skills(job_text(job))
        matched = [skill for skill in required if skill in resume_skills]
        missing = [skill for skill in required if skill not in resume_skills]
        denominator = max(len(required), MIN_REQUIRED_FOR_FULL_CREDIT)
        coverage = min(1.0, len(matched) / denominator) if required else 0.0
        text_score = min(1.0, float(similarity) / TEXT_CEILING)

        results.append({
            "job": job,
            "score": 100 * (skill_weight * coverage + (1 - skill_weight) * text_score),
            "skill_points": 100 * skill_weight * coverage,
            "text_points": 100 * (1 - skill_weight) * text_score,
            "coverage": coverage,
            "text_score": text_score,
            "matched": matched,
            "missing": missing,
            "required": required,
            "cosine": float(similarity),
            "best_cosine": best,
            "needs_years": required_years(job),
            "resume_years": resume["years"],
        })

    results.sort(key=lambda result: result["score"], reverse=True)

    # Where each listing sits on wording alone, so the explanation can say it.
    by_text = sorted(results, key=lambda result: result["cosine"], reverse=True)
    for rank, result in enumerate(by_text, start=1):
        result["text_rank"] = rank

    return results

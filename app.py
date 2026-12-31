"""A small Streamlit page in front of the same scoring code as the CLI."""

import tempfile

import streamlit as st

from src.explain import explain
from src.jobs import load_jobs
from src.resume import parse_resume, resume_from_text
from src.scorer import score_jobs

st.set_page_config(page_title="Fresher job matcher", page_icon="🎯", layout="wide")
st.title("Fresher job matcher")
st.caption("Give it a resume and a list of listings. It ranks the listings and says why.")

with st.sidebar:
    st.header("Settings")
    skill_weight = st.slider(
        "Skill weight", 0.0, 1.0, 0.5, 0.05,
        help="How much of the score comes from skill overlap. The rest is text similarity.",
    )
    top = st.slider("Listings to explain", 1, 15, 5)
    jobs_path = st.text_input("Jobs CSV", "data/jobs.csv")

resume_file = st.file_uploader("Your resume (PDF)", type="pdf")
pasted = st.text_area("...or paste the resume text", height=120)

resume = None
if resume_file is not None:
    with tempfile.NamedTemporaryFile(suffix=".pdf", delete=False) as handle:
        handle.write(resume_file.read())
        resume = parse_resume(handle.name)
elif pasted.strip():
    resume = resume_from_text(pasted)

if resume is None:
    # Nothing uploaded: show the page with the sample resume so it is usable straight away.
    resume = parse_resume("data/sample_resume.pdf")
    st.caption("Showing `data/sample_resume.pdf`. Upload your own resume above to replace it.")

try:
    jobs = load_jobs(jobs_path)
except FileNotFoundError:
    st.error(f"No jobs file at {jobs_path}")
    st.stop()

results = score_jobs(resume, jobs, skill_weight=skill_weight)

first, second, third = st.columns(3)
first.metric("Listings scored", len(results))
second.metric("Years of experience", f"{resume['years']:.1f}")
third.metric("Skills found", len(resume["skills"]))
st.write(f"**{resume['name']}** | " + (", ".join(resume["skills"]) or "no skills found"))

def short(skills, limit=3):
    """Keep table cells short: three skills, then a count."""
    if len(skills) <= limit:
        return ", ".join(skills)
    return ", ".join(skills[:limit]) + f" +{len(skills) - limit} more"


st.subheader("Ranked listings")
table = [
    {
        "rank": rank,
        "score": round(result["score"], 1),
        "title": result["job"]["title"],
        "company": result["job"]["company"],
        "matched": short(result["matched"]),
        "missing": short(result["missing"]) or "-",
    }
    for rank, result in enumerate(results, start=1)
]
st.dataframe(
    table,
    use_container_width=True,
    hide_index=True,
    column_config={
        "score": st.column_config.ProgressColumn("score", min_value=0, max_value=100, format="%.1f"),
    },
)

st.subheader("Why each listing scored what it did")
for rank, result in enumerate(results[:top], start=1):
    job = result["job"]
    with st.expander(f"{rank}. {job['title']} at {job['company']} - {result['score']:.1f}/100", expanded=(rank == 1)):
        closing = f" | apply by {job['apply_by']}" if job["apply_by"] not in ("", "-") else ""
        st.caption(f"{job['company']} | {job['location']} | {job['kind']} | {job['pay']}{closing}")
        for line in explain(result, len(results)):
            st.write(line)
        st.markdown(f"[Open the listing]({job['url']})")

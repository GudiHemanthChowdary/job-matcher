# Fresher job matcher
Live demo: https://fresher-job-matcher.streamlit.app/

Give it your resume and a list of job listings. It scores every listing, ranks them,
and says which skills matched, which are missing, and why each one landed where it did.

I built this while applying for Python and machine learning internships. Reading a
dozen listings side by side and guessing which ones fit is worse than measuring it.

## What it does

- Reads a resume PDF and pulls out the skills and the years of experience it can find.
- Reads job listings from a CSV file. No scraping, so the demo never breaks because a
  job board changed its HTML.
- Scores each listing two ways: a skill overlap score and a TF-IDF cosine similarity
  score over the wording.
- Blends the two into one number out of 100, ranks the listings, and explains the score
  for each one: matched skills, missing skills, wording overlap, experience check.
- Ships with a small Streamlit page if you would rather click than type.

## Example

Running it on `data/sample_resume.pdf` against the 13 listings in `data/jobs.csv`:

```
Resume: ANANYA RAO
Skills found: Git, GitHub, MS Excel, Machine Learning, NumPy, Pandas, Python, SQL, Streamlit, scikit-learn
Years of experience: 0 (fresher)

13 listings scored. Weights: 50% skills, 50% text.

 1.  65.2 [#############.......]  AI / Machine Learning Fresher
      Nexvia Technologies | Work from home | ₹ 3.5-4.5 LPA

      score 65.2/100 = 50.0 from skills + 15.2 from wording
      skills: 4 of 4 (Python, Machine Learning, Pandas, NumPy)
      missing: nothing
      wording: cosine 0.046 (closest listing here: 0.080)
      experience: asks 0.0 years, resume has 0.0 - fine
      why: You have all 4 skills it asks for. On wording alone it is number 5 of 13.
      The skills half is doing more of the work here.
```

The full output for all 13 listings is in `docs/example_output.txt`.

There is also a Streamlit page over the same code, `streamlit run app.py`:

![The Streamlit page](docs/app.png)

## Quick start

```bash
git clone https://github.com/GudiHemanthChowdary/job-matcher.git
cd job-matcher

python -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

# run it on the sample resume that comes with the repo
python -m src.cli --resume data/sample_resume.pdf --jobs data/jobs.csv --top 5

# run it on your own resume (put the PDF in resumes/ first)
python -m src.cli --resume resumes/my_resume.pdf --jobs data/jobs.csv --top 5
```

Other options:

```bash
python -m src.cli --help
python -m src.cli --resume resumes/my_resume.pdf --skill-weight 0.8   # trust skills more than wording
python -m src.cli --resume resumes/my_resume.pdf --export results.csv  # full ranked table as CSV
streamlit run app.py                                                   # the web page
python -m unittest discover -s tests                                   # the tests
```

## What each file does

| File | What it does |
| --- | --- |
| `src/skills.py` | The list of 46 skills, and the regex matching that finds them in text |
| `src/resume.py` | Opens the PDF, pulls out skills and years of experience |
| `src/jobs.py` | Loads the listings CSV, builds the text for each listing |
| `src/scorer.py` | TF-IDF cosine similarity, skill overlap, the blended score |
| `src/explain.py` | Turns the numbers into the sentences you read in the output |
| `src/cli.py` | The command line program: arguments, printing, CSV export |
| `app.py` | The Streamlit page, on top of the same scoring code |
| `tests/test_scorer.py` | 13 tests for the parts that are easy to get wrong |
| `data/jobs.csv` | 13 real fresher listings, collected 31 Dec 2026 |
| `data/sample_resume.pdf` | A made-up fresher resume so the repo runs out of the box |
| `WALKTHROUGH.md` | A file by file walkthrough of the code, and interview questions |

## How the score works

Every listing gets two scores between 0 and 1, then they are blended.

**1. Skill overlap.** The listing's required skills are compared to the skills found
in the resume.

```
coverage = matched / max(number of skills the listing asks for, 3)
```

The `max(..., 3)` matters: a listing that names only one skill should not score full
marks just because you have that one skill. Two matching skills is thin evidence, so a
thin listing gets a thinner score.

**2. Wording similarity.** Both the resume and the listing are turned into TF-IDF
vectors and compared with cosine similarity. TF-IDF gives a word a high weight when it
appears in this document but is rare across all the documents, so "python" counts for
more than "the". Cosine similarity then measures the angle between the two vectors,
which is a number from 0 to 1 that does not care how long either document is.

Cosine between a one-page resume and a 40-word job ad is small in absolute terms
(0.02 to 0.08 in this dataset), so it is divided by 0.15 and capped at 1. That ceiling
is a constant in `src/scorer.py`, not a law of nature.

**3. Blend.**

```
score = 100 * (0.5 * coverage + 0.5 * text_score)
```

`--skill-weight` changes the 0.5. Set it to 0.8 and the skill match dominates; set it
to 0 and the program ranks purely on wording.

## The jobs CSV

One row per listing. `data/jobs.csv` has these columns:

| Column | Meaning |
| --- | --- |
| `id` | Any unique number |
| `title`, `company`, `location` | What the listing says |
| `kind` | `Internship` or `Job` |
| `pay` | Stipend per month, or CTC per year, as written on the listing |
| `duration` | Internship length, `-` if not an internship |
| `experience` | Years required, `0` for fresher roles |
| `apply_by` | Last date to apply, `-` if the listing has none |
| `skills` | The listing's own skill list, separated by semicolons |
| `description` | A short version of the responsibilities |
| `url` | Link to the original listing |

The listings in the file are real ones from Internshala, checked on 31 December 2026.
The links are still in the file, so you can confirm each one yourself. Apply-by dates
move, so treat them as a snapshot, not as live data.

If a listing has no `skills` column filled in, the code falls back to reading the
skills out of the description text, which is what a scraped dataset would need.

## Limitations

Worth knowing before you trust a number:

- The skill list is hand written, 46 skills. Anything outside it is invisible to the
  skill score, and a resume that names a skill differently ("SKLearn" instead of
  "scikit-learn") needs the pattern added.
- PDF text only. A scanned resume is an image, and this does not do OCR.
- Experience is a regex over "2 years" and "6 months". It is not a resume parser.
- The wording score is the weaker half. Cosine similarity rewards shared vocabulary, so
  two listings that use the same template score close together even when the jobs differ.
- English only.
- 13 listings is a small test set. The rankings are stable on it, but it is not a
  benchmark.

## What I would do next

- Add a `--why-not` view that ranks listings by how close they are to a match after
  learning the two or three missing skills.
- Weight skills by how often they appear across the listings, so a rare skill counts
  more than a common one.
- Try sentence embeddings (`sentence-transformers`) in place of TF-IDF and compare the
  rankings on the same 13 listings.
- Let the CSV carry must-have and nice-to-have skills separately.

## Honest note

This is my first project. I built it as a guided exercise with AI assistance for the
first draft, then read every file and wrote `WALKTHROUGH.md` so I can explain the code
line by line instead of pointing at a repo I do not understand. If you are reading this
as a recruiter, the walkthrough is the part that shows what I actually know.

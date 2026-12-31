# Walkthrough

This file goes through the project in the order you should read it. The goal is that
after one careful pass you can open any file and explain what it does and why it is
written that way, without notes.

Read it with the code open next to it. Every section names the file it is talking about.

---

## 1. The whole program in 60 seconds

You run:

```bash
python -m src.cli --resume resumes/my_resume.pdf --jobs data/jobs.csv --top 5
```

Then this happens, in order:

1. `src/cli.py` reads the command line arguments.
2. `src/resume.py` opens the PDF with `pdfplumber`, gets the text, and hands it to
   `src/skills.py`, which finds the skills it recognises. It also pulls out years of
   experience with a regex.
3. `src/jobs.py` reads `data/jobs.csv` into a list of dictionaries, one per listing, and
   turns each listing into one block of text.
4. `src/scorer.py` turns the resume and all the listings into TF-IDF vectors, compares
   the resume vector with each listing vector, computes the skill overlap, and blends the
   two into a score out of 100.
5. `src/explain.py` turns each score back into sentences.
6. `src/cli.py` prints the ranked list, then the explanation for the top N.

`app.py` does steps 2 to 5 again for the Streamlit page. It imports the same functions,
so there is no second copy of the logic. If you fix a bug in `scorer.py`, the web page
gets the fix too.

That is the whole architecture. Six small files, one direction of data flow:

```
PDF  -> resume.py -> {skills, years}
                        \
CSV  -> jobs.py    ->   scorer.py -> explain.py -> cli.py / app.py
```

---

## 2. Read the code in this order

| Order | File | Lines | Why here |
| --- | --- | --- | --- |
| 1 | `src/skills.py` | 102 | Everything else depends on knowing what a skill is |
| 2 | `src/resume.py` | 65 | Turns a PDF into skills and years |
| 3 | `src/jobs.py` | 56 | Turns a CSV into listings |
| 4 | `src/scorer.py` | 77 | The actual scoring maths |
| 5 | `src/explain.py` | 61 | Numbers into sentences |
| 6 | `src/cli.py` | 87 | Wiring, arguments, printing |
| 7 | `app.py` | 91 | The same thing with buttons |
| 8 | `tests/test_scorer.py` | 116 | Proof that the tricky parts behave |

---

## 3. `src/skills.py`: what counts as a skill

The file is one dictionary, `SKILL_PATTERNS`, and three small functions.

The dictionary maps one canonical name to the phrases that mean it:

```python
"scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
"MS Excel": ["ms excel", "ms-excel", "excel"],
```

The canonical name is what gets printed. The phrases are what gets searched for. This is
the whole reason the dictionary exists: a listing says "SKLearn", a resume says
"scikit-learn", and without the mapping they would never meet.

`normalise()` lowercases the text and flattens punctuation that varies between files
(the curly apostrophe, the en dash and the em dash). Everything after this point works
on lowercase text.

`find_skills()` builds one regex per phrase and returns the canonical names that matched.
The interesting part is how the regex is built:

```python
re.compile(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])")
```

Two things are going on.

`re.escape(p)` makes the phrase safe to put in a regex. Without it, `c++` would mean
"one or more c" and would match every word with a c in it.

`(?<![a-z0-9])` and `(?![a-z0-9])` are lookarounds. They mean "the character before is
not a letter or digit" and "the character after is not a letter or digit". The obvious
choice here is `\b`, the word boundary, and it is wrong for this job: `\b` does not sit
between `c` and `+`, so `\bc\+\+\b` never matches anything. The lookarounds handle `c++`
and `tcp/ip` correctly, and they still stop `ml` from matching inside `html` and `sql`
from matching inside `mysql`. That is the test
`test_short_names_do_not_match_inside_longer_words`, and it is the kind of bug that
silently ruins a keyword matcher.

`canonical_skill()` is used on the skills that come from the CSV. If a listing says
"Power BI" we keep it. If it says "Underwater basket weaving", we keep it as written, so
it still counts as a requirement the resume does not meet. Dropping unknown skills would
make every listing look easier than it is.

---

## 4. `src/resume.py`: the PDF

`read_pdf_text()` opens the PDF with `pdfplumber` and joins the text of every page. If
the file is missing it raises `FileNotFoundError` with the path in the message, because
"no resume found at resumes/my_resume.pdf" is a better error than a traceback.

`extract_years()` is two regexes and a `max()`:

```python
for match in re.finditer(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text, re.I):
    years = max(years, float(match.group(1)))
for match in re.finditer(r"(\d+)\s*\+?\s*months?", text, re.I):
    years = max(years, round(int(match.group(1)) / 12, 2))
```

It catches "2 years", "3+ yrs", "1.5 years" and turns "6 months" into 0.5. It keeps the
largest number it finds. A resume that never mentions experience returns 0.0, which is
the right answer for a fresher and is what your own resume returns.

It is a regex, not a resume parser. It would read "3 years" in a sentence like "the
course is 3 years long" as experience. That is a real limitation and it is in the README.

`guess_name()` takes the first short line without digits. On a normal resume that is the
name in the header. It is only used for the "Resume: ..." line, so a wrong guess is
cosmetic.

`parse_resume()` returns one dictionary with everything the rest of the program needs:

```python
{"path": ..., "name": ..., "text": ..., "skills": [...], "years": 0.0}
```

`resume_from_text()` returns the same shape for text pasted into the Streamlit page. Same
dictionary means the scorer never needs to know where the resume came from.

---

## 5. `src/jobs.py`: the CSV

`load_jobs()` reads the CSV with `csv.DictReader`, which gives one dictionary per row
keyed by the header names. Every field is stripped of whitespace, and a missing column
becomes an empty string instead of a `None` that would break later.

`required_skills()` decides what a listing asks for:

```python
if job["skills"]:
    names = [part.strip() for part in job["skills"].split(";") if part.strip()]
    return [canonical_skill(name) for name in names]
return find_skills(job["description"])
```

The CSV has a `skills` column holding the listing's own skill list separated by
semicolons. If a listing has no such column, the code falls back to reading skills out of
the description. That fallback matters: a scraped dataset rarely has a clean skills
column, and this is the branch you would rely on if you swapped the CSV for a scraper.

`job_text()` builds the single block of text that TF-IDF will see for a listing: title,
company, skills, description. Including the title matters, because "Machine Learning
Intern" carries signal that the description sometimes buries.

`required_years()` reads the `experience` column. `"0-1"` means 0, because a fresher can
apply. If the column is empty it looks for "fresher" or "no experience" in the
description.

---

## 6. `src/scorer.py`: the maths

This is the file to know best. Read it top to bottom; it is 77 lines.

### Step 1: one document per listing, plus the resume

```python
documents = [resume["text"]] + [job_text(job) for job in jobs]
```

`documents[0]` is the resume. `documents[1]` is the first listing, and so on. Remember
that offset, because everything below depends on it.

### Step 2: TF-IDF

```python
vectorizer = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), sublinear_tf=True)
matrix = vectorizer.fit_transform(documents)
```

What each argument does:

- `stop_words="english"` drops "the", "and", "for" and about 300 other words that appear
  everywhere and mean nothing. Without it, every listing looks similar to every resume.
- `ngram_range=(1, 2)` uses single words and pairs of words. Pairs let "machine learning"
  count as one feature instead of two ordinary words that also appear separately.
- `sublinear_tf=True` uses `1 + log(count)` instead of the raw count. A word that appears
  20 times should count more than one that appears twice, but not ten times more.

TF-IDF itself: a word scores high when it appears often in this document and rarely in
the others. The "rarely in the others" part is what makes it useful. If all 13 listings
say "intern", that word carries almost no weight; if one listing says "PostgreSQL" and
nothing else does, that word carries a lot.

`fit_transform` learns the vocabulary and the weights from all the documents at once, and
returns a matrix with one row per document and one column per word or word pair. Most of
the matrix is zero, which is why sklearn stores it as a sparse matrix.

`fit` on all the documents, resume included, is deliberate: the word weights are then
relative to this batch. The trade-off is that the same listing can score slightly
differently in a different batch of listings. Worth saying out loud in an interview.

### Step 3: cosine similarity

```python
cosine = cosine_similarity(matrix[0], matrix[1:]).ravel()
```

Each row of the matrix is a vector. Cosine similarity is the cosine of the angle between
two vectors:

```
cos(A, B) = (A . B) / (|A| * |B|)
```

1.0 means the same words in the same proportions, 0 means nothing in common. Because it
is an angle, it does not care how long the documents are: a 2-page resume and a 40-word
ad can still be compared. Euclidean distance would not do that, which is the standard
answer to "why cosine and not distance".

`matrix[0]` is the resume, `matrix[1:]` is every listing, so the result is one number per
listing. `.ravel()` flattens it from a 2D array to a 1D array.

The values are small, 0.02 to 0.08 here. That is normal. A resume and a short job ad share
few exact phrases, and TF-IDF gives no credit for synonyms. "Built a REST API" and
"develop RESTful services" overlap on one word out of five.

### Step 4: the two component scores

```python
denominator = max(len(required), MIN_REQUIRED_FOR_FULL_CREDIT)
coverage = min(1.0, len(matched) / denominator) if required else 0.0
text_score = min(1.0, float(similarity) / TEXT_CEILING)
```

`coverage` is the skill score. `MIN_REQUIRED_FOR_FULL_CREDIT` is 3, so:

- a listing asking for 8 skills where you have 3 gives 3/8 = 0.375
- a listing asking for 2 skills where you have both gives 2/3 = 0.667, not 1.0
- a listing asking for 1 skill where you have it gives 1/3 = 0.333

Without the `max`, a listing that asks for one skill you happen to have would score a
perfect skill match and jump to the top of the list. That is the single easiest way to
game a keyword matcher, and this is the guard against it.

`text_score` divides the cosine by `TEXT_CEILING`, 0.15, and caps the result at 1. The
ceiling exists because cosine on documents this short never gets near 1, so a raw 0.06
would contribute almost nothing and the skill score would decide everything. 0.15 is a
constant picked from this dataset, and it is a fair interview question: "why 0.15?" The
honest answer is that it is a calibration constant, not a law, and it lives in one place
so it can be changed.

### Step 5: blend, and sort

```python
"score": 100 * (skill_weight * coverage + (1 - skill_weight) * text_score)
...
results.sort(key=lambda result: result["score"], reverse=True)
```

Half the score is skills, half is wording, by default. `--skill-weight 0.8` moves it.
Both component point values are kept in the result dictionary so `explain.py` can show
the split, which is the whole point of the project: a score you can defend.

The last block records where each listing ranks on wording alone:

```python
by_text = sorted(results, key=lambda result: result["cosine"], reverse=True)
for rank, result in enumerate(by_text, start=1):
    result["text_rank"] = rank
```

That is what lets the explanation say "on wording alone it is number 5 of 13" instead of
showing a bare 0.046.

---

## 7. `src/explain.py`: numbers into sentences

Every function here is short on purpose. `explain()` builds a list of lines:

- the score, split into its two halves
- how many required skills matched, and which ones
- what is missing
- the cosine, and the best cosine in the batch
- the experience check
- a `why` sentence that says which half is doing the work

The `why` sentence is assembled from two helpers. `_skill_sentence()` handles the case of
no skills listed, one skill, two skills and more, so the grammar does not come out as
"You have all 1 skills". `_text_sentence()` uses `text_rank`.

Nothing here computes anything. It only formats what `scorer.py` already decided. That
separation is why you can change the output format without touching the maths, and why
the tests can check the maths without checking any text.

---

## 8. `src/cli.py`: the front door

`main()` uses `argparse`. Four arguments matter:

- `--resume`, required, the PDF path
- `--jobs`, default `data/jobs.csv`
- `--top`, how many listings get a full explanation, default 5
- `--skill-weight`, default 0.5
- `--export`, optional path for the full table as CSV

`print_report()` prints the resume summary once, then every listing as one line, then
the full explanation for the top N. `bar()` turns a score into 20 characters of `#` and
`.` so the ranking is visible at a glance.

`export_csv()` writes rank, score, title, company, location, matched skills, missing
skills and cosine. This exists because the ranked table is the thing you would actually
use when deciding where to apply, and a CSV opens in Excel.

Note the shape of the program: `main()` reads arguments, calls three functions, prints.
There is no logic in it that is not visible in one screen. That is on purpose. Logic
lives in the modules where the tests can reach it.

---

## 9. `app.py`: the same thing with buttons

Streamlit reruns the whole file top to bottom on every interaction. So the file is a
straight line: settings in the sidebar, resume input, load jobs, score, display.

The resume comes from either the file uploader or the text box. An uploaded PDF is
written to a temporary file so `parse_resume()` can read it like any other PDF; pasted
text goes through `resume_from_text()`. Both produce the same dictionary, so the scoring
code below does not care which one happened.

The table is a list of dictionaries passed to `st.dataframe`, and each of the top N
listings gets an `st.expander` with the same `explain()` lines the command line prints.

---

## 10. `tests/test_scorer.py`: the tests that matter

13 tests, `unittest`, no extra dependency. Run them with:

```bash
python -m unittest discover -s tests
```

They cover the four things most likely to break silently:

- skill matching: `ml` must not fire on `html`, `sql` must not fire on `mysql`, `c++` and
  `tcp/ip` must match
- year extraction: 2 years, 6 months, and no mention
- ranking: the listing that matches more skills ranks first, and matched and missing
  lists are correct
- the guards: a listing with no skills does not crash, the thin-skill rule holds, a bad
  `--skill-weight` raises `ValueError`

`test_thin_skill_lists_do_not_get_full_credit` is the one to point at if an interviewer
asks whether you tested the interesting decision. It asserts that one matched skill out
of one gives 1/3 of the skill score, not all of it.

---

## 11. A real run, traced by hand

Your resume, the ANIVALE listing (asks for Python and Machine Learning), the default
weights:

1. Skills found in the resume: Artificial Intelligence, MS Office, Machine Learning,
   Python, Routing & Switching, ServiceNow, TCP/IP. Seven skills.
2. The listing asks for Python and Machine Learning. Both are in that list, so
   `matched = 2`, `missing = 0`.
3. `denominator = max(2, 3) = 3`, so `coverage = 2/3 = 0.667`, worth `0.5 * 0.667 * 100
   = 33.3` points.
4. The TF-IDF cosine between the resume and this listing came out at 0.025.
   `0.025 / 0.15 = 0.167`, worth `0.5 * 0.167 * 100 = 8.3` points. The printout says 8.2
   because it uses the exact cosine, not the rounded 0.025.
5. Total: 41.5 out of 100.

That is the whole scoring model, one listing at a time. If you can do that arithmetic
for one listing, you can do it for any listing on the screen.

The higher paying listings score lower, and that is the honest result: an ML internship
asking for R, NLP and deep learning gives you 3 of 8 skills, so it earns fewer skill
points no matter how well the wording lines up.

---

## 12. Interview questions you should be able to answer

**Walk me through what happens when I run your command.**
Section 1 of this file, in your own words, in about 40 seconds. Name the files and the
order.

**Why TF-IDF instead of just counting keywords?**
Keyword counting treats "python" and "the" as equally important. TF-IDF weights a word by
how often it appears in this document and how rare it is across all of them, so common
words fade and distinctive ones stand out. It also compares whole documents, not just the
skills column, so it picks up wording the skill list does not know.

**Why not sentence embeddings or an LLM?**
For 13 listings, TF-IDF is 20 lines, runs in a second, needs no model download, and I can
explain every number it produces. Embeddings would probably rank slightly better and
would make the explanation worse: "the vectors are close" is not something I can defend
line by line. It is on my list to try as a comparison, not as a replacement yet.

**Why cosine similarity and not Euclidean distance?**
Cosine measures the angle between the two vectors, so document length drops out. A
one-page resume and a two-page resume with the same content should score the same against
a listing; with Euclidean distance they would not. Cosine is also bounded at 0 to 1 for
non-negative counts, which makes it easy to blend with another 0 to 1 score.

**What does the `max(len(required), 3)` do and why is it there?**
It stops a listing that names one skill from scoring a perfect skill match. One matched
skill out of one is not strong evidence; three is closer to a real requirement list. It is
a heuristic, it is in one constant, and I can show you the test that pins it.

**Why divide the cosine by 0.15?**
Because cosines between a resume and a 40-word ad land between 0.02 and 0.08, so a raw
cosine would contribute almost nothing next to a skill score that can reach 1. 0.15 is the
ceiling I calibrated on this dataset. It is a constant, not a law, and if I doubled the
corpus I would recalibrate it.

**What happens with a 10-page resume?**
The text gets longer, so the TF-IDF vector gets more non-zero entries and the cosine with
any single listing usually goes down. Nothing crashes, but long resumes would need
trimming or section weighting to stay comparable.

**How do you handle a skill that is not in your list?**
For a listing, `canonical_skill()` keeps it as written, so it counts as a requirement the
resume fails to meet. For a resume, it is invisible: only phrases in `SKILL_PATTERNS` are
found. That asymmetry is a real limitation, and the fix is to grow the list or to extract
skills with a model.

**Why a CSV instead of scraping Internshala?**
Scraping breaks when a site changes its HTML, and it was not the point of the project. The
CSV keeps the scoring testable: the same 13 rows give the same scores every run. The code
already has the fallback that reads skills out of a description, which is the branch a
scraper would need.

**How is this tested?**
13 unit tests over the parts that fail silently: skill boundaries, year extraction,
ranking order, the thin-skill guard, the weight validation. I ran the CLI on a real resume
and on the sample resume and checked the top few by hand against the arithmetic in
section 11.

**What is the biggest weakness?**
The wording half. TF-IDF gives no credit for synonyms, and two listings built from the
same template score almost the same. The skill half is the honest signal; the wording half
mostly breaks ties. I would say that before an interviewer finds it.

**How would you scale it to 10,000 listings?**
The vectorizer is already fit once over all documents and the comparison is a single
matrix multiply, so 10,000 rows is fine in memory as a sparse matrix. The parts that would
need work are the CSV load and the printing. At that size I would also cache the vectorizer
and store the vectors rather than recomputing on every run.

**Why is the top listing the top listing?**
Run the trace in section 11 for it. Say the two component numbers, not just the total.

**What would you change if a recruiter used this?**
Separate must-have from nice-to-have skills in the CSV, add a minimum score filter, and
show the missing skills as a learning list ordered by how many listings ask for them. That
last one is the most useful output for a candidate.

**What did you learn?**
Pick two real things: that word-boundary regexes break on `c++`, and that a scoring model
is only as good as its guards, because the naive version put a one-skill listing at the
top.

---

## 13. Things to change so it becomes yours

Small changes, each one teachable in an interview because you did it:

1. Add three skills to `SKILL_PATTERNS` that are on your resume but missing, then rerun
   and watch your own scores move.
2. Add a listing to `jobs.csv` yourself, from a real ad, and check the score by hand.
3. Run with `--skill-weight 0.2` and `--skill-weight 0.8` and write down which ranking you
   think is more useful and why.
4. Change `MIN_REQUIRED_FOR_FULL_CREDIT` to 1 and see the one-skill listings jump to the
   top. Then put it back. That is the bug the guard prevents.
5. Add a `--missing-report` flag that counts, across all listings, how often each missing
   skill appears, and prints the top five. That tells you what to learn next, which is the
   most useful thing this project could do for you.

If you do number 5, add a test for it and mention it in the README. That is a real feature,
not a tutorial exercise, and it is yours.

---

## 14. If someone asks whether you built it yourself

Say this, because it is true and it is the strongest version of the truth:

> I built it as my first project, with AI help for the first draft. What I did was read
> every file, run it on my own resume, work out the scores by hand to check them, and
> write the walkthrough. I can explain any line in it, and I know its weak points: the
> wording score is the weak half, the skill list is hand written, and the 0.15 ceiling is
> a constant I calibrated rather than derived.

That answer is better than pretending. It also moves the conversation to the parts you
can defend, which is where you want to be.

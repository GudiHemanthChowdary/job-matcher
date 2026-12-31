"""Small tests for the parts that are easy to get wrong.

Run them with:  python -m unittest discover -s tests
"""

import unittest

from src.resume import extract_years
from src.scorer import score_jobs
from src.skills import canonical_skill, find_skills


def make_resume(skills, text=None):
    return {
        "name": "Test Candidate",
        "text": text or ("Python and machine learning coursework. " + " ".join(skills)),
        "skills": skills,
        "years": 0.0,
    }


def make_job(title, skills, description="", experience="0"):
    return {
        "id": title,
        "title": title,
        "company": "Test Co",
        "location": "Work from home",
        "kind": "Internship",
        "pay": "0",
        "duration": "-",
        "experience": experience,
        "apply_by": "-",
        "skills": "; ".join(skills),
        "required_skills": skills,
        "description": description,
        "url": "https://example.com",
    }


class SkillTests(unittest.TestCase):
    def test_finds_skills_in_plain_text(self):
        found = find_skills("Built a Python script and studied machine learning.")
        self.assertIn("Python", found)
        self.assertIn("Machine Learning", found)

    def test_short_names_do_not_match_inside_longer_words(self):
        # "ml" must not fire on "html", and "sql" must not fire on "mysql".
        found = find_skills("Wrote HTML and CSS. Used MySQL.")
        self.assertNotIn("Machine Learning", found)
        self.assertNotIn("SQL", found)

    def test_symbols_are_matched(self):
        self.assertIn("C++", find_skills("C++ and Java"))
        self.assertIn("TCP/IP", find_skills("TCP/IP basics"))

    def test_canonical_skill_keeps_unknown_names(self):
        self.assertEqual(canonical_skill("Power BI"), "Power BI")
        self.assertEqual(canonical_skill("Underwater basket weaving"), "Underwater basket weaving")


class YearTests(unittest.TestCase):
    def test_years(self):
        self.assertEqual(extract_years("2 years of experience"), 2.0)
        self.assertEqual(extract_years("3+ yrs in support"), 3.0)

    def test_months_become_a_fraction(self):
        self.assertEqual(extract_years("6 months internship"), 0.5)

    def test_no_mention_is_zero(self):
        self.assertEqual(extract_years("Final-year BCA student"), 0.0)


class ScoringTests(unittest.TestCase):
    def test_better_skill_match_ranks_first(self):
        resume = make_resume(["Python", "Machine Learning"])
        jobs = [
            make_job("ML intern", ["Python", "Machine Learning", "NLP"]),
            make_job("Java intern", ["Java", "Spring", "DBMS"]),
        ]
        results = score_jobs(resume, jobs)
        self.assertEqual(results[0]["job"]["title"], "ML intern")
        self.assertEqual(results[0]["matched"], ["Python", "Machine Learning"])
        self.assertEqual(results[0]["missing"], ["NLP"])

    def test_score_is_between_zero_and_hundred(self):
        resume = make_resume(["Python"])
        results = score_jobs(resume, [make_job("Any", ["Python", "SQL"])])
        self.assertGreaterEqual(results[0]["score"], 0)
        self.assertLessEqual(results[0]["score"], 100)

    def test_skill_only_weight(self):
        resume = make_resume(["Python", "SQL", "Machine Learning"])
        job = make_job("Three of three", ["Python", "SQL", "Machine Learning"])
        results = score_jobs(resume, [job], skill_weight=1.0)
        self.assertAlmostEqual(results[0]["score"], 100.0)

    def test_thin_skill_lists_do_not_get_full_credit(self):
        # One matched skill out of one is 1/3 of the skill score, not all of it.
        resume = make_resume(["Machine Learning"])
        job = make_job("One skill", ["Machine Learning"])
        results = score_jobs(resume, [job], skill_weight=1.0)
        self.assertAlmostEqual(results[0]["coverage"], 1 / 3)

    def test_listing_without_skills_does_not_crash(self):
        resume = make_resume(["Python"])
        job = make_job("No skills listed", [])
        results = score_jobs(resume, [job])
        self.assertEqual(results[0]["coverage"], 0.0)

    def test_bad_weight_is_rejected(self):
        with self.assertRaises(ValueError):
            score_jobs(make_resume(["Python"]), [make_job("Any", ["Python"])], skill_weight=2)


if __name__ == "__main__":
    unittest.main()

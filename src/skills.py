"""The skill list, and the code that finds those skills in a piece of text.

Every skill has one canonical name (the name we show in reports) and a list of
phrases that mean the same thing in a job ad or a resume. Adding a skill is a
one-line change: add it to SKILL_PATTERNS.
"""

import re

SKILL_PATTERNS = {
    "Python": ["python"],
    "Java": ["java"],
    "C++": ["c++", "cpp"],
    "JavaScript": ["javascript"],
    "HTML": ["html"],
    "CSS": ["css"],
    "Django": ["django"],
    "Flask": ["flask"],
    "FastAPI": ["fastapi"],
    "REST API": ["rest api", "restful api", "rest apis"],
    "SQL": ["sql"],
    "MySQL": ["mysql"],
    "PostgreSQL": ["postgresql", "postgres"],
    "MongoDB": ["mongodb"],
    "MS Excel": ["ms excel", "ms-excel", "excel"],
    "Power BI": ["power bi", "powerbi"],
    "Tableau": ["tableau"],
    "Pandas": ["pandas"],
    "NumPy": ["numpy"],
    "Matplotlib": ["matplotlib"],
    "scikit-learn": ["scikit-learn", "sklearn", "scikit learn"],
    "TensorFlow": ["tensorflow"],
    "PyTorch": ["pytorch"],
    "Machine Learning": ["machine learning", "ml"],
    "Deep Learning": ["deep learning"],
    "NLP": ["nlp", "natural language processing"],
    "Computer Vision": ["computer vision"],
    "Artificial Intelligence": ["artificial intelligence", "ai"],
    "Data Science": ["data science"],
    "Data Analytics": ["data analytics", "data analysis", "data analyst"],
    "Data Structures": ["data structures"],
    "DBMS": ["dbms", "database management"],
    "OOP": ["oop", "object oriented", "object-oriented"],
    "Git": ["git"],
    "GitHub": ["github"],
    "Linux": ["linux"],
    "Docker": ["docker"],
    "AWS": ["aws", "amazon web services"],
    "Streamlit": ["streamlit"],
    "Statistics": ["statistics", "statistical"],
    "Web Scraping": ["web scraping", "beautifulsoup", "scrapy"],
    "R Programming": ["r programming", "r language"],
    "ServiceNow": ["servicenow", "service now"],
    "TCP/IP": ["tcp/ip", "tcp ip"],
    "Routing & Switching": ["routing and switching", "routing & switching"],
    "MS Office": ["ms office", "microsoft office"],
}

# Builds one regex per skill phrase, the first time it is needed.
_COMPILED = None


def _compiled():
    global _COMPILED
    if _COMPILED is None:
        _COMPILED = []
        for name, phrases in SKILL_PATTERNS.items():
            patterns = [
                # Not \b: word boundaries do not work around symbols like "c++"
                # or "tcp/ip". These lookarounds mean "no letter or digit here".
                re.compile(r"(?<![a-z0-9])" + re.escape(p) + r"(?![a-z0-9])")
                for p in phrases
            ]
            _COMPILED.append((name, patterns))
    return _COMPILED


def normalise(text):
    """Lowercase the text and flatten the punctuation that varies between files."""
    text = text.lower()
    text = text.replace("\u2013", "-").replace("\u2014", "-")  # en/em dash
    text = text.replace("\u2019", "'")
    return text


def find_skills(text):
    """Return the canonical skills that appear in this text, sorted."""
    text = normalise(text)
    found = [name for name, patterns in _compiled() if any(p.search(text) for p in patterns)]
    return sorted(found)


def canonical_skill(name):
    """Map a skill name from a job listing onto our canonical name when we know it.

    Unknown skills are kept as written, so a listing can still ask for something
    that is not in our list. It then counts as missing, which is correct.
    """
    if name in SKILL_PATTERNS:
        return name
    found = find_skills(name)
    return found[0] if len(found) == 1 else name

"""Read a resume PDF and pull out the two things the matcher needs: skills and years."""

import re
from pathlib import Path

import pdfplumber

from .skills import find_skills


def read_pdf_text(path):
    """Return all the text in the PDF, page by page."""
    path = Path(path)
    if not path.exists():
        raise FileNotFoundError(f"No resume found at {path}")
    with pdfplumber.open(path) as pdf:
        pages = [(page.extract_text() or "") for page in pdf.pages]
    return "\n".join(pages)


def extract_years(text):
    """How many years of experience the resume claims.

    Looks for "2 years", "3+ yrs", "6 months" and keeps the largest number it
    finds. A resume that never mentions experience returns 0.0, which is the
    normal answer for a fresher.
    """
    years = 0.0
    for match in re.finditer(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:years?|yrs?)", text, re.I):
        years = max(years, float(match.group(1)))
    for match in re.finditer(r"(\d+)\s*\+?\s*months?", text, re.I):
        years = max(years, round(int(match.group(1)) / 12, 2))
    return years


def guess_name(text):
    """The first short line of a resume is almost always the person's name."""
    for line in text.splitlines():
        line = line.strip()
        if 2 <= len(line) <= 40 and not any(ch.isdigit() for ch in line):
            return line
    return "Unknown"


def parse_resume(path):
    """Everything the rest of the program needs, in one dictionary."""
    text = read_pdf_text(path)
    return {
        "path": str(path),
        "name": guess_name(text),
        "text": text,
        "skills": find_skills(text),
        "years": extract_years(text),
    }


def resume_from_text(text):
    """Same shape as parse_resume(), for text pasted into the Streamlit page."""
    return {
        "path": "(pasted text)",
        "name": guess_name(text),
        "text": text,
        "skills": find_skills(text),
        "years": extract_years(text),
    }

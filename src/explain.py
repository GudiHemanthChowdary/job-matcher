"""Turn the numbers from scorer.py into sentences a person can read."""


def _skill_sentence(result):
    required = result["required"]
    if not required:
        return "The listing names no skills, so only the wording was compared."
    if not result["missing"]:
        if len(required) == 1:
            return "You have the only skill it asks for."
        if len(required) == 2:
            return "You have both skills it asks for."
        return f"You have all {len(required)} skills it asks for."
    return (
        f"You have {len(result['matched'])} of {len(required)} skills it asks for; "
        f"the gap is {', '.join(result['missing'])}."
    )


def _text_sentence(result, total_jobs):
    if result["best_cosine"] == 0:
        return "No words at all were shared with this ad."
    if result["text_rank"] == 1:
        return "Your resume's wording overlaps this ad more than any other listing here."
    return f"On wording alone it is number {result['text_rank']} of {total_jobs}."


def explain(result, total_jobs):
    """One listing, explained: the numbers, then why they came out that way."""
    lines = []
    lines.append(
        f"score {result['score']:.1f}/100 = "
        f"{result['skill_points']:.1f} from skills + {result['text_points']:.1f} from wording"
    )
    if result["required"]:
        have = ", ".join(result["matched"]) if result["matched"] else "none"
        lines.append(f"skills: {len(result['matched'])} of {len(result['required'])} ({have})")
        lines.append(f"missing: {', '.join(result['missing']) if result['missing'] else 'nothing'}")
    else:
        lines.append("skills: none listed, so only wording was compared")
    lines.append(
        f"wording: cosine {result['cosine']:.3f} "
        f"(closest listing here: {result['best_cosine']:.3f})"
    )
    if result["needs_years"] > result["resume_years"]:
        lines.append(
            f"experience: asks {result['needs_years']:.1f} years, "
            f"resume has {result['resume_years']:.1f} - short"
        )
    else:
        lines.append(
            f"experience: asks {result['needs_years']:.1f} years, "
            f"resume has {result['resume_years']:.1f} - fine"
        )

    carrying = "skills" if result["skill_points"] >= result["text_points"] else "wording"
    lines.append(
        f"why: {_skill_sentence(result)} {_text_sentence(result, total_jobs)} "
        f"The {carrying} half is doing more of the work here."
    )
    return lines

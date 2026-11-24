from __future__ import annotations

import re
from dataclasses import dataclass

from .models import Job
from .util import unique


@dataclass
class Classification:
    category: str
    relevance: int
    matched: list[str]


CATEGORY_TERMS: dict[str, list[tuple[str, int]]] = {
    "video": [
        ("video annotation", 12),
        ("video annotator", 12),
        ("video labeling", 12),
        ("video labelling", 12),
        ("video labeler", 12),
        ("video evaluation", 10),
        ("video data", 7),
        ("shot boundary", 10),
        ("shot transition", 10),
        ("scene segmentation", 9),
        ("temporal localization", 9),
        ("frame-by-frame", 8),
        ("frame by frame", 8),
        ("visual annotation", 9),
        ("visual labeling", 9),
        ("visual description", 8),
        ("multimodal annotation", 8),
        ("computer vision annotation", 8),
    ],
    "image": [
        ("image annotation", 11),
        ("image labeling", 11),
        ("image labelling", 11),
        ("bounding box", 8),
        ("polygon annotation", 8),
        ("semantic segmentation", 8),
        ("lidar annotation", 9),
        ("geospatial annotation", 8),
        ("data labeling", 7),
        ("data labelling", 7),
    ],
    "audio": [
        ("audio annotation", 11),
        ("audio transcription", 11),
        ("transcription", 8),
        ("transcriber", 9),
        ("speech annotation", 9),
        ("music annotation", 11),
        ("music annotator", 11),
        ("audio evaluation", 8),
        ("voice recording", 6),
    ],
    "llm": [
        ("ai trainer", 10),
        ("ai training", 8),
        ("rlhf", 9),
        ("model evaluation", 8),
        ("response ranking", 8),
        ("prompt writing", 7),
        ("prompt engineering", 6),
        ("red team", 6),
        ("ai feedback", 7),
        ("content moderation", 9),
        ("search quality rater", 8),
        ("data annotation", 8),
        ("data annotator", 9),
        ("data labeler", 8),
        ("content reviewer", 8),
    ],
    "general": [
        ("annotator", 8),
        ("annotation", 6),
        ("labeling", 5),
        ("labelling", 5),
        ("data quality", 5),
        ("content review", 5),
        ("evaluation specialist", 6),
        ("rater", 5),
    ],
}

TITLE_STRONG = re.compile(
    r"\b("
    r"annotator|annotation specialist|annotation associate|data annotator|"
    r"video annotator|image annotator|music annotator|audio annotator|"
    r"labeler|labeller|labeling specialist|labelling specialist|"
    r"transcriber|transcriptionist|transcription specialist|"
    r"ai trainer|ai training specialist|data trainer|model evaluator|"
    r"evaluation specialist|content moderator|content reviewer|search quality rater|"
    r"rlhf specialist|data quality analyst"
    r")\b",
    re.I,
)

EXCLUDE_TITLE = re.compile(
    r"\b("
    r"software engineer|machine learning engineer|data engineer|platform engineer|"
    r"engineering manager|product manager|project manager|program manager|"
    r"senior manager|data manager|manager|supervisor|head of|director|"
    r"account executive|account manager|sales development|sales engineer|"
    r"business development|partnerships?|vendor manager|"
    r"customer success|recruiter|talent acquisition|marketing|"
    r"solutions? architect|solution engineer|devops|site reliability|"
    r"network engineer|research scientist|applied scientist"
    r")\b",
    re.I,
)

NEGATIVE_DESCRIPTION = re.compile(
    r"\b("
    r"annotation platform|annotation tooling|annotation pipeline|"
    r"build (?:and|the) annotation|annotation systems engineer"
    r")\b",
    re.I,
)

# The radar is tuned for Ryan's profile: software/AI workflows, English and
# Swahili. Licensed-domain and other-language roles are down-ranked, not
# hidden, so they can still be reviewed manually.
DOMAIN_MISMATCH = re.compile(
    r"\b("
    r"biology|chemistry|physics|medical|clinical|nurse|nursing|dentist|dental|"
    r"veterinary|legal|lawyer|attorney|accountant|finance|pharmacist"
    r")\b",
    re.I,
)

LANGUAGE_MISMATCH = re.compile(
    r"\b("
    r"norwegian|german|french|spanish|portuguese|arabic|amharic|basque|"
    r"chinese|japanese|korean|hindi|bengali|turkish|russian|italian|dutch|"
    r"polish|vietnamese|thai|indonesian|malay"
    r")\b",
    re.I,
)


def _hits(text: str, terms: list[tuple[str, int]]) -> tuple[int, list[str]]:
    score = 0
    matched: list[str] = []
    lowered = text.lower()
    for term, weight in terms:
        if term in lowered:
            score += weight
            matched.append(term)
    return score, matched


def classify(title: str, description: str, tags: list[str] | None = None) -> Classification:
    title = title or ""
    description = description or ""
    tag_text = " ".join(tags or [])
    haystack = f"{title} {description} {tag_text}"

    if EXCLUDE_TITLE.search(title) and not TITLE_STRONG.search(title):
        return Classification("other", 0, [])
    if NEGATIVE_DESCRIPTION.search(title):
        return Classification("other", 0, [])

    best_category = "other"
    best_score = 0
    best_matches: list[str] = []
    for category, terms in CATEGORY_TERMS.items():
        score, matched = _hits(haystack, terms)
        if score > best_score:
            best_category = category
            best_score = score
            best_matches = matched

    # A strong title is worth a lot; a description-only mention should not
    # flood the radar with engineering roles.
    title_strong = bool(TITLE_STRONG.search(title))
    title_hits, title_matches = _hits(title, [term for terms in CATEGORY_TERMS.values() for term in terms])
    if title_hits:
        # Title terms count three times in total: once in the category score
        # above, plus twice here. This keeps a real "video annotation" title
        # well clear of a description-only mention.
        best_score += title_hits * 2
        best_matches.extend(title_matches)

    if not title_strong and best_score < 16:
        return Classification("other", 0, unique(best_matches))

    relevance = min(100, best_score + (10 if title_strong else 0))
    if DOMAIN_MISMATCH.search(f"{title} {description[:600]}"):
        relevance = max(16, relevance - 25)
    if LANGUAGE_MISMATCH.search(title) and not re.search(r"\b(?:english|swahili)\b", title, re.I):
        relevance = max(16, relevance - 20)

    return Classification(best_category, relevance, unique(best_matches))


def score_job(job: Job) -> Job:
    result = classify(job.title, job.description, job.tags)
    job.category = result.category
    job.relevance = result.relevance
    if result.matched:
        job.tags = unique(job.tags + result.matched[:6])
    return job


def relevant(job: Job, minimum: int = 16) -> bool:
    return job.category != "other" and job.relevance >= minimum

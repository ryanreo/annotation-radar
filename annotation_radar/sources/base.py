from __future__ import annotations

import re
from typing import Any

from ..models import Job
from ..util import clean_text, parse_date, stable_id


SALARY_RE = re.compile(
    r"(?:(?:US)?\$|USD\s?)\s?\d[\d,]*(?:\.\d+)?"
    r"(?:\s?(?:-|–|to)\s?(?:(?:US)?\$|USD\s?)?\d[\d,]*(?:\.\d+)?)?"
    r"(?:\s?(?:/|per\s?)(?:hour|hr|month|mo|year|yr|task|audio hour|minute|min))?",
    re.I,
)


def salary_from_text(*values: Any) -> str:
    for value in values:
        text = clean_text(value)
        if not text:
            continue
        match = SALARY_RE.search(text)
        if match:
            return match.group(0).strip()
    return ""


def make_job(
    *,
    source: str,
    source_id: str,
    title: str,
    company: str = "",
    location: str = "",
    description: str = "",
    url: str = "",
    apply_url: str = "",
    listing_url: str = "",
    posted_at: Any = "",
    salary: str = "",
    work_mode: str = "",
    countries: list[str] | None = None,
    regions: list[str] | None = None,
    tags: list[str] | None = None,
    raw: dict[str, Any] | None = None,
) -> Job:
    title = clean_text(title)
    company = clean_text(company)
    url = clean_text(url)
    source_id = clean_text(source_id)
    job = Job(
        source=source,
        source_id=source_id,
        title=title,
        company=company,
        location=clean_text(location),
        description=clean_text(description),
        url=url,
        apply_url=clean_text(apply_url),
        listing_url=clean_text(listing_url),
        posted_at=parse_date(posted_at),
        salary=clean_text(salary),
        work_mode=clean_text(work_mode),
        countries=[str(item).lower() for item in (countries or []) if item],
        regions=[str(item).lower() for item in (regions or []) if item],
        tags=[clean_text(tag) for tag in (tags or []) if tag],
        raw=raw or {},
    )
    job.id = stable_id(source, source_id or url, title, company)
    return job

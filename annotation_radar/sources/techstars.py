from __future__ import annotations

import logging
import re
import urllib.parse

from ..fetch import fetch_html, getro_job_detail, getro_jobs_from_search
from ..models import SourceMeta
from ..util import clean_text
from .base import make_job

LOG = logging.getLogger("annotation_radar.techstars")

META = SourceMeta(
    name="techstars",
    kind="getro",
    url="https://jobs.techstars.com",
    description="Techstars portfolio job board (Getro), including Beatpulse contractor roles.",
)

BASE = "https://jobs.techstars.com/jobs"
QUERIES = [
    "annotator",
    "video annotation",
    "data annotation",
    "music annotator",
    "AI trainer",
    "transcription",
    "content moderation",
    "rlhf",
    "beatpulse",
]

INTERESTING = re.compile(
    r"annotat|label|transcri|trainer|evaluat|rater|moderat|content review|"
    r"video|audio|music|multimodal",
    re.I,
)


def _detail_url(org_slug: str, slug: str) -> str:
    if not org_slug or not slug:
        return ""
    return f"https://jobs.techstars.com/companies/{org_slug}/jobs/{slug}"


def fetch(limit: int = 40, use_scrapling: bool = False, stealth: bool = False) -> list:
    del limit
    seen: set[str] = set()
    jobs = []
    detail_candidates: list[tuple[str, str, str]] = []

    for query in QUERIES:
        url = f"{BASE}?{urllib.parse.urlencode({'q': query})}"
        try:
            html = fetch_html(url, use_scrapling=False)
        except Exception as exc:  # noqa: BLE001
            LOG.warning("techstars search failed for %s: %s", query, exc)
            continue
        for row in getro_jobs_from_search(html, url, "techstars"):
            slug = str(row.get("source_id") or "")
            if not slug or slug in seen:
                continue
            seen.add(slug)
            title = row.get("title") or ""
            if not title:
                continue
            listing_url = row.get("listing_url") or ""
            if not listing_url:
                raw = row.get("raw") or {}
                org = raw.get("organization") or {}
                listing_url = _detail_url(clean_text(org.get("slug")), clean_text(raw.get("slug")))
            job = make_job(
                source="techstars",
                source_id=slug,
                title=title,
                company=row.get("company"),
                location=row.get("location"),
                description=row.get("description"),
                url=row.get("url") or listing_url,
                apply_url=row.get("apply_url"),
                listing_url=listing_url,
                posted_at=row.get("posted_at"),
                work_mode=row.get("work_mode"),
                tags=row.get("tags") or [],
                raw=row.get("raw") or {},
            )
            jobs.append(job)
            if listing_url and INTERESTING.search(title):
                detail_candidates.append((job.id, listing_url, job.title))

    # Fetch a few detail pages so eligibility is based on the actual text,
    # not the sometimes-wrong workMode metadata.
    by_id = {job.id: job for job in jobs}
    for job_id, detail_url, title in detail_candidates[:10]:
        try:
            html = fetch_html(
                detail_url,
                use_scrapling=use_scrapling,
                stealth=stealth,
            )
            detail = getro_job_detail(html)
        except Exception as exc:  # noqa: BLE001
            LOG.debug("techstars detail failed for %s: %s", title, exc)
            continue
        if not detail:
            continue
        job = by_id.get(job_id)
        if not job:
            continue
        description = clean_text(detail.get("description"))
        if description:
            job.description = description
        if detail.get("compensationPublic") and detail.get("compensationAmountMinCents") is not None:
            job.salary = _format_compensation(detail)

    LOG.info("techstars: %s unique rows", len(jobs))
    return jobs


def _format_compensation(detail: dict) -> str:
    currency = clean_text(detail.get("compensationCurrency"))
    period = clean_text(detail.get("compensationPeriod")).replace("_", " ")
    low = detail.get("compensationAmountMinCents")
    high = detail.get("compensationAmountMaxCents")
    if low is None:
        return ""
    low_value = float(low) / 100.0
    high_value = float(high) / 100.0 if high is not None else None
    if high_value and high_value != low_value:
        return f"{currency} {low_value:,.0f}–{high_value:,.0f} / {period}".strip()
    return f"{currency} {low_value:,.0f} / {period}".strip()

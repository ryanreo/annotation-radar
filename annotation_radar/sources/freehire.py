from __future__ import annotations

import logging
import urllib.parse

from ..fetch import get_json
from ..models import SourceMeta
from ..util import clean_text
from .base import make_job

LOG = logging.getLogger("annotation_radar.freehire")

META = SourceMeta(
    name="freehire",
    kind="aggregator",
    url="https://freehire.me",
    description="Keyless API over 3M+ jobs indexed from company ATS boards.",
)

BASE = "https://freehire.me/api/v1/jobs/search"

KENYA_QUERIES = [
    "annotation",
    "annotator",
    "video annotation",
    "data annotation",
    "AI trainer",
    "transcription",
    "content moderation",
    "multimodal",
]

AFRICA_QUERIES = [
    "annotation",
    "video annotation",
    "transcription",
    "AI trainer",
]

GLOBAL_QUERIES = [
    "video annotation",
    "data annotation",
]


def _fetch_query(params: dict[str, str]) -> list[dict]:
    url = f"{BASE}?{urllib.parse.urlencode(params)}"
    try:
        data = get_json(url, timeout=30)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("freehire query failed: %s (%s)", params, exc)
        return []
    rows = data.get("data") if isinstance(data, dict) else None
    return rows if isinstance(rows, list) else []


def fetch(limit: int = 50, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    limit = max(10, min(limit, 100))
    seen: set[str] = set()
    jobs = []

    requests: list[dict[str, str]] = []
    for query in KENYA_QUERIES:
        requests.append({"q": query, "countries": "ke", "limit": str(limit)})
    for query in AFRICA_QUERIES:
        requests.append({"q": query, "regions": "africa", "limit": str(limit)})
    for query in GLOBAL_QUERIES:
        requests.append({"q": query, "work_mode": "remote", "limit": str(limit)})

    for params in requests:
        for row in _fetch_query(params):
            slug = clean_text(row.get("public_slug"))
            if not slug or slug in seen:
                continue
            seen.add(slug)
            title = clean_text(row.get("title"))
            if not title:
                continue
            apply_url = clean_text(row.get("url"))
            listing_url = f"https://freehire.me/jobs/{slug}"
            enrichment = row.get("enrichment") or {}
            requirements = enrichment.get("requirements") or []
            requirement_text = " ".join(
                clean_text(item.get("text"))
                for item in requirements
                if isinstance(item, dict) and item.get("text")
            )
            description = " ".join(
                part
                for part in (clean_text(row.get("description")), requirement_text)
                if part
            )
            tags = list(row.get("skills") or [])
            if enrichment.get("category"):
                tags.append(clean_text(enrichment.get("category")))
            reality = row.get("reality") or {}
            jobs.append(
                make_job(
                    source="freehire",
                    source_id=slug,
                    title=title,
                    company=clean_text(row.get("company")),
                    location=clean_text(row.get("location")),
                    description=description,
                    url=apply_url or listing_url,
                    apply_url=apply_url,
                    listing_url=listing_url,
                    posted_at=row.get("posted_at") or row.get("created_at"),
                    salary=clean_text(row.get("salary") or row.get("salary_text")),
                    work_mode=clean_text(row.get("work_mode")),
                    countries=row.get("countries") or [],
                    regions=row.get("regions") or [],
                    tags=tags,
                    raw={
                        "freehire_source": row.get("source"),
                        "reality": reality,
                        "enrichment_category": enrichment.get("category"),
                    },
                )
            )
    LOG.info("freehire: %s unique rows", len(jobs))
    return jobs

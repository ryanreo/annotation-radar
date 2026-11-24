from __future__ import annotations

import logging

from ..fetch import get_json
from ..models import SourceMeta
from ..util import clean_text
from .base import make_job, salary_from_text

LOG = logging.getLogger("annotation_radar.jobicy")

META = SourceMeta(
    name="jobicy",
    kind="api",
    url="https://jobicy.com",
    description="Remote job feed with a public JSON API.",
)


def fetch(limit: int = 100, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    try:
        data = get_json(f"https://jobicy.com/api/v2/remote-jobs?count={min(limit, 100)}", timeout=30)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("jobicy failed: %s", exc)
        return []
    jobs = []
    for row in data.get("jobs") or []:
        salary = ""
        low, high = row.get("annualSalaryMin"), row.get("annualSalaryMax")
        currency = row.get("salaryCurrency") or "USD"
        if low and high:
            salary = f"{currency} {float(low):,.0f}–{float(high):,.0f} / year"
        elif low:
            salary = f"{currency} {float(low):,.0f}+ / year"
        jobs.append(
            make_job(
                source="jobicy",
                source_id=str(row.get("id") or row.get("url") or ""),
                title=row.get("jobTitle"),
                company=row.get("companyName"),
                location=row.get("jobGeo") or "Remote",
                description=row.get("jobDescription") or row.get("jobExcerpt"),
                url=row.get("url"),
                apply_url=row.get("url"),
                posted_at=row.get("pubDate"),
                salary=salary or salary_from_text(row.get("jobDescription")),
                work_mode="remote",
                tags=[*(row.get("jobIndustry") or []), *(row.get("jobType") or [])],
                raw={"jobicy_id": row.get("id")},
            )
        )
    LOG.info("jobicy: %s rows", len(jobs))
    return jobs

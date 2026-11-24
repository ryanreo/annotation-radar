from __future__ import annotations

import logging

from ..fetch import get_json
from ..models import SourceMeta
from .base import make_job

LOG = logging.getLogger("annotation_radar.himalayas")

META = SourceMeta(
    name="himalayas",
    kind="api",
    url="https://himalayas.app",
    description="Remote job board with public API and location restrictions.",
)


def fetch(limit: int = 100, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    try:
        data = get_json(f"https://himalayas.app/jobs/api?limit={min(limit, 100)}", timeout=30)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("himalayas failed: %s", exc)
        return []
    jobs = []
    for row in data.get("jobs") or []:
        restrictions = row.get("locationRestrictions") or []
        if isinstance(restrictions, str):
            restrictions = [restrictions]
        salary = ""
        low, high = row.get("minSalary"), row.get("maxSalary")
        currency = row.get("salaryCurrency") or "USD"
        if low and high:
            salary = f"{currency} {float(low):,.0f}–{float(high):,.0f} / year"
        jobs.append(
            make_job(
                source="himalayas",
                source_id=str(row.get("guid") or row.get("title") or ""),
                title=row.get("title"),
                company=row.get("companyName"),
                location=", ".join(str(item) for item in restrictions) or "Remote",
                description=row.get("description") or row.get("excerpt"),
                url=row.get("applicationLink") or row.get("url"),
                apply_url=row.get("applicationLink") or row.get("url"),
                posted_at=(row.get("pubDate") or 0) * 1000 if row.get("pubDate") else "",
                salary=salary,
                work_mode="remote",
                tags=[*(row.get("categories") or []), *(row.get("seniority") or [])],
                raw={"himalayas_guid": row.get("guid")},
            )
        )
    LOG.info("himalayas: %s rows", len(jobs))
    return jobs

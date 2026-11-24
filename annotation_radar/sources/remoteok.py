from __future__ import annotations

import logging

from ..fetch import get_json
from ..models import SourceMeta
from .base import make_job

LOG = logging.getLogger("annotation_radar.remoteok")

META = SourceMeta(
    name="remoteok",
    kind="api",
    url="https://remoteok.com",
    description="Large remote job feed with a public JSON endpoint.",
)


def fetch(limit: int = 100, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    try:
        data = get_json("https://remoteok.com/api", timeout=30)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("remoteok failed: %s", exc)
        return []
    if not isinstance(data, list):
        return []
    jobs = []
    for row in data:
        if not isinstance(row, dict) or not row.get("position"):
            continue
        salary = ""
        low, high = row.get("salary_min"), row.get("salary_max")
        if low and high:
            salary = f"${float(low):,.0f}–${float(high):,.0f} / year"
        jobs.append(
            make_job(
                source="remoteok",
                source_id=str(row.get("id") or row.get("url") or ""),
                title=row.get("position"),
                company=row.get("company"),
                location=row.get("location") or "Remote",
                description=row.get("description"),
                url=row.get("url") or row.get("apply_url"),
                apply_url=row.get("apply_url") or row.get("url"),
                posted_at=row.get("date"),
                salary=salary,
                work_mode="remote",
                tags=row.get("tags") or [],
                raw={"remoteok_id": row.get("id")},
            )
        )
    LOG.info("remoteok: %s rows", len(jobs))
    return jobs[: max(limit, 1)]

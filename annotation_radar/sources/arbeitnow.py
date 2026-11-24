from __future__ import annotations

import logging

from ..fetch import get_json
from ..models import SourceMeta
from .base import make_job

LOG = logging.getLogger("annotation_radar.arbeitnow")

META = SourceMeta(
    name="arbeitnow",
    kind="api",
    url="https://www.arbeitnow.com",
    description="European remote/visa job board with a public API.",
)


def fetch(limit: int = 100, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    try:
        data = get_json("https://www.arbeitnow.com/api/job-board-api", timeout=30)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("arbeitnow failed: %s", exc)
        return []
    jobs = []
    for row in data.get("data") or []:
        jobs.append(
            make_job(
                source="arbeitnow",
                source_id=str(row.get("slug") or row.get("url") or ""),
                title=row.get("title"),
                company=row.get("company_name"),
                location=row.get("location") or ("Remote" if row.get("remote") else ""),
                description=row.get("description"),
                url=row.get("url"),
                apply_url=row.get("url"),
                posted_at=row.get("created_at"),
                work_mode="remote" if row.get("remote") else "",
                tags=[*(row.get("tags") or []), *(row.get("job_types") or [])],
                raw={"arbeitnow_slug": row.get("slug")},
            )
        )
    LOG.info("arbeitnow: %s rows", len(jobs))
    return jobs[: max(limit, 1)]

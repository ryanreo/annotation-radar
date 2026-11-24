from __future__ import annotations

import logging
import urllib.parse

from ..fetch import get_json
from ..models import SourceMeta
from ..util import clean_text
from .base import make_job, salary_from_text

LOG = logging.getLogger("annotation_radar.remotive")

META = SourceMeta(
    name="remotive",
    kind="api",
    url="https://remotive.com",
    description="Curated remote tech jobs; public JSON API.",
)

BASE = "https://remotive.com/api/remote-jobs"
QUERIES = ["annotation", "annotator", "video", "transcription", "AI trainer", "content moderation"]


def fetch(limit: int = 100, use_scrapling: bool = False, stealth: bool = False) -> list:
    del use_scrapling, stealth
    seen: set[str] = set()
    jobs = []
    for query in QUERIES:
        url = f"{BASE}?{urllib.parse.urlencode({'search': query, 'limit': min(limit, 100)})}"
        try:
            data = get_json(url, timeout=30)
        except Exception as exc:  # noqa: BLE001
            LOG.warning("remotive query failed for %s: %s", query, exc)
            continue
        for row in data.get("jobs") or []:
            source_id = str(row.get("id") or row.get("url") or "")
            if not source_id or source_id in seen:
                continue
            seen.add(source_id)
            jobs.append(
                make_job(
                    source="remotive",
                    source_id=source_id,
                    title=row.get("title"),
                    company=row.get("company_name"),
                    location=row.get("candidate_required_location") or "Remote",
                    description=row.get("description"),
                    url=row.get("url"),
                    apply_url=row.get("url"),
                    posted_at=row.get("publication_date"),
                    salary=clean_text(row.get("salary")) or salary_from_text(row.get("description")),
                    work_mode="remote",
                    tags=(row.get("tags") or []) + [row.get("job_type") or ""],
                    raw={"remotive_id": row.get("id")},
                )
            )
    LOG.info("remotive: %s unique rows", len(jobs))
    return jobs

from __future__ import annotations

import json
import os
from typing import Any

from . import __version__
from .db import list_jobs, stats
from .shortlist import DEFAULT_TAXONOMY, ShortlistError, load_shortlist
from .util import load_json, now_iso


def _ensure(path: str) -> None:
    os.makedirs(path, exist_ok=True)


def export_all(
    connection,
    *,
    docs_dir: str,
    platforms_path: str,
    shortlist_path: str | None = None,
    limit: int = 500,
) -> dict[str, Any]:
    data_dir = os.path.join(docs_dir, "data")
    _ensure(data_dir)

    jobs = list_jobs(connection, limit=limit, sort="newest")
    platforms = load_json(platforms_path, default=[]) or []
    for platform in platforms:
        if isinstance(platform, dict) and platform.get("kenya") == "yes":
            platform["kenya"] = "eligible"

    if shortlist_path is None:
        shortlist_path = os.path.join(os.path.dirname(platforms_path), "shortlist.json")
    try:
        shortlist_payload = load_shortlist(shortlist_path).to_dict()
    except ShortlistError:
        shortlist_payload = {
            "title": "High-quality annotation shortlist",
            "generated_at": "",
            "criteria": "",
            "taxonomy": DEFAULT_TAXONOMY,
            "coverage": {},
            "sites": [],
        }

    counts = connection.execute(
        "SELECT source, COUNT(*) AS count FROM jobs GROUP BY source ORDER BY count DESC"
    ).fetchall()
    categories = connection.execute(
        "SELECT category, COUNT(*) AS count FROM jobs GROUP BY category ORDER BY count DESC"
    ).fetchall()
    summary = stats(connection)

    job_data = []
    for job in jobs:
        data = job.to_dict()
        data["is_new"] = bool(job.is_new)
        # Keep the payload small enough for a static host; the database keeps
        # the full description for search and digests.
        data["description"] = (data.get("description") or "")[:3000]
        job_data.append(data)

    verified_dates = sorted(
        str(item.get("last_verified"))
        for item in platforms
        if isinstance(item, dict) and item.get("last_verified")
    )
    meta = {
        "app": "Annotation Radar",
        "version": __version__,
        "generated_at": now_iso(),
        "stats": summary,
        "sources": [dict(row) for row in counts],
        "categories": [dict(row) for row in categories],
        "platform_count": len(platforms),
        "platforms_verified": verified_dates[-1] if verified_dates else "",
        "shortlist_count": len(shortlist_payload.get("sites") or []),
        "annotation_types": [
            item.get("id") for item in shortlist_payload.get("taxonomy") or []
        ],
        "disclaimer": (
            "Kenya eligibility is a heuristic from the job text and source metadata. "
            "Always confirm the country requirement in the application."
        ),
    }

    with open(os.path.join(data_dir, "jobs.json"), "w", encoding="utf-8") as handle:
        json.dump({"jobs": job_data, "meta": meta}, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(data_dir, "platforms.json"), "w", encoding="utf-8") as handle:
        json.dump({"platforms": platforms, "meta": meta}, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(data_dir, "shortlist.json"), "w", encoding="utf-8") as handle:
        json.dump(shortlist_payload, handle, ensure_ascii=False, indent=2)
    with open(os.path.join(data_dir, "meta.json"), "w", encoding="utf-8") as handle:
        json.dump(meta, handle, ensure_ascii=False, indent=2)
    return meta

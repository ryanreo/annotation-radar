from __future__ import annotations

import json
import os
import sqlite3
from datetime import datetime, timedelta, timezone
from typing import Any

from .models import Job
from .util import now_iso


SCHEMA = """
CREATE TABLE IF NOT EXISTS jobs (
    id TEXT PRIMARY KEY,
    source TEXT NOT NULL,
    source_id TEXT,
    title TEXT NOT NULL,
    company TEXT,
    location TEXT,
    description TEXT,
    url TEXT,
    apply_url TEXT,
    listing_url TEXT,
    posted_at TEXT,
    salary TEXT,
    work_mode TEXT,
    countries TEXT,
    regions TEXT,
    tags TEXT,
    category TEXT,
    relevance INTEGER DEFAULT 0,
    kenya_score INTEGER DEFAULT 0,
    kenya_label TEXT,
    kenya_reason TEXT,
    first_seen TEXT NOT NULL,
    last_seen TEXT NOT NULL,
    is_new INTEGER DEFAULT 0
);

CREATE INDEX IF NOT EXISTS idx_jobs_first_seen ON jobs(first_seen);
CREATE INDEX IF NOT EXISTS idx_jobs_kenya ON jobs(kenya_score);
CREATE INDEX IF NOT EXISTS idx_jobs_source ON jobs(source);

CREATE TABLE IF NOT EXISTS runs (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    started_at TEXT NOT NULL,
    finished_at TEXT,
    source TEXT,
    found INTEGER DEFAULT 0,
    relevant INTEGER DEFAULT 0,
    new_jobs INTEGER DEFAULT 0,
    errors TEXT
);
"""


def connect(path: str) -> sqlite3.Connection:
    os.makedirs(os.path.dirname(os.path.abspath(path)), exist_ok=True)
    connection = sqlite3.connect(path)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA journal_mode=WAL")
    connection.execute("PRAGMA foreign_keys=ON")
    connection.executescript(SCHEMA)
    return connection


def row_to_job(row: sqlite3.Row) -> Job:
    data = dict(row)
    for key in ("countries", "regions", "tags"):
        try:
            data[key] = json.loads(data.get(key) or "[]")
        except json.JSONDecodeError:
            data[key] = []
    data["id"] = data.get("id") or ""
    data["is_new"] = int(data.get("is_new") or 0)
    return Job(**{key: value for key, value in data.items() if key in Job.__dataclass_fields__})


def count_jobs(connection: sqlite3.Connection) -> int:
    row = connection.execute("SELECT COUNT(*) AS count FROM jobs").fetchone()
    return int(row["count"] if row else 0)


def upsert_job(
    connection: sqlite3.Connection,
    job: Job,
    *,
    first_run: bool = False,
    new_window_hours: int = 48,
) -> tuple[str, bool]:
    """Insert or update a job. Returns (state, is_new)."""
    existing = connection.execute("SELECT id, first_seen FROM jobs WHERE id = ?", (job.id,)).fetchone()
    now = now_iso()
    if existing:
        connection.execute(
            """
            UPDATE jobs SET
                title = ?, company = ?, location = ?, description = ?, url = ?,
                apply_url = ?, listing_url = ?, posted_at = ?, salary = ?,
                work_mode = ?, countries = ?, regions = ?, tags = ?,
                category = ?, relevance = ?, kenya_score = ?, kenya_label = ?,
                kenya_reason = ?, last_seen = ?
            WHERE id = ?
            """,
            (
                job.title,
                job.company,
                job.location,
                job.description,
                job.url,
                job.apply_url,
                job.listing_url,
                job.posted_at,
                job.salary,
                job.work_mode,
                json.dumps(job.countries, ensure_ascii=False),
                json.dumps(job.regions, ensure_ascii=False),
                json.dumps(job.tags, ensure_ascii=False),
                job.category,
                job.relevance,
                job.kenya_score,
                job.kenya_label,
                job.kenya_reason,
                now,
                job.id,
            ),
        )
        connection.commit()
        return "updated", bool(connection.execute("SELECT is_new FROM jobs WHERE id = ?", (job.id,)).fetchone()["is_new"])

    is_new = 0 if first_run else 1
    connection.execute(
        """
        INSERT INTO jobs (
            id, source, source_id, title, company, location, description,
            url, apply_url, listing_url, posted_at, salary, work_mode,
            countries, regions, tags, category, relevance,
            kenya_score, kenya_label, kenya_reason,
            first_seen, last_seen, is_new
        ) VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
        """,
        (
            job.id,
            job.source,
            job.source_id,
            job.title,
            job.company,
            job.location,
            job.description,
            job.url,
            job.apply_url,
            job.listing_url,
            job.posted_at,
            job.salary,
            job.work_mode,
            json.dumps(job.countries, ensure_ascii=False),
            json.dumps(job.regions, ensure_ascii=False),
            json.dumps(job.tags, ensure_ascii=False),
            job.category,
            job.relevance,
            job.kenya_score,
            job.kenya_label,
            job.kenya_reason,
            now,
            now,
            is_new,
        ),
    )
    connection.commit()
    return "inserted", bool(is_new)


def expire_new_flags(connection: sqlite3.Connection, new_window_hours: int = 48) -> None:
    cutoff = (datetime.now(timezone.utc) - timedelta(hours=new_window_hours)).replace(microsecond=0).isoformat()
    connection.execute("UPDATE jobs SET is_new = 0 WHERE is_new = 1 AND first_seen < ?", (cutoff,))
    connection.commit()


def record_run(
    connection: sqlite3.Connection,
    *,
    started_at: str,
    source: str,
    found: int,
    relevant: int,
    new_jobs: int,
    errors: list[str],
) -> None:
    connection.execute(
        """
        INSERT INTO runs (started_at, finished_at, source, found, relevant, new_jobs, errors)
        VALUES (?, ?, ?, ?, ?, ?, ?)
        """,
        (started_at, now_iso(), source, found, relevant, new_jobs, json.dumps(errors)),
    )
    connection.commit()


def list_jobs(
    connection: sqlite3.Connection,
    *,
    kenya_only: bool = False,
    strict_kenya: bool = False,
    new_only: bool = False,
    days: int | None = None,
    category: str | None = None,
    source: str | None = None,
    query: str | None = None,
    limit: int = 200,
    sort: str = "newest",
) -> list[Job]:
    clauses: list[str] = []
    params: list[Any] = []
    if strict_kenya:
        clauses.append("kenya_score >= 100")
    elif kenya_only:
        clauses.append("kenya_score >= 65")
    if new_only:
        clauses.append("is_new = 1")
    if days:
        cutoff = (datetime.now(timezone.utc) - timedelta(days=days)).replace(microsecond=0).isoformat()
        clauses.append("(first_seen >= ? OR posted_at >= ?)")
        params.extend([cutoff, cutoff])
    if category:
        clauses.append("category = ?")
        params.append(category)
    if source:
        clauses.append("source = ?")
        params.append(source)
    if query:
        clauses.append("(title LIKE ? OR company LIKE ? OR description LIKE ? OR tags LIKE ?)")
        like = f"%{query}%"
        params.extend([like, like, like, like])

    where = f"WHERE {' AND '.join(clauses)}" if clauses else ""
    if sort == "fit":
        order = "ORDER BY relevance DESC, kenya_score DESC, COALESCE(posted_at, first_seen) DESC"
    elif sort == "score":
        order = "ORDER BY kenya_score DESC, relevance DESC, first_seen DESC"
    elif sort == "company":
        order = "ORDER BY company COLLATE NOCASE ASC, first_seen DESC"
    else:
        order = "ORDER BY COALESCE(posted_at, first_seen) DESC, relevance DESC"
    rows = connection.execute(
        f"SELECT * FROM jobs {where} {order} LIMIT ?",
        (*params, limit),
    ).fetchall()
    return [row_to_job(row) for row in rows]


def stats(connection: sqlite3.Connection) -> dict[str, Any]:
    total = count_jobs(connection)
    kenya = connection.execute("SELECT COUNT(*) AS c FROM jobs WHERE kenya_score >= 65").fetchone()["c"]
    strict = connection.execute("SELECT COUNT(*) AS c FROM jobs WHERE kenya_score >= 100").fetchone()["c"]
    new = connection.execute("SELECT COUNT(*) AS c FROM jobs WHERE is_new = 1").fetchone()["c"]
    new_kenya = connection.execute(
        "SELECT COUNT(*) AS c FROM jobs WHERE is_new = 1 AND kenya_score >= 65"
    ).fetchone()["c"]
    sources = connection.execute("SELECT COUNT(DISTINCT source) AS c FROM jobs").fetchone()["c"]
    last_run = connection.execute(
        "SELECT * FROM runs ORDER BY id DESC LIMIT 1"
    ).fetchone()
    return {
        "total": int(total),
        "kenya": int(kenya),
        "strict_kenya": int(strict),
        "new": int(new),
        "new_kenya": int(new_kenya),
        "sources": int(sources),
        "last_run": dict(last_run) if last_run else None,
    }


def recent_runs(connection: sqlite3.Connection, limit: int = 20) -> list[dict[str, Any]]:
    rows = connection.execute("SELECT * FROM runs ORDER BY id DESC LIMIT ?", (limit,)).fetchall()
    return [dict(row) for row in rows]

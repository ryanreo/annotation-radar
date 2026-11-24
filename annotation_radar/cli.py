from __future__ import annotations

import argparse
import json
import logging
import sys
import webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from functools import partial
from pathlib import Path

from . import __version__
from .classify import relevant, score_job
from .config import DB_PATH, DOCS_DIR, NEW_WINDOW_HOURS, PLATFORMS_PATH, SHORTLIST_PATH
from .db import (
    connect,
    count_jobs,
    expire_new_flags,
    list_jobs,
    recent_runs,
    record_run,
    row_to_job,
    stats,
    upsert_job,
)
from .eligibility import score_kenya
from .export import export_all
from .models import Job
from .shortlist import TAXONOMY_ORDER, ShortlistError, load_shortlist, type_labels
from .sources import SOURCES, source_meta, source_names
from .util import load_json, now_iso, truncate

LOG = logging.getLogger("annotation_radar")


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="annotation-radar",
        description="Kenya-first radar for AI annotation, transcription, and AI-training jobs.",
    )
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    parser.add_argument("-v", "--verbose", action="store_true", help="Show source-level logs.")
    sub = parser.add_subparsers(dest="command", required=True)

    scan = sub.add_parser("scan", help="Fetch jobs from enabled sources.")
    scan.add_argument(
        "--source",
        action="append",
        choices=source_names(),
        help="Only scan this source. Repeat for multiple sources.",
    )
    scan.add_argument("--all", action="store_true", help="Scan every enabled source (default).")
    scan.add_argument("--limit", type=int, default=40, help="Per-source result cap (default: 40).")
    scan.add_argument("--scrapling", action="store_true", help="Use Scrapling for HTML sources if installed.")
    scan.add_argument("--stealth", action="store_true", help="Use Scrapling stealth browser (implies --scrapling).")
    scan.add_argument("--no-export", action="store_true", help="Skip writing docs/data after the scan.")
    scan.add_argument(
        "--reset",
        action="store_true",
        help="Delete the local database first and treat this run as fresh (useful for a clean demo).",
    )
    scan.add_argument("--quiet", action="store_true", help="Only print the final summary.")

    listing = sub.add_parser("list", help="List jobs already in the local database.")
    listing.add_argument("--kenya", action="store_true", help="Only Kenya-eligible/likely roles.")
    listing.add_argument("--strict-kenya", action="store_true", help="Only explicitly Kenya-eligible roles.")
    listing.add_argument("--new", action="store_true", help="Only jobs first seen within the new window.")
    listing.add_argument("--days", type=int, help="Only jobs first seen or posted within N days.")
    listing.add_argument("--category", help="Filter by video/image/audio/llm/general.")
    listing.add_argument("--source", help="Filter by source name.")
    listing.add_argument("--query", help="Search title, company, description, and tags.")
    listing.add_argument("--limit", type=int, default=30)
    listing.add_argument("--sort", choices=["newest", "fit", "score", "company"], default="newest")
    listing.add_argument("--json", action="store_true", help="Print machine-readable JSON.")

    digest = sub.add_parser("digest", help="Write a Markdown digest of current matches.")
    digest.add_argument("--kenya", action="store_true", default=True, help="Kenya-eligible only (default).")
    digest.add_argument("--all", action="store_true", help="Include all jobs, not just Kenya-eligible.")
    digest.add_argument(
        "--new",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Only jobs discovered in the new window (default: on; use --no-new to include older jobs).",
    )
    digest.add_argument("--limit", type=int, default=25)
    digest.add_argument("--out", default="digest.md", help="Output Markdown path.")

    platforms = sub.add_parser("platforms", help="Show the curated platform directory.")
    platforms.add_argument("--kenya", action="store_true", help="Only Kenya-eligible/likely platforms.")
    platforms.add_argument("--json", action="store_true")

    shortlist = sub.add_parser(
        "shortlist",
        help="Show the 10-site high-quality annotation shortlist, with all-type coverage.",
    )
    shortlist.add_argument("--limit", type=int, default=10, help="Number of sites to show (default: 10).")
    shortlist.add_argument(
        "--type",
        action="append",
        choices=TAXONOMY_ORDER,
        help="Only sites covering this annotation type. Repeat for multiple types.",
    )
    shortlist.add_argument(
        "--all-types",
        action="store_true",
        help="Fail unless the selected sites cover every annotation type in the taxonomy.",
    )
    shortlist.add_argument("--json", action="store_true", help="Print machine-readable JSON.")

    sub.add_parser("stats", help="Show database and scan statistics.")
    sub.add_parser("sources", help="List configured live sources.")
    sub.add_parser(
        "reclassify",
        help="Re-score stored jobs after changing classification or eligibility rules (no network).",
    )

    serve = sub.add_parser("serve", help="Serve the static dashboard locally.")
    serve.add_argument("--port", type=int, default=8787)
    serve.add_argument("--no-open", action="store_true", help="Do not open a browser.")

    return parser


def _job_from_source(job: Job) -> Job:
    return score_kenya(score_job(job))


def _print_source_result(name: str, raw: int, relevant_count: int, inserted: int, updated: int, new_count: int) -> None:
    print(
        f"  {name:<12} raw={raw:<4} relevant={relevant_count:<3} "
        f"new={new_count:<3} updated={updated:<3} inserted={inserted}"
    )


def scan(args: argparse.Namespace) -> int:
    source_list = args.source or source_names()
    if args.all:
        source_list = source_names()
    if not source_list:
        print("No sources selected.", file=sys.stderr)
        return 2

    if args.reset:
        for suffix in ("", "-wal", "-shm"):
            Path(str(DB_PATH) + suffix).unlink(missing_ok=True)
        print("Reset: local database cleared; this scan is treated as fresh.")

    connection = connect(str(DB_PATH))
    first_run = False if args.reset else count_jobs(connection) == 0
    if first_run:
        print("First run: existing jobs are treated as baseline, not 'new'.")

    all_errors: list[str] = []
    total_relevant = 0
    total_new = 0
    total_inserted = 0

    print(f"Scanning {len(source_list)} source(s)…")
    for name in source_list:
        if name not in SOURCES:
            continue
        meta, fetcher = SOURCES[name]
        started_at = now_iso()
        errors: list[str] = []
        try:
            raw_jobs = fetcher(
                limit=args.limit,
                use_scrapling=args.scrapling or args.stealth,
                stealth=args.stealth,
            )
        except Exception as exc:  # noqa: BLE001
            errors.append(str(exc))
            raw_jobs = []
            LOG.warning("%s failed: %s", name, exc)

        raw_count = len(raw_jobs)
        relevant_jobs: list[Job] = []
        seen_ids: set[str] = set()
        for job in raw_jobs:
            if not job.title or not job.id or job.id in seen_ids:
                continue
            seen_ids.add(job.id)
            job = _job_from_source(job)
            if not relevant(job):
                continue
            relevant_jobs.append(job)

        inserted = 0
        updated = 0
        new_count = 0
        for job in relevant_jobs:
            state, is_new = upsert_job(
                connection,
                job,
                first_run=first_run,
                new_window_hours=NEW_WINDOW_HOURS,
            )
            if state == "inserted":
                inserted += 1
                if is_new:
                    new_count += 1
            else:
                updated += 1

        total_relevant += len(relevant_jobs)
        total_new += new_count
        total_inserted += inserted
        record_run(
            connection,
            started_at=started_at,
            source=name,
            found=raw_count,
            relevant=len(relevant_jobs),
            new_jobs=new_count,
            errors=errors,
        )
        all_errors.extend(f"{name}: {error}" for error in errors)
        if not args.quiet:
            _print_source_result(name, raw_count, len(relevant_jobs), inserted, updated, new_count)

    expire_new_flags(connection, NEW_WINDOW_HOURS)
    summary = stats(connection)
    connection.close()

    if not args.no_export:
        connection = connect(str(DB_PATH))
        meta = export_all(
            connection,
            docs_dir=str(DOCS_DIR),
            platforms_path=str(PLATFORMS_PATH),
            shortlist_path=str(SHORTLIST_PATH),
        )
        connection.close()
        print(f"Dashboard data written to {Path(DOCS_DIR) / 'data'}")

    print(
        f"\nDone. relevant={total_relevant} new={total_new} inserted={total_inserted} "
        f"total_jobs={summary['total']} kenya={summary['kenya']} new_kenya={summary['new_kenya']}"
    )
    if all_errors:
        print(f"{len(all_errors)} source error(s); run with -v for details.", file=sys.stderr)
    return 0


def _format_job_line(job: Job) -> str:
    flags = []
    if job.is_new:
        flags.append("NEW")
    flags.append(f"K{job.kenya_score:>3}")
    flags.append(f"{job.relevance:>3}")
    title = truncate(job.title, 48)
    company = truncate(job.company or "—", 24)
    location = truncate(job.location or "—", 20)
    return (
        f"{' '.join(flags):<12} {title:<48} {company:<24} "
        f"{job.source:<10} {location:<20} {job.kenya_label}"
    )


def list_command(args: argparse.Namespace) -> int:
    connection = connect(str(DB_PATH))
    jobs = list_jobs(
        connection,
        kenya_only=args.kenya,
        strict_kenya=args.strict_kenya,
        new_only=args.new,
        days=args.days,
        category=args.category,
        source=args.source,
        query=args.query,
        limit=args.limit,
        sort=args.sort,
    )
    connection.close()
    if args.json:
        print(json.dumps([job.to_dict() for job in jobs], ensure_ascii=False, indent=2))
        return 0
    if not jobs:
        print("No matching jobs. Run `python -m annotation_radar scan` first, or relax the filters.")
        return 0
    print(f"{'FLAGS':<12} {'TITLE':<48} {'COMPANY':<24} {'SOURCE':<10} {'LOCATION':<20} KENYA")
    print("-" * 138)
    for job in jobs:
        print(_format_job_line(job))
        if job.salary:
            print(f"{'':<12} pay: {job.salary}")
        link = job.apply_url or job.url or job.listing_url
        if link:
            print(f"{'':<12} {link}")
    return 0


def digest_command(args: argparse.Namespace) -> int:
    connection = connect(str(DB_PATH))
    jobs = list_jobs(
        connection,
        kenya_only=not args.all,
        new_only=args.new,
        limit=args.limit,
        sort="score",
    )
    connection.close()
    lines = [
        "# Annotation Radar — latest matches",
        "",
        f"_Generated {datetime.now().strftime('%Y-%m-%d %H:%M')} · "
        f"{len(jobs)} job(s)_",
        "",
    ]
    if not jobs:
        lines.append("No matches. Run a scan or relax the filters.")
    for job in jobs:
        lines.extend(
            [
                f"## {job.title}",
                f"**{job.company or 'Unknown company'}** · {job.source}",
                "",
                f"- Location: {job.location or 'Not stated'}",
                f"- Kenya: **{job.kenya_label}** ({job.kenya_score}/100) — {job.kenya_reason}",
                f"- Relevance: {job.relevance}/100 · category: {job.category or '—'}",
            ]
        )
        if job.salary:
            lines.append(f"- Pay: {job.salary}")
        if job.posted_at:
            lines.append(f"- Posted: {job.posted_at}")
        link = job.apply_url or job.url or job.listing_url
        if link:
            lines.append(f"- Apply: {link}")
        lines.append("")
    output = Path(args.out)
    output.write_text("\n".join(lines), encoding="utf-8")
    print(f"Wrote {output.resolve()}")
    return 0


def platforms_command(args: argparse.Namespace) -> int:
    data = load_json(str(PLATFORMS_PATH), default=[]) or []
    if args.kenya:
        data = [item for item in data if item.get("kenya") in {"eligible", "likely", "yes"}]
    if args.json:
        print(json.dumps(data, ensure_ascii=False, indent=2))
        return 0
    print(f"{'PLATFORM':<30} {'KENYA':<12} {'PAY':<28} FOCUS")
    print("-" * 120)
    for item in data:
        print(
            f"{truncate(item.get('name', ''), 30):<30} "
            f"{item.get('kenya', ''):<12} "
            f"{truncate(item.get('pay', ''), 28):<28} "
            f"{truncate(item.get('focus', ''), 44)}"
        )
    return 0


def shortlist_command(args: argparse.Namespace) -> int:
    try:
        data = load_shortlist(str(SHORTLIST_PATH))
    except ShortlistError as exc:
        print(f"Shortlist error: {exc}", file=sys.stderr)
        return 2

    sites = data.select(limit=args.limit, types=args.type)
    if not sites:
        print("No shortlist sites match those annotation types.", file=sys.stderr)
        return 1

    missing = data.missing_types(sites)
    if args.all_types and missing:
        labels = type_labels(data.taxonomy)
        print(
            "Selected sites do not cover: " + ", ".join(labels.get(item, item) for item in missing),
            file=sys.stderr,
        )
        return 1

    if args.json:
        print(json.dumps(data.to_dict(sites), ensure_ascii=False, indent=2))
        return 0

    labels = type_labels(data.taxonomy)
    print(f"{data.title}")
    print(f"{data.criteria}")
    print()
    print(f"{'#':<3} {'QUALITY':<8} {'SITE':<34} {'KENYA':<10} {'TYPES':<6} COVERAGE")
    print("-" * 132)
    for site in sites:
        coverage = ", ".join(labels.get(item, item) for item in site.annotation_types)
        print(
            f"{site.rank:<3} {site.quality:<8} {truncate(site.name, 34):<34} "
            f"{site.kenya:<10} {site.coverage_count}/6   {coverage}"
        )
        print(f"    {site.url}")
    print()
    print("Coverage across the selected sites:")
    coverage = data.coverage(sites)
    for type_id in data.type_ids:
        names = coverage[type_id]
        print(f"  {labels.get(type_id, type_id):<12} {len(names)}/{len(sites)}  {', '.join(names)}")
    print()
    print(
        f"{sum(1 for site in sites if site.coverage_count == 6)} of {len(sites)} sites cover all six "
        "annotation families; every site covers at least four."
    )
    if missing:
        print("Not covered by this selection: " + ", ".join(labels.get(item, item) for item in missing))
    else:
        print("All six annotation families are covered by this selection.")
    return 0


def stats_command(args: argparse.Namespace) -> int:
    connection = connect(str(DB_PATH))
    summary = stats(connection)
    runs = recent_runs(connection, limit=8)
    connection.close()
    print(json.dumps({"stats": summary, "recent_runs": runs}, indent=2, ensure_ascii=False))
    return 0


def sources_command(args: argparse.Namespace) -> int:
    for meta in source_meta():
        print(f"{meta.name:<12} {meta.kind:<10} {meta.url}")
        print(f"{'':<12} {meta.description}")
    return 0


def reclassify_command(args: argparse.Namespace) -> int:
    """Apply current rules to rows already in the database, without fetching."""
    connection = connect(str(DB_PATH))
    rows = connection.execute("SELECT * FROM jobs").fetchall()
    kept = 0
    removed = 0
    for row in rows:
        job = _job_from_source(row_to_job(row))
        if not relevant(job):
            connection.execute("DELETE FROM jobs WHERE id = ?", (job.id,))
            removed += 1
            continue
        upsert_job(connection, job, first_run=False)
        kept += 1
    connection.commit()
    expire_new_flags(connection, NEW_WINDOW_HOURS)
    summary = stats(connection)
    connection.close()

    connection = connect(str(DB_PATH))
    export_all(
        connection,
        docs_dir=str(DOCS_DIR),
        platforms_path=str(PLATFORMS_PATH),
        shortlist_path=str(SHORTLIST_PATH),
    )
    connection.close()
    print(
        f"Reclassified {len(rows)} rows: kept={kept} removed={removed} "
        f"total={summary['total']} kenya={summary['kenya']}"
    )
    return 0


class _DashboardHandler(SimpleHTTPRequestHandler):
    """Static handler that never lets a browser cache stale dashboard data."""

    def end_headers(self) -> None:
        self.send_header("Cache-Control", "no-store, max-age=0")
        super().end_headers()


def serve_command(args: argparse.Namespace) -> int:
    DOCS_DIR.mkdir(parents=True, exist_ok=True)
    connection = connect(str(DB_PATH))
    export_all(
        connection,
        docs_dir=str(DOCS_DIR),
        platforms_path=str(PLATFORMS_PATH),
        shortlist_path=str(SHORTLIST_PATH),
    )
    connection.close()
    handler = partial(_DashboardHandler, directory=str(DOCS_DIR))
    server = None
    last_error: OSError | None = None
    for candidate in range(args.port, args.port + 10):
        try:
            server = ThreadingHTTPServer(("127.0.0.1", candidate), handler)
            break
        except OSError as exc:
            last_error = exc
    if server is None:
        print(f"Could not bind a port: {last_error}", file=sys.stderr)
        return 1
    url = f"http://127.0.0.1:{server.server_address[1]}/"
    print(f"Serving Annotation Radar at {url}")
    if not args.no_open:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")
    finally:
        server.server_close()
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    logging.basicConfig(
        level=logging.DEBUG if args.verbose else logging.WARNING,
        format="%(levelname)s %(name)s: %(message)s",
    )
    if args.command == "scan":
        return scan(args)
    if args.command == "list":
        return list_command(args)
    if args.command == "digest":
        return digest_command(args)
    if args.command == "platforms":
        return platforms_command(args)
    if args.command == "shortlist":
        return shortlist_command(args)
    if args.command == "stats":
        return stats_command(args)
    if args.command == "sources":
        return sources_command(args)
    if args.command == "reclassify":
        return reclassify_command(args)
    if args.command == "serve":
        return serve_command(args)
    parser.print_help()
    return 2


if __name__ == "__main__":
    raise SystemExit(main())

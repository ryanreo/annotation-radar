from __future__ import annotations

import gzip
import json
import logging
import re
import time
import urllib.error
import urllib.parse
import urllib.request
import zlib
from typing import Any

from .util import clean_text, parse_date

LOG = logging.getLogger("annotation_radar.fetch")

DEFAULT_HEADERS = {
    "User-Agent": (
        "AnnotationRadar/0.1 (+https://github.com/ryanreo/annotation-radar; "
        "Kenya-first job discovery; contact: ryanosagiede4@gmail.com)"
    ),
    "Accept": "application/json, text/html;q=0.9, */*;q=0.8",
    "Accept-Language": "en-KE,en;q=0.9",
    "Accept-Encoding": "gzip, deflate",
}


class FetchError(RuntimeError):
    pass


def _decode_response(response: Any) -> str:
    raw = response.read()
    encoding = (response.headers.get("Content-Encoding") or "").lower()
    if encoding == "gzip":
        raw = gzip.decompress(raw)
    elif encoding == "deflate":
        raw = zlib.decompress(raw)
    charset = response.headers.get_content_charset() or "utf-8"
    return raw.decode(charset, errors="replace")


def get_text(
    url: str,
    *,
    timeout: int = 25,
    retries: int = 2,
    headers: dict[str, str] | None = None,
) -> str:
    merged = dict(DEFAULT_HEADERS)
    if headers:
        merged.update(headers)
    last_error: Exception | None = None
    for attempt in range(retries + 1):
        try:
            request = urllib.request.Request(url, headers=merged)
            with urllib.request.urlopen(request, timeout=timeout) as response:
                return _decode_response(response)
        except (urllib.error.HTTPError, urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if attempt < retries:
                time.sleep(1.0 + attempt * 1.5)
    raise FetchError(f"GET {url} failed: {last_error}") from last_error


def get_json(url: str, *, timeout: int = 25, retries: int = 2) -> Any:
    text = get_text(url, timeout=timeout, retries=retries)
    try:
        return json.loads(text)
    except json.JSONDecodeError as exc:
        raise FetchError(f"GET {url} returned invalid JSON: {exc}") from exc


def fetch_html(
    url: str,
    *,
    use_scrapling: bool = False,
    stealth: bool = False,
    timeout: int = 30,
) -> str:
    """Fetch a page, optionally through Scrapling.

    Scrapling is intentionally optional: the core radar uses only the standard
    library. When installed, `--scrapling` uses the hardening to render JS-heavy
    or bot-protected career pages.
    """
    if not use_scrapling:
        return get_text(url, timeout=timeout)

    try:
        if stealth:
            from scrapling.fetchers import StealthyFetcher  # type: ignore

            page = StealthyFetcher.fetch(
                url,
                headless=True,
                network_idle=True,
                timeout=timeout * 1000,
            )
        else:
            from scrapling.fetchers import Fetcher  # type: ignore

            page = Fetcher.get(url, timeout=timeout)

        for attribute in ("html_content", "body", "text"):
            value = getattr(page, attribute, None)
            if isinstance(value, str) and value.strip():
                return value

        value = str(page)
        if value.strip():
            return value
        raise FetchError("Scrapling returned an empty page")
    except ImportError as exc:
        raise FetchError(
            "Scrapling is not installed. Use: pip install -r requirements-optional.txt"
        ) from exc
    except Exception as exc:  # noqa: BLE001 - optional backend must degrade cleanly
        raise FetchError(f"Scrapling failed for {url}: {exc}") from exc


def absolute_url(base: str, href: str) -> str:
    if not href:
        return ""
    return urllib.parse.urljoin(base, href)


def extract_next_data(html: str) -> dict[str, Any] | None:
    match = re.search(
        r'<script[^>]+id=["\']__NEXT_DATA__["\'][^>]*>(.*?)</script>',
        html,
        re.S | re.I,
    )
    if not match:
        return None
    try:
        data = json.loads(match.group(1))
    except json.JSONDecodeError:
        return None
    return data if isinstance(data, dict) else None


def extract_json_ld(html: str) -> list[dict[str, Any]]:
    blocks: list[dict[str, Any]] = []
    for match in re.finditer(
        r'<script[^>]+type=["\']application/ld\+json["\'][^>]*>(.*?)</script>',
        html,
        re.S | re.I,
    ):
        try:
            value = json.loads(match.group(1))
        except json.JSONDecodeError:
            continue
        candidates = value if isinstance(value, list) else [value]
        for candidate in candidates:
            if not isinstance(candidate, dict):
                continue
            if "@graph" in candidate:
                for node in candidate.get("@graph") or []:
                    if isinstance(node, dict):
                        blocks.append(node)
            else:
                blocks.append(candidate)
    return blocks


def _location_text(job: dict[str, Any]) -> str:
    locations = job.get("jobLocation") or []
    if isinstance(locations, dict):
        locations = [locations]
    parts: list[str] = []
    for location in locations:
        if not isinstance(location, dict):
            continue
        address = location.get("address") or {}
        if isinstance(address, dict):
            for key in ("addressLocality", "addressRegion", "addressCountry"):
                value = address.get(key)
                if value:
                    parts.append(str(value))
        name = location.get("name")
        if name:
            parts.append(str(name))
    return ", ".join(dict.fromkeys(parts))


def json_ld_jobs(html: str, page_url: str, source: str) -> list[dict[str, Any]]:
    jobs: list[dict[str, Any]] = []
    for block in extract_json_ld(html):
        job_type = block.get("@type")
        types = job_type if isinstance(job_type, list) else [job_type]
        if not any(str(item).lower() == "jobposting" for item in types if item):
            continue
        org = block.get("hiringOrganization") or {}
        if isinstance(org, dict):
            company = clean_text(org.get("name"))
        else:
            company = clean_text(org)
        jobs.append(
            {
                "source": source,
                "source_id": str(block.get("identifier") or block.get("url") or page_url),
                "title": clean_text(block.get("title")),
                "company": company,
                "location": _location_text(block),
                "description": clean_text(block.get("description")),
                "url": absolute_url(page_url, str(block.get("url") or page_url)),
                "posted_at": parse_date(block.get("datePosted")),
                "work_mode": "remote" if "remote" in str(block.get("jobLocationType", "")).lower() else "",
                "raw": block,
            }
        )
    return jobs


def getro_jobs_from_search(html: str, board_url: str, source: str) -> list[dict[str, Any]]:
    data = extract_next_data(html)
    if not data:
        return []
    try:
        state = data["props"]["pageProps"]["initialState"]
    except (KeyError, TypeError):
        return []
    found = (state.get("jobs") or {}).get("found") or []
    results: list[dict[str, Any]] = []
    for job in found:
        if not isinstance(job, dict):
            continue
        organization = job.get("organization") or {}
        if not isinstance(organization, dict):
            organization = {}
        company = clean_text(organization.get("name"))
        org_slug = clean_text(organization.get("slug"))
        slug = clean_text(job.get("slug"))
        listing_url = ""
        if org_slug and slug:
            listing_url = f"https://jobs.techstars.com/companies/{org_slug}/jobs/{slug}"
        locations = job.get("locations") or job.get("searchableLocations") or []
        if isinstance(locations, dict):
            locations = [locations]
        location_parts: list[str] = []
        for item in locations:
            if isinstance(item, dict):
                location_parts.append(
                    clean_text(
                        item.get("name")
                        or item.get("location")
                        or item.get("formattedAddress")
                        or ""
                    )
                )
            elif item:
                location_parts.append(clean_text(item))
        results.append(
            {
                "source": source,
                "source_id": str(job.get("id") or slug or job.get("url")),
                "title": clean_text(job.get("title")),
                "company": company,
                "location": ", ".join(dict.fromkeys(part for part in location_parts if part)),
                "description": "",
                "url": clean_text(job.get("url")) or listing_url,
                "apply_url": clean_text(job.get("url")),
                "listing_url": listing_url,
                "posted_at": parse_date(job.get("createdAt")),
                "work_mode": clean_text(job.get("workMode")),
                "tags": [clean_text(tag) for tag in (job.get("skills") or []) if tag],
                "raw": job,
            }
        )
    return results


def getro_job_detail(html: str) -> dict[str, Any]:
    data = extract_next_data(html)
    if not data:
        return {}
    try:
        state = data["props"]["pageProps"]["initialState"]
        current = (state.get("jobs") or {}).get("currentJob") or {}
    except (KeyError, TypeError):
        return {}
    if not isinstance(current, dict):
        return {}
    return current

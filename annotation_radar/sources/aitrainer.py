from __future__ import annotations

import html as html_lib
import json
import logging
import re

from ..fetch import fetch_html
from ..models import SourceMeta
from ..util import clean_text, parse_date, strip_html
from .base import make_job

LOG = logging.getLogger("annotation_radar.aitrainer")

META = SourceMeta(
    name="aitrainer",
    kind="html",
    url="https://aitrainer.work/jobs/kenya",
    description="Kenya-filtered AI training and annotation job board.",
)

URL = "https://aitrainer.work/jobs/kenya"

PLATFORM_NAMES = {
    "micro1": "micro1",
    "mercor": "Mercor",
    "turing": "Turing",
    "ethos": "Ethos",
    "sme-careers": "SME Careers",
    "sme_careers": "SME Careers",
    "alignerr": "Alignerr",
    "outlier": "Outlier",
    "perle": "Perle",
    "meridial": "Meridial",
    "afterquery": "AfterQuery",
    "handshake": "Handshake AI",
    "invisible": "Invisible Technologies",
}

CARD_RE = re.compile(r"<article class=\"job-card.*?</article>", re.S)
ATTR_RE = re.compile(r"(data-[a-z0-9-]+)=\"([^\"]*)\"", re.I)
LINK_RE = re.compile(r"<a[^>]+href=\"([^\"]+)\"", re.I)


def _parse_json_attr(value: str) -> list:
    value = html_lib.unescape(value or "")
    try:
        parsed = json.loads(value)
        return parsed if isinstance(parsed, list) else [parsed]
    except json.JSONDecodeError:
        return []


def fetch(limit: int = 40, use_scrapling: bool = False, stealth: bool = False) -> list:
    del limit
    try:
        page = fetch_html(URL, use_scrapling=use_scrapling, stealth=stealth)
    except Exception as exc:  # noqa: BLE001
        LOG.warning("aitrainer failed: %s", exc)
        return []

    jobs = []
    for match in CARD_RE.finditer(page):
        card = match.group(0)
        attrs = {key.lower(): html_lib.unescape(value) for key, value in ATTR_RE.findall(card)}
        job_id = attrs.get("data-job-id", "").strip()
        title = attrs.get("data-umami-event-job-title") or ""
        if not job_id or not title:
            continue
        link_match = LINK_RE.search(card)
        href = link_match.group(1) if link_match else ""
        url = f"https://aitrainer.work{href}" if href.startswith("/") else href
        platform = attrs.get("data-platform", "").strip()
        company = PLATFORM_NAMES.get(platform.lower(), platform.replace("-", " ").title())
        regions = _parse_json_attr(attrs.get("data-regions", "[]"))
        region_text = ", ".join(str(region) for region in regions)
        pay = attrs.get("data-pay", "").strip()
        pay_model = attrs.get("data-pay-model", "").strip()
        salary = f"${pay}/{pay_model}" if pay and pay_model and pay_model != "task" else (f"${pay}/task" if pay else "")
        search_terms = attrs.get("data-search-terms", "")
        domain = attrs.get("data-domain", "")

        # The wrapper immediately before each card carries the posting date.
        window_start = max(0, match.start() - 900)
        before = page[window_start : match.start()]
        date_match = re.findall(r'data-date="([^"]+)"', before)
        posted_at = parse_date(date_match[-1]) if date_match else ""

        description = f"{strip_html(card)} {search_terms}".strip()
        jobs.append(
            make_job(
                source="aitrainer",
                source_id=job_id,
                title=title,
                company=company,
                location=region_text or "Remote",
                description=description,
                url=url,
                apply_url=url,
                posted_at=posted_at,
                salary=salary,
                work_mode="remote" if "remote" in region_text.lower() else "",
                tags=[domain] if domain else [],
                raw={"regions": regions, "domain": domain, "platform": platform},
            )
        )
    LOG.info("aitrainer: %s cards", len(jobs))
    return jobs

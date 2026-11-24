from __future__ import annotations

import json
import os
import shutil
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest.mock import patch

from annotation_radar.classify import classify, relevant, score_job
from annotation_radar.db import (
    connect,
    expire_new_flags,
    list_jobs,
    stats,
    upsert_job,
)
from annotation_radar.eligibility import score_kenya
from annotation_radar.export import export_all
from annotation_radar.fetch import (
    getro_job_detail,
    getro_jobs_from_search,
    json_ld_jobs,
)
from annotation_radar.models import Job
from annotation_radar.shortlist import (
    TAXONOMY_ORDER,
    ShortlistError,
    load_shortlist,
)
from annotation_radar.sources.base import salary_from_text
from annotation_radar.sources.freehire import fetch as fetch_freehire
from annotation_radar.util import parse_date, stable_id


def make_job(**overrides) -> Job:
    values = {
        "source": "test",
        "source_id": "1",
        "title": "Video Annotator",
        "company": "Example",
        "location": "Remote",
        "description": "",
    }
    values.update(overrides)
    return Job(**values)


class ClassificationTests(unittest.TestCase):
    def test_video_annotation_scores_as_video(self) -> None:
        result = classify(
            "AI Trainer - Video Annotation",
            "Annotate short video clips, tag objects and actions, and evaluate video quality.",
        )
        self.assertEqual(result.category, "video")
        self.assertGreaterEqual(result.relevance, 16)
        self.assertIn("video annotation", result.matched)

    def test_sales_role_is_not_an_annotation_job(self) -> None:
        result = classify(
            "Enterprise Account Manager - AI/ML Data Services",
            "Sell data annotation services to enterprise customers.",
        )
        self.assertEqual(result.category, "other")
        self.assertEqual(result.relevance, 0)

    def test_annotation_specialist_with_engineering_title_is_kept(self) -> None:
        result = classify(
            "Data Annotation Specialist - Software Engineer (Agent Trajectories)",
            "Use Python and Bash to build and validate agentic workflows for model training.",
        )
        self.assertNotEqual(result.category, "other")

    def test_strong_title_reaches_relevance_threshold(self) -> None:
        job = score_job(make_job(title="Data Annotator", description=""))
        self.assertTrue(relevant(job))
        self.assertGreaterEqual(job.relevance, 16)

    def test_unrelated_title_is_ignored(self) -> None:
        result = classify("Senior Backend Engineer", "Build APIs and services.")
        self.assertEqual(result.category, "other")


class EligibilityTests(unittest.TestCase):
    def test_explicit_kenya_country_code(self) -> None:
        job = score_kenya(make_job(countries=["ke"]))
        self.assertEqual(job.kenya_score, 100)
        self.assertEqual(job.kenya_label, "Kenya eligible")

    def test_kenya_in_location(self) -> None:
        job = score_kenya(make_job(location="Nairobi, Kenya"))
        self.assertEqual(job.kenya_score, 100)

    def test_other_african_country_is_not_kenya_eligible(self) -> None:
        job = score_kenya(make_job(countries=["za"], location="Cape Town"))
        self.assertEqual(job.kenya_score, 35)
        self.assertEqual(job.kenya_label, "Other African country")
        self.assertLess(job.kenya_score, 65)

    def test_explicit_kenya_exclusion(self) -> None:
        job = score_kenya(make_job(description="This role is not available in Kenya."))
        self.assertEqual(job.kenya_score, 0)
        self.assertEqual(job.kenya_label, "Restricted")

    def test_us_only_is_restricted_even_with_global_language(self) -> None:
        job = score_kenya(
            make_job(
                location="Remote",
                description="US only. Join our global network of AI trainers.",
            )
        )
        self.assertEqual(job.kenya_score, 0)

    def test_generic_global_network_is_not_worldwide(self) -> None:
        job = score_kenya(
            make_job(
                location="London",
                description="We are a global network of annotation professionals.",
            )
        )
        self.assertLess(job.kenya_score, 65)
        self.assertEqual(job.kenya_label, "Unclear")

    def test_explicit_worldwide_description(self) -> None:
        job = score_kenya(
            make_job(
                location="Remote",
                description="This is a remote role open worldwide to anyone with a laptop.",
            )
        )
        self.assertEqual(job.kenya_score, 85)
        self.assertEqual(job.kenya_label, "Worldwide")

    def test_country_list_without_kenya_wins_over_worldwide_location(self) -> None:
        job = score_kenya(
            make_job(
                location="Remote",
                countries=["ca"],
                description="Work from anywhere in the world.",
            )
        )
        self.assertEqual(job.kenya_label, "Country-restricted")


class DatabaseTests(unittest.TestCase):
    def setUp(self) -> None:
        self.temp = tempfile.TemporaryDirectory()
        self.path = os.path.join(self.temp.name, "radar.db")
        self.connection = connect(self.path)

    def tearDown(self) -> None:
        self.connection.close()
        self.temp.cleanup()

    def test_first_run_is_baseline(self) -> None:
        state, is_new = upsert_job(
            self.connection,
            make_job(id="a"),
            first_run=True,
            new_window_hours=48,
        )
        self.assertEqual(state, "inserted")
        self.assertFalse(is_new)
        self.assertEqual(stats(self.connection)["new"], 0)

    def test_later_runs_mark_new_jobs(self) -> None:
        upsert_job(self.connection, make_job(id="a"), first_run=True)
        state, is_new = upsert_job(
            self.connection,
            make_job(id="b", source_id="2"),
            first_run=False,
        )
        self.assertEqual(state, "inserted")
        self.assertTrue(is_new)
        self.assertEqual(stats(self.connection)["new"], 1)

    def test_existing_job_is_updated_and_not_duplicated(self) -> None:
        upsert_job(self.connection, make_job(id="a"), first_run=True)
        state, is_new = upsert_job(
            self.connection,
            make_job(id="a", title="Updated title"),
            first_run=False,
        )
        self.assertEqual(state, "updated")
        self.assertFalse(is_new)
        self.assertEqual(stats(self.connection)["total"], 1)

    def test_strict_kenya_filter_works_without_kenya_flag(self) -> None:
        ke = score_kenya(make_job(id="ke", countries=["ke"]))
        other = score_kenya(make_job(id="other", source_id="2", location="London"))
        upsert_job(self.connection, ke, first_run=True)
        upsert_job(self.connection, other, first_run=True)

        jobs = list_jobs(self.connection, strict_kenya=True)
        self.assertEqual([job.id for job in jobs], ["ke"])

    def test_new_window_expiry(self) -> None:
        upsert_job(self.connection, make_job(id="a"), first_run=False)
        old = (datetime.now(timezone.utc) - timedelta(hours=72)).replace(microsecond=0).isoformat()
        self.connection.execute("UPDATE jobs SET first_seen = ? WHERE id = ?", (old, "a"))
        self.connection.commit()
        expire_new_flags(self.connection, 48)
        self.assertEqual(stats(self.connection)["new"], 0)


class ParserTests(unittest.TestCase):
    def test_parse_iso_date(self) -> None:
        self.assertEqual(parse_date("2026-10-29T12:00:00Z"), "2026-10-29T12:00:00+00:00")

    def test_parse_unix_milliseconds(self) -> None:
        self.assertTrue(parse_date(1_790_000_000_000).startswith("2026-"))

    def test_salary_from_text(self) -> None:
        self.assertEqual(salary_from_text("Pay is $25-30 per hour."), "$25-30 per hour")

    def test_stable_id_is_deterministic(self) -> None:
        self.assertEqual(stable_id("a", "b"), stable_id("a", "b"))
        self.assertNotEqual(stable_id("a", "b"), stable_id("a", "c"))

    def test_json_ld_job_posting(self) -> None:
        html = """
        <script type="application/ld+json">
        {"@type":"JobPosting","title":"Video Annotator",
         "description":"Annotate video clips.",
         "datePosted":"2026-10-20",
         "hiringOrganization":{"name":"Example AI"},
         "jobLocation":{"address":{"addressLocality":"Nairobi","addressCountry":"KE"}},
         "url":"https://example.com/jobs/1"}
        </script>
        """
        jobs = json_ld_jobs(html, "https://example.com/jobs/1", "example")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["company"], "Example AI")
        self.assertIn("Nairobi", jobs[0]["location"])

    def test_getro_search_and_detail(self) -> None:
        payload = {
            "props": {
                "pageProps": {
                    "initialState": {
                        "jobs": {
                            "found": [
                                {
                                    "id": 7,
                                    "title": "Video Annotation Contractor",
                                    "slug": "video-annotation",
                                    "organization": {"name": "Beatpulse", "slug": "beatpulse"},
                                    "locations": [{"name": "Remote"}],
                                    "createdAt": "2026-07-27T10:00:00Z",
                                    "workMode": "remote",
                                }
                            ]
                        }
                    }
                }
            }
        }
        html = f'<script id="__NEXT_DATA__" type="application/json">{json.dumps(payload)}</script>'
        jobs = getro_jobs_from_search(html, "https://jobs.techstars.com/jobs", "techstars")
        self.assertEqual(len(jobs), 1)
        self.assertEqual(jobs[0]["company"], "Beatpulse")
        self.assertIn("/companies/beatpulse/jobs/video-annotation", jobs[0]["listing_url"])

        detail_payload = {
            "props": {
                "pageProps": {
                    "initialState": {
                        "jobs": {
                            "currentJob": {
                                "description": "Annotate video frames.",
                                "compensationPublic": True,
                                "compensationCurrency": "USD",
                                "compensationPeriod": "hour",
                                "compensationAmountMinCents": 800,
                                "compensationAmountMaxCents": 1000,
                            }
                        }
                    }
                }
            }
        }
        detail_html = (
            f'<script id="__NEXT_DATA__" type="application/json">'
            f"{json.dumps(detail_payload)}</script>"
        )
        detail = getro_job_detail(detail_html)
        self.assertEqual(detail["description"], "Annotate video frames.")

    def test_freehire_parser_normalises_countries_and_requirements(self) -> None:
        row = {
            "public_slug": "video-annotator-kenya",
            "title": "Video Annotator",
            "company": "Example",
            "location": "Nairobi",
            "url": "https://example.com/apply",
            "description": "<p>Annotate video clips.</p>",
            "countries": ["ke"],
            "regions": ["africa"],
            "skills": ["video"],
            "enrichment": {
                "category": "design",
                "requirements": [{"text": "Must be based in Kenya."}],
            },
            "reality": {"class": "fresh"},
        }
        with patch("annotation_radar.sources.freehire._fetch_query", return_value=[row]):
            jobs = fetch_freehire(limit=10)
        self.assertEqual(len(jobs), 1)
        job = jobs[0]
        self.assertEqual(job.countries, ["ke"])
        self.assertIn("Must be based in Kenya", job.description)
        self.assertIn("video", job.tags)


class ShortlistTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls) -> None:
        cls.path = Path(__file__).resolve().parents[1] / "data" / "shortlist.json"
        cls.shortlist = load_shortlist(str(cls.path))

    def test_ten_sites_and_all_types_are_covered(self) -> None:
        self.assertEqual(len(self.shortlist.sites), 10)
        self.assertEqual(set(self.shortlist.type_ids), set(TAXONOMY_ORDER))
        self.assertEqual(self.shortlist.missing_types(), [])

    def test_every_site_is_broad_and_high_quality(self) -> None:
        for site in self.shortlist.sites:
            self.assertGreaterEqual(site.coverage_count, 4, site.name)
            self.assertGreaterEqual(site.quality, 80, site.name)
            self.assertNotEqual(site.kenya, "restricted", site.name)
            self.assertTrue(site.url.startswith("https://"), site.name)

    def test_select_orders_by_quality_and_filters_types(self) -> None:
        top = self.shortlist.select(limit=3)
        self.assertEqual([site.rank for site in top], [1, 2, 3])
        threed = self.shortlist.select(types=["3d"])
        self.assertGreaterEqual(len(threed), 5)
        self.assertTrue(all(site.covers("3d") for site in threed))

    def test_missing_types_are_reported(self) -> None:
        ypai = [site for site in self.shortlist.sites if site.name == "YPAI"]
        missing = self.shortlist.missing_types(ypai)
        self.assertIn("3d", missing)
        self.assertIn("multimodal", missing)

    def test_coverage_counts(self) -> None:
        coverage = self.shortlist.coverage()
        self.assertEqual(len(coverage["video"]), 10)
        self.assertEqual(len(coverage["image"]), 10)
        self.assertEqual(len(coverage["audio"]), 8)
        self.assertEqual(len(coverage["3d"]), 7)
        self.assertEqual(len(coverage["multimodal"]), 7)

    def test_missing_file_raises(self) -> None:
        with self.assertRaises(ShortlistError):
            load_shortlist(str(self.path.parent / "does-not-exist.json"))


class ExportTests(unittest.TestCase):
    def test_export_writes_jobs_and_platforms(self) -> None:
        with tempfile.TemporaryDirectory() as temp:
            db_path = os.path.join(temp, "radar.db")
            docs = os.path.join(temp, "docs")
            os.makedirs(docs)
            platforms = os.path.join(temp, "platforms.json")
            shortlist = os.path.join(temp, "shortlist.json")
            with open(platforms, "w", encoding="utf-8") as handle:
                json.dump(
                    [
                        {
                            "name": "Example",
                            "url": "https://example.com",
                            "kenya": "yes",
                            "last_verified": "2026-10-29",
                        }
                    ],
                    handle,
                )
            shutil.copyfile(
                Path(__file__).resolve().parents[1] / "data" / "shortlist.json",
                shortlist,
            )
            connection = connect(db_path)
            upsert_job(
                connection,
                make_job(id="a", description="x" * 5000, countries=["ke"]),
                first_run=True,
            )
            meta = export_all(
                connection,
                docs_dir=docs,
                platforms_path=platforms,
            )
            connection.close()

            self.assertTrue(os.path.exists(os.path.join(docs, "data", "jobs.json")))
            self.assertTrue(os.path.exists(os.path.join(docs, "data", "platforms.json")))
            self.assertTrue(os.path.exists(os.path.join(docs, "data", "shortlist.json")))
            self.assertEqual(meta["platforms_verified"], "2026-10-29")
            self.assertEqual(meta["shortlist_count"], 10)
            self.assertEqual(meta["annotation_types"], list(TAXONOMY_ORDER))
            with open(os.path.join(docs, "data", "jobs.json"), encoding="utf-8") as handle:
                payload = json.load(handle)
            self.assertEqual(len(payload["jobs"]), 1)
            self.assertEqual(len(payload["jobs"][0]["description"]), 3000)
            with open(os.path.join(docs, "data", "shortlist.json"), encoding="utf-8") as handle:
                shortlist_payload = json.load(handle)
            self.assertEqual(len(shortlist_payload["sites"]), 10)


if __name__ == "__main__":
    unittest.main()

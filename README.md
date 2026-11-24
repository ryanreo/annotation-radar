# Annotation Radar

A Kenya-first job radar for **every annotation family** — video, image, audio, text, 3D/LiDAR, and multimodal — plus AI-training / RLHF roles. It scans public job APIs and boards, scores each role for relevance and Kenyan eligibility, stores everything in SQLite, and publishes a static dashboard that puts new Kenya-eligible roles and a **10-site high-quality shortlist** first.

Built for Ryan Eromosele Osagiede (Nairobi) while applying to Beatpulse Labs and similar AI-data companies.

![Python](https://img.shields.io/badge/python-3.10%2B-3776AB) ![Dependencies](https://img.shields.io/badge/runtime%20deps-none-0B6B6B) ![Sources](https://img.shields.io/badge/live%20sources-8-0B6B6B) ![Platforms](https://img.shields.io/badge/platform%20directory-49-0B6B6B) ![Shortlist](https://img.shields.io/badge/top%20shortlist-10-0B6B6B) ![Types](https://img.shields.io/badge/annotation%20types-6-0B6B6B)

---

## Why this exists

Annotation work is scattered across job boards, startup portfolios, and invite-only platforms. Most boards also make it hard to answer the only question that matters from Nairobi:

> Can I actually do this job from Kenya?

Annotation Radar does four things:

1. **Finds the work** — eight public sources, queried with annotation-specific terms.
2. **Covers every annotation family** — video, image, audio, text, 3D/LiDAR, and multimodal, with a machine-checked shortlist.
3. **Scores Kenya eligibility** — explicit Kenya > Africa/EMEA > worldwide > remote-unverified > country-restricted.
4. **Surfaces what is new** — `first_seen` tracking marks roles discovered in the last 48 hours, so repeat scans show genuinely fresh listings rather than the same board.

It is deliberately **stdlib-only** at runtime. No API keys, no paid proxy, no browser automation required. Scrapling is an optional hardening layer for JS-heavy or bot-protected pages.

---

## Quick start

**One-click on Windows:** double-click `run.cmd` (it scans, then opens the dashboard).

Or run the steps manually:

```powershell
cd annotation-radar

# 1. Scan all eight sources (first run is a baseline)
python -m annotation_radar -v scan

# 2. See the best current matches
python -m annotation_radar list --kenya --limit 30

# 3. See only roles discovered in the last 48 hours
python -m annotation_radar list --new --kenya

# 4. See the 10-site shortlist and verify all six annotation types are covered
python -m annotation_radar shortlist --all-types

# 5. Open the dashboard
python -m annotation_radar serve
```

The dashboard is served at **http://127.0.0.1:8787/** (if that port is busy, it automatically tries 8788–8796 and prints the actual URL) and reads `docs/data/*.json`. It is a plain static site, so it can also be hosted on GitHub Pages, Cloudflare Pages, or any static host.

No install step is required. If you prefer an editable install:

```powershell
python -m pip install -e .
annotation-radar scan
```

### First run vs. new roles

The first scan treats everything it finds as a **baseline** (`is_new = 0`). This avoids presenting 300 old listings as "new". On later scans:

- a job never seen before is inserted with `is_new = 1`;
- a job seen before is updated, and keeps its original `first_seen`;
- after 48 hours, `is_new` expires.

That makes `list --new` and the dashboard's **New + Kenya** preset a real change feed, not a board-wide "recently posted" filter.

`scan --reset` is the exception: it deletes the database first and marks everything it finds as new. Use it for a clean demo, not for normal daily tracking. If you change scoring rules, run `reclassify` instead of rescanning — it re-scores stored rows without network calls.

---

## Commands

| Command | What it does |
| --- | --- |
| `python -m annotation_radar scan` | Scan all enabled sources and refresh dashboard data. |
| `python -m annotation_radar scan --source freehire --source aitrainer` | Scan selected sources only. |
| `python -m annotation_radar scan --limit 80` | Raise the per-source cap (default 40). |
| `python -m annotation_radar scan --all --no-export` | Scan without rewriting `docs/data`. |
| `python -m annotation_radar scan --reset` | Clear the local database and treat this scan as fresh (demo / clean rebuild). |
| `python -m annotation_radar reclassify` | Re-score stored jobs after changing rules; no network calls. |
| `python -m annotation_radar list --kenya` | Kenya-eligible and likely roles (score ≥ 65). |
| `python -m annotation_radar list --strict-kenya` | Only explicit Kenya roles (score = 100). |
| `python -m annotation_radar list --new --kenya` | New in the last 48 hours and Kenya-eligible. |
| `python -m annotation_radar list --category video` | Filter by `video`, `image`, `audio`, `llm`, or `general`. |
| `python -m annotation_radar list --query swahili` | Search title, company, description, and tags. |
| `python -m annotation_radar list --new --kenya --sort fit` | Rank new Kenya roles by fit, not just eligibility. |
| `python -m annotation_radar list --json` | Machine-readable output for scripts. |
| `python -m annotation_radar digest` | Write `digest.md` with the current best matches. |
| `python -m annotation_radar platforms --kenya` | Print the curated platform directory. |
| `python -m annotation_radar shortlist --all-types` | Show the 10-site shortlist and verify all six annotation families are covered. |
| `python -m annotation_radar shortlist --type 3d` | Only sites covering 3D/LiDAR; repeat `--type` for multiple requirements. |
| `python -m annotation_radar shortlist --json` | Machine-readable shortlist with coverage matrix. |
| `python -m annotation_radar sources` | List configured live sources. |
| `python -m annotation_radar stats` | Show counts and recent scan runs. |
| `python -m annotation_radar serve --port 8787` | Serve the dashboard locally. |

Global flags go **before** the subcommand: `python -m annotation_radar -v scan`.

---

## How Kenya eligibility is scored

The score is a transparent heuristic, not a legal determination. It is intentionally conservative: a generic "global company" sentence must not turn a US-only role into a Kenya-eligible one.

| Score | Label | Meaning |
| ---: | --- | --- |
| 100 | Kenya eligible | Kenya is explicitly named in the location, country metadata, or description. |
| 85 | Worldwide | Location/description explicitly says worldwide, anywhere, or work-from-anywhere. |
| 82 | Africa eligible | Tagged or described as Africa / sub-Saharan Africa. |
| 74 | Africa / EMEA | EMEA coverage, which includes Kenya. |
| 62 | Remote — verify | Remote, but no country or region stated. Confirm before applying. |
| 35 | Other African country | Lists an African country but not Kenya; treat as restricted until confirmed. |
| 42 | Unclear | No location or remote-eligibility information. |
| 12 / 8 | Country-restricted | Lists countries but not Kenya, or contains an explicit restriction. |
| 0 | Restricted | Explicitly excludes Kenya or restricts to another country. |

Country codes and location text take priority over description-level "remote" language. That ordering is deliberate: it fixed false positives where a Canada-based role mentioned a "global network" and scored as worldwide.

**Always confirm the country requirement on the application page.** Eligibility changes by project, contractor agreement, and payment provider.

---

## Sources

| Source | Type | Why it is included |
| --- | --- | --- |
| **freehire** | Keyless API, 3M+ jobs | Broad ATS coverage, country filters (`countries=ke`, `regions=africa`). |
| **Techstars / Getro** | Startup portfolio board | Includes Beatpulse and other AI-data startups that post contractor roles. |
| **aitrainer.work** | Kenya-filtered HTML board | Aggregates micro1, Turing, Mercor, Ethos, SME Careers, Alignerr, Outlier, and others. |
| **Remotive** | Public JSON API | Remote roles with `candidate_required_location`. |
| **RemoteOK** | Public JSON API | High-volume remote feed. |
| **Jobicy** | Public JSON API | Remote roles with salary and geography metadata. |
| **Himalayas** | Public JSON API | Explicit `locationRestrictions`. |
| **Arbeitnow** | Public JSON API | European remote/visa board; useful for EMEA coverage. |

The radar does **not** scrape LinkedIn, Indeed, or Glassdoor. Those platforms prohibit it in their terms, and the same roles are available through the public sources above. Social discovery is done manually through Agent Reach (see `docs/RESEARCH.md`).

---

## Dashboard

`docs/index.html` is a static dashboard with:

- **Stats**: new + Kenya, Kenya-eligible, jobs tracked, sources with jobs.
- **Top 10 shortlist**: ten high-quality sites, quality scores, Kenya status, and a coverage strip for all six annotation families.
- **New + Kenya** preset: the fastest path to a fresh, eligible role.
- **Filters**: source, category, eligibility, new-only, sort, free-text search.
- **Job cards**: Kenya score, fit score, reason, pay, location, source, age, apply link.
- **Platform directory**: 49 platforms with Kenya status, rate guidance, notes, and a link to the platform.

The dashboard reads:

```text
docs/data/jobs.json       jobs + meta
docs/data/platforms.json  curated platform directory + meta
docs/data/shortlist.json  10-site shortlist + taxonomy + coverage
docs/data/meta.json       counts, sources, categories, generated_at
```

Regenerate it with any `scan`, or directly with `python -m annotation_radar serve` (which exports before serving).

---

## Optional: Scrapling backend

The core scanner uses `urllib` only. For pages that need browser rendering or anti-bot handling:

```powershell
python -m pip install -r requirements-optional.txt

# Polite HTTP fetcher
python -m annotation_radar scan --source techstars --scrapling

# Headless stealth browser (slower; use sparingly)
python -m annotation_radar scan --source techstars --stealth
```

Scrapling is used only for HTML sources (`techstars`, `aitrainer`). API sources ignore the flag. Respect each site's terms and rate limits; the radar sends a descriptive User-Agent and retries conservatively.

---

## Configuration

| Environment variable | Default | Purpose |
| --- | --- | --- |
| `ANNOTATION_RADAR_DB` | `data/radar.db` | SQLite database path. |
| `ANNOTATION_RADAR_PLATFORMS` | `data/platforms.json` | Platform directory path. |
| `ANNOTATION_RADAR_SHORTLIST` | `data/shortlist.json` | 10-site shortlist and annotation taxonomy path. |
| `ANNOTATION_RADAR_NEW_HOURS` | `48` | How long a newly discovered job stays flagged as new. |

---

## Project layout

```text
annotation-radar/
├── annotation_radar/
│   ├── cli.py            # scan / list / digest / platforms / shortlist / stats / sources / serve
│   ├── db.py             # SQLite schema, upsert, first_seen, filters
│   ├── classify.py       # category + relevance scoring
│   ├── eligibility.py    # Kenya heuristic
│   ├── shortlist.py      # 10-site validation, coverage matrix, annotation taxonomy
│   ├── fetch.py          # stdlib HTTP, optional Scrapling, JSON-LD + Getro parsers
│   ├── export.py         # writes docs/data/*.json
│   └── sources/          # eight source adapters
├── data/
│   ├── platforms.json    # 49 curated platforms and boards
│   ├── shortlist.json    # 10 high-quality sites + all-type coverage
│   └── radar.db          # generated SQLite database
├── docs/
│   ├── index.html        # dashboard
│   ├── styles.css
│   ├── app.js
│   ├── RESEARCH.md       # platform research, rates, red flags, social findings
│   ├── SHORTLIST.md      # the 10 sites, coverage matrix, why each one
│   ├── dashboard-preview.png
│   └── data/             # generated dashboard JSON
├── tests/                # stdlib unittest suite
├── run.cmd / run.sh      # one-click scan + dashboard
└── .github/workflows/    # scheduled scan + Pages deploy
```

---

## Tests

```powershell
python -m unittest discover -s tests -v
```

The suite covers classification, Kenya eligibility edge cases, first-run/new-role semantics, database filters, source parsers, salary/date helpers, export output, and the shortlist's 10-site / six-type coverage invariant. It uses only the standard library, so it runs in CI without installing anything.

---

## Deploy

### GitHub Pages

1. Push the project to a repository.
2. Enable **Settings → Pages → Build and deployment → GitHub Actions**.
3. The included workflow runs a scan twice a day and deploys `docs/`.

The dashboard is fully static; no server or database is needed at view time.

### Scheduled scans

`.github/workflows/radar.yml` runs at 06:00 and 18:00 UTC, commits refreshed `docs/data`, and deploys Pages. It can also be triggered manually with **Run workflow**.

---

## Limitations and ethics

- **Eligibility is a heuristic.** A role can be technically open worldwide but require a language, credential, time zone, or payment method that excludes you. Read the listing.
- **Rates vary by project and country.** Platform-level pay ranges are indicative, not offers.
- **Sources change.** Boards rename fields and add bot protection. A failing source is logged in `runs.errors`; other sources still complete.
- **No LinkedIn/Indeed/Glassdoor scraping.** The tool respects those sites' terms and uses public APIs and startup boards instead.
- **No personal data is collected.** The database stores public job listings only.
- **Verify before paying.** No legitimate annotation platform should ask a candidate to pay a fee, buy equipment, or send crypto.

---

## Research

The companion reports are:

- [`docs/SHORTLIST.md`](docs/SHORTLIST.md) — the 10 sites, all-six-type coverage matrix, why each one, and caveats.
- [`docs/RESEARCH.md`](docs/RESEARCH.md) — Beatpulse Labs, 49 platforms, rates, social findings, and a 30-day plan.

The research report covers:

- Beatpulse Labs: company background, funding, hiring signals, contractor reports, and red flags.
- 49 platforms and boards, with Kenya status and rate guidance.
- Rate benchmarks for video annotation and AI-training work.
- GitHub tools that informed the build (Scrapling, JobSpy, freehire, awesome lists).
- Social-media leads found through Agent Reach.
- A practical application plan for the next 30 days.

---

## License

MIT. Job data remains the property of the originating boards and companies.

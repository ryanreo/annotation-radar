from __future__ import annotations

import os
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "data"
DOCS_DIR = ROOT / "docs"

# Editable/source installs read the project directory. A wheel install falls
# back to the copy bundled inside the package.
_PROJECT_PLATFORMS = DATA_DIR / "platforms.json"
_PACKAGED_PLATFORMS = Path(__file__).resolve().parent / "data" / "platforms.json"
_DEFAULT_PLATFORMS = _PROJECT_PLATFORMS if _PROJECT_PLATFORMS.exists() else _PACKAGED_PLATFORMS

_PROJECT_SHORTLIST = DATA_DIR / "shortlist.json"
_PACKAGED_SHORTLIST = Path(__file__).resolve().parent / "data" / "shortlist.json"
_DEFAULT_SHORTLIST = _PROJECT_SHORTLIST if _PROJECT_SHORTLIST.exists() else _PACKAGED_SHORTLIST

DB_PATH = Path(os.environ.get("ANNOTATION_RADAR_DB", DATA_DIR / "radar.db"))
PLATFORMS_PATH = Path(os.environ.get("ANNOTATION_RADAR_PLATFORMS", _DEFAULT_PLATFORMS))
SHORTLIST_PATH = Path(os.environ.get("ANNOTATION_RADAR_SHORTLIST", _DEFAULT_SHORTLIST))
NEW_WINDOW_HOURS = int(os.environ.get("ANNOTATION_RADAR_NEW_HOURS", "48"))

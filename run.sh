#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")"

echo "Scanning public job sources..."
python3 -m annotation_radar scan "$@"

echo
echo "Starting the dashboard (the exact URL is printed below)."
python3 -m annotation_radar serve

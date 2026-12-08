#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
trap 'result=$?; if [ "$result" -ne 0 ]; then printf "\nSetup stopped. Review the message above. Press Return to close. "; read -r _ || true; fi' EXIT
if [[ "$(uname -s)" != Darwin ]]; then
  echo "This setup is for macOS."
  exit 1
fi
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
git ls-remote origin HEAD >/dev/null
.venv/bin/python automation/refresh.py --smoke --interactive
hour_minute="$(osascript -e 'text returned of (display dialog "The two-report test passed. Enter the daily refresh time in 24-hour local time." default answer "08:00" buttons {"Cancel", "Schedule"} default button "Schedule")')"
.venv/bin/python automation/install_daily.py "$hour_minute"
printf '\nDaily refresh scheduled. Press Return to close. '
read -r _

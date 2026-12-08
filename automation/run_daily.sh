#!/bin/bash
set -euo pipefail
ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$ROOT"
printf '\nSynergy refresh started at %s\n' "$(date)"
osascript -e 'display notification "Look for the Synergy browser window. If asked, enter your emailed code there." with title "Synergy refresh starting"' || true
if GIT_TERMINAL_PROMPT=0 .venv/bin/python automation/refresh.py --interactive --publish; then
  osascript -e 'display notification "The validated feed is available in GitHub." with title "Synergy refresh complete"' || true
else
  osascript -e 'display notification "The refresh failed. See Synergy Data Feed in Library/Logs." with title "Synergy refresh needs attention"' || true
  exit 1
fi

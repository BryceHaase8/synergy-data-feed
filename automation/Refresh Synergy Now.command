#!/bin/bash
set -u
agent="gui/$(id -u)/com.synergy-data-feed.daily-refresh"
if launchctl kickstart "$agent"; then
  printf 'Refresh requested. Look for the Synergy browser window and enter the emailed code there if prompted.\n'
else
  printf '\nThe scheduled refresh could not be started. If setup has not finished, run Set Up Daily Refresh.command first.\n'
fi
printf '\nPress Return to close this window. '
read -r _ || true

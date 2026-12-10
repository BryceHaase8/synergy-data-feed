# Synergy refresh runner

Run this from a local checkout of the private feed repository. The runner uses a dedicated Chromium profile and Synergy’s CSV buttons. It stages and validates the 93 exports before publishing a single commit to main. An export failure leaves the previous GitHub snapshot available.

## First run

Use Python 3.10 or later and a local Git setup that can clone and push to this repository over HTTPS.

```sh
python3 -m venv .venv
.venv/bin/python -m pip install playwright
.venv/bin/python -m playwright install chromium
.venv/bin/python automation/refresh.py --login
.venv/bin/python automation/refresh.py --smoke
.venv/bin/python automation/refresh.py
```

Enter credentials only in the browser window opened by the login command. The dedicated profile defaults to `~/.synergy-feed-browser`. It contains Synergy session data and belongs on the local computer.

The smoke test checks one standard and one tracking report. The command without a mode downloads and validates the complete batch in a temporary directory. Both leave GitHub untouched. Once the full dry run succeeds, run this command manually to verify publishing before scheduling it.

```sh
.venv/bin/python automation/refresh.py --publish
```

Schedule the publish command daily with the computer’s task scheduler. Use absolute paths to the checkout and virtual environment Python. Run it as the same account that completed Synergy sign-in and configured Git authentication. If Synergy requires sign-in again, rerun the login command locally. The feed currently targets the 2026–27 NCAA Division I men’s season excluding exhibitions, with totals and a zero minimum.

## Mac daily setup

In Finder, open the cloned repository’s `automation` folder and double-click **Set Up Daily Refresh.command**. You need Python and local Git access. If HTTPS authentication is missing, install [GitHub CLI](https://cli.github.com/) and reopen the setup file. The installer opens GitHub browser sign-in and checks repository access before continuing. The installer sets up Chromium, opens the two-report test, and asks you to confirm the daily time after the test succeeds. The default is 8:00 a.m. in the Mac’s local time.

The Mac’s scheduled job posts a start notification and opens a dedicated browser every day. If Synergy prompts for the emailed code, enter it in that browser. The runner waits for the leaderboard for up to 15 minutes, then exports and publishes automatically as soon as sign-in completes. It does not access your inbox. A failed run keeps the previous GitHub snapshot. The Mac must have a logged-in desktop session to show the sign-in window. Logs are in `~/Library/Logs/Synergy Data Feed/refresh.log`.

If the scheduled run was missed, first check for an open Synergy window after waking the Mac. If none appears, double-click **Refresh Synergy Now.command** in Finder. It starts the installed LaunchAgent on demand, using the same browser profile, GitHub credentials, and log as the scheduled run.

## Shot Creation

The daily run also exports Assisted, Unassisted, Off the Dribble, Off of Movement,
and Stationary to `Player Offense/Shot Creation/`. The five files publish
together when all validate. If a Shot Creation export fails, the original 93
reports still publish and the run logs which Shot Creation report needs attention.
Any previously published Shot Creation files stay available.

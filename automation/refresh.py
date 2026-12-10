"""Download the Synergy pregame feed through its signed-in browser UI."""

import argparse
import csv
from pathlib import Path
import re
import shutil
import subprocess
import tempfile
from urllib.parse import parse_qs, urlencode, urlparse

ROOT = Path(__file__).resolve().parents[1]
REPO = "https://github.com/BryceHaase8/synergy-data-feed.git"
ORIGIN = "https://apps.synergysports.com"
FOLDERS = ("Player Offense", "Player Defense", "Team Style", "Team Tracking")
LEAGUE = "54457dce300969b132fcfb37"
SEASON = "6a7de6ec9654df0a914765ab"
DIVISION = "54457dce300969b132fcfb4a"
FILTERS = {
    "leagueId": LEAGUE,
    "seasonId": SEASON,
    "competitionKeys": LEAGUE + ":CEE",
    "conferenceIds": DIVISION,
    "teamAdjustedComparisonGroupId": "648ac7b0a79824aa31db2b35",
    "playerImpactComparisonGroupId": "648ac7b0a79824aa31db2b37",
    "perGame": "0",
    "cutoff": "0",
    "cutoffPerGame": "0",
    "pageIndex": "0",
}

PLAY_TYPES = {
    "Isolation": 10, "P&R Ball Handler": 11, "Post-Up": 15, "P&R Roll Man": 31,
    "Spot Up": 50, "Off Screen": 67, "Hand Off": 78, "Cut": 81,
    "Offensive Rebounds": 89, "Transition": 92,
}
COVERAGES = {
    "Drop Screener": "ScreenerDefenseSoft",
    "Hedge Screener": "ScreenerDefenseShow",
    "Switch Screener": "ScreenerDefenseSwitch",
    "Trap Screener": "ScreenerDefenseBlitz",
    "Ice Screener": "ScreenerDefenseIce",
    "Over Handler": "BhDefenseOver",
    "Under Handler": "BhDefenseUnder",
}


def reports():
    for folder, kind in (
        ("Player Offense/Play Types", 0), ("Team Style/Offense", 2),
        ("Team Style/Defense", 3),
    ):
        for name, situation in PLAY_TYPES.items():
            yield Path(folder, name + ".csv"), kind, str(situation), None

    groups = [
        ("Player Offense/3PT Contest", 0, 6, "ShotTypeCatchAndShootContest", {
            "0+ Feet": "TightlyContested", "4+ Feet": "Contested",
            "6+ Feet": "Open", "10+ Feet": "WideOpen",
        }),
        ("Player Offense/Drives", 0, 3, "DriveTendencies", {
            "All Drives": "All", "Drive Starts Catch": "StartedAttackingCloseout",
            "Drive Starts Iso": "StartedWithIso", "Drive Starts Two Man": "StartedWithPick",
            "Left Drives": "Left", "Right Drives": "Right",
        }),
        ("Player Offense/Post Ups", 0, 5, "PostTendencies", {
            "All Posts": "All", "Post From Pass": "StartedWithPostPass",
            "Post From Dribble": "DribbledIntoPost", "Post 12 or Less": "StartDistFromHoopRange1",
            "Post 12 to 15": "StartDistFromHoopRange2", "Post 15 to 18": "StartDistFromHoopRange3",
            "Post 18 or More": "StartDistFromHoopRange4", "Post Double": "DoubleTeamed",
            "Post Not Doubled": "NotDoubleTeamed",
        }),
        ("Player Offense/Ball Screen Handler", 0, 2, "PicksBhTendencies", {
            "All PnR": "All", "PnR Goes Left": "AllGoesLeft", "PnR Goes Right": "AllGoesRight",
            "Accepts Left": "AcceptsGoesLeft", "Accepts Right": "AcceptsGoesRight",
            "Rejects Left": "RejectsGoesLeft", "Rejects Right": "RejectsGoesRight",
            "BHD Over": "BhDefenseOver", "BHD Under": "BhDefenseUnder",
            "BHD Switch": "BhDefenseSwitch", "Screener D Drop": "ScreenerDefenseSoft",
            "Screener D Trap": "ScreenerDefenseShow",
        }),
        ("Player Offense/Ball Screen Screener", 0, 1, "PicksScreenerTendencies", {
            "All Screens": "All", "Screen and Roll": "PicksAndRolls", "Screen and Pop": "PicksAndPops",
        }),
        ("Player Defense/Matchups", 1, 8, "ChanceTendenciesDefensiveOffensiveRole", {
            "Guards": "BallHandlers", "Wings": "Wings", "Bigs": "Bigs",
        }),
        ("Player Defense/Actions", 1, 8, "ChanceTendenciesDefensivePlayType", {
            "Drives": "Drives", "Isolation": "Isolations", "Screens": "Picks", "Post Ups": "Posts",
        }),
        ("Team Tracking/Process/Paint", 2, 7, "ChanceTendenciesOffensivePaintTouch", {
            "Paint Touch": "WithTouch", "No Paint Touch": "WithNoTouch",
        }),
        ("Team Tracking/Process/Passes", 2, 7, "ChanceTendenciesOffensivePassesMadePassRange", {
            "0-1 Passes": "1", "2-3 Passes": "2Or3", "4+ Passes": "4",
        }),
        ("Team Tracking/Process/Ball Reversals", 2, 7, "ChanceTendenciesOffensiveBallReversalsRange", {
            "0 Reversals": "1", "1 Reversal": "2", "2 Reversals": "3",
        }),
        ("Team Tracking/Ball Screens/Offense", 2, 2, "PicksBhTendencies", COVERAGES),
        ("Team Tracking/Ball Screens/Defense", 3, 2, "PicksBhTendencies", COVERAGES),
    ]
    for folder, kind, tab, prefix, entries in groups:
        for name, situation in entries.items():
            yield Path(folder, name + ".csv"), kind, prefix + situation, tab


SHOT_CREATION = Path("Player Offense/Shot Creation")


def shot_creation_reports():
    situations = {
        "Assisted": "ShotCreatedFromPotentialAssists",
        "Unassisted": "ShotCreatedFromUnassisted",
        "Off the Dribble": "ShotCreatedOffOfDribble",
        "Off of Movement": "ShotCreatedOffOfMovement",
        "Stationary": "ShotCreatedOffOfStationary",
    }
    for name, situation in situations.items():
        yield SHOT_CREATION / (name + ".csv"), 0, situation, 6


def report_url(kind, situation, tab):
    params = dict(FILTERS, reportType=str(kind), situation=situation)
    if tab is None:
        route = "leaderboards"
        params.update(competitionKey=LEAGUE + ":CEE", conferenceId=DIVISION,
                      orderBy="pointsPerPossession:desc", quickSearchPhrase="")
    else:
        route = "tracking-leaderboards"
        params.update(orderBy="totalEvents:desc", actionType="1", tab=str(tab))
    return f"{ORIGIN}/basketball/{route}?{urlencode(params)}", params


def read_csv(path):
    with path.open(encoding="utf-8-sig", newline="") as stream:
        if stream.readline().strip() != "sep=,":
            stream.seek(0)
        reader = csv.reader(stream)
        header = next(reader, [])
        rows = list(reader)
    if not rows or any(len(row) != len(header) for row in rows):
        raise ValueError(f"Malformed or empty CSV: {path}")
    return header, rows


def export(page, report, target):
    relative, kind, situation, tab = report
    url, params = report_url(kind, situation, tab)
    page.goto(url, wait_until="domcontentloaded", timeout=60_000)
    csv_button = page.get_by_role("button", name="CSV", exact=True)
    page.wait_for_function(
        """() => location.hostname === 'auth.synergysportstech.com' ||
          [...document.querySelectorAll('button')].some(e => e.textContent.trim() === 'CSV' && !e.disabled)""",
        timeout=60_000,
    )
    if urlparse(page.url).hostname == "auth.synergysportstech.com":
        raise RuntimeError("Synergy sign-in required. Run refresh.py --login, then retry.")
    actual = parse_qs(urlparse(page.url).query, keep_blank_values=True)
    for key in ("leagueId", "seasonId", "reportType", "situation", "perGame", "cutoff"):
        if actual.get(key) != [params[key]]:
            raise RuntimeError(f"{relative}: unexpected {key}: {actual.get(key)}")
    page.get_by_text("NCAA Division I", exact=True).first.wait_for(timeout=15_000)
    page.get_by_role("spinbutton").first.wait_for(timeout=15_000)
    if page.get_by_role("spinbutton").first.input_value() != "0":
        raise RuntimeError(f"{relative}: minimum events is not zero")
    if tab is None:
        page.get_by_role("button", name=f"Play Types {relative.stem}", exact=True).wait_for(timeout=15_000)
    with page.expect_download(timeout=90_000) as event:
        csv_button.click(timeout=20_000)
    target.parent.mkdir(parents=True, exist_ok=True)
    event.value.save_as(target)
    header, rows = read_csv(target)
    if relative.parent == SHOT_CREATION:
        required = {"Rank", "Player", "Team", "Total Shots", "FG Att"}
        if not required.issubset(header) or len(header) != len(set(header)):
            raise RuntimeError(f"{relative}: expected a player shot leaderboard CSV")
        count_name = "Total Shots"
    else:
        reference, _ = read_csv(ROOT / relative)
        if header != reference:
            raise RuntimeError(f"{relative}: CSV columns differ from the reference feed")
        count_name = "Poss" if tab is None else next(h for h in header if h.startswith("Total "))
    index = header.index(count_name)
    if not any(row[index] for row in rows) or any(
        row[index] and not re.fullmatch(r"\d+", row[index]) for row in rows
    ):
        raise RuntimeError(f"{relative}: expected whole-number event totals")
    if kind in (2, 3) and len(rows) < 300:
        raise RuntimeError(f"{relative}: only {len(rows)} team rows")
    print(f"{relative}: {len(rows)} rows", flush=True)


def git(*args, cwd=ROOT):
    command = ["git"]
    gh = shutil.which("gh")
    if gh and subprocess.run(
        [gh, "auth", "status", "--hostname", "github.com"],
        stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
    ).returncode == 0:
        command += ["-c", "credential.helper=", "-c", "credential.helper=!gh auth git-credential"]
    return subprocess.check_output([*command, *args], cwd=cwd, text=True).strip()


def publish(stage, checkout, items):
    git("clone", "--quiet", "--branch", "main", REPO, str(checkout))
    for relative, *_ in items:
        destination = checkout / relative
        destination.parent.mkdir(parents=True, exist_ok=True)
        destination.write_bytes((stage / relative).read_bytes())
    git("add", "--", *FOLDERS, cwd=checkout)
    if not git("diff", "--cached", "--name-only", cwd=checkout):
        print("GitHub already contains these exports.")
        return
    git("commit", "-m", "Refresh Synergy pregame exports", cwd=checkout)
    git("push", "origin", "HEAD:main", cwd=checkout)
    commit = git("rev-parse", "HEAD", cwd=checkout)
    if git("ls-remote", "origin", "refs/heads/main", cwd=checkout).split()[0] != commit:
        raise RuntimeError("Could not verify the published GitHub commit")
    print(f"Published {commit}")


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--login", action="store_true")
    modes.add_argument("--smoke", action="store_true", help="Check one standard and one tracking export")
    modes.add_argument("--publish", action="store_true", help="Publish the complete validated batch to GitHub")
    parser.add_argument("--interactive", action="store_true", help="Open Synergy and wait for your sign-in code")
    modes.add_argument("--check-manifest", action="store_true")
    parser.add_argument("--profile", type=Path, default=Path.home() / ".synergy-feed-browser")
    args = parser.parse_args()
    items = list(reports())
    shot_items = list(shot_creation_reports())
    actual = {file.relative_to(ROOT) for folder in FOLDERS for file in (ROOT / folder).rglob("*.csv")}
    base_paths = {item[0] for item in items}
    shot_paths = {item[0] for item in shot_items}
    if len(items) != 93 or len(base_paths) != 93 or not base_paths <= actual <= base_paths | shot_paths:
        raise RuntimeError("The manifest does not match the repository's CSV paths")
    if args.check_manifest:
        print("Verified 93 existing CSV paths and five Shot Creation reports.")
        return

    from playwright.sync_api import Error, sync_playwright

    with tempfile.TemporaryDirectory(prefix="synergy-feed-") as temp:
        stage = Path(temp) / "exports"
        shot_failure = None
        with sync_playwright() as playwright:
            context = playwright.chromium.launch_persistent_context(
                str(args.profile.expanduser()), headless=not (args.login or args.interactive), accept_downloads=True,
            )
            try:
                page = context.pages[0] if context.pages else context.new_page()
                if args.login:
                    page.goto(report_url(0, "10", None)[0], wait_until="domcontentloaded")
                    input("Complete Synergy sign-in in the browser, then press Enter here. ")
                    if urlparse(page.url).hostname != "apps.synergysports.com":
                        raise RuntimeError("Synergy sign-in did not return to the report.")
                    return
                if args.interactive:
                    page.goto(report_url(0, "10", None)[0], wait_until="domcontentloaded")
                    print("Waiting for Synergy. If prompted, complete sign-in in the browser.", flush=True)
                    page.get_by_role("button", name="CSV", exact=True).wait_for(timeout=900_000)
                selected = [items[0], next(item for item in items if item[3] is not None)] if args.smoke else items
                for item in selected:
                    export(page, item, stage / item[0])
                if not args.smoke:
                    for item in shot_items:
                        try:
                            export(page, item, stage / item[0])
                        except (Error, OSError, RuntimeError, ValueError, csv.Error) as exc:
                            shot_failure = f"{item[0]}: {exc}"
                            break
                    if shot_failure is None:
                        selected = selected + shot_items
            finally:
                context.close()
        if args.publish:
            publish(stage, Path(temp) / "checkout", selected)
        else:
            print(f"Validated {len(selected)} exports. GitHub was not changed.")
        if shot_failure:
            status = "The original feed was published. " if args.publish else ""
            raise SystemExit(f"{status}Shot Creation was not refreshed: {shot_failure}")


if __name__ == "__main__":
    main()

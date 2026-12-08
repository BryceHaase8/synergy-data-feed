"""Install the local daily Synergy refresh as a macOS LaunchAgent."""

import os
from pathlib import Path
import plistlib
import re
import subprocess
import sys

ROOT = Path(__file__).resolve().parents[1]
LABEL = "com.synergy-data-feed.daily-refresh"


def main():
    if sys.platform != "darwin":
        raise SystemExit("This scheduler is for macOS.")
    if len(sys.argv) != 2 or not re.fullmatch(r"(?:[01]\d|2[0-3]):[0-5]\d", sys.argv[1]):
        raise SystemExit("Enter local time as HH:MM, for example 07:00.")
    hours, minutes = map(int, sys.argv[1].split(":"))
    folder = Path.home() / "Library" / "LaunchAgents"
    logs = Path.home() / "Library" / "Logs" / "Synergy Data Feed"
    folder.mkdir(parents=True, exist_ok=True)
    logs.mkdir(parents=True, exist_ok=True)
    config = folder / f"{LABEL}.plist"
    domain = f"gui/{os.getuid()}"
    agent = f"{domain}/{LABEL}"
    rendered = plistlib.dumps({
        "Label": LABEL,
        "ProgramArguments": [
            "/bin/bash", str(ROOT / "automation" / "run_daily.sh"),
        ],
        "WorkingDirectory": str(ROOT),
        "EnvironmentVariables": {"PATH": "/opt/homebrew/bin:/usr/local/bin:/usr/bin:/bin"},
        "StartCalendarInterval": {"Hour": hours, "Minute": minutes},
        "StandardOutPath": str(logs / "refresh.log"),
        "StandardErrorPath": str(logs / "refresh.log"),
    })
    previous = config.read_bytes() if config.exists() else None
    was_loaded = subprocess.run(["launchctl", "print", agent], capture_output=True).returncode == 0
    if was_loaded:
        subprocess.run(["launchctl", "bootout", agent], check=True)
    try:
        config.write_bytes(rendered)
        subprocess.run(["launchctl", "bootstrap", domain, str(config)], check=True)
        subprocess.run(["launchctl", "print", agent], stdout=subprocess.DEVNULL, check=True)
    except (OSError, subprocess.CalledProcessError):
        if previous is None:
            config.unlink(missing_ok=True)
        else:
            config.write_bytes(previous)
            if was_loaded:
                subprocess.run(["launchctl", "bootstrap", domain, str(config)], check=False)
        raise
    print(f"Scheduled daily at {sys.argv[1]} in the Mac's local time. Log: {logs / 'refresh.log'}")


if __name__ == "__main__":
    main()

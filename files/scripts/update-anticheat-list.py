#!/usr/bin/env python3
"""Updates the list of games with anti-cheat that medleyos-games uses.

The data is games.json from the repository of Are We Anti-Cheat Yet
(https://github.com/AreWeAntiCheatYet/AreWeAntiCheatYet, MIT license), not its
web page, whose design can change. Only what medleyos-games needs is kept.

It runs in two places:
- In each image build (BlueBuild script module), so that the daily images
  carry a recent list. If the download fails or its format has changed, the
  build goes on with the copy committed in the repository.
- By hand, to refresh that copy: files/scripts/update-anticheat-list.py
"""

import datetime
import json
import os
import sys
import urllib.request
from pathlib import Path

URL = ("https://raw.githubusercontent.com/AreWeAntiCheatYet/"
       "AreWeAntiCheatYet/HEAD/games.json")
LIST = "usr/share/medleyos/anticheat-games.json"
STATUSES = {"Denied", "Broken", "Planned", "Running", "Supported"}
MINIMUM = 500  # games; the real list has more than a thousand


def reduce(games):
    """Keeps name, status, anti-cheats and Steam id. ValueError if unusable."""
    reduced = []
    for game in games:
        try:
            name, status, anticheats = game["name"], game["status"], game["anticheats"]
            steam = (game.get("storeIds") or {}).get("steam") or ""
        except (AttributeError, KeyError, TypeError):
            continue
        if (status in STATUSES and isinstance(name, str) and isinstance(anticheats, list)
                and all(isinstance(a, str) for a in anticheats)):
            reduced.append({"name": name, "status": status.lower(),
                            "anticheats": anticheats, "steam": str(steam)})
    if len(reduced) < MINIMUM:
        raise ValueError(f"only {len(reduced)} usable games: has the format changed?")
    return sorted(reduced, key=lambda game: (game["name"].casefold(), game["steam"]))


def main():
    # BlueBuild sets CONFIG_DIRECTORY for the scripts of an image build.
    building = "CONFIG_DIRECTORY" in os.environ
    target = (Path("/") if building else Path(__file__).resolve().parent.parent / "system") / LIST
    try:
        with urllib.request.urlopen(URL, timeout=60) as response:
            games = reduce(json.load(response))
    except (OSError, ValueError, TypeError) as error:
        print(f"The list was not updated: {error}", file=sys.stderr)
        sys.exit(0 if building else 1)
    data = {
        "source": "https://github.com/AreWeAntiCheatYet/AreWeAntiCheatYet",
        "license": "MIT License, Copyright (c) 2021 Starz0r, Curve",
        "date": datetime.datetime.now(datetime.timezone.utc).date().isoformat(),
    }
    # One game per line, so that the changes can be reviewed.
    lines = ",\n".join(json.dumps(game, ensure_ascii=False) for game in games)
    header = json.dumps(data, ensure_ascii=False, indent=0)[:-2]
    target.write_text(f'{header},\n"games": [\n{lines}\n]\n}}\n', encoding="utf-8")
    print(f"{len(games)} games written to {target}")


if __name__ == "__main__":
    main()

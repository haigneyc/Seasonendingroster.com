#!/usr/bin/env python3
"""Import final-week Yahoo player lists. Run after generating the season pages."""
import argparse
import json
from pathlib import Path
import xml.etree.ElementTree as ET

import requests

ROOT = Path(__file__).resolve().parents[1]
PUBLIC = ROOT / "site_data"


def yahoo_token():
    config = json.loads((ROOT / "oauth2.json").read_text(encoding="utf-8"))
    token = json.loads((ROOT / "token.json").read_text(encoding="utf-8"))
    response = requests.post(
        "https://api.login.yahoo.com/oauth2/get_token",
        auth=(config["client_id"], config["client_secret"]),
        data={"grant_type": "refresh_token", "refresh_token": token["refresh_token"],
              "redirect_uri": config["redirect_uri"]}, timeout=30,
    )
    response.raise_for_status()
    return response.json()["access_token"]


def final_lineup(session, entry):
    url = f"https://fantasysports.yahooapis.com/fantasy/v2/team/{entry['key']}/roster;week={entry['week']}"
    response = session.get(url, timeout=30)
    response.raise_for_status()
    # Strip Yahoo's XML namespace so every field is scoped to its team/player.
    root = ET.fromstring(response.content)
    for node in root.iter():
        node.tag = node.tag.rsplit("}", 1)[-1]
    team = root.find("team")
    if team is None or team.findtext("team_key") != entry["key"]:
        raise ValueError("Unexpected Yahoo team")
    roster = team.find("roster")
    if roster is None or roster.findtext("week") != str(entry["week"]):
        raise ValueError("Yahoo did not return the requested final week")
    players = []
    for player in roster.findall("players/player"):
        name = player.findtext("name/full")
        position = player.findtext("selected_position/position")
        if not name or not position:
            raise ValueError("Incomplete player entry")
        players.append({"name": name, "position": position, "team": player.findtext("editorial_team_abbr", "")})
    if not players:
        raise ValueError("No archived players")
    return players


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--season", type=int, action="append", help="Limit import to this season (repeatable)")
    args = parser.parse_args()
    archive = json.loads((PUBLIC / "roster_archive.json").read_text(encoding="utf-8"))["franchises"]
    seasons = sorted({r["season"] for rows in archive.values() for r in rows})
    if args.season and set(args.season) - set(seasons):
        parser.error("Requested season is outside the team archive")
    pending = [s for s in args.season or seasons if not (PUBLIC / f"rosters_{s}.json").exists()]
    if not pending:
        print("All requested seasons already have snapshots.")
        return
    if not all((ROOT / name).exists() for name in ["oauth2.json", "token.json"]):
        parser.exit(1, "Yahoo authorization required. Configure oauth2.json and run scripts/yahoo_auth_cli.py locally.\n")
    with requests.Session() as session:
        session.headers["Authorization"] = "Bearer " + yahoo_token()
        failed = []
        for season in pending:
            snapshot = []
            try:
                for owner, rows in archive.items():
                    for entry in rows:
                        if entry["season"] == season:
                            snapshot.append({"owner": owner, "team_name": entry["team"], "week": entry["week"],
                                             "players": final_lineup(session, entry)})
            except (requests.RequestException, ValueError, ET.ParseError) as error:
                print(f"{season}: {error}")
                failed.append(season)
                continue
            target = PUBLIC / f"rosters_{season}.json"
            temp = target.with_suffix(".json.tmp")
            temp.write_text(json.dumps(snapshot, ensure_ascii=False, indent=2), encoding="utf-8")
            temp.replace(target)
            print(f"{season}: saved {len(snapshot)} teams")
        print("Run scripts/generate_season_pages.py to refresh the archive index.")
        if failed:
            raise SystemExit(1)


if __name__ == "__main__":
    main()

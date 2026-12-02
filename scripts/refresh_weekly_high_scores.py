"""Refresh the public weekly prize standings from finalized Yahoo scoreboards."""
import json
from pathlib import Path
from xml.etree import ElementTree

import requests


def main():
    path = Path("site_data/weekly_high_scores.json")
    previous = json.loads(path.read_text(encoding="utf-8"))
    season, league_id = previous["season"], previous["league_id"]
    session = requests.Session()
    token = json.loads(Path("token.json").read_text())["access_token"]
    session.headers["Authorization"] = f"Bearer {token}"

    def fetch(resource):
        response = session.get(
            f"https://fantasysports.yahooapis.com/fantasy/v2/{resource}", timeout=30
        )
        response.raise_for_status()
        return ElementTree.fromstring(response.content)

    games = fetch(f"games;game_codes=nfl;seasons={season}")
    game = games.findtext(".//{*}game/{*}game_key")
    league = f"league/{game}.l.{league_id}"
    settings = fetch(f"{league}/settings")
    playoff_week = int(settings.findtext(".//{*}playoff_start_week"))
    current_week = int(settings.findtext(".//{*}current_week"))
    teams = {
        team.findtext("{*}team_id"): team.findtext("{*}name")
        for team in fetch(f"{league}/teams").findall(".//{*}teams/{*}team")
    }
    if len(teams) != int(settings.findtext(".//{*}num_teams")) or not all(teams.values()):
        raise ValueError("Incomplete Yahoo team list")
    weeks = []
    for week in range(1, min(current_week + 1, playoff_week)):
        board = fetch(f"{league}/scoreboard;week={week}")
        games = board.findall(".//{*}matchups/{*}matchup")
        if not games or any(game.findtext("{*}status") != "postevent" for game in games):
            break
        scores = {
            team.findtext("{*}team_id"): float(team.findtext("{*}team_points/{*}total"))
            for game in games for team in game.findall("{*}teams/{*}team")
        }
        if scores.keys() != teams.keys():
            raise ValueError(f"Incomplete Yahoo scoreboard for Week {week}")
        high = max(scores.values())
        weeks.append({"week": week, "score": high,
                      "winners": sorted(key for key, score in scores.items() if score == high)})
    if len(weeks) < len(previous["weeks"]):
        raise ValueError("Yahoo returned fewer completed weeks than the published standings")
    updated = dict(previous, teams=teams, weeks=weeks)
    if updated != previous:
        path.write_text(json.dumps(updated, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")


if __name__ == "__main__":
    main()
